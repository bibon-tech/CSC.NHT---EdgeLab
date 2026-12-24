"""Stream module alias providing VisionStream."""

# =============================================================================
# KHỐI 1: File "tên gọi phụ" (alias) trỏ sang VisionStream
# - Chức năng: Lấy lớp VisionStream từ file vision_stream.py và cho phép gọi
#   nó thông qua tên file ngắn hơn là core.stream.
# - Vì sao làm vậy: Để những đoạn code cũ (nếu có) vẫn gọi "from core.stream
#   import VisionStream" mà không bị lỗi tìm không thấy file.
# - Kết quả khi chạy: Cung cấp đúng lớp VisionStream dưới tên module core.stream.
# =============================================================================
from .vision_stream import VisionStream

# Khai báo danh sách công khai chỉ gồm VisionStream khi dùng "from core.stream import *"
__all__ = ["VisionStream"]
