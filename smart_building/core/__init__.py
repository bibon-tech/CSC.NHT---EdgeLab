"""
Core package initialization for EcoZone AI pipeline.
Exposes VisionStream, PerspectiveTransformer, get_zone_id, YOLOv8OpenVINODetector, and ColorDetector.
"""

# =============================================================================
# KHỐI 1: Gom các công cụ chính ra "quầy lễ tân" của thư mục core
# - Chức năng: Nhập sẵn các class và hàm quan trọng từ các file con trong cùng
#   thư mục core (dấu "." nghĩa là tìm ngay trong thư mục hiện tại).
# - Vì sao làm vậy: Để file bên ngoài chỉ cần viết ngắn gọn
#   "from core import ColorDetector" thay vì phải nhớ tên từng file con.
# - Kết quả khi chạy: 5 công cụ chính được nạp sẵn vào bộ nhớ của gói core.
# =============================================================================
from .vision_stream import VisionStream           # Công cụ đọc luồng hình ảnh từ camera
from .transform import PerspectiveTransformer, get_zone_id  # Công cụ bẻ thẳng góc nhìn & tìm ô 0..5
from .detector import YOLOv8OpenVINODetector      # AI YOLOv8 nhận diện người thật
from .color_detector import ColorDetector         # Bộ lọc tìm vật mẫu màu vàng trên sa bàn

# =============================================================================
# KHỐI 2: Danh sách công khai (__all__) - giống như "tờ thực đơn chính thức"
# - Chức năng: Quy định đúng 5 cái tên được phép xuất ra ngoài khi ai đó gọi
#   lệnh "from core import *".
# - Vì sao làm vậy: Tránh làm lộ các biến hoặc thư viện phụ bên trong ra ngoài.
# - Kết quả khi chạy: Tạo ra danh sách __all__ gồm 5 tên công cụ công khai.
# =============================================================================
__all__ = [
    "VisionStream",
    "PerspectiveTransformer",
    "get_zone_id",
    "YOLOv8OpenVINODetector",
    "ColorDetector",
]

