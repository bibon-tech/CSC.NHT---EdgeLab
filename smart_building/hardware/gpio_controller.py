"""
hardware/gpio_controller.py
BCM GPIO controller for 6 Zone LEDs and L298N Fan PWM Speed Control.
Supports hardware control on Raspberry Pi and console simulation on non-ARM/Windows platforms.
"""

# ==============================================================================
# FILE: hardware/gpio_controller.py
# MỤC ĐÍCH: "Cánh tay điều khiển điện" của hệ thống EcoZone AI trên Raspberry Pi:
#   1. Bật/tắt 6 đèn LED (hoặc 6 rơ-le) tương ứng với 6 khu vực (Zone 0 -> Zone 5).
#   2. Điều chỉnh tốc độ quạt DC (thông qua mạch cầu H L298N) nhanh hay chậm bằng
#      kỹ thuật băm xung PWM dựa trên nhiệt độ phòng và số người đang có mặt.
# ==============================================================================
# ==============================================================================
# [KHỐI 1: NẠP THƯ VIỆN & CẤU HÌNH CHÂN CẮM GPIO]
# Chức năng: Lấy sơ đồ chân cắm của 6 đèn và 3 chân quạt từ config.py.
#            Nếu không tìm thấy config.py thì dùng bộ chân mặc định + chế độ giả lập.
# Khi chạy: Chuẩn bị sẵn các hằng số ZONE_LEDS, FAN_ENA_PIN, FAN_IN1_PIN, FAN_IN2_PIN,
#           IS_SIMULATION và RELAY_ACTIVE_LOW cho lớp GPIOController sử dụng.
# ==============================================================================
from typing import List  # Dùng để chú thích kiểu dữ liệu danh sách (ví dụ List[int] = danh sách số nguyên)

try:
    from config import IS_SIMULATION, ZONE_LEDS, FAN_ENA_PIN, FAN_IN1_PIN, FAN_IN2_PIN, RELAY_ACTIVE_LOW
except ImportError:
    IS_SIMULATION = True
    # Từ điển ánh xạ: Khu vực số mấy -> nối vào chân GPIO nào trên Raspberry Pi
    ZONE_LEDS = {0: 17, 1: 27, 2: 22, 3: 23, 4: 24, 5: 25}
    FAN_ENA_PIN = 18         # Chân phát xung PWM chỉnh tốc độ quạt
    FAN_IN1_PIN = 5          # Chân điều khiển chiều quay quạt số 1
    FAN_IN2_PIN = 6          # Chân điều khiển chiều quay quạt số 2
    RELAY_ACTIVE_LOW = False # False = mức CAO (3.3V) bật đèn; True = mức THẤP (0V) bật rơ-le


# ==============================================================================
# [KHỐI 2: HÀM TÍNH TỐC ĐỘ QUẠT THÔNG MINH — calculate_fan_duty()]
# Chức năng: Tính toán xem quạt nên quay ở mức bao nhiêu phần trăm (0% đến 100%)
#            dựa vào nhiệt độ phòng (temp) và tổng số người (total_people).
# Công thức toán học:
#   - Nếu không có ai trong phòng (total_people <= 0) -> TẮT QUẠT (0%) để tiết kiệm điện!
#   - Nếu có người: Mức cơ bản là 40%, mỗi độ tăng trên 25°C cộng thêm 5%, mỗi người cộng thêm 10%.
#     Sau đó kẹp kết quả trong đoạn [0, 100] để không bao giờ vượt quá 100% hay nhỏ hơn 0%.
# Khi chạy: Trả về một số nguyên từ 0 đến 100.
#   Ví dụ: Phòng 29°C có 2 người -> 40 + (29 - 25)*5 + 2*10 = 40 + 20 + 20 = 80 (%).
# ==============================================================================
def calculate_fan_duty(temp: float, total_people: int) -> int:
    """
    Calculate L298N DC fan PWM duty cycle percentage based on temperature and total people count.

    Formula:
      0 if total_people <= 0 else min(100, max(0, int(round(40 + (temp - 25) * 5 + total_people * 10))))

    :param temp: Ambient temperature in degrees Celsius.
    :param total_people: Number of detected people in all zones.
    :return: Integer PWM duty cycle percentage clamped to [0, 100].
    """
    if total_people <= 0:
        return 0
    raw_duty = 40.0 + (temp - 25.0) * 5.0 + total_people * 10.0
    # round(...): Làm tròn số thập phân; int(...): Đổi sang số nguyên;
    # max(0, ...) và min(100, ...): Kẹp giá trị chắc chắn nằm trong khoảng 0 đến 100.
    return min(100, max(0, int(round(raw_duty))))


# ==============================================================================
# [KHỐI 3: LỚP GPIOController — BỘ ĐIỀU KHIỂN ĐÈN 6 KHU VỰC & QUẠT PWM]
# Chức năng: Quản lý toàn bộ phần cứng đầu ra (6 đèn/rơ-le và quạt DC).
#            Tự động hỗ trợ cả mạch rơ-le kích mức thấp (Active-LOW) lẫn LED thường (Active-HIGH),
#            và tự chuyển sang in chữ mô phỏng trên màn hình khi chạy trên Windows.
# ==============================================================================
class GPIOController:
    """
    GPIO Controller for 6 zone LEDs and PWM fan driver.
    """

    # --------------------------------------------------------------------------
    # [HÀM KHỞI TẠO: __init__()]
    # Chức năng: Thiết lập tất cả các chân GPIO là chân XUẤT TÍN HIỆU (OUT), đặt trạng thái
    #            tắt an toàn ngay từ đầu để tránh bật đồng loạt 6 rơ-le gây sụt nguồn,
    #            cho quạt và khởi động bộ băm xung PWM 
    # Khi chạy:
    #   - Trên Pi thật: Các chân GPIO sẵn sàng, đèn tắt hết, quạt đứng im (0%).
    #   - Trên Windows/giả lập: In "[SIMULATION] GPIOController initialized in simulation mode."
    # --------------------------------------------------------------------------
    def __init__(
        self,
        is_simulation: bool = IS_SIMULATION,
        relay_active_low: bool = RELAY_ACTIVE_LOW,
    ) -> None:
        """
        Initialize GPIO Controller.

        :param is_simulation: If True, operates in simulation mode with console logging.
        :param relay_active_low: If True, uses active-LOW logic (0V/LOW = ON, 3.3V/HIGH = OFF).
        """
        self.is_simulation = is_simulation
        self.relay_active_low = relay_active_low
        # Tạo danh sách 6 số 0: [0, 0, 0, 0, 0, 0] thể hiện cả 6 khu vực ban đầu đều trống
        self.current_zones: List[int] = [0] * 6
        self.current_fan_duty: int = 0
        self.pwm = None
        self.GPIO = None

        if not self.is_simulation:
            try:
                # Nạp thư viện điều khiển chân cắm Raspberry Pi (trên Debian Trixie dùng gói rpi-lgpio thay thế)
                import RPi.GPIO as GPIO
                self.GPIO = GPIO
                # GPIO.setmode(GPIO.BCM): Chọn cách đánh số chân theo mã chip Broadcom (GPIO 17, 27...) thay vì số thứ tự vật lý
                self.GPIO.setmode(self.GPIO.BCM)
                # GPIO.setwarnings(False): Tắt cảnh báo thừa nếu chân đã từng được dùng ở lần chạy trước
                self.GPIO.setwarnings(False)

                # Chọn mức điện áp ban đầu để TẮT đèn/rơ-le an toàn lúc mới khởi động:
                # - Nếu là rơ-le Active-LOW: mức HIGH (3.3V) là TẮT (rất quan trọng để tránh sụt nguồn lúc mới bật Pi!)
                # - Nếu là LED thường Active-HIGH: mức LOW (0V) là TẮT.
                initial_led_state = self.GPIO.HIGH if self.relay_active_low else self.GPIO.LOW
                for pin in ZONE_LEDS.values():
                    # GPIO.setup(pin, OUT, initial=...): Biến chân đó thành đầu ra điện và gán ngay trạng thái tắt
                    self.GPIO.setup(pin, self.GPIO.OUT, initial=initial_led_state)

                # Cấu hình 3 chân điều khiển mạch cầu H L298N của quạt là đầu ra (OUT)
                self.GPIO.setup(FAN_ENA_PIN, self.GPIO.OUT)
                self.GPIO.setup(FAN_IN1_PIN, self.GPIO.OUT)
                self.GPIO.setup(FAN_IN2_PIN, self.GPIO.OUT)

                # GPIO.output(...): Đặt IN1 = HIGH (3.3V) và IN2 = LOW (0V) để quạt luôn quay theo chiều thuận
                self.GPIO.output(FAN_IN1_PIN, self.GPIO.HIGH)
                self.GPIO.output(FAN_IN2_PIN, self.GPIO.LOW)

                # GPIO.PWM(FAN_ENA_PIN, 1000): Tạo bộ băm xung PWM tốc độ 1000 lần/giây (1000Hz) trên chân ENA.
                # Vì sao dùng PWM? Để điều chỉnh độ mạnh yếu của quạt mượt mà từ 0% đến 100% thay vì chỉ có Bật/Tắt.
                self.pwm = self.GPIO.PWM(FAN_ENA_PIN, 1000)
                # pwm.start(0): Bắt đầu chạy PWM ở mức 0% (quạt đứng yên lúc mới khởi động)
                self.pwm.start(0)
            except (ImportError, RuntimeError, Exception) as exc:
                # Nếu không phải Raspberry Pi hoặc lỗi phần cứng -> tự động chuyển sang chế độ giả lập an toàn
                self.is_simulation = True
                print(f"[SIMULATION] Hardware GPIO driver unavailable ({exc}). Operating in simulation mode.")

        if self.is_simulation:
            print("[SIMULATION] GPIOController initialized in simulation mode.")

    # --------------------------------------------------------------------------
    # [HÀM CẬP NHẬT 6 ĐÈN KHU VỰC: update_zones()]
    # Chức năng: Nhận danh sách 6 số (1 = có người, 0 = không có người) rồi bật/tắt
    #            đúng 6 đèn tương ứng theo đúng cực tính (Active-LOW hoặc Active-HIGH).
    # Khi chạy:
    #   - Trên Pi thật: Đèn ở khu vực có người sáng lên, khu vực trống tắt đi.
    #   - Ở chế độ giả lập: In ra dòng "[SIMULATION] Zone LEDs updated -> Zone 0: ON, Zone 1: OFF, ..."
    # --------------------------------------------------------------------------
    def update_zones(self, zones: List[int]) -> None:
        """
        Update LED outputs for 6 zones.
        Active-HIGH: occupied (1) -> GPIO.HIGH (3.3V), empty (0) -> GPIO.LOW (0V).
        Active-LOW: occupied (1) -> GPIO.LOW (0V), empty (0) -> GPIO.HIGH (3.3V).

        :param zones: List of 6 integers (0 or 1) representing zone occupancy.
        """
        # list(zones): Tạo một bản sao mới của danh sách để lưu lại trạng thái hiện tại
        self.current_zones = list(zones)
        if not self.is_simulation and self.GPIO is not None:
            # enumerate(zones): Duyệt qua từng khu vực, lấy cả chỉ số (idx: 0..5) lẫn trạng thái (state: 0 hoặc 1)
            for idx, state in enumerate(zones):
                if idx in ZONE_LEDS:
                    pin = ZONE_LEDS[idx]
                    if self.relay_active_low:
                        # Rơ-le kích mức thấp: có người (state=1) -> xuất 0V (LOW); trống -> xuất 3.3V (HIGH)
                        pin_state = self.GPIO.LOW if state else self.GPIO.HIGH
                    else:
                        # LED thường: có người (state=1) -> xuất 3.3V (HIGH); trống -> xuất 0V (LOW)
                        pin_state = self.GPIO.HIGH if state else self.GPIO.LOW
                    # GPIO.output(pin, pin_state): Xuất điện áp thực tế ra chân cắm đó
                    self.GPIO.output(pin, pin_state)
        else:
            # ", ".join([...]): Ghép trạng thái 6 khu vực thành 1 chuỗi chữ đẹp mắt để in ra màn hình
            status_str = ", ".join([f"Zone {i}: {'ON' if s else 'OFF'}" for i, s in enumerate(zones)])
            print(f"[SIMULATION] Zone LEDs updated -> {status_str}")

    # --------------------------------------------------------------------------
    # [HÀM ĐIỀU KHIỂN TỐC ĐỘ QUẠT: set_fan()]
    # Chức năng: Gọi calculate_fan_duty() để tính % tốc độ quạt, rồi đẩy mức % đó ra mạch L298N.
    # Khi chạy:
    #   - Trên Pi thật: Quạt đổi tốc độ quay ngay lập tức.
    #   - Ở chế độ giả lập: In "[SIMULATION] Fan duty set to ...% (Temp: ...°C, People: ...)"
    #   - Trả về con số % tốc độ quạt vừa tính được để giao diện Web hiển thị.
    # --------------------------------------------------------------------------
    def set_fan(self, temp: float, total_people: int) -> int:
        """
        Calculate and set DC fan PWM duty cycle based on temperature and total people count.

        :param temp: Ambient temperature in °C.
        :param total_people: Total count of detected people.
        :return: Calculated integer PWM duty cycle percentage.
        """
        # Gọi hàm calculate_fan_duty() ở trên để tính tốc độ quạt (0 -> 100)
        duty = calculate_fan_duty(temp, total_people)
        self.current_fan_duty = duty
        if not self.is_simulation and self.pwm is not None:
            # pwm.ChangeDutyCycle(duty): Thay đổi tỷ lệ bật/tắt xung điện (0% = tắt, 50% = quay vừa, 100% = tối đa)
            self.pwm.ChangeDutyCycle(duty)
        else:
            print(f"[SIMULATION] Fan duty set to {duty}% (Temp: {temp}°C, People: {total_people})")
        return duty

    # --------------------------------------------------------------------------
    # [HÀM DỌN DẸP PHẦN CỨNG: cleanup()]
    # Chức năng: Tắt xung PWM của quạt và đưa tất cả các chân GPIO về trạng thái nghỉ an toàn
    #            khi người dùng tắt chương trình (Ctrl+C hoặc tắt máy).
    # Khi chạy: Quạt ngừng quay, đèn tắt, giải phóng tài nguyên GPIO cho hệ điều hành.
    # --------------------------------------------------------------------------
    def cleanup(self) -> None:
        """
        Stop PWM output and clean up GPIO configuration.
        """
        if not self.is_simulation and self.GPIO is not None:
            if self.pwm is not None:
                try:
                    # pwm.stop(): Dừng phát xung PWM cho quạt
                    self.pwm.stop()
                except Exception:
                    pass
                self.pwm = None
            try:
                # GPIO.cleanup(): Trả tất cả các chân GPIO đã dùng về trạng thái mặc định an toàn
                self.GPIO.cleanup()
            except Exception:
                pass
        else:
            print("[SIMULATION] GPIOController cleaned up.")
