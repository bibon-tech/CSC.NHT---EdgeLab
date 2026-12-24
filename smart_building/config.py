"""
EcoZone AI Smart Energy Management System
Central Configuration Module (config.py)
"""

# ==============================================================================
# FILE: config.py
# MỤC ĐÍCH: "Bảng điều khiển trung tâm" lưu tất cả cài đặt dùng chung của toàn bộ
#           dự án EcoZone AI (chế độ giả lập hay phần cứng thật, đường link camera ESP32,
#           sơ đồ chân cắm Raspberry Pi, kích thước lưới 3x2, ngưỡng nhận diện AI/màu,
#           và đường dẫn tới các file mô hình).
# ==============================================================================

# ==============================================================================
# [KHỐI 1: NẠP THƯ VIỆN HỆ THỐNG & TỰ ĐỘNG PHÁT HIỆN CHẾ ĐỘ GIẢ LẬP]
# Chức năng: Tự kiểm tra xem code đang chạy trên Raspberry Pi thật hay trên laptop
#            Windows/Mac để tự động bật/tắt chế độ giả lập (IS_SIMULATION).
# Khi chạy: Tạo ra biến `IS_SIMULATION` (True nếu chạy mô phỏng trên PC, False nếu chạy thật trên Pi).
# ==============================================================================
import os        # Thư viện làm việc với biến môi trường (os.getenv) và đường dẫn file (os.path)
import platform  # Thư viện kiểm tra loại chip CPU của máy tính (ARM của Pi hay x86 của PC)
import sys       # Thư viện kiểm tra hệ điều hành (sys.platform: linux, win32, darwin...)


# ------------------------------------------------------------------------------
# [HÀM: detect_simulation_mode()]
# Chức năng: Kiểm tra theo 3 bước để quyết định có chạy chế độ giả lập hay không:
#   1. Nếu người dùng đã cài sẵn biến môi trường IS_SIMULATION hoặc ECOZONE_SIMULATION -> nghe theo ngay.
#   2. Nếu máy KHÔNG phải Linux chạy chip ARM (tức là Windows/Mac/PC thường) -> bật giả lập (True).
#   3. Nếu đúng là Linux ARM (Raspberry Pi) -> thử nạp thư viện `RPi.GPIO`:
#      nạp được thì chạy phần cứng thật (False), thiếu thư viện thì lùi về giả lập (True).
# Khi chạy: Trả về True (giả lập) hoặc False (chạy phần cứng thật).
# ------------------------------------------------------------------------------
def detect_simulation_mode() -> bool:
    """
    Auto-detects whether the system is running in simulation mode.
    Returns True for non-ARM platforms (Windows, macOS, x86_64 Linux)
    or if hardware libraries are missing.
    Can be overridden by setting environment variable IS_SIMULATION=1/0 or ECOZONE_SIMULATION=1/0.
    """
    # os.getenv(...): Đọc giá trị biến môi trường từ hệ điều hành (giống như công tắc cài đặt bên ngoài code)
    env_sim = os.getenv("IS_SIMULATION") or os.getenv("ECOZONE_SIMULATION")
    if env_sim is not None:
        # .lower(): Chuyển sang chữ thường để "TRUE", "True", "1", "yes" đều được hiểu là bật giả lập
        return env_sim.lower() in ("true", "1", "yes")

    # sys.platform.startswith("linux"): Kiểm tra có phải hệ điều hành Linux không
    is_linux = sys.platform.startswith("linux")
    # platform.machine().lower(): Lấy tên kiến trúc CPU (Raspberry Pi 4 64-bit sẽ là "aarch64")
    machine = platform.machine().lower()
    is_arm = ("arm" in machine) or ("aarch64" in machine)

    if not is_linux or not is_arm:
        return True

    # Trên Raspberry Pi Linux ARM: thử import RPi.GPIO xem đã cài thư viện điều khiển chân chưa
    try:
        import RPi.GPIO  # type: ignore # noqa: F401
        return False
    except ImportError:
        return True


# Cờ trạng thái toàn cục: các file khác (app.py, hardware/) sẽ đọc biến này để biết có chạy thật hay giả lập
IS_SIMULATION: bool = detect_simulation_mode()

# ==============================================================================
# [KHỐI 2: ĐỊA CHỈ CAMERA ESP32 & SƠ ĐỒ CHÂN CẮM RASPBERRY PI (GPIO)]
# Chức năng: Quy định đường link nhận video từ ESP32-S3 và bản đồ nối dây từ Raspberry Pi
#            ra 6 đèn khu vực (3 hàng x 2 cột), 3 chân điều khiển quạt L298N và 1 chân cảm biến DHT11.
# Khi chạy: Các module phần cứng đọc đúng các số chân BCM này để xuất tín hiệu điện chính xác.
# ==============================================================================
# Đường link mặc định của luồng video MJPEG từ ESP32 (có thể đổi nhanh bằng biến môi trường ESP32_STREAM_URL)
ESP32_STREAM_URL: str = os.getenv(
    "ESP32_STREAM_URL", "http://172.20.10.2:81/stream"
)

# Bản đồ 6 đèn LED/rơ-le tương ứng 6 khu vực trên bàn mô hình 30cm x 40cm (3 hàng x 2 cột)
ZONE_LEDS: dict[int, int] = {
    0: 17,  # Zone 0: Hàng 0 - Trái (GPIO 17)
    1: 27,  # Zone 1: Hàng 0 - Phải (GPIO 27)
    2: 22,  # Zone 2: Hàng 1 - Trái (GPIO 22)
    3: 23,  # Zone 3: Hàng 1 - Phải (GPIO 23)
    4: 24,  # Zone 4: Hàng 2 - Trái (GPIO 24)
    5: 25,  # Zone 5: Hàng 2 - Phải (GPIO 25)
}

# 3 chân nối tới mạch cầu H L298N để điều khiển tốc độ và chiều quay quạt DC
FAN_ENA_PIN: int = 18     # Chân phát xung PWM chỉnh tốc độ quạt (0% -> 100%)
FAN_IN1_PIN: int = 5      # Chân chọn chiều quay 1
FAN_IN2_PIN: int = 6      # Chân chọn chiều quay 2
FAN_PWM_FREQ: int = 1000  # Tần số băm xung PWM: 1000Hz (1000 lần/giây)

# Chân dữ liệu của cảm biến nhiệt độ & độ ẩm DHT11
DHT_PIN: int = 4  # GPIO 4

# ==============================================================================
# [KHỐI 3: CẤU HÌNH AN TOÀN RƠ-LE, CHỐNG NHẤP NHÁY & TÍNH TIẾT KIỆM ĐIỆN]
# Chức năng: Đặt cực tính rơ-le, thời gian giữ đèn sau khi người rời đi, khóa an toàn
#            khi mất camera thật, và công suất điện (Watt) của từng đèn/quạt để tính điện tiết kiệm.
# Khi chạy: Giúp rơ-le không bị nhảy tạch tạch liên tục và tính ra chỉ số tiết kiệm điện trên Dashboard.
# ==============================================================================
# RELAY_ACTIVE_LOW: True (1) nếu dùng mạch rơ-le thương mại kích mức thấp (0V = bật); False (0) nếu cắm LED trực tiếp
RELAY_ACTIVE_LOW: bool = os.getenv("RELAY_ACTIVE_LOW", "0").lower() in ("1", "true", "yes")
# ZONE_HOLD_SECONDS: Thời gian giữ đèn sáng thêm (mặc định 3.0 giây) sau khi không thấy người để đèn đỡ chớp tắt
ZONE_HOLD_SECONDS: float = float(os.getenv("ZONE_HOLD_SECONDS", "3.0"))
# SYNTHETIC_HARDWARE_LOCKOUT: Khi mất camera thật (chạy ảnh giả lập), khóa không cho bật đèn/quạt thật
SYNTHETIC_HARDWARE_LOCKOUT: bool = os.getenv("SYNTHETIC_HARDWARE_LOCKOUT", "1").lower() in ("1", "true", "yes")
# ESP32_REPROBE_INTERVAL: Cứ mỗi 5 giây thử kết nối lại camera ESP32 nếu bị rớt mạng
ESP32_REPROBE_INTERVAL: float = float(os.getenv("ESP32_REPROBE_INTERVAL", "5.0"))

# Công suất giả định dùng để tính thống kê năng lượng tiết kiệm trên giao diện Web:
ZONE_LIGHT_WATTS: float = float(os.getenv("ZONE_LIGHT_WATTS", "10.0"))  # Mỗi đèn khu vực tốn 10W
FAN_MAX_WATTS: float = float(os.getenv("FAN_MAX_WATTS", "5.0"))         # Quạt chạy 100% tốn 5W

# ==============================================================================
# [KHỐI 4: THÔNG SỐ HÌNH HỌC KHUNG HÌNH & LƯỚI 3 HÀNG x 2 CỘT]
# Chức năng: Định nghĩa kích thước mặt bàn sau khi nắn phẳng từ góc nhìn trên xuống (600x400 px)
#            và chia đúng thành 3 hàng x 2 cột -> mỗi ô rộng 300px, cao 133px.
# Khi chạy: Mọi thuật toán xác định khu vực (transform.py, app.py) đều dùng chung kích thước chuẩn này.
# ==============================================================================
WARP_WIDTH: int = 600
WARP_HEIGHT: int = 400
GRID_ROWS: int = 3
GRID_COLS: int = 2
CELL_WIDTH: int = WARP_WIDTH // GRID_COLS   # Phép chia lấy phần nguyên (//): 600 // 2 = 300 pixel
CELL_HEIGHT: int = WARP_HEIGHT // GRID_ROWS # 400 // 3 = 133 pixel

# ==============================================================================
# [KHỐI 5: THÔNG SỐ NHẬN DIỆN AI (YOLOv8) & NHẬN DIỆN MÀU SẮC (COLOR MODE)]
# Chức năng:
#   - Chế độ AI: Chỉ nhận diện người thật (mã lớp COCO = 0) với độ tự tin >= 35% (0.35).
#   - Chế độ Color: Dải màu HSV để bắt vật mẫu màu vàng (cốc dán giấy vàng) có diện tích >= 500 pixel.
# Khi chạy: Bộ lọc AI và bộ lọc màu lấy các ngưỡng này để quyết định đâu là người/vật mẫu hợp lệ.
# ==============================================================================
CONFIDENCE_THRESHOLD: float = float(os.getenv("CONFIDENCE_THRESHOLD", "0.35"))  # Độ tự tin tối thiểu 35%
PERSON_CLASS_ID: int = 0        # Trong bộ dữ liệu chuẩn COCO, số 0 đại diện cho "person" (con người)
VALID_CLASS_IDS: list[int] = [0]  # Danh sách các vật thể cần đếm: chỉ lấy người

# Dải màu vàng trong không gian màu HSV [Hue (tông màu), Saturation (độ đậm), Value (độ sáng)]
COLOR_YELLOW_HSV_LOWER: list[int] = [20, 100, 100]  # Ngưỡng dưới của màu vàng
COLOR_YELLOW_HSV_UPPER: list[int] = [35, 255, 255]  # Ngưỡng trên của màu vàng
COLOR_MIN_CONTOUR_AREA: int = 500                   # Vùng màu vàng phải rộng ít nhất 500 pixel vuông (lọc nhiễu lấm tấm)
# os.path.abspath(__file__): Lấy đường dẫn đầy đủ của chính file config.py này
# os.path.dirname(...): Lấy thư mục chứa config.py (tức thư mục smart_building/)
# os.path.join(...): Ghép tên thư mục với tên file để luôn tìm đúng file dù chạy lệnh từ đâu!
COLOR_CONFIG_PATH: str = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "color_config.json"
)

# Chế độ nhận diện mặc định khi mới bật app: 'color' (màu vàng cho mô hình) hoặc 'ai' (người thật)
DEFAULT_DETECTION_MODE: str = os.getenv("DEFAULT_DETECTION_MODE", "color")

# ==============================================================================
# [KHỐI 6: NEO ĐƯỜNG DẪN TUYỆT ĐỐI TỚI MÔ HÌNH AI & FILE HIỆU CHUẨN]
# Chức năng: Ghép đường dẫn gốc `BASE_DIR` với thư mục mô hình YOLOv8 OpenVINO và file
#            ma trận hiệu chuẩn `perspective_matrix.npy`.
# Vì sao phải neo bằng BASE_DIR? Để dù bạn đứng ở thư mục cha hay thư mục con chạy lệnh Python,
# chương trình vẫn luôn tìm trúng file, không bao giờ báo lỗi "FileNotFoundError".
# ==============================================================================
BASE_DIR: str = os.path.dirname(os.path.abspath(__file__))

MODEL_DIR: str = os.path.join(BASE_DIR, "models", "yolov8n_openvino_model")
MODEL_XML: str = os.path.join(MODEL_DIR, "yolov8n.xml")
PERSPECTIVE_MATRIX_PATH: str = os.path.join(BASE_DIR, "perspective_matrix.npy")
