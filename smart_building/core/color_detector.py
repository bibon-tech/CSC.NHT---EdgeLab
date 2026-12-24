"""
Color Detection Module for EcoZone AI Smart Building System.
Detects yellow proxy objects (such as yellow sticker cups) in camera / warped frames,
cleans morphological noise, extracts contours, computes bottom-center anchors,
optionally applies perspective transform, and maps detections to 6 zones.
"""

# =============================================================================
# KHỐI 1: Nhập thư viện & đọc thông số màu vàng mặc định
# - Chức năng: Nạp thư viện xử lý ảnh (cv2), tính toán mảng số (numpy), khóa
#   luồng (threading), hàm chia ô (get_zone_id) và lấy ngưỡng màu vàng từ config.py.
# - Vì sao có nhiều lớp try/except: Nếu không tìm thấy file config.py thì tự
#   dùng bộ số mặc định để chương trình vẫn chạy bình thường, không bị lỗi.
# - Kết quả khi chạy: Có sẵn ngưỡng màu vàng HSV [20, 100, 100] -> [35, 255, 255],
#   diện tích tối thiểu 500 pixel và kích thước mặt bàn 600x400.
# =============================================================================
import logging    # Ghi lại nhật ký hoạt động của chương trình
import threading  # Chạy song song mà không dẫm lên nhau (tạo ổ khóa RLock bảo vệ dữ liệu)
from typing import List, Optional, Sequence, Tuple, Union
import cv2          # Thư viện OpenCV chuyên xử lý hình ảnh
import numpy as np  # Thư viện xử lý mảng số (ảnh là mảng các điểm ảnh)

try:
    import config
    # getattr(): lấy giá trị từ file config.py, nếu thiếu thì lấy giá trị mặc định phía sau
    COLOR_YELLOW_HSV_LOWER = getattr(config, "COLOR_YELLOW_HSV_LOWER", [20, 100, 100])
    COLOR_YELLOW_HSV_UPPER = getattr(config, "COLOR_YELLOW_HSV_UPPER", [35, 255, 255])
    COLOR_MIN_CONTOUR_AREA = getattr(config, "COLOR_MIN_CONTOUR_AREA", 500)
    WARP_WIDTH = getattr(config, "WARP_WIDTH", 600)
    WARP_HEIGHT = getattr(config, "WARP_HEIGHT", 400)
except ImportError:
    try:
        from .. import config  # type: ignore
        COLOR_YELLOW_HSV_LOWER = getattr(config, "COLOR_YELLOW_HSV_LOWER", [20, 100, 100])
        COLOR_YELLOW_HSV_UPPER = getattr(config, "COLOR_YELLOW_HSV_UPPER", [35, 255, 255])
        COLOR_MIN_CONTOUR_AREA = getattr(config, "COLOR_MIN_CONTOUR_AREA", 500)
        WARP_WIDTH = getattr(config, "WARP_WIDTH", 600)
        WARP_HEIGHT = getattr(config, "WARP_HEIGHT", 400)
    except ImportError:
        COLOR_YELLOW_HSV_LOWER = [20, 100, 100]
        COLOR_YELLOW_HSV_UPPER = [35, 255, 255]
        COLOR_MIN_CONTOUR_AREA = 500
        WARP_WIDTH = 600
        WARP_HEIGHT = 400

# Lấy hàm get_zone_id từ transform.py để quy đổi tọa độ (x, y) thành mã ô 0..5
from core.transform import get_zone_id

# Tạo bộ ghi nhật ký riêng cho file color_detector.py
logger = logging.getLogger(__name__)


# =============================================================================
# KHỐI 2: Lớp ColorDetector — "Đôi mắt" tìm đồ vật màu vàng trên sa bàn
# - Chức năng: Lọc màu vàng từ ảnh camera, quét nhiễu, chống lóa đèn LED, đếm
#   số vật màu vàng và chỉ ra ô nào trong 6 ô đang có vật.
# =============================================================================
class ColorDetector:
    """
    HSV Color Detector for identifying yellow markers/proxies in 30x40cm physical model.
    Provides thread-safe detection and binary mask inspection.
    """

    def __init__(
        self,
        lower_hsv: Optional[Union[np.ndarray, Sequence[int]]] = None,
        upper_hsv: Optional[Union[np.ndarray, Sequence[int]]] = None,
        min_contour_area: Optional[float] = None,
        morph_kernel_size: Tuple[int, int] = (5, 5),
        enable_glare_recovery: bool = True,
    ) -> None:
        """
        Initialize ColorDetector with HSV bounds, minimum contour area, and structuring element.

        Args:
            lower_hsv: Lower HSV threshold bounds [H, S, V] (default [20, 100, 100])
            upper_hsv: Upper HSV threshold bounds [H, S, V] (default [35, 255, 255])
            min_contour_area: Minimum contour pixel area to retain (default 500.0)
            morph_kernel_size: Kernel size tuple for morphological opening/closing
            enable_glare_recovery: Recover specular-glared highlights adjacent to valid detections
        """
        # ---------------------------------------------------------------------
        # Khối khởi tạo (__init__): Chuẩn bị ngưỡng màu, diện tích và các "cọ lau nhiễu"
        # - Kết quả khi chạy: Tạo xong đối tượng ColorDetector với đầy đủ thông
        #   số HSV, bộ lọc nhiễu và ổ khóa luồng an toàn.
        # ---------------------------------------------------------------------
        raw_lower = lower_hsv if lower_hsv is not None else COLOR_YELLOW_HSV_LOWER
        raw_upper = upper_hsv if upper_hsv is not None else COLOR_YELLOW_HSV_UPPER

        # np.array(..., dtype=np.uint8): lưu ngưỡng màu dạng mảng số nguyên 0..255 đúng chuẩn OpenCV
        self.lower_hsv = np.array(raw_lower, dtype=np.uint8)
        self.upper_hsv = np.array(raw_upper, dtype=np.uint8)

        raw_area = min_contour_area if min_contour_area is not None else COLOR_MIN_CONTOUR_AREA
        self.min_contour_area = float(raw_area)

        self.morph_kernel_size = morph_kernel_size
        # cv2.getStructuringElement(): tạo các "cây cọ" hình chữ nhật/hình tròn để lau nhiễu và vá lỗ ảnh
        self.kernel = cv2.getStructuringElement(cv2.MORPH_RECT, morph_kernel_size)# Cọ 5x5 lau nhiễu chính
        self._seed_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))# Cọ nhỏ 3x3 giữ viền cốc mỏng
        self.enable_glare_recovery = bool(enable_glare_recovery)
        self._glare_halo_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))# Cọ tròn 15x15 cứu vùng bị chói đèn
        self._last_mask = None

        # threading.RLock(): ổ khóa đảm bảo không có 2 luồng nào sửa/đọc cài đặt cùng lúc
        self._lock = threading.RLock()
        logger.info(
            "ColorDetector initialized with HSV [%s - %s], min_area=%.1f, kernel=%s",
            self.lower_hsv.tolist(),
            self.upper_hsv.tolist(),
            self.min_contour_area,
            self.morph_kernel_size,
        )

    # =========================================================================
    # KHỐI 3: Đổi & xem cài đặt trực tiếp (update_config & get_config)
    # - Chức năng: Cho phép giao diện web chỉnh lại ngưỡng màu vàng, diện tích
    #   tối thiểu, hoặc bật/tắt chống lóa ngay khi camera đang chạy.
    # - Kết quả khi chạy: Cập nhật cấu hình mới và trả về từ điển (dict) chứa
    #   các thông số hiện tại để gửi lên web (dạng JSON).
    # =========================================================================
    def update_config(
        self,
        lower_hsv: Optional[Union[np.ndarray, Sequence[int]]] = None,
        upper_hsv: Optional[Union[np.ndarray, Sequence[int]]] = None,
        min_contour_area: Optional[float] = None,
        enable_glare_recovery: Optional[bool] = None,
    ) -> dict:
        """Dynamically update HSV bounds, minimum contour area, and glare recovery setting."""
        with self._lock:
            if lower_hsv is not None:
                self.lower_hsv = np.array(lower_hsv, dtype=np.uint8)
            if upper_hsv is not None:
                self.upper_hsv = np.array(upper_hsv, dtype=np.uint8)
            if min_contour_area is not None:
                # max(10.0, ...): không cho diện tích tối thiểu nhỏ hơn 10 để tránh bắt nhầm 1-2 điểm bụi
                self.min_contour_area = max(10.0, float(min_contour_area))
            if enable_glare_recovery is not None:
                self.enable_glare_recovery = bool(enable_glare_recovery)
            return {
                "lower_hsv": self.lower_hsv.tolist(),
                "upper_hsv": self.upper_hsv.tolist(),
                "min_contour_area": float(self.min_contour_area),
                "enable_glare_recovery": bool(self.enable_glare_recovery),
            }

    def get_config(self) -> dict:
        """Return current detector configuration as JSON-serializable dict."""
        with self._lock:
            return {
                "lower_hsv": self.lower_hsv.tolist(),
                "upper_hsv": self.upper_hsv.tolist(),
                "min_contour_area": float(self.min_contour_area),
                "enable_glare_recovery": bool(self.enable_glare_recovery),
            }

    # =========================================================================
    # KHỐI 4: Tạo mặt nạ đen-trắng lọc màu vàng (_compute_mask)
    # - Chức năng: Biến ảnh màu thành ảnh đen-trắng (chỗ màu vàng -> trắng 255,
    #   chỗ khác -> đen 0), đồng thời xóa bụi nhiễu và "cứu" chỗ bị đèn LED chiếu lóa.
    # - Kết quả khi chạy: Trả về mảng ảnh 2 chiều đen-trắng (mask) sạch nhiễu
    #   và lưu 1 bản sao vào self._last_mask.
    # =========================================================================
    def _compute_mask(self, frame: np.ndarray) -> np.ndarray:
        """
        Internal helper to segment yellow pixels, recover LED specular glare via 2-step
        geodesic dilation from 3x3-filtered yellow seeds, and perform morphological cleanup.
        """
        # Bước 1: Kiểm tra ảnh đầu vào có hợp lệ không (đủ 3 kênh màu B-G-R, không rỗng)
        # Nếu ảnh hỏng -> trả về ảnh đen 600x400 để không bị sập chương trình.
        if (
            frame is None
            or not isinstance(frame, np.ndarray)
            or frame.size == 0
            or frame.ndim != 3
            or frame.shape[2] != 3
            or not np.issubdtype(frame.dtype, np.number)
        ):
            return np.zeros((WARP_HEIGHT, WARP_WIDTH), dtype=np.uint8)

        # Nếu ảnh chưa ở dạng số nguyên 0..255 (uint8) -> sửa lỗi NaN/vô cực rồi ép về 0..255
        if frame.dtype != np.uint8:
            frame = np.clip(
                np.nan_to_num(frame, nan=0.0, posinf=255.0, neginf=0.0),
                0,
                255,
            ).astype(np.uint8)

        # Bước 2: Đổi hệ màu và lọc điểm màu vàng
        # cv2.cvtColor(..., BGR2HSV): đổi ảnh sang hệ HSV (Tông màu - Độ đậm - Độ sáng) để dễ lọc màu vàng
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        # cv2.inRange(): điểm nào nằm trong dải màu vàng thì tô trắng (255), ngoài dải thì tô đen (0)
        base_mask = cv2.inRange(hsv, self.lower_hsv, self.upper_hsv)

        # Bước 3: Quét bụi nhiễu nhỏ lần 1 bằng cọ 3x3
        # cv2.morphologyEx(..., MORPH_OPEN): co nhỏ rồi phình ra để xóa các chấm bụi li ti nhưng vẫn giữ viền cốc mỏng
        seed_mask = cv2.morphologyEx(base_mask, cv2.MORPH_OPEN, self._seed_kernel)

        # Bước 4: Cứu các vùng bị lóa sáng do đèn LED (Glare Recovery)
        # Vì sao: Chỗ bị đèn chiếu thẳng sẽ bạc màu gần như trắng, bộ lọc màu vàng dễ bỏ sót.
        # Cách làm: Tìm các vùng "vàng nhạt rất sáng" nằm sát ngay cạnh vùng vàng đã chắc chắn rồi nối lại.
        if self.enable_glare_recovery and int(self.lower_hsv[1]) > 20 and np.any(seed_mask):
            h_low = max(0, int(self.lower_hsv[0]) - 5)
            h_high = min(179, int(self.upper_hsv[0]) + 5)
            glare_lower = np.array([h_low, 15, 210], dtype=np.uint8)
            glare_upper = np.array([h_high, int(self.lower_hsv[1]) - 1, 255], dtype=np.uint8)
            # Tìm các điểm ảnh có khả năng bị chói sáng (màu vàng nhạt, độ sáng >= 210)
            glare_candidates = cv2.inRange(hsv, glare_lower, glare_upper)

            recovered = seed_mask
            for _ in range(2):
                # cv2.dilate(): phình rộng vùng vàng chắc chắn ra một vòng hào quang (halo)
                halo = cv2.dilate(recovered, self._glare_halo_kernel)
                # cv2.bitwise_and / bitwise_or: chỉ lấy phần chói nằm TRONG vòng hào quang rồi ghép vào mặt nạ
                recovered = cv2.bitwise_or(recovered, cv2.bitwise_and(glare_candidates, halo))
            mask = recovered
        else:
            mask = seed_mask

        # Bước 5: Làm sạch lần cuối bằng cọ 5x5
        # MORPH_OPEN xóa nốt bụi thừa; MORPH_CLOSE trám kín các lỗ đen nhỏ nằm bên trong hình cái cốc
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, self.kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, self.kernel)

        # Lưu 1 bản sao mặt nạ cuối cùng để giao diện web có thể xem kiểm tra (debug)
        self._last_mask = mask.copy()
        return mask

    # =========================================================================
    # KHỐI 5: Các hàm lấy ảnh mặt nạ để xem kiểm tra (get_last_mask & get_mask)
    # - Chức năng: Cho phép bên ngoài lấy ảnh đen-trắng để xem máy đang lọc màu
    #   có chuẩn hay không.
    # - Kết quả khi chạy: Trả về bản sao mảng ảnh đen-trắng (hoặc None nếu chưa chạy).
    # =========================================================================
    def get_last_mask(self):
        """Return a thread-safe copy of the most recently computed binary mask, or None."""
        with self._lock:
            return None if self._last_mask is None else self._last_mask.copy()

    def get_mask(self, frame: np.ndarray) -> np.ndarray:
        """
        Generate and return the binary segmented mask for debug/inspection.

        Args:
            frame: Input BGR image frame (numpy ndarray)

        Returns:
            Binary mask (numpy ndarray, uint8) where yellow pixels are 255 and rest are 0.
        """
        with self._lock:
            return self._compute_mask(frame)

    # =========================================================================
    # KHỐI 6: Hàm detect — Đếm số vật màu vàng và xác định ô nào đang có vật
    # - Chức năng: Chạy toàn bộ quy trình từ ảnh camera -> lọc mặt nạ -> khoanh
    #   từng mảng trắng -> bỏ mảng nhỏ -> tìm điểm đáy -> đổi sang mã ô 0..5.
    # - Kết quả khi chạy: Trả về cặp (occupied_zones, total_people):
    #     + occupied_zones: danh sách 6 số 0 hoặc 1 (vd: [1, 0, 0, 1, 0, 0]).
    #     + total_people: tổng số vật màu vàng hợp lệ đếm được.
    # =========================================================================
    def detect(self, frame: np.ndarray, transformer=None) -> Tuple[List[int], int]:
        """
        Detect yellow objects, extract contours, filter noise by area, and map to 6 zones.

        Args:
            frame: Input BGR frame (numpy ndarray, typically 600x400 warped or raw)
            transformer: Optional PerspectiveTransformer for mapping raw frame coordinates

        Returns:
            (occupied_zones, total_people):
                occupied_zones: List of 6 integers (0 or 1) indicating zone occupancy
                total_people: Total count of valid detected objects
        """
        with self._lock:
            # Kiểm tra nhanh ảnh đầu vào; nếu hỏng thì báo không có vật nào ([0,0,0,0,0,0], 0)
            if (
                frame is None
                or not isinstance(frame, np.ndarray)
                or frame.size == 0
                or frame.ndim != 3
                or frame.shape[2] != 3
                or not np.issubdtype(frame.dtype, np.number)
            ):
                return [0] * 6, 0

            # Gọi _compute_mask để lấy ảnh đen-trắng chỉ còn lại các vùng màu vàng
            mask = self._compute_mask(frame)

            # cv2.findContours(): tìm đường viền ngoài cùng (RETR_EXTERNAL) bao quanh từng mảng màu trắng
            contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

            # Khởi tạo trạng thái ban đầu: cả 6 ô đều trống (0) và tổng số vật là 0
            occupied_zones = [0] * 6
            total_people = 0

            for contour in contours:
                # cv2.contourArea(): tính diện tích mảng trắng; nhỏ hơn ngưỡng (vd 500 px) thì là nhiễu -> bỏ qua
                area = cv2.contourArea(contour)
                if area < self.min_contour_area:
                    continue

                # cv2.boundingRect(): vẽ hình chữ nhật ôm sát vật (tọa độ góc trái trên x, y và rộng w, cao h)
                x, y, w, h = cv2.boundingRect(contour)
                # Lấy điểm chính giữa cạnh dưới cùng (đáy vật tiếp xúc với mặt bàn) để xác định ô chính xác nhất
                x_center = float(x + w / 2.0)
                y_max = float(y + h)

                # Nếu có bộ bẻ góc nhìn (transformer) -> quy đổi điểm đáy về mặt bàn phẳng 600x400
                if transformer is not None:
                    try:
                        pt_warped = transformer.transform_point(x_center, y_max)
                        x_center, y_max = float(pt_warped[0]), float(pt_warped[1])
                        # Nếu điểm nằm ngoài phạm vi mặt bàn 600x400 thì bỏ qua
                        if not (0.0 <= x_center <= float(WARP_WIDTH) and 0.0 <= y_max <= float(WARP_HEIGHT)):
                            continue
                    except Exception as e:
                        logger.warning(
                            "Perspective transform failed for point (%.1f, %.1f): %s",
                            x_center,
                            y_max,
                            e,
                        )

                # Gọi get_zone_id để đổi tọa độ (x_center, y_max) thành số ô từ 0 đến 5
                zone_id = get_zone_id(x_center, y_max)
                if 0 <= zone_id < 6:
                    occupied_zones[zone_id] = 1  # Đánh dấu ô này có vật (1)
                total_people += 1                # Tăng tổng số vật đếm được lên 1

            return occupied_zones, total_people
