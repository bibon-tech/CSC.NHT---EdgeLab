"""
OpenVINO YOLOv8 Person Detector Module for EcoZone AI.
Includes multi-threaded inference, class 0 (person) filtering, bottom-center zone mapping,
and a robust mock detection fallback for simulation mode or missing models.
"""

# =============================================================================
# KHỐI 1: Nhập thư viện, đọc cài đặt AI và kiểm tra thư viện OpenVINO
# - Chức năng: Nạp các thư viện cần thiết, đọc đường dẫn mô hình AI YOLOv8,
#   ngưỡng độ tin cậy (0.35), lớp cần tìm (lớp 0 = con người) và kiểm tra xem
#   máy tính đã cài OpenVINO để chạy AI thật hay chưa.
# - Kết quả khi chạy: Có sẵn cấu hình AI và biến OPENVINO_AVAILABLE (True/False).
# =============================================================================
import os         # Dùng để kiểm tra file mô hình AI có tồn tại trên ổ cứng không
import logging    # Dùng để ghi nhật ký hoạt động / cảnh báo
import threading  # Dùng để tạo ổ khóa (Lock) cho phép chạy AI an toàn giữa nhiều luồng
from typing import Tuple, List, Optional
import numpy as np  # Xử lý mảng số lớn (đầu vào/ra của mạng AI)
import cv2          # OpenCV: thu phóng ảnh, chuẩn bị dữ liệu và lọc khung trùng lặp (NMS)

try:
    import config
    MODEL_XML = getattr(config, "MODEL_XML", "models/yolov8n_openvino_model/yolov8n.xml")
    CONF_THRESHOLD = getattr(config, "CONFIDENCE_THRESHOLD", 0.35)
    VALID_CLASS_IDS = getattr(config, "VALID_CLASS_IDS", [0])
    IS_SIMULATION = getattr(config, "IS_SIMULATION", False)
    WARP_WIDTH = getattr(config, "WARP_WIDTH", 600)
    WARP_HEIGHT = getattr(config, "WARP_HEIGHT", 400)
except ImportError:
    try:
        from .. import config  # type: ignore
        MODEL_XML = getattr(config, "MODEL_XML", "models/yolov8n_openvino_model/yolov8n.xml")
        CONF_THRESHOLD = getattr(config, "CONFIDENCE_THRESHOLD", 0.35)
        VALID_CLASS_IDS = getattr(config, "VALID_CLASS_IDS", [0])
        IS_SIMULATION = getattr(config, "IS_SIMULATION", False)
        WARP_WIDTH = getattr(config, "WARP_WIDTH", 600)
        WARP_HEIGHT = getattr(config, "WARP_HEIGHT", 400)
    except ImportError:
        MODEL_XML = "models/yolov8n_openvino_model/yolov8n.xml"
        CONF_THRESHOLD = 0.35
        VALID_CLASS_IDS = [0]
        IS_SIMULATION = False
        WARP_WIDTH = 600
        WARP_HEIGHT = 400

# Lấy hàm get_zone_id để đổi tọa độ bàn chân người sang mã ô 0..5
from core.transform import get_zone_id

logger = logging.getLogger(__name__)

# Thử nhập động cơ OpenVINO (thư viện giúp chạy AI nhanh trên CPU như Raspberry Pi)
# Hỗ trợ cả bản OpenVINO mới (openvino) và bản cũ (openvino.runtime)
OPENVINO_AVAILABLE = False
try:
    from openvino import Core
    OPENVINO_AVAILABLE = True
except ImportError:
    try:
        from openvino.runtime import Core
        OPENVINO_AVAILABLE = True
    except ImportError:
        OPENVINO_AVAILABLE = False


# =============================================================================
# KHỐI 2: Lớp YOLOv8OpenVINODetector — "Bộ não AI" nhận diện người thật
# - Chức năng: Nạp mô hình YOLOv8 để tìm người trong khung hình camera. Nếu
#   không có file AI hoặc đang chạy chế độ mô phỏng thì tự chuyển sang chế độ
#   giả lập (_detect_mock) để toàn hệ thống vẫn chạy trơn tru.
# =============================================================================
class YOLOv8OpenVINODetector:
    """
    YOLOv8 OpenVINO Person Detector with thread safety and simulation/mock fallback.
    """

    # -------------------------------------------------------------------------
    # Khối khởi tạo (__init__): Nạp mô hình AI lên CPU (hoặc bật chế độ giả lập)
    # - Kết quả khi chạy: Nếu nạp thành công -> self.use_real_model = True và
    #   sẵn sàng dự đoán; nếu thiếu file/đang mô phỏng -> self.use_real_model = False.
    # -------------------------------------------------------------------------
    def __init__(
        self,
        model_xml: Optional[str] = None,
        conf_threshold: Optional[float] = None,
        valid_class_ids: Optional[list[int]] = None,
        is_simulation: Optional[bool] = None,
    ) -> None:
        self.model_xml = model_xml if model_xml is not None else MODEL_XML
        self.conf_threshold = conf_threshold if conf_threshold is not None else CONF_THRESHOLD
        self.valid_class_ids = valid_class_ids if valid_class_ids is not None else VALID_CLASS_IDS
        self.is_simulation = is_simulation if is_simulation is not None else IS_SIMULATION

        # threading.Lock(): ổ khóa đảm bảo mỗi lần chỉ có 1 khung hình đi qua bộ não AI
        self._lock = threading.Lock()
        self.use_real_model = False
        self.compiled_model = None
        self.input_layer = None
        self.output_layer = None

        # os.path.exists(): kiểm tra file mô hình (.xml) có thực sự nằm trên máy không
        if OPENVINO_AVAILABLE and not self.is_simulation and os.path.exists(self.model_xml):
            try:
                # Core(): khởi động động cơ OpenVINO
                core = Core()
                # core.read_model(): đọc cấu trúc mạng nơ-ron YOLOv8 từ ổ cứng
                model = core.read_model(model=self.model_xml)
                try:
                    # core.compile_model(): "dịch" mô hình sang mã tối ưu cho CPU (ưu tiên độ trễ thấp, 4 luồng)
                    self.compiled_model = core.compile_model(
                        model=model,
                        device_name="CPU",
                        config={"PERFORMANCE_HINT": "LATENCY", "INFERENCE_NUM_THREADS": 4},
                    )
                except Exception:
                    # Nếu CPU không hỗ trợ cấu hình nâng cao thì biên dịch kiểu mặc định
                    self.compiled_model = core.compile_model(model=model, device_name="CPU")
                # Lấy cổng đầu vào (input) và cổng đầu ra (output) của mô hình AI
                self.input_layer = self.compiled_model.input(0)
                self.output_layer = self.compiled_model.output(0)
                self.use_real_model = True
                logger.info("OpenVINO YOLOv8 Detector initialized successfully from %s", self.model_xml)
            except Exception as e:
                logger.warning("Failed to compile OpenVINO model %s: %s. Using mock detection fallback.", self.model_xml, e)
                self.use_real_model = False
        else:
            logger.info("OpenVINO IR model unavailable at %s or simulation mode active. Using mock detection fallback.", self.model_xml)
            self.use_real_model = False

    # =========================================================================
    # KHỐI 3: Hàm detect — Cửa vào chính để nhận diện người và gán ô
    # - Chức năng: Kiểm tra ảnh hợp lệ, rồi quyết định chạy bằng AI thật
    #   (_detect_openvino) hay chạy bằng bộ giả lập (_detect_mock).
    # - Kết quả khi chạy: Trả về cặp (occupied_zones, total_people_count) gồm
    #   danh sách 6 ô [0/1] và tổng số người phát hiện được.
    # =========================================================================
    def detect(
        self,
        frame: np.ndarray,
        transformer=None,
        force_mock: bool = False,
    ) -> Tuple[List[int], int]:
        """
        Thread-safe detection and zone mapping.
        Accepts an optional PerspectiveTransformer; if provided, detection runs on the raw
        frame (better quality) and bounding box anchor points are mapped through the
        perspective matrix for accurate zone assignment.

        Returns:
            (occupied_zones, total_people_count):
            occupied_zones: list of 6 integers (0 or 1)
            total_people_count: int
        """
        with self._lock:
            # Kiểm tra ảnh có bị rỗng hoặc sai định dạng không; nếu hỏng trả về 6 ô trống
            if (
                frame is None
                or not isinstance(frame, np.ndarray)
                or frame.size == 0
                or frame.ndim != 3
                or frame.shape[2] != 3
                or not np.issubdtype(frame.dtype, np.number)
            ):
                return [0] * 6, 0

            # Chọn nhánh xử lý: ép giả lập -> _detect_mock; có AI thật -> _detect_openvino
            if force_mock:
                return self._detect_mock(frame, transformer=transformer)
            elif self.use_real_model and self.compiled_model is not None:
                return self._detect_openvino(frame, transformer=transformer)
            else:
                return self._detect_mock(frame, transformer=transformer)

    # =========================================================================
    # KHỐI 4: Hàm _detect_openvino — Chạy AI YOLOv8 thật để tìm người
    # - Chức năng: Chuẩn bị ảnh 640x640 -> đưa vào AI dự đoán -> lọc bỏ dự đoán
    #   mơ hồ -> xóa khung bị trùng (NMS) -> chiếu tọa độ bàn chân sang bàn phẳng
    #   600x400 -> xác định từng ô 0..5.
    # - Kết quả khi chạy: Trả về (occupied_zones, total_people) dựa trên người thật.
    # =========================================================================
    def _detect_openvino(self, frame: np.ndarray, transformer=None) -> Tuple[List[int], int]:
        # Bước 1: Kiểm tra an toàn đầu vào và danh sách lớp (class ID) cần nhận diện
        if (
            frame is None
            or not isinstance(frame, np.ndarray)
            or frame.size == 0
            or frame.ndim != 3
            or frame.shape[2] != 3
            or not np.issubdtype(frame.dtype, np.number)
        ):
            return [0] * 6, 0

        if not self.valid_class_ids:
            return [0] * 6, 0

        if frame.dtype != np.uint8:
            frame = np.clip(
                np.nan_to_num(frame, nan=0.0, posinf=255.0, neginf=0.0),
                0,
                255,
            ).astype(np.uint8)

        # Lưu chiều cao (orig_h) và chiều rộng (orig_w) của ảnh gốc để lát nữa đổi lại tọa độ
        orig_h, orig_w = frame.shape[:2]

        # Bước 2: Đóng gói ảnh theo đúng chuẩn mà YOLOv8 yêu cầu
        # cv2.dnn.blobFromImage(): 1 phát làm 4 việc cực nhanh bằng C++:
        #   1) chia độ sáng cho 255 (về 0..1), 2) đổi cỡ về 640x640,
        #   3) đảo kênh màu BGR -> RGB, 4) xếp lại chiều mảng cho AI đọc được.
        input_tensor = cv2.dnn.blobFromImage(
            frame,
            scalefactor=1.0 / 255.0,
            size=(640, 640),
            swapRB=True,
            crop=False,
        )

        # Bước 3: Cho bộ não AI dự đoán -> thu về bảng 8.400 dự đoán thô (shape: 84 x 8400)
        # (4 dòng đầu là tọa độ khung [cx, cy, w, h], 80 dòng sau là điểm tin cậy cho 80 loại vật thể)
        results = self.compiled_model([input_tensor])[self.output_layer]
        raw_out = results[0]  # Shape: (84, 8400)

        # Bước 4: Chỉ lấy điểm tin cậy của lớp cần tìm (mặc định lớp 0 = "person" nằm ở hàng 4)
        if len(self.valid_class_ids) == 1:
            scores = raw_out[4 + self.valid_class_ids[0], :]
        else:
            scores = np.max(raw_out[[4 + cid for cid in self.valid_class_ids], :], axis=0)

        # np.flatnonzero(): tìm nhanh vị trí các dự đoán có độ tự tin >= ngưỡng (vd >= 0.35 = 35%)
        valid_indices = np.flatnonzero(scores >= self.conf_threshold)

        if valid_indices.size == 0:
            return [0] * 6, 0

        # Chỉ giữ lại các dự đoán đạt chuẩn và xoay bảng (transpose .T) để dễ duyệt từng người
        valid_preds = raw_out[:, valid_indices].T  # Shape: (M, 84)
        valid_scores = scores[valid_indices]

        if len(valid_preds) == 0:
            return [0] * 6, 0

        # Bước 5: Đổi tọa độ khung từ cỡ 640x640 về lại cỡ ảnh gốc
        boxes = []
        scale_x = orig_w / 640.0
        scale_y = orig_h / 640.0

        for pred in valid_preds:
            cx, cy, w, h = pred[0], pred[1], pred[2], pred[3]
            x1 = (cx - w / 2.0) * scale_x
            y1 = (cy - h / 2.0) * scale_y
            bw = w * scale_x
            bh = h * scale_y
            boxes.append([int(x1), int(y1), int(bw), int(bh)])

        # Bước 6: Lọc khung chồng chéo bằng NMS (Non-Maximum Suppression)
        # cv2.dnn.NMSBoxes(): AI thường vẽ 2-3 khung đè lên cùng 1 người; hàm này giữ lại
        # khung tự tin nhất và xóa các khung bị chồng quá 45% (0.45) để không đếm trùng 1 người thành 2.
        indices = cv2.dnn.NMSBoxes(boxes, valid_scores.tolist(), self.conf_threshold, 0.45)

        occupied_zones = [0] * 6
        if len(indices) == 0:
            return occupied_zones, 0

        if isinstance(indices, tuple):
            indices = indices[0]
        else:
            indices = indices.flatten()

        total_people = 0

        # Bước 7: Với mỗi người hợp lệ, lấy điểm bàn chân -> chiếu lên bản đồ 600x400 -> gán ô 0..5
        for idx in indices:
            pred = valid_preds[idx]
            cx_net, cy_net, h_net = pred[0], pred[1], pred[3]
            # Điểm chính giữa cạnh dưới khung = vị trí bàn chân chạm sàn
            x_center_raw = cx_net * scale_x
            y_max_raw = (cy_net + h_net / 2.0) * scale_y
            # Nếu có transformer -> chiếu điểm bàn chân từ ảnh camera nghiêng sang bản đồ phẳng 600x400
            if transformer is not None:
                try:
                    pt_warped = transformer.transform_point(x_center_raw, y_max_raw)
                    x_center, y_max = float(pt_warped[0]), float(pt_warped[1])
                    # Người đứng ngoài vùng bàn/phòng đã căn chỉnh thì bỏ qua
                    if not (0.0 <= x_center <= float(WARP_WIDTH) and 0.0 <= y_max <= float(WARP_HEIGHT)):
                        continue
                except Exception:
                    x_center, y_max = x_center_raw, y_max_raw
            else:
                x_center, y_max = x_center_raw, y_max_raw

            # Đổi tọa độ bàn chân sang mã ô 0..5 và bật ô đó thành 1
            zone_id = get_zone_id(x_center, y_max)
            occupied_zones[zone_id] = 1
            total_people += 1

        return occupied_zones, total_people

    # =========================================================================
    # KHỐI 5: Hàm _detect_mock — Bộ nhận diện giả lập khi không có file AI
    # - Chức năng: Tìm "người giả màu xanh lá" được vẽ bởi luồng mô phỏng
    #   (VisionStream._generate_synthetic_frame) để vẫn test được cả hệ thống.
    # - Kết quả khi chạy: Trả về (occupied_zones, total_people) giống hệt AI thật.
    # =========================================================================
    def _detect_mock(self, frame: np.ndarray, transformer=None) -> Tuple[List[int], int]:
        """
        Mock detection engine for simulation mode or missing model files.
        Detects green synthetic target shapes in frames (from synthetic stream) or returns standard mock results.
        """
        if (
            frame is None
            or not isinstance(frame, np.ndarray)
            or frame.size == 0
            or frame.ndim != 3
            or frame.shape[2] != 3
            or not np.issubdtype(frame.dtype, np.number)
        ):
            return [0] * 6, 0

        if frame.dtype != np.uint8:
            frame = np.clip(
                np.nan_to_num(frame, nan=0.0, posinf=255.0, neginf=0.0),
                0,
                255,
            ).astype(np.uint8)

        occupied_zones = [0] * 6

        # Đổi ảnh sang HSV và lọc riêng màu xanh lá đậm của hình người giả lập
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        lower_green = np.array([55, 150, 100], dtype=np.uint8)
        upper_green = np.array([85, 255, 255], dtype=np.uint8)
        mask = cv2.inRange(hsv, lower_green, upper_green)

        # Tìm các mảng màu xanh lá có diện tích > 50 pixel (bỏ qua chấm nhiễu nhỏ)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        valid_contours = [c for c in contours if cv2.contourArea(c) > 50]

        total_people = 0
        for contour in valid_contours:
            # Lấy điểm đáy của hình người màu xanh lá, quy đổi tọa độ (nếu có) rồi gán ô 0..5
            x, y, w, h = cv2.boundingRect(contour)
            x_center = float(x + w / 2.0)
            y_max = float(y + h)

            if transformer is not None:
                try:
                    pt_warped = transformer.transform_point(x_center, y_max)
                    x_center, y_max = float(pt_warped[0]), float(pt_warped[1])
                    if not (0.0 <= x_center <= float(WARP_WIDTH) and 0.0 <= y_max <= float(WARP_HEIGHT)):
                        continue
                except Exception:
                    pass

            zone_id = get_zone_id(x_center, y_max)
            occupied_zones[zone_id] = 1
            total_people += 1

        return occupied_zones, total_people
