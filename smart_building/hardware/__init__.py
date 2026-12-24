"""
Hardware package for EcoZone AI Smart Energy Management System.
Exports GPIOController, calculate_fan_duty, and DHTSensor.
"""

# ==============================================================================
# FILE: hardware/__init__.py
# MỤC ĐÍCH: File "lễ tân" của thư mục hardware.
#
# GIẢI THÍCH DỄ HIỂU (Học sinh lớp 9):
# - Khi có file __init__.py nằm bên trong thư mục hardware/, Python sẽ hiểu cả
#   thư mục này là một "gói thư viện" (package) gọn gàng.
# - Thay vì các file khác phải viết dài dòng kiểu:
#       from hardware.gpio_controller import GPIOController
#   thì nhờ file này "mời sẵn ra cửa", chúng chỉ cần viết ngắn gọn:
#       from hardware import GPIOController, DHTSensor
# ==============================================================================

# [KHỐI 1: Nhập các công cụ từ những file con bên trong thư mục hardware]
# Chức năng: Lấy bộ điều khiển đèn/quạt (GPIOController), hàm tính tốc độ quạt
#            (calculate_fan_duty) và bộ đọc cảm biến nhiệt độ/độ ẩm (DHTSensor).
# Dấu chấm "." trước tên file nghĩa là "tìm ngay trong cùng thư mục hiện tại".
# Khi chạy: Các tên hàm và lớp này được nạp sẵn vào gói hardware để file khác dùng.
from .gpio_controller import GPIOController, calculate_fan_duty
from .dht_sensor import DHTSensor

# [KHỐI 2: Danh sách công khai (__all__)]
# Chức năng: Giống như "bảng thực đơn" liệt kê chính xác 3 món được phép xuất ra ngoài
#            khi ai đó dùng lệnh `from hardware import *`.
# Khi chạy: Chỉ 3 thành phần nằm trong danh sách này mới được chia sẻ ra bên ngoài,
#           giúp code sạch sẽ và tránh lộ các biến tạm bên trong.
__all__ = [
    "GPIOController",
    "calculate_fan_duty",
    "DHTSensor",
]
