"""
EcoZone AI - Flask SSE Server & Real-time Web Dashboard
Milestone 2 Implementation (app.py)
"""

# ==============================================================================
# FILE: app.py
# MỤC ĐÍCH: "Bộ não trung tâm" và "Máy chủ Web" của toàn bộ hệ thống EcoZone AI.
#
# Chương trình này chạy song song 2 công việc cùng lúc:
#   1. Luồng nền (`background_pipeline_worker`): Cứ mỗi 0.1 giây (10 lần/giây) lặp lại vòng tròn:
#      Lấy ảnh từ camera -> Nắn phẳng mặt bàn -> Nhận diện cốc vàng (Color) ->
#      Đọc nhiệt độ/độ ẩm (DHT11) -> Bật/tắt 6 đèn & chỉnh tốc độ quạt (GPIO) -> Tính điện tiết kiệm.
#   2. Máy chủ Web Flask (cổng 5000): Phục vụ giao diện bảng điều khiển (Dashboard) đẹp mắt trên
#      trình duyệt, truyền số liệu trực tiếp (SSE), phát video trực tiếp (MJPEG) và nhận lệnh
#      đổi chế độ AI/Color hoặc hiệu chuẩn 4 góc camera từ người dùng.
# ==============================================================================

# ==============================================================================
# [KHỐI 1: NẠP THƯ VIỆN, CẤU HÌNH LOG & LẤY THÔNG SỐ TỪ config.py]
# Chức năng: Nạp các thư viện chuẩn (json, threading, signal...), thư viện web Flask,
#            thư viện xử lý ảnh (cv2, numpy) và các module con của dự án (core/, hardware/).
# Khi chạy: Chuẩn bị sẵn công cụ ghi nhật ký `logger`, đọc tất cả hằng số từ config.py
#           (có giá trị dự phòng nếu thiếu file) và khởi tạo ứng dụng web `app = Flask(__name__)`.
# ==============================================================================
import json       # Chuyển đổi dữ liệu Python (dict/list) sang chuỗi JSON để gửi lên trình duyệt Web
import logging    # Ghi nhật ký hoạt động có kèm giờ giấc [asctime] và mức độ (INFO/WARNING/ERROR)
import os         # Kiểm tra file tồn tại (os.path.exists) và xóa file (os.remove)
import signal     # Bắt tín hiệu tắt chương trình (Ctrl+C / tắt Raspberry Pi) để dọn dẹp phần cứng an toàn
import sys        # Thoát chương trình sạch sẽ bằng sys.exit(0)
import threading  # Tạo luồng chạy song song (Thread) và khóa bảo vệ dữ liệu chung (Lock)
import time       # Đo thời gian, tạo độ trễ (sleep) và định dạng đồng hồ giờ:phút:giây
from typing import Optional
from flask import Flask, Response, render_template, jsonify, request  # Bộ công cụ tạo Web Server
import cv2        # OpenCV: vẽ lưới, nén ảnh JPEG, tính ma trận phối cảnh
import numpy as np  # NumPy: xử lý mảng ảnh và lưu/tải ma trận

# logging.basicConfig(...): Cài đặt khuôn mẫu hiển thị nhật ký trên màn hình dòng lệnh
logging.basicConfig(level=logging.INFO, format='[%(asctime)s] %(levelname)s in %(module)s: %(message)s')
logger = logging.getLogger(__name__)

# Nạp tất cả hằng số cấu hình từ file config.py (dùng getattr để có giá trị dự phòng nếu thiếu biến)
try:
    import config
    IS_SIMULATION = getattr(config, 'IS_SIMULATION', True)
    DHT_PIN = getattr(config, 'DHT_PIN', 4)
    ESP32_STREAM_URL = getattr(config, 'ESP32_STREAM_URL', "http://172.20.10.2:81/stream")
    MODEL_XML = getattr(config, 'MODEL_XML', "models/yolov8n_openvino_model/yolov8n.xml")
    CONFIDENCE_THRESHOLD = getattr(config, 'CONFIDENCE_THRESHOLD', 0.35)
    WARP_WIDTH = getattr(config, 'WARP_WIDTH', 600)
    WARP_HEIGHT = getattr(config, 'WARP_HEIGHT', 400)
    GRID_ROWS = getattr(config, 'GRID_ROWS', 3)
    GRID_COLS = getattr(config, 'GRID_COLS', 2)
    CELL_WIDTH = getattr(config, 'CELL_WIDTH', 300)
    CELL_HEIGHT = getattr(config, 'CELL_HEIGHT', 133)
    PERSPECTIVE_MATRIX_PATH = getattr(config, 'PERSPECTIVE_MATRIX_PATH', "perspective_matrix.npy")
    ZONE_HOLD_SECONDS = getattr(config, 'ZONE_HOLD_SECONDS', 3.0)
    SYNTHETIC_HARDWARE_LOCKOUT = getattr(config, 'SYNTHETIC_HARDWARE_LOCKOUT', True)
    ZONE_LIGHT_WATTS = getattr(config, 'ZONE_LIGHT_WATTS', 10.0)
    FAN_MAX_WATTS = getattr(config, 'FAN_MAX_WATTS', 5.0)
except ImportError:
    config = None
    IS_SIMULATION = True
    DHT_PIN = 4
    ESP32_STREAM_URL = "http://172.20.10.2:81/stream"
    MODEL_XML = "models/yolov8n_openvino_model/yolov8n.xml"
    CONFIDENCE_THRESHOLD = 0.35
    WARP_WIDTH = 600
    WARP_HEIGHT = 400
    GRID_ROWS = 3
    GRID_COLS = 2
    CELL_WIDTH = 300
    CELL_HEIGHT = 133
    PERSPECTIVE_MATRIX_PATH = "perspective_matrix.npy"
    ZONE_HOLD_SECONDS = 3.0
    SYNTHETIC_HARDWARE_LOCKOUT = True
    ZONE_LIGHT_WATTS = 10.0
    FAN_MAX_WATTS = 5.0

# Module imports
try:
    from core.vision_stream import VisionStream
except ImportError:
    VisionStream = None

try:
    from core.transform import PerspectiveTransformer
except ImportError:
    PerspectiveTransformer = None

try:
    from core.detector import YOLOv8OpenVINODetector
except ImportError:
    YOLOv8OpenVINODetector = None

try:
    from core.color_detector import ColorDetector
except ImportError:
    ColorDetector = None

try:
    from hardware.gpio_controller import GPIOController
except ImportError:
    GPIOController = None

try:
    from hardware.dht_sensor import DHTSensor
except ImportError:
    DHTSensor = None

# Flask(__name__): Khởi tạo đối tượng máy chủ Web Flask chính của chương trình
app = Flask(__name__)

# ==============================================================================
# [KHỐI 2: BỘ NHỚ DÙNG CHUNG & KHÓA BẢO VỆ ĐA LUỒNG (Thread Locks)]
# Chức năng: Vì luồng nền (xử lý camera) và luồng Web (phục vụ trình duyệt) cùng đọc/ghi
#            chung các biến như `latest_telemetry`, `latest_raw_frame`, `current_mode`...
#            nên mỗi biến đều cần một "ổ khóa" `threading.Lock()`.
# Vì sao cần ổ khóa? Giống như chìa khóa phòng: chỉ 1 luồng được sửa dữ liệu tại 1 thời điểm
# để tránh tình trạng 2 luồng đụng nhau làm hỏng/rách dữ liệu!
# Khi chạy: Khởi tạo sẵn các biến lưu trạng thái ban đầu (6 khu vực trống, 28°C, 65%, tiết kiệm 100%).
# ==============================================================================
mode_lock = threading.Lock()
current_mode = getattr(config, "DEFAULT_DETECTION_MODE", "color")  # Chế độ hiện tại: 'color' hoặc 'ai'

telemetry_lock = threading.Lock()
latest_telemetry = {
    "zones": [0, 0, 0, 0, 0, 0],
    "temp": 28.0,
    "humidity": 65.0,
    "fan_speed": 0,
    "total_people": 0,
    "timestamp": int(time.time()),
    "zone_activity": [0, 0, 0, 0, 0, 0],
    "mode": current_mode,
    "power_watts": 0.0,
    "power_saved_watts": 6 * ZONE_LIGHT_WATTS + FAN_MAX_WATTS,
    "savings_pct": 100.0,
    "energy_saved_wh": 0.0,
    "camera_source": "none",
}

# Bộ đệm lưu khung hình GỐC chưa nắn phẳng (dùng để gửi lên trang /calibrate cho người dùng chấm 4 góc)
raw_frame_lock = threading.Lock()
latest_raw_frame: Optional[np.ndarray] = None

# Bộ đệm lưu khung hình ĐÃ VẼ LƯỚI 3x2 (dạng bytes JPEG) & bộ đệm ảnh đen trắng gỡ lỗi HSV
annotated_frame_lock = threading.Lock()
latest_annotated_frame: bytes = b''
debug_frame_lock = threading.Lock()
latest_debug_frame: bytes = b''

# Bộ nhớ thời điểm nhìn thấy người gần nhất ở từng khu vực (0..5) để giữ đèn sáng thêm vài giây
zone_hysteresis_lock = threading.Lock()
zone_last_seen_ts: list[Optional[float]] = [None] * 6

# Nhật ký sự kiện phát hiện (giữ tối đa 50 dòng mới nhất giống hàng đợi vòng)
detection_log_lock = threading.Lock()
detection_log = []
zone_activity = [0] * 6
MAX_LOG_ENTRIES = 50

is_running = True  # Công tắc tổng: True = hệ thống đang chạy; khi chuyển thành False mọi vòng lặp sẽ dừng êm

# Các biến toàn cục giữ đối tượng điều khiển phần cứng & thị giác máy tính
gpio_ctrl_instance = None
dht_sensor_instance = None
vision_stream_instance = None
transformer_instance = None
detector_instance = None
ai_detector_instance = None
color_detector_instance = None


# ==============================================================================
# [KHỐI 3: LỚP GIẢ LẬP DỰ PHÒNG (Fallback Mock Classes)]
# Chức năng: Nếu vì lý do nào đó thiếu file `hardware/gpio_controller.py` hoặc `dht_sensor.py`,
#            2 lớp dự phòng này sẽ đóng thế để trang web và AI vẫn chạy bình thường không bị sập.
# Khi chạy: Trả về nhiệt độ/độ ẩm mẫu (28.0, 65.0) và tính tốc độ quạt đúng công thức chuẩn.
# ==============================================================================
class FallbackGPIOController:
    """Mock GPIO Controller if hardware.gpio_controller is missing."""
    def __init__(self, is_simulation=True, relay_active_low=False):
        self.is_simulation = is_simulation
        self.relay_active_low = relay_active_low
        logger.info("Initialized FallbackGPIOController (simulation mode)")

    def update_zones(self, zones):
        pass

    def set_fan(self, temp, total_people):
        if total_people == 0:
            return 0
        duty = min(100, max(0, int(round(40 + (temp - 25) * 5 + total_people * 10))))
        return duty

    def cleanup(self):
        logger.info("FallbackGPIOController cleanup complete")


class FallbackDHTSensor:
    """Mock DHT Sensor if hardware.dht_sensor is missing."""
    def __init__(self, pin=4, is_simulation=True, min_interval=2.5):
        self.pin = pin
        self.is_simulation = is_simulation
        self.min_interval = min_interval

    def read(self):
        return (28.0, 65.0)

    def cleanup(self):
        pass


# ==============================================================================
# [KHỐI 4: KHỞI TẠO TOÀN BỘ DÂY CHUYỀN XỬ LÝ — initialize_pipeline_components()]
# Chức năng: Chạy 1 lần khi luồng nền bắt đầu để đánh thức tất cả 5 "nhân viên" của hệ thống:
#   1. `GPIOController`: Điều khiển 6 đèn/rơ-le và quạt PWM.
#   2. `DHTSensor`: Đọc cảm biến nhiệt độ & độ ẩm.
#   3. `VisionStream`: Kết nối và liên tục lấy ảnh từ camera ESP32 (gọi `.start()`).
#   4. `PerspectiveTransformer`: Nạp ma trận `perspective_matrix.npy` để nắn phẳng góc nhìn bàn.
#   5. `ColorDetector`: Nạp bộ nhận diện cốc vàng (tự đọc file `color_config.json` nếu đã tinh chỉnh trước đó).
# Khi chạy: Trả về bộ 5 đối tượng chính và sẵn sàng cho vòng lặp xử lý ảnh phía dưới.
# ==============================================================================
def initialize_pipeline_components():
    global gpio_ctrl_instance, dht_sensor_instance, vision_stream_instance, transformer_instance
    global detector_instance, ai_detector_instance, color_detector_instance

    # GPIO Controller
    if GPIOController is not None:
        try:
            gpio_ctrl_instance = GPIOController(
                is_simulation=IS_SIMULATION,
                relay_active_low=getattr(config, "RELAY_ACTIVE_LOW", False)
            )
        except Exception as e:
            logger.warning(f"Failed to initialize GPIOController: {e}, falling back to mock")
            gpio_ctrl_instance = FallbackGPIOController(is_simulation=True)
    else:
        gpio_ctrl_instance = FallbackGPIOController(is_simulation=True)

    # DHT Sensor
    if DHTSensor is not None:
        try:
            dht_sensor_instance = DHTSensor(pin=DHT_PIN, is_simulation=IS_SIMULATION)
        except Exception as e:
            logger.warning(f"Failed to initialize DHTSensor: {e}, falling back to mock")
            dht_sensor_instance = FallbackDHTSensor(pin=DHT_PIN, is_simulation=True)
    else:
        dht_sensor_instance = FallbackDHTSensor(pin=DHT_PIN, is_simulation=True)

    # Vision Stream
    if VisionStream is not None:
        try:
            # Force is_simulation=False to use ESP32 camera instead of laptop webcam
            vision_stream_instance = VisionStream(stream_url=ESP32_STREAM_URL, is_simulation=False)
            vision_stream_instance.start()
        except Exception as e:
            logger.warning(f"Failed to initialize VisionStream: {e}")
            vision_stream_instance = None

    # Perspective Transformer
    if PerspectiveTransformer is not None:
        try:
            transformer_instance = PerspectiveTransformer(matrix_path=PERSPECTIVE_MATRIX_PATH)
        except Exception as e:
            logger.warning(f"Failed to initialize PerspectiveTransformer: {e}")
            transformer_instance = None

    # YOLO AI Detector
    if YOLOv8OpenVINODetector is not None:
        try:
            # Force is_simulation=False for the detector so it loads YOLOv8 on Windows
            ai_detector_instance = YOLOv8OpenVINODetector(
                model_xml=MODEL_XML,
                conf_threshold=CONFIDENCE_THRESHOLD,
                is_simulation=False
            )
        except Exception as e:
            logger.warning(f"Failed to initialize YOLOv8OpenVINODetector: {e}")
            ai_detector_instance = None
    else:
        ai_detector_instance = None
    detector_instance = ai_detector_instance

    # Color Detector
    if ColorDetector is not None:
        try:
            lower = getattr(config, "COLOR_YELLOW_HSV_LOWER", [20, 100, 100])
            upper = getattr(config, "COLOR_YELLOW_HSV_UPPER", [35, 255, 255])
            min_area = getattr(config, "COLOR_MIN_CONTOUR_AREA", 500.0)
            glare_rec = True
            cfg_path = getattr(config, "COLOR_CONFIG_PATH", "color_config.json")
            if os.path.exists(cfg_path):
                try:
                    with open(cfg_path, "r", encoding="utf-8") as f:
                        saved = json.load(f)
                    lower = saved.get("lower_hsv", lower)
                    upper = saved.get("upper_hsv", upper)
                    min_area = saved.get("min_contour_area", min_area)
                    glare_rec = saved.get("enable_glare_recovery", glare_rec)
                    logger.info("Loaded custom color configuration from %s", cfg_path)
                except Exception as err:
                    logger.warning("Failed to load color config from %s: %s", cfg_path, err)

            color_detector_instance = ColorDetector(
                lower_hsv=lower,
                upper_hsv=upper,
                min_contour_area=min_area,
                enable_glare_recovery=glare_rec,
            )
        except Exception as e:
            logger.warning(f"Failed to initialize ColorDetector: {e}")
            color_detector_instance = None
    else:
        color_detector_instance = None

    return gpio_ctrl_instance, dht_sensor_instance, vision_stream_instance, transformer_instance, ai_detector_instance


# ==============================================================================
# [KHỐI 5: VẼ LƯỚI 3x2 & THANH THÔNG SỐ LÊN KHUNG HÌNH — annotate_frame()]
# Chức năng: Nhận tấm ảnh mặt bàn 600x400 rồi "trang trí" thêm thông tin trực quan lên trên:
#   - Chia 6 ô (3 hàng x 2 cột) bằng `divmod(zone_id, GRID_COLS)`.
#   - Ô nào có người -> phủ lớp màu xanh lá trong suốt (`cv2.addWeighted`), ghi chữ "OCCUPIED"
#     và vẽ chấm tròn xanh góc trên phải (`cv2.circle`). Ô trống -> phủ mờ xám và ghi "empty".
#   - Dưới đáy ảnh: Vẽ thanh HUD tối màu hiển thị số người, nhiệt độ, % quạt và đồng hồ `HH:MM:SS`.
# Khi chạy: Trả về bức ảnh BGR 600x400 hoàn chỉnh để phát lên khung Video trên trang Dashboard.
# ==============================================================================
def annotate_frame(frame, occupied_zones, total_people, fan_speed, temp):
    """
    Draw 3x2 zone grid overlay, occupancy markers, and telemetry HUD on a BGR frame.
    Returns annotated BGR frame at 600x400.
    """
    if frame is None or frame.size == 0:
        out = np.zeros((WARP_HEIGHT, WARP_WIDTH, 3), dtype=np.uint8)
    elif frame.shape[:2] != (WARP_HEIGHT, WARP_WIDTH):
        out = cv2.resize(frame.copy(), (WARP_WIDTH, WARP_HEIGHT))
    else:
        out = frame.copy()

    h, w = out.shape[:2]
    cell_w = w // GRID_COLS  # 300 px
    cell_h = h // GRID_ROWS  # 133 px

    # Draw 6 zone cells (3 rows x 2 columns) with semi-transparent overlays
    for zone_id in range(6):
        row, col = divmod(zone_id, GRID_COLS)  # row: 0..2, col: 0..1
        x1, y1 = col * cell_w, row * cell_h
        x2 = x1 + cell_w
        y2 = h if row == GRID_ROWS - 1 else y1 + cell_h
        is_occ = bool(occupied_zones[zone_id]) if zone_id < len(occupied_zones) else False

        color = (20, 200, 120) if is_occ else (80, 80, 100)
        alpha = 0.28 if is_occ else 0.08

        if y2 > y1 and x2 > x1:
            roi = out[y1:y2, x1:x2]
            color_patch = np.empty_like(roi)
            color_patch[:] = color
            cv2.addWeighted(color_patch, alpha, roi, 1.0 - alpha, 0.0, roi)
        cv2.rectangle(out, (x1, y1), (x2, y2), color, 1)

        # Zone ID label (Z0 to Z5)
        cv2.putText(out, f"Z{zone_id}", (x1 + 10, y1 + 24),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (230, 230, 255), 1, cv2.LINE_AA)

        # Occupied / empty text
        status_color = (20, 220, 130) if is_occ else (100, 100, 120)
        cv2.putText(out, "OCCUPIED" if is_occ else "empty", (x1 + 10, y1 + 46),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.38, status_color, 1, cv2.LINE_AA)

        # Green dot indicator
        if is_occ:
            cv2.circle(out, (x2 - 16, y1 + 16), 7, (20, 200, 120), -1)
            cv2.circle(out, (x2 - 16, y1 + 16), 7, (255, 255, 255), 1)

    # HUD bar at bottom
    hud_y = h - 32
    cv2.rectangle(out, (0, hud_y), (w, h), (10, 10, 30), -1)
    hud_text = f"People: {total_people}  |  Temp: {temp:.1f}\u00b0C  |  Fan: {fan_speed}%"
    cv2.putText(out, hud_text, (10, hud_y + 20),
                cv2.FONT_HERSHEY_SIMPLEX, 0.48, (180, 220, 255), 1, cv2.LINE_AA)

    ts = time.strftime("%H:%M:%S")
    ts_w = cv2.getTextSize(ts, cv2.FONT_HERSHEY_SIMPLEX, 0.42, 1)[0][0]
    cv2.putText(out, ts, (w - ts_w - 8, hud_y + 20),
                cv2.FONT_HERSHEY_SIMPLEX, 0.42, (120, 140, 180), 1, cv2.LINE_AA)

    return out


# ==============================================================================
# [KHỐI 6: BỘ TRỄ GIỮ ĐÈN CHỐNG NHẤP NHÁY (Hysteresis) — apply_zone_hysteresis() & reset_zone_hysteresis()]
# Chức năng:
#   - `apply_zone_hysteresis()`: Khi phát hiện có người -> BẬT ĐÈN NGAY LẬP TỨC.
#     Nhưng khi người vừa khuất bóng -> CHỜ THÊM `ZONE_HOLD_SECONDS` (mặc định 3 giây) mới tắt.
#     Vì sao? Để rơ-le cơ không bị đóng/ngắt "tạch tạch" liên tục nếu camera bị rung hoặc AI
#     chớp mất nhận diện trong tích tắc 0.2 giây!
#   - `reset_zone_hysteresis()`: Xóa sạch bộ nhớ thời gian giữ đèn (dùng khi đổi chế độ AI/Color,
#     hiệu chuẩn lại camera hoặc khi khóa an toàn ảnh giả lập).
# Khi chạy: Trả về danh sách 6 số (0 hoặc 1) đã được làm mượt, ổn định để gửi xuống phần cứng.
# ==============================================================================
def apply_zone_hysteresis(
    raw_zones: list[int],
    now: Optional[float] = None,
    hold_seconds: Optional[float] = None,
) -> list[int]:
    """
    Temporal occupancy FSM with turn-off grace period (hold-time hysteresis).
    Turns ON immediately upon detection; waits hold_seconds before turning OFF to prevent
    mechanical relay chatter from transient occlusions or borderline confidence jitter.
    """
    t_now = time.monotonic() if now is None else float(now)
    hold = ZONE_HOLD_SECONDS if hold_seconds is None else float(hold_seconds)
    stabilized = [0] * 6

    with zone_hysteresis_lock:
        for i in range(6):
            is_detected = bool(raw_zones[i]) if i < len(raw_zones) else False
            if is_detected:
                zone_last_seen_ts[i] = t_now
                stabilized[i] = 1
            elif (
                hold > 0.0
                and zone_last_seen_ts[i] is not None
                and (t_now - zone_last_seen_ts[i]) < hold
            ):
                stabilized[i] = 1
            else:
                stabilized[i] = 0

    return stabilized


def reset_zone_hysteresis() -> None:
    """Clears hold-time timestamps so zones turn OFF immediately on lockout or context change."""
    with zone_hysteresis_lock:
        for i in range(6):
            zone_last_seen_ts[i] = None


# ==============================================================================
# [KHỐI 7: LUỒNG NỀN XỬ LÝ LIÊN TỤC 10 LẦN/GIÂY — background_pipeline_worker()]
# Chức năng: Đây là "trái tim" của EcoZone AI, chạy vòng lặp `while is_running:` mãi mãi:
#   1. Đọc 1 khung hình từ camera -> lưu bản gốc vào `latest_raw_frame` -> nắn phẳng 600x400.
#   2. Chạy đúng bộ nhận diện đang chọn:
#      - Chế độ `color`: Đưa ảnh ĐÃ NẮN PHẲNG (`warped_frame`) vào `color_detector_instance.detect()`.
#      - Chế độ `ai`: Đưa ảnh GỐC (`frame`) vào `ai_detector_instance.detect()` kèm `transformer`
#        để AI nhìn người không bị méo rồi tự chiếu điểm chân xuống lưới 600x400.
#   3. Kiểm tra khóa an toàn (`lockout_active`): Nếu chạy trên Pi thật mà camera mất tín hiệu
#      (đang dùng ảnh giả lập `synthetic`) -> ép tắt hết đèn/quạt thật để không bật lung tung.
#   4. Qua bộ trễ giữ đèn (`apply_zone_hysteresis`) -> đọc nhiệt độ/độ ẩm (`dht_sensor.read()`)
#      -> chỉnh quạt (`gpio_ctrl.set_fan()`) & bật/tắt 6 đèn (`gpio_ctrl.update_zones()`).
#   5. Tính công suất tiêu thụ thực tế (W), công suất tiết kiệm, % tiết kiệm và tổng điện năng Wh.
#   6. Ghi nhật ký (`detection_log`), vẽ khung hình (`annotate_frame` + `cv2.imencode('.jpg')`)
#      và cập nhật gói số liệu `latest_telemetry` để Web Dashboard lấy hiển thị ngay lập tức.
#   7. Ngủ phần thời gian còn dư của chu kỳ 0.1 giây (`time.sleep`) để CPU chạy êm, không quá tải.
# Khi chạy: Toàn bộ đèn, quạt và số liệu trên trang web cập nhật mượt mà theo thời gian thực!
# ==============================================================================
def background_pipeline_worker():
    """Continuous background processing loop: Vision -> Raw Buffer -> Transform -> Detector -> GPIO -> Telemetry."""
    global latest_telemetry, is_running, latest_annotated_frame, latest_raw_frame, latest_debug_frame
    global detection_log, zone_activity, current_mode, ai_detector_instance, color_detector_instance

    gpio_ctrl, dht_sensor, vision_stream, transformer, detector = initialize_pipeline_components()
    logger.info("Background pipeline worker thread started")

    energy_saved_wh = 0.0
    last_energy_ts = time.monotonic()
    baseline_watts = 6.0 * float(ZONE_LIGHT_WATTS) + float(FAN_MAX_WATTS)
    target_period = 0.1

    while is_running:
        loop_start = time.monotonic()
        try:
            raw_occupied_zones = [0, 0, 0, 0, 0, 0]
            total_people = 0
            warped_frame = None
            source_type = "none"

            # Read active mode under lock
            with mode_lock:
                active_mode = current_mode

            # Vision pipeline
            if vision_stream is not None:
                source_type = vision_stream.get_source_type()
                ret, frame = vision_stream.read_frame()
                if ret and frame is not None and frame.size > 0:
                    # Update thread-safe unwarped frame buffer before transform
                    with raw_frame_lock:
                        latest_raw_frame = frame.copy()

                    if transformer is not None:
                        warped_frame = transformer.warp(frame)
                    else:
                        warped_frame = cv2.resize(frame, (WARP_WIDTH, WARP_HEIGHT))

                    # Branch based on active detection mode
                    if active_mode == "color" and color_detector_instance is not None:
                        raw_occupied_zones, total_people = color_detector_instance.detect(warped_frame)
                    elif active_mode == "ai" and ai_detector_instance is not None:
                        raw_occupied_zones, total_people = ai_detector_instance.detect(
                            frame,
                            transformer=transformer,
                            force_mock=(source_type == "synthetic" and IS_SIMULATION),
                        )

            # Synthetic hardware lockout: never hold or toggle real relays from synthetic fallback frames
            lockout_active = (
                not IS_SIMULATION
                and SYNTHETIC_HARDWARE_LOCKOUT
                and source_type == "synthetic"
            )
            if lockout_active:
                reset_zone_hysteresis()
                occupied_zones = [0, 0, 0, 0, 0, 0]
                hw_zones = [0, 0, 0, 0, 0, 0]
                hw_people = 0
            else:
                # Stabilize zones with hold-time hysteresis
                occupied_zones = apply_zone_hysteresis(raw_occupied_zones, now=loop_start)
                hw_zones = occupied_zones
                hw_people = max(int(total_people), sum(occupied_zones))

            # Read sensors
            temp, humidity = dht_sensor.read() if dht_sensor is not None else (28.0, 65.0)

            # Control hardware
            fan_speed = gpio_ctrl.set_fan(temp, hw_people) if gpio_ctrl is not None else 0
            if gpio_ctrl is not None:
                gpio_ctrl.update_zones(hw_zones)

            # Energy & Carbon savings calculation
            now_mono = time.monotonic()
            dt = max(0.0, min(5.0, now_mono - last_energy_ts))
            last_energy_ts = now_mono
            actual_watts = sum(hw_zones) * float(ZONE_LIGHT_WATTS) + (float(fan_speed) / 100.0) * float(FAN_MAX_WATTS)
            saved_watts = max(0.0, baseline_watts - actual_watts)
            savings_pct = (saved_watts / baseline_watts * 100.0) if baseline_watts > 0.0 else 0.0
            energy_saved_wh += saved_watts * (dt / 3600.0)

            # Update zone activity counters + detection log (skip when synthetic hardware lockout is active)
            if not lockout_active:
                with detection_log_lock:
                    for i, occ in enumerate(occupied_zones):
                        if occ:
                            zone_activity[i] += 1
                    if hw_people > 0:
                        occ_names = [f"Z{i}" for i, v in enumerate(occupied_zones) if v]
                        detection_log.append({
                            "ts": time.strftime("%H:%M:%S"),
                            "people": hw_people,
                            "zones": occ_names,
                            "fan": fan_speed,
                            "temp": round(temp, 1),
                        })
                        if len(detection_log) > MAX_LOG_ENTRIES:
                            detection_log.pop(0)

            # Build annotated MJPEG frame (HSV debug mask is encoded on-demand in /debug_feed)
            if warped_frame is not None:
                annotated = annotate_frame(warped_frame, occupied_zones, hw_people, fan_speed, temp)
                _, jpeg = cv2.imencode('.jpg', annotated, [cv2.IMWRITE_JPEG_QUALITY, 90])
                with annotated_frame_lock:
                    latest_annotated_frame = jpeg.tobytes()

            # Update shared telemetry with active mode & energy KPIs
            with telemetry_lock:
                latest_telemetry = {
                    "zones": [int(z) for z in hw_zones],
                    "temp": float(temp),
                    "humidity": float(humidity),
                    "fan_speed": int(fan_speed),
                    "total_people": int(hw_people),
                    "timestamp": int(time.time()),
                    "zone_activity": list(zone_activity),
                    "mode": active_mode,
                    "power_watts": round(actual_watts, 1),
                    "power_saved_watts": round(saved_watts, 1),
                    "savings_pct": round(savings_pct, 1),
                    "energy_saved_wh": round(energy_saved_wh, 4),
                    "camera_source": source_type,
                }

        except Exception as e:
            logger.error(f"Error in background pipeline worker loop: {e}")

        elapsed = time.monotonic() - loop_start
        time.sleep(max(0.005, target_period - elapsed))

    logger.info("Background pipeline worker thread stopped")


# ==============================================================================
# [KHỐI 8: CÁC ĐƯỜNG DẪN WEB & API CỦA MÁY CHỦ FLASK (Flask Routes)]
# Chức năng: Định nghĩa các "cửa giao dịch" (URL) để trình duyệt Web gọi tới:
#   - `/` và `/calibrate`: Trả về trang HTML giao diện chính và trang hiệu chuẩn camera.
#   - `/calibrate/snapshot`: Chụp 1 tấm ảnh gốc (JPEG) để người dùng chấm 4 góc trên web.
#   - `/calibrate/save` (POST): Nhận 4 điểm người dùng chấm, quy đổi sang kích thước ảnh thật,
#     kiểm tra đa giác lồi/thuận chiều kim đồng hồ, tính ma trận 3x3 (`cv2.getPerspectiveTransform`),
#     lưu ra `perspective_matrix.npy` và cập nhật nóng vào `transformer_instance`.
#   - `/calibrate/reset` (POST): Đặt lại ma trận đơn vị `np.eye(3)` và xóa file `.npy` cũ.
#   - `/stream`: Kênh SSE (Server-Sent Events) đẩy JSON số liệu mỗi 0.1 giây lên Dashboard.
#   - `/video_feed`, `/raw_feed`, `/debug_feed`: 3 kênh phát video MJPEG trực tiếp
#     (ảnh đã vẽ lưới 3x2, ảnh camera gốc, và ảnh đen trắng mặt nạ màu HSV).
#   - `/detection_log`, `/detection_log/clear`: Xem 20 dòng nhật ký mới nhất hoặc xóa nhật ký.
#   - `/set_mode`, `/get_mode`: Chuyển đổi qua lại giữa chế độ 'color' và 'ai' ngay khi đang chạy.
#   - `/api/color_config` (GET/POST): Đọc hoặc lưu bộ ngưỡng màu HSV tùy chỉnh ra `color_config.json`.
# Khi chạy: Người dùng mở trình duyệt vào `http://<IP>:5000` là điều khiển được toàn bộ hệ thống!
# ==============================================================================
# --- Đường dẫn '/' : Trả về trang chủ Dashboard (templates/index.html) bằng render_template() ---
@app.route('/')
def index():
    """Serves the main EcoZone AI Web Dashboard UI."""
    return render_template('index.html')


# --- Đường dẫn '/calibrate' : Trả về trang giao diện hiệu chuẩn camera (templates/calibrate.html) ---
@app.route('/calibrate')
def calibrate():
    """Serves the interactive web camera calibration page."""
    return render_template('calibrate.html')


# --- Đường dẫn '/calibrate/snapshot' : Chụp 1 tấm ảnh gốc (chưa nắn) nén thành JPEG gửi lên web ---
# Các hàm chính: latest_raw_frame.copy() (lấy bản sao an toàn), cv2.imencode('.jpg', ...) (nén ảnh sang JPEG),
# Response(..., mimetype='image/jpeg') (gửi ảnh kèm lệnh không lưu cache để luôn thấy hình mới nhất).
@app.route('/calibrate/snapshot')
def calibrate_snapshot():
    """
    Captures one unwarped/raw frame from VisionStream (or latest raw frame buffer),
    encodes as JPEG and returns with Content-Type: image/jpeg.
    Handles fallbacks if stream is not ready or warming up.
    """
    frame = None
    with raw_frame_lock:
        if latest_raw_frame is not None and latest_raw_frame.size > 0:
            frame = latest_raw_frame.copy()

    # Fallback to direct read from vision_stream_instance if available
    if frame is None and vision_stream_instance is not None:
        try:
            ret, vs_frame = vision_stream_instance.read_frame()
            if ret and vs_frame is not None and vs_frame.size > 0:
                frame = vs_frame.copy()
        except Exception as e:
            logger.warning(f"Error reading frame directly from VisionStream: {e}")

    # Fallback to synthetic 640x480 test pattern if stream is offline/warming up
    if frame is None or frame.size == 0:
        logger.info("VisionStream not ready; returning synthetic fallback snapshot")
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        frame[:] = (40, 40, 50)
        cv2.rectangle(frame, (50, 40), (590, 440), (180, 180, 180), 2)
        cv2.line(frame, (320, 40), (320, 440), (80, 80, 90), 1)
        cv2.line(frame, (50, 240), (590, 240), (80, 80, 90), 1)
        cv2.putText(frame, "STANDBY / SYNTHETIC CALIBRATION SNAPSHOT", (70, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 2)
        cv2.putText(frame, "Click 4 corners: TL -> TR -> BR -> BL", (120, 465),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)

    ret, jpeg = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 90])
    if not ret or jpeg is None:
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        _, jpeg = cv2.imencode('.jpg', frame)

    return Response(
        jpeg.tobytes(),
        mimetype='image/jpeg',
        headers={
            'Cache-Control': 'no-cache, no-store, must-revalidate',
            'Pragma': 'no-cache',
            'Expires': '0'
        }
    )


# --- Đường dẫn '/calibrate/save' (POST) : Nhận 4 góc bàn người dùng chấm trên Web -> tính & lưu ma trận ---
# Các hàm chính: request.get_json() (đọc 4 điểm), np.all(np.isfinite(...)) (chặn số vô cực/NaN),
# cv2.isContourConvex() (kiểm tra tứ giác lồi), cv2.contourArea(..., oriented=True) (kiểm tra chấm thuận
# chiều kim đồng hồ và diện tích >= 100px²), cv2.getPerspectiveTransform() (tính ma trận 3x3),
# np.save() (lưu xuống file perspective_matrix.npy), và reset_zone_hysteresis() (xóa nhớ đèn cũ).
@app.route('/calibrate/save', methods=['POST'])
def calibrate_save():
    """
    Accepts JSON with 4 corner points and display dimensions,
    calculates homography/perspective transform matrix mapping to 600x400 Birds-Eye canvas
    using cv2.getPerspectiveTransform(src_points, dst_points)
    where dst_points are [[0,0],[600,0],[600,400],[0,400]],
    saves matrix to perspective_matrix.npy as (3,3) float, updates live transformer,
    returns JSON {"status": "ok"}.
    """
    try:
        data = request.get_json(force=True, silent=True)
        if not data or not isinstance(data, dict):
            return jsonify({"status": "error", "message": "Invalid JSON payload"}), 400

        points = data.get("points")
        if not points or not isinstance(points, (list, tuple)) or len(points) != 4:
            return jsonify({"status": "error", "message": "Exactly 4 corner points required"}), 400

        # Extract [x, y] coordinates
        parsed_points = []
        for idx, pt in enumerate(points):
            if isinstance(pt, (list, tuple)) and len(pt) >= 2:
                x, y = float(pt[0]), float(pt[1])
            elif isinstance(pt, dict) and 'x' in pt and 'y' in pt:
                x, y = float(pt['x']), float(pt['y'])
            else:
                return jsonify({"status": "error", "message": f"Malformed coordinate at index {idx}"}), 400
            parsed_points.append([x, y])

        # Coordinate scaling from display canvas to native image resolution
        disp_w = float(data.get("img_width") or 0)
        disp_h = float(data.get("img_height") or 0)

        # Get native snapshot resolution
        native_w, native_h = 640.0, 480.0
        with raw_frame_lock:
            if latest_raw_frame is not None and latest_raw_frame.size > 0:
                native_h, native_w = float(latest_raw_frame.shape[0]), float(latest_raw_frame.shape[1])

        if disp_w > 0 and disp_h > 0:
            scale_x = native_w / disp_w
            scale_y = native_h / disp_h
        else:
            scale_x, scale_y = 1.0, 1.0

        with np.errstate(over="ignore", invalid="ignore"):
            src_points = np.float32([[pt[0] * scale_x, pt[1] * scale_y] for pt in parsed_points])

        # Validate finite coordinates, convexity, clockwise order, and minimum area
        if not np.all(np.isfinite(src_points)):
            return jsonify({
                "status": "error",
                "message": "Corner coordinates must be finite numbers"
            }), 400
        if not cv2.isContourConvex(src_points.reshape(-1, 1, 2)):
            return jsonify({
                "status": "error",
                "message": "Corners must form a convex quadrilateral in clockwise order (TL -> TR -> BR -> BL)"
            }), 400
        if cv2.contourArea(src_points, oriented=True) < 100.0:
            return jsonify({
                "status": "error",
                "message": "Corners must be clicked in clockwise order (TL -> TR -> BR -> BL) with area >= 100 px^2"
            }), 400

        # Destination points for 600x400 Bird's-Eye perspective view: TL, TR, BR, BL
        dst_points = np.float32([
            [0.0, 0.0],
            [float(WARP_WIDTH), 0.0],
            [float(WARP_WIDTH), float(WARP_HEIGHT)],
            [0.0, float(WARP_HEIGHT)]
        ])

        # Calculate 3x3 Homography Perspective Matrix
        M = cv2.getPerspectiveTransform(src_points, dst_points)
        if M is None or M.shape != (3, 3):
            return jsonify({"status": "error", "message": "Perspective transform matrix computation failed"}), 400

        # Ensure float32 representation
        M = M.astype(np.float32)

        # Save to disk
        np.save(PERSPECTIVE_MATRIX_PATH, M)
        logger.info("Saved new perspective matrix to %s (shape: %s)", PERSPECTIVE_MATRIX_PATH, M.shape)

        # Dynamically update running transformer in-memory and reset hysteresis memory
        if transformer_instance is not None:
            transformer_instance.matrix = M
            logger.info("Updated live transformer instance with new perspective matrix")
        reset_zone_hysteresis()

        return jsonify({
            "status": "ok",
            "message": "Calibration matrix saved successfully"
        }), 200

    except cv2.error as cv_err:
        logger.error(f"OpenCV error during perspective transform: {cv_err}")
        return jsonify({"status": "error", "message": f"Geometry error (collinear points?): {cv_err}"}), 400
    except Exception as e:
        logger.error(f"Unexpected error during calibration save: {e}", exc_info=True)
        return jsonify({"status": "error", "message": str(e)}), 500


# --- Đường dẫn '/stream' : Kênh truyền số liệu trực tiếp (SSE - Server-Sent Events) ---
# Các hàm chính: json.dumps(latest_telemetry) (đổi dữ liệu Python sang chuỗi JSON),
# `yield f"data: {payload}\n\n"` (đẩy liên tục từng gói tin mỗi 0.1s mà không cần trình duyệt tải lại trang).
@app.route('/stream')
def stream():
    """Server-Sent Events (SSE) streaming endpoint for telemetry."""
    def event_generator():
        while is_running:
            with telemetry_lock:
                payload = json.dumps(latest_telemetry)
            yield f"data: {payload}\n\n"
            time.sleep(0.1)

    return Response(
        event_generator(),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no',
            'Connection': 'keep-alive'
        }
    )


# --- Đường dẫn '/video_feed' : Phát luồng video MJPEG ĐÃ VẼ LƯỚI 3x2 lên Dashboard ---
# Cách chạy: Dùng vòng lặp `yield` gửi từng khung ảnh JPEG ngăn cách bởi `--frame` (giống sách lật).
# Nếu camera chưa kịp gửi ảnh đầu tiên -> hiển thị ảnh chờ "Warming up AI pipeline...".
@app.route('/video_feed')
def video_feed():
    """MJPEG stream of the annotated (zone-overlaid) camera view."""
    def generate():
        # Build a placeholder frame once
        ph = np.zeros((WARP_HEIGHT, WARP_WIDTH, 3), dtype=np.uint8)
        cv2.putText(ph, 'Warming up AI pipeline...', (80, 200),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (100, 120, 160), 2)
        _, enc = cv2.imencode('.jpg', ph)
        placeholder = enc.tobytes()

        while is_running:
            with annotated_frame_lock:
                frame_bytes = latest_annotated_frame

            chosen = frame_bytes if frame_bytes else placeholder
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + chosen + b'\r\n')
            time.sleep(0.1)

    return Response(generate(),
                    mimetype='multipart/x-mixed-replace; boundary=frame',
                    headers={'Cache-Control': 'no-cache'})


# --- Đường dẫn '/calibrate/reset' (POST) : Xóa hiệu chuẩn về mặc định ---
# Các hàm chính: np.eye(3) (tạo ma trận đơn vị 3x3 = giữ nguyên ảnh gốc), os.remove() (xóa file .npy cũ).
@app.route('/calibrate/reset', methods=['POST'])
def calibrate_reset():
    """Resets the active perspective transform to identity matrix and removes saved .npy file."""
    try:
        identity = np.eye(3, dtype=np.float32)
        if transformer_instance is not None:
            transformer_instance.matrix = identity
        if os.path.exists(PERSPECTIVE_MATRIX_PATH):
            os.remove(PERSPECTIVE_MATRIX_PATH)
        reset_zone_hysteresis()
        logger.info("Calibration reset to identity matrix")
        return jsonify({"status": "ok", "message": "Calibration reset to identity matrix"}), 200
    except Exception as e:
        logger.error(f"Error resetting calibration: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


# --- Đường dẫn '/raw_feed' : Phát luồng video MJPEG GỐC (chưa nắn phẳng, chưa vẽ lưới) ---
@app.route('/raw_feed')
def raw_feed():
    """MJPEG stream of the unwarped raw camera view."""
    def generate():
        ph = np.zeros((480, 640, 3), dtype=np.uint8)
        cv2.putText(ph, 'Waiting for raw camera frame...', (110, 240),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (120, 140, 180), 2)
        _, enc = cv2.imencode('.jpg', ph)
        placeholder = enc.tobytes()

        while is_running:
            frame_copy = None
            with raw_frame_lock:
                if latest_raw_frame is not None and latest_raw_frame.size > 0:
                    frame_copy = latest_raw_frame.copy()
            if frame_copy is not None:
                ok, enc_frame = cv2.imencode('.jpg', frame_copy, [cv2.IMWRITE_JPEG_QUALITY, 85])
                chosen = enc_frame.tobytes() if ok else placeholder
            else:
                chosen = placeholder
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + chosen + b'\r\n')
            time.sleep(0.1)

    return Response(generate(),
                    mimetype='multipart/x-mixed-replace; boundary=frame',
                    headers={'Cache-Control': 'no-cache'})


# --- Đường dẫn '/debug_feed' : Phát luồng ảnh đen trắng mặt nạ màu HSV để người dùng căn chỉnh màu vàng ---
# Các hàm chính: color_detector_instance.get_mask() (tách vùng màu vàng thành trắng, nền thành đen),
# cv2.cvtColor(..., cv2.COLOR_GRAY2BGR) (đổi ảnh xám sang 3 kênh màu để nén JPEG gửi lên web).
@app.route('/debug_feed')
def debug_feed():
    """MJPEG stream of the HSV binary mask computed/encoded on-demand for calibration."""
    def generate():
        ph = np.zeros((WARP_HEIGHT, WARP_WIDTH, 3), dtype=np.uint8)
        cv2.putText(ph, 'Waiting for HSV debug mask...', (110, 200),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (120, 140, 180), 2)
        _, enc = cv2.imencode('.jpg', ph)
        placeholder = enc.tobytes()

        while is_running:
            mask = None
            if color_detector_instance is not None:
                with mode_lock:
                    active_mode_now = current_mode
                if active_mode_now == "color":
                    mask = color_detector_instance.get_last_mask()
                if mask is None:
                    raw_copy = None
                    with raw_frame_lock:
                        if latest_raw_frame is not None and latest_raw_frame.size > 0:
                            raw_copy = latest_raw_frame.copy()
                    if raw_copy is not None:
                        if transformer_instance is not None:
                            warped = transformer_instance.warp(raw_copy)
                        else:
                            warped = cv2.resize(raw_copy, (WARP_WIDTH, WARP_HEIGHT))
                        mask = color_detector_instance.get_mask(warped)

            if mask is not None and mask.size > 0:
                mask_bgr = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)
                ok, mask_jpeg = cv2.imencode('.jpg', mask_bgr, [cv2.IMWRITE_JPEG_QUALITY, 80])
                chosen = mask_jpeg.tobytes() if ok else placeholder
            else:
                chosen = placeholder

            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + chosen + b'\r\n')
            time.sleep(0.1)

    return Response(generate(),
                    mimetype='multipart/x-mixed-replace; boundary=frame',
                    headers={'Cache-Control': 'no-cache'})


# --- Đường dẫn '/detection_log' & '/detection_log/clear' : Xem 20 dòng nhật ký mới nhất hoặc xóa sạch nhật ký ---
@app.route('/detection_log')
def get_detection_log():
    """Returns the last 20 detection events + per-zone activity counts as JSON."""
    with detection_log_lock:
        return jsonify({'log': list(detection_log[-20:]), 'zone_activity': list(zone_activity)})


@app.route('/detection_log/clear', methods=['POST'])
def clear_detection_log():
    """Clears the server-side detection event log buffer."""
    with detection_log_lock:
        detection_log.clear()
    return jsonify({'status': 'ok'}), 200


# --- Đường dẫn '/set_mode' (POST) & '/get_mode' (GET) : Đổi chế độ nhận diện ('color' <-> 'ai') hoặc hỏi chế độ hiện tại ---
# Khi đổi chế độ thành công -> gọi reset_zone_hysteresis() để đèn cập nhật ngay theo chế độ mới.
@app.route('/set_mode', methods=['POST'])
def set_mode():
    """
    Sets the active detection mode ('color' or 'ai').
    Accepts JSON: {"mode": "color"} or {"mode": "ai"}.
    Thread-safely updates current_mode and returns status.
    """
    global current_mode
    try:
        data = request.get_json(force=True, silent=True)
        if not data or not isinstance(data, dict):
            return jsonify({"status": "error", "message": "Invalid mode. Must be 'color' or 'ai'"}), 400

        mode = data.get("mode")
        if not mode or not isinstance(mode, str):
            return jsonify({"status": "error", "message": "Invalid mode. Must be 'color' or 'ai'"}), 400

        mode_clean = mode.strip().lower()
        if mode_clean not in ("color", "ai"):
            return jsonify({"status": "error", "message": "Invalid mode. Must be 'color' or 'ai'"}), 400

        with mode_lock:
            current_mode = mode_clean
        reset_zone_hysteresis()

        logger.info(f"Detection mode updated to '{current_mode}'")
        return jsonify({"status": "ok", "mode": current_mode}), 200

    except Exception as e:
        logger.error(f"Error updating detection mode: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/get_mode', methods=['GET'])
def get_mode():
    """
    Returns the current active detection mode ('color' or 'ai').
    """
    with mode_lock:
        mode = current_mode
    return jsonify({"status": "ok", "mode": mode}), 200


# --- Đường dẫn '/api/color_config' (GET/POST) : Đọc hoặc cập nhật ngưỡng lọc màu vàng HSV và lưu vào color_config.json ---
# Khi POST: kiểm tra 3 số [H, S, V] nằm trong 0..255 -> gọi color_detector_instance.update_config(...)
# để áp dụng ngay lập tức -> dùng json.dump() lưu xuống ổ cứng để lần sau khởi động không bị mất.
@app.route('/api/color_config', methods=['GET'])
def get_color_config():
    """Returns the active HSV thresholds, min_area, and glare_recovery settings."""
    if color_detector_instance is not None:
        return jsonify({"status": "ok", "config": color_detector_instance.get_config()}), 200
    return jsonify({
        "status": "ok",
        "config": {
            "lower_hsv": getattr(config, "COLOR_YELLOW_HSV_LOWER", [20, 100, 100]),
            "upper_hsv": getattr(config, "COLOR_YELLOW_HSV_UPPER", [35, 255, 255]),
            "min_contour_area": float(getattr(config, "COLOR_MIN_CONTOUR_AREA", 500.0)),
            "enable_glare_recovery": True,
        }
    }), 200


@app.route('/api/color_config', methods=['POST'])
def set_color_config():
    """
    Updates active HSV color thresholds live and persists them to color_config.json.
    Accepts JSON:
    {
      "lower_hsv": [24, 130, 100],
      "upper_hsv": [35, 255, 255],
      "min_contour_area": 500.0,
      "enable_glare_recovery": true
    }
    """
    try:
        data = request.get_json(force=True, silent=True)
        if not data or not isinstance(data, dict):
            return jsonify({"status": "error", "message": "Invalid JSON payload"}), 400

        lower = data.get("lower_hsv")
        upper = data.get("upper_hsv")
        min_area = data.get("min_contour_area")
        glare_rec = data.get("enable_glare_recovery")

        if lower is not None:
            if not isinstance(lower, (list, tuple)) or len(lower) != 3 or not all(0 <= int(v) <= 255 for v in lower):
                return jsonify({"status": "error", "message": "lower_hsv must be a 3-element list [H, S, V]"}), 400
            lower = [int(v) for v in lower]

        if upper is not None:
            if not isinstance(upper, (list, tuple)) or len(upper) != 3 or not all(0 <= int(v) <= 255 for v in upper):
                return jsonify({"status": "error", "message": "upper_hsv must be a 3-element list [H, S, V]"}), 400
            upper = [int(v) for v in upper]

        if min_area is not None:
            min_area = max(10.0, float(min_area))

        if glare_rec is not None:
            glare_rec = bool(glare_rec)

        if color_detector_instance is not None:
            updated_cfg = color_detector_instance.update_config(
                lower_hsv=lower,
                upper_hsv=upper,
                min_contour_area=min_area,
                enable_glare_recovery=glare_rec,
            )

            # Persist to disk
            cfg_path = getattr(config, "COLOR_CONFIG_PATH", "color_config.json")
            try:
                with open(cfg_path, "w", encoding="utf-8") as f:
                    json.dump(updated_cfg, f, indent=2)
                logger.info("Persisted updated color config to %s", cfg_path)
            except Exception as e:
                logger.warning("Failed to write color config to %s: %s", cfg_path, e)

            return jsonify({"status": "ok", "config": updated_cfg}), 200

        return jsonify({"status": "error", "message": "Color detector instance not available"}), 500

    except Exception as e:
        logger.error("Error setting color config: %s", e)
        return jsonify({"status": "error", "message": str(e)}), 400


# ==============================================================================
# [KHỐI 9: TẮT HỆ THỐNG AN TOÀN & ĐIỂM BẮT ĐẦU CHƯƠNG TRÌNH]
# Chức năng:
#   - `handle_shutdown_signal()`: Khi người dùng bấm Ctrl+C (SIGINT) hoặc hệ điều hành tắt dịch vụ
#     (SIGTERM), hàm này sẽ đặt `is_running = False`, rồi lần lượt gọi `.cleanup()` trên GPIO,
#     `.cleanup()` trên DHT11 (tránh khóa kẹt chân GPIO 4), và `.stop()` trên camera trước khi thoát.
#   - Khối `if __name__ == '__main__':`: Đăng ký hàm bắt tín hiệu tắt máy (`signal.signal`),
#     khởi chạy luồng nền `background_pipeline_worker` ở chế độ `daemon=True` (tự tắt theo chương trình
#     chính), rồi mở máy chủ Web Flask lắng nghe trên mọi địa chỉ IP (`0.0.0.0`) ở cổng `5000`.
# Khi chạy: Bắt đầu toàn bộ hệ thống EcoZone AI và in thông báo mở server tại `http://0.0.0.0:5000`.
# ==============================================================================
def handle_shutdown_signal(sig, frame):
    global is_running, gpio_ctrl_instance, dht_sensor_instance, vision_stream_instance
    logger.info(f"Received signal {sig}, initiating graceful shutdown...")
    is_running = False
    if gpio_ctrl_instance is not None:
        try:
            gpio_ctrl_instance.cleanup()
        except Exception as e:
            logger.error(f"Error during GPIO cleanup: {e}")
    if dht_sensor_instance is not None and hasattr(dht_sensor_instance, "cleanup"):
        try:
            dht_sensor_instance.cleanup()
        except Exception as e:
            logger.error(f"Error during DHT cleanup: {e}")
    if vision_stream_instance is not None and hasattr(vision_stream_instance, "stop"):
        try:
            vision_stream_instance.stop()
        except Exception as e:
            logger.error(f"Error during VisionStream cleanup: {e}")
    sys.exit(0)


if __name__ == '__main__':
    signal.signal(signal.SIGINT, handle_shutdown_signal)
    signal.signal(signal.SIGTERM, handle_shutdown_signal)

    worker_thread = threading.Thread(target=background_pipeline_worker, daemon=True)
    worker_thread.start()

    logger.info("Starting EcoZone AI Flask SSE Web Server on http://0.0.0.0:5000")
    app.run(host='0.0.0.0', port=5000, debug=False, use_reloader=False, threaded=True)
