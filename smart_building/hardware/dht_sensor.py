"""
hardware/dht_sensor.py
Interface for DHT11 Temperature and Humidity Sensor.
Provides hardware readings on Raspberry Pi GPIO or static simulated readings on non-ARM/Windows platforms.
"""

# ==============================================================================
# FILE: hardware/dht_sensor.py
# MỤC ĐÍCH: Đọc nhiệt độ (°C) và độ ẩm (%) từ cảm biến DHT11 gắn trên Raspberry Pi.
#           Nếu đang chạy thử trên máy tính Windows/Mac (không có cảm biến thật),
#           nó sẽ tự chuyển sang chế độ "giả lập" trả về số mẫu (28.0°C, 65.0%)
#           để chương trình vẫn chạy bình thường mà không bị lỗi.
# ==============================================================================

# ==============================================================================
# [KHỐI 1: NẠP THƯ VIỆN & KIỂM TRA MÔI TRƯỜNG PHẦN CỨNG]
# Chức năng: Nạp công cụ đo thời gian (time), ghi nhật ký (logging), lấy cấu hình
#            chân cắm từ config.py, và kiểm tra xem máy có cài thư viện đọc DHT11 thật không.
# Khi chạy: Xác định được biến HAS_ADAFRUIT_DHT là True (trên Raspberry Pi có thư viện)
#           hoặc False (trên Windows/laptop bình thường).
# ==============================================================================
import time     # Thư viện đo thời gian (dùng để kiểm tra xem đã qua 2.5 giây chưa)
import logging  # Thư viện ghi nhật ký hoạt động (giúp theo dõi lỗi mà không làm rối màn hình)

# Khối try...except: Thử lấy chân cắm DHT_PIN và cờ IS_SIMULATION từ file config.py.
# Nếu chạy lẻ file này mà không tìm thấy config.py -> dùng giá trị mặc định an toàn (chân 4, chế độ giả lập).
try:
    from config import DHT_PIN, IS_SIMULATION
except ImportError:
    DHT_PIN = 4
    IS_SIMULATION = True

# Thử nạp 2 thư viện điều khiển phần cứng Raspberry Pi (board và adafruit_dht).
# Nếu máy tính không phải Raspberry Pi -> bắt lỗi và đánh dấu HAS_ADAFRUIT_DHT = False để không sập chương trình.
try:
    import board
    import adafruit_dht
    HAS_ADAFRUIT_DHT = True
except (ImportError, NotImplementedError, RuntimeError):
    HAS_ADAFRUIT_DHT = False

# logging.getLogger(__name__): Tạo một "cuốn sổ nhật ký" mang tên đúng file này (hardware.dht_sensor)
# để ghi lại các thông báo thông tin (info), cảnh báo (warning) hoặc gỡ lỗi (debug).
logger = logging.getLogger(__name__)


# ==============================================================================
# [KHỐI 2: LỚP DHTSensor — BỘ ĐIỀU KHIỂN CẢM BIẾN NHIỆT ĐỘ & ĐỘ ẨM]
# Chức năng: Đóng gói toàn bộ việc khởi tạo, đọc dữ liệu (có bộ nhớ đệm để không
#            làm đơ video camera), và dọn dẹp chân cắm khi tắt máy.
# ==============================================================================
class DHTSensor:
    """
    Interface for DHT11 Temperature and Humidity Sensor.
    Supports hardware readings via adafruit_dht with 3 retries and fallback to last valid or simulated reading.
    """

    # --------------------------------------------------------------------------
    # [HÀM KHỞI TẠO: __init__()]
    # Chức năng: Chạy tự động 1 lần khi tạo đối tượng DHTSensor mới.
    #            Nó lưu lại số chân cắm, thời gian chờ giữa 2 lần đọc (mặc định 2.5 giây)
    #            và kết nối tới cảm biến DHT11 thật (nếu không phải chế độ giả lập).
    # Khi chạy:
    #   - Trên Pi thật: Kết nối chân GPIO và ghi log "Initialized DHT11 sensor on GPIO pin ..."
    #   - Trên Windows / khi lỗi phần cứng: In "[SIMULATION] DHTSensor initialized in simulation mode."
    # --------------------------------------------------------------------------
    def __init__(
        self,
        pin: int = DHT_PIN,
        is_simulation: bool = IS_SIMULATION,
        min_interval: float = 2.5,
    ) -> None:
        """
        Initialize DHTSensor.

        :param pin: BCM GPIO pin number for DHT11 data line.
        :param is_simulation: If True, uses static simulated readings.
        :param min_interval: Minimum interval in seconds between physical sensor reads.
        """
        self.pin = pin
        # Bật chế độ giả lập nếu người dùng yêu cầu HOẶC máy không có thư viện adafruit_dht
        self.is_simulation = is_simulation or not HAS_ADAFRUIT_DHT
        # float(min_interval): Ép kiểu sang số thực (ví dụ 2.5 giây) để tính toán thời gian chính xác
        self.min_interval = float(min_interval)
        self.last_poll_time: float = 0.0  # Lưu thời điểm lần gần nhất đã hỏi cảm biến (ban đầu là 0)
        # Giá trị nhiệt độ/độ ẩm hợp lệ gần nhất (mặc định ban đầu: 28.0°C và 65.0%)
        self.last_valid_reading: tuple[float, float] = (28.0, 65.0)
        self._dht_device = None  # Biến giữ đối tượng cảm biến thật (ban đầu chưa có nên là None)

        if not self.is_simulation:
            try:
                # getattr(board, f"D{self.pin}"): Tìm đúng đối tượng chân cắm theo tên, ví dụ pin=4 -> lấy board.D4.
                # Vì sao gọi: Thư viện adafruit_dht yêu cầu truyền đối tượng chân (board.D4) chứ không nhận số 4 trực tiếp.
                pin_attr = getattr(board, f"D{self.pin}")
                # adafruit_dht.DHT11(pin_attr): Khởi tạo trình điều khiển cho cảm biến DHT11 trên chân vừa tìm.
                self._dht_device = adafruit_dht.DHT11(pin_attr)
                # logger.info(...): Ghi vào nhật ký báo đã kết nối cảm biến thành công.
                logger.info(f"Initialized DHT11 sensor on GPIO pin {self.pin}")
            except Exception as exc:
                # Nếu khởi tạo phần cứng thất bại (ví dụ chân đang bận) -> ghi cảnh báo và tự lùi về chế độ giả lập
                logger.warning(
                    f"Failed to initialize adafruit_dht on pin {self.pin}: {exc}. "
                    "Falling back to simulation mode."
                )
                self.is_simulation = True

        if self.is_simulation:
            print("[SIMULATION] DHTSensor initialized in simulation mode.")

    # --------------------------------------------------------------------------
    # [HÀM ĐỌC CẢM BIẾN: read()]
    # Chức năng: Trả về cặp số (nhiệt độ °C, độ ẩm %) mà KHÔNG BAO GIỜ làm đứng/giật luồng video.
    #            - Nếu gọi lại quá nhanh (chưa đủ 2.5 giây kể từ lần đọc trước): trả ngay kết quả cũ
    #              đã nhớ trong bộ nhớ đệm (cực nhanh < 0.1ms) vì DHT11 ngoài đời đo rất chậm.
    #            - Nếu đã đủ 2.5 giây: thử đọc cảm biến tối đa 3 lần (không dùng time.sleep() chờ đợi).
    #              Nếu đọc lỗi, trả ngay kết quả hợp lệ gần nhất để hệ thống chạy mượt liên tục.
    # Khi chạy: Trả về một bộ 2 số thực (temperature, humidity), ví dụ (29.0, 68.0).
    # --------------------------------------------------------------------------
    def read(self) -> tuple[float, float]:
        """
        Read temperature (°C) and humidity (%) from sensor.

        Returns cached reading immediately if called within min_interval seconds.
        In simulation mode, returns static (28.0, 65.0).
        In hardware mode, retries up to 3 times on hardware read errors without blocking sleeps,
        returning last_valid_reading immediately on failure.

        :return: Tuple of (temperature, humidity) floats.
        """
        # time.time(): Lấy mốc thời gian hiện tại (tính bằng giây) để so với lần đọc trước
        now = time.time()
        # Nếu chưa trôi qua đủ min_interval (2.5 giây) -> trả luôn kết quả cũ đã lưu, không làm phiền cảm biến
        if (now - self.last_poll_time) < self.min_interval:
            return self.last_valid_reading

        # Cập nhật mốc thời gian lần đọc mới nhất
        self.last_poll_time = now

        # Nếu đang ở chế độ giả lập (hoặc chưa có cảm biến thật) -> in thông báo và trả số mẫu (28.0, 65.0)
        if self.is_simulation or self._dht_device is None:
            print("[SIMULATION] DHT11 read -> (28.0, 65.0)")
            return self.last_valid_reading

        # range(1, 4): Tạo dãy số 1, 2, 3 -> thử đọc cảm biến tối đa 3 lần liên tiếp
        for attempt in range(1, 4):
            try:
                # Đọc thuộc tính .temperature và .humidity từ cảm biến thật
                temp = self._dht_device.temperature
                hum = self._dht_device.humidity
                # Chỉ chấp nhận khi cả nhiệt độ và độ ẩm đều có giá trị hợp lệ (không bị None)
                if temp is not None and hum is not None:
                    # float(...): Ép sang số thực, lưu vào bộ nhớ đệm rồi trả kết quả ra ngay
                    self.last_valid_reading = (float(temp), float(hum))
                    return self.last_valid_reading
            except Exception as exc:
                # Cảm biến DHT11 hay bị nhiễu tín hiệu (lỗi CRC/timeout). Ta chỉ ghi log mức debug
                # và KHÔNG gọi time.sleep() để tránh làm khựng toàn bộ camera/web server.
                logger.debug(f"DHT read attempt {attempt}/3 failed: {exc}")

        # Nếu cả 3 lần đều thất bại -> trả ngay kết quả hợp lệ gần nhất để giao diện không bị trắng số
        logger.debug("DHT11 sensor read failed. Returning last valid reading immediately.")
        return self.last_valid_reading

    # --------------------------------------------------------------------------
    # [HÀM DỌN DẸP TÀI NGUYÊN: cleanup()]
    # Chức năng: Giải phóng chân cắm GPIO của cảm biến DHT11 khi tắt chương trình.
    # Vì sao cực kỳ quan trọng? Trên Raspberry Pi OS mới (libgpiod), nếu tắt app mà không
    # gọi .exit(), chân GPIO số 4 có thể bị "kẹt khóa", lần sau mở app lên sẽ báo lỗi "Line 4 is busy"!
    # Khi chạy: Giải phóng phần cứng an toàn (hoặc in "[SIMULATION] DHTSensor cleaned up.").
    # --------------------------------------------------------------------------
    def cleanup(self) -> None:
        """
        Release underlying hardware sensor resources.
        """
        if self._dht_device is not None:
            try:
                # self._dht_device.exit(): Báo hệ điều hành Linux trả lại chân GPIO cho tự do
                self._dht_device.exit()
            except Exception as exc:
                logger.debug(f"Error during DHT device exit: {exc}")
            self._dht_device = None
        if self.is_simulation:
            print("[SIMULATION] DHTSensor cleaned up.")
