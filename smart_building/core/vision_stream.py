"""
Vision Stream Ingestion Engine for EcoZone AI.
Handles MJPEG decoding, auto-reconnection, and simulation fallbacks (webcam, video file, synthetic frame generator).
"""

# =============================================================================
# KHỐI 1: Nhập thư viện & nạp file cấu hình
# - Chức năng: Nạp các thư viện mạng (socket, ipaddress), luồng chạy ngầm
#   (threading), thời gian (time), toán học (math), xử lý ảnh/video (cv2, numpy)
#   và thử đọc cấu hình mặc định từ config.py.
# - Kết quả khi chạy: Sẵn sàng đầy đủ công cụ để thu hình từ ESP32-CAM, webcam,
#   file video hoặc tự vẽ khung hình giả lập.
# =============================================================================
import os         # Đọc biến môi trường (như CAMERA_FLIP, FORCE_ESP32_ONLY)
import math       # Dùng sin/cos để làm vật giả lập di chuyển mượt qua 6 ô
import time       # Dùng để đếm giờ chờ kết nối lại và giữ tốc độ ~30 khung hình/giây
import ipaddress  # Kiểm tra địa chỉ IP nhận qua mạng có hợp lệ không
import logging    # Ghi lại nhật ký kết nối / cảnh báo
import threading  # Chạy vòng lặp đọc camera ở luồng nền để không làm đơ giao diện web
from typing import Tuple, Optional
import numpy as np  # Tạo ảnh giả lập dạng mảng số
import cv2          # OpenCV: mở camera/video, lật ảnh, vẽ hình giả lập
import socket       # Lắng nghe gói tin UDP trong mạng WiFi để tự tìm IP của ESP32-CAM

try:
    import config
except ImportError:
    try:
        from .. import config  # type: ignore
    except ImportError:
        config = None

logger = logging.getLogger(__name__)


# =============================================================================
# KHỐI 2: Lớp VisionStream — "Người quay phim chạy ngầm" của hệ thống
# - Chức năng: Liên tục đọc khung hình mới nhất từ nguồn video (ưu tiên ESP32,
#   không có thì chuyển sang webcam -> video -> ảnh tự vẽ), tự kết nối lại khi
#   mất sóng và luôn giữ sẵn 1 ảnh mới nhất để bộ AI lấy dùng ngay.
# =============================================================================
class VisionStream:
    """
    Decodes MJPEG video stream from ESP32 camera, local webcam, video file, or synthetic generator.
    Provides auto-reconnection and a thread-safe frame producer interface.
    """

    # -------------------------------------------------------------------------
    # Khối khởi tạo (__init__): Lưu địa chỉ camera, chế độ mô phỏng và biến trạng thái
    # - Kết quả khi chạy: Tạo xong đối tượng VisionStream (chưa bật camera ngay,
    #   phải gọi start() mới bắt đầu quay).
    # -------------------------------------------------------------------------
    def __init__(
        self,
        stream_url: Optional[str] = None,
        is_simulation: Optional[bool] = None,
        reconnect_interval: float = 2.0,
        webcam_index: int = 0,
        video_path: Optional[str] = None,
        reprobe_interval: Optional[float] = None,
    ) -> None:
        if config is not None:
            default_url = getattr(config, "ESP32_STREAM_URL", "http://172.20.10.2:81/stream")
            default_sim = getattr(config, "IS_SIMULATION", False)
            default_reprobe = getattr(config, "ESP32_REPROBE_INTERVAL", 5.0)
        else:
            default_url = "http://172.20.10.2:81/stream"
            default_sim = False
            default_reprobe = 5.0

        self.stream_url = stream_url if stream_url is not None else default_url
        self.is_simulation = is_simulation if is_simulation is not None else default_sim
        self.reconnect_interval = reconnect_interval  # Thời gian chờ (giây) trước khi thử kết nối lại
        self.webcam_index = webcam_index              # Số thứ tự webcam trên máy (0 = webcam mặc định)
        self.video_path = video_path                  # Đường dẫn file video dự phòng (nếu có)
        self.reprobe_interval = float(reprobe_interval if reprobe_interval is not None else default_reprobe)

        self.cap: Optional[cv2.VideoCapture] = None   # Đối tượng mở camera/video của OpenCV
        self.active_source_type: str = "none"         # Nguồn đang dùng: 'esp32', 'webcam', 'video', 'synthetic'

        self._lock = threading.Lock()                 # Ổ khóa bảo vệ ảnh mới nhất khi đọc/ghi cùng lúc
        self._running = False                         # Cờ báo vòng lặp nền đang chạy hay đã tắt
        self._thread: Optional[threading.Thread] = None

        self._latest_frame: Optional[np.ndarray] = None  # Lưu khung hình mới nhất đọc được
        self._latest_ret: bool = False                   # True nếu khung hình mới nhất đọc thành công
        self._sim_step: int = 0                          # Bộ đếm bước chạy cho hình vẽ giả lập

    # =========================================================================
    # KHỐI 3: Các hàm điều khiển công khai (start, stop, read_frame, is_connected, get_source_type)
    # - Chức năng: Bật/tắt luồng đọc camera, lấy khung hình mới nhất và hỏi xem
    #   camera có đang kết nối hay đang dùng nguồn nào.
    # - Kết quả khi chạy: Cung cấp giao diện gọn nhẹ, an toàn cho app.py sử dụng.
    # =========================================================================
    def start(self) -> "VisionStream":
        """Start the background frame capture producer thread."""
        with self._lock:
            if self._running:
                return self
            self._running = True
            # threading.Thread(..., daemon=True): tạo luồng chạy ngầm (tự tắt khi chương trình chính tắt)
            self._thread = threading.Thread(
                target=self._capture_loop, daemon=True, name="VisionStreamThread"
            )
            self._thread.start()  # Bắt đầu chạy hàm _capture_loop ở nền
            logger.info("VisionStream background capture thread started.")
            return self

    def stop(self) -> None:
        """Stop background capture thread and release resources."""
        self._running = False
        # .join(timeout=2.0): đợi tối đa 2 giây để luồng nền dừng hẳn rồi mới đóng camera
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        with self._lock:
            self._release_cap()
            logger.info("VisionStream stopped and resources released.")

    def read_frame(self) -> Tuple[bool, Optional[np.ndarray]]:
        """
        Thread-safe method to retrieve the latest frame.
        Returns:
            (ret, frame): tuple where ret is bool and frame is BGR numpy array (640x480).
        """
        with self._lock:
            if self._latest_frame is None:
                return False, None
            # .copy(): trả về 1 bản sao ảnh để bên ngoài vẽ đè lên không làm hỏng ảnh gốc bên trong
            return self._latest_ret, self._latest_frame.copy()

    def is_connected(self) -> bool:
        """Check if frame acquisition is currently successful."""
        with self._lock:
            return self._latest_ret and self._latest_frame is not None

    def get_source_type(self) -> str:
        """Get the description of active video source type ('esp32', 'webcam', 'video', 'synthetic')."""
        with self._lock:
            return self.active_source_type

    # Hàm phụ đóng đối tượng camera hiện tại để giải phóng phần cứng / bộ nhớ
    def _release_cap(self) -> None:
        if self.cap is not None:
            try:
                self.cap.release()
            except Exception as e:
                logger.warning("Error releasing VideoCapture: %s", e)
            self.cap = None

    # =========================================================================
    # KHỐI 4: Tự động dò IP của ESP32-CAM & kết nối nguồn video (_discover_camera_ip, _try_open_esp32, _init_source)
    # - Chức năng: Lắng nghe tín hiệu "loa phát thanh" (UDP broadcast) từ ESP32
    #   để tự biết IP của camera mà không cần gõ tay; sau đó thử mở theo thứ tự
    #   ưu tiên: ESP32 -> Webcam -> File video -> Ảnh tự vẽ (synthetic).
    # - Kết quả khi chạy: Mở thành công 1 nguồn video và gán self.active_source_type.
    # =========================================================================
    def _discover_camera_ip(self, timeout: float = 3.0) -> Optional[str]:
        """Listens for UDP broadcasts from the ESP32 to automatically discover its IP."""
        logger.info("Starting UDP Auto-Discovery for ESP32 camera...")
        sock = None
        try:
            # socket.socket(AF_INET, SOCK_DGRAM): mở "cái tai nghe" mạng UDP để hứng gói tin phát quảng bá
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            # bind(("0.0.0.0", 12345)): lắng nghe trên cổng 12345 của tất cả card mạng
            sock.bind(("0.0.0.0", 12345))
            # settimeout(): chỉ chờ tối đa vài giây (mặc định 3s), không có thì dừng tránh bị treo
            sock.settimeout(timeout)

            # recvfrom(1024): nhận gói tin từ ESP32 (vd: "ECOZONE_CAM:192.168.1.50") và địa chỉ người gửi
            data, addr = sock.recvfrom(1024)
            msg = data.decode('utf-8', errors='ignore').strip()

            if msg.startswith("ECOZONE_CAM:"):
                raw_ip = msg.split(":", 1)[1].strip()
                try:
                    # ipaddress.ip_address(): kiểm tra chuỗi IP có đúng định dạng thật không
                    ip_obj = ipaddress.ip_address(raw_ip)
                except ValueError:
                    logger.warning("Rejected malformed UDP camera IP '%s' from %s", raw_ip, addr)
                    return None

                # Kiểm tra bảo mật: IP khai báo trong tin nhắn phải khớp với IP thật của máy gửi (tránh giả mạo)
                sender_ip = addr[0] if addr else ""
                if sender_ip not in ("127.0.0.1", "::1", "") and str(ip_obj) != sender_ip:
                    logger.warning(
                        "Rejected mismatched UDP camera announcement '%s' from sender '%s'",
                        ip_obj,
                        sender_ip,
                    )
                    return None

                url = f"http://{ip_obj}:81/stream"
                logger.info("Auto-Discovery SUCCESS! Camera found at %s", url)
                return url
        except socket.timeout:
            logger.warning("UDP Auto-Discovery timed out (no camera broadcast detected).")
        except Exception as e:
            logger.warning("UDP Auto-Discovery error: %s", e)
        finally:
            # Luôn đóng socket dù thành công hay lỗi để không bị rò rỉ cổng mạng
            if sock is not None:
                try:
                    sock.close()
                except Exception:
                    pass

        return None

    def _try_open_esp32(self, discovery_timeout: float = 3.0) -> Tuple[Optional[cv2.VideoCapture], Optional[np.ndarray]]:
        """Attempt UDP discovery and open ESP32 MJPEG stream, verifying first frame."""
        # Thử tự dò IP mới qua UDP trước; nếu tìm được thì cập nhật self.stream_url
        discovered_url = self._discover_camera_ip(timeout=discovery_timeout)
        if discovered_url:
            self.stream_url = discovered_url

        logger.info("Attempting ESP32 MJPEG stream connection: %s", self.stream_url)
        # cv2.VideoCapture(): mở luồng video MJPEG từ đường dẫn HTTP của ESP32
        cap = cv2.VideoCapture(self.stream_url)
        if cap.isOpened():
            # Đọc thử ngay 1 khung hình đầu tiên để chắc chắn camera thực sự đang phát hình
            ret, frame = cap.read()
            if ret and frame is not None and frame.size > 0:
                return cap, frame
        try:
            cap.release()
        except Exception:
            pass
        return None, None

    def _init_source(self) -> bool:
        # Đóng nguồn cũ (nếu có) trước khi mở nguồn mới
        self._release_cap()

        # Ưu tiên 1: Thử kết nối ESP32-CAM (nếu không bật chế độ mô phỏng)
        if not self.is_simulation:
            cap_esp32, _ = self._try_open_esp32(discovery_timeout=3.0)
            if cap_esp32 is not None:
                self.cap = cap_esp32
                self.active_source_type = "esp32"
                logger.info("Successfully connected to ESP32 stream.")
                return True
            logger.warning("Failed to open ESP32 stream at %s", self.stream_url)

            # Nếu người dùng bật cờ FORCE_ESP32_ONLY=1 -> chỉ dùng ESP32, không chuyển nguồn dự phòng
            force_esp32 = os.getenv("FORCE_ESP32_ONLY", "0").lower() in ("1", "true", "yes")
            if force_esp32:
                logger.info("FORCE_ESP32_ONLY is active. Skipping fallbacks.")
                return False

            logger.info("Auto-fallback engaged: attempting webcam, video, and synthetic sources.")

        # Các phương án dự phòng khi mất ESP32 hoặc đang chạy chế độ mô phỏng:
        # Ưu tiên 2: Thử mở webcam gắn trên máy tính/Raspberry Pi
        logger.info("Trying local webcam index %d", self.webcam_index)
        self.cap = cv2.VideoCapture(self.webcam_index)
        if self.cap.isOpened():
            ret, frame = self.cap.read()
            if ret and frame is not None and frame.size > 0:
                self.active_source_type = "webcam"
                logger.info("Webcam open successful.")
                return True
            self._release_cap()

        # Ưu tiên 3: Thử mở file video quay sẵn (nếu có truyền video_path)
        if self.video_path:
            logger.info("Trying video file: %s", self.video_path)
            self.cap = cv2.VideoCapture(self.video_path)
            if self.cap.isOpened():
                self.active_source_type = "video"
                logger.info("Video file open successful.")
                return True
            self._release_cap()

        # Ưu tiên 4 (cuối cùng): Tự vẽ khung hình giả lập bằng code để hệ thống luôn chạy được
        self.active_source_type = "synthetic"
        logger.info("Webcam/video unavailable. Using synthetic frame generator fallback.")
        return True

    # =========================================================================
    # KHỐI 5: Vòng lặp thu hình chạy ngầm (_capture_loop)
    # - Chức năng: Chạy liên tục trong luồng nền để đọc từng khung hình mới,
    #   tự động nối lại nếu rớt mạng, tự quay lại ESP32 khi ESP32 bật lại, lật
    #   ảnh nếu có cấu hình CAMERA_FLIP và cất ảnh mới nhất vào self._latest_frame.
    # - Kết quả khi chạy: Luôn cập nhật self._latest_frame ~30 lần mỗi giây.
    # =========================================================================
    def _capture_loop(self) -> None:
        consecutive_failures = 0
        # time.monotonic(): đồng hồ bấm giờ tăng đều (không bị ảnh hưởng nếu giờ hệ thống đổi)
        last_reprobe_time = time.monotonic()

        while self._running:
            # Nếu chưa có nguồn nào -> gọi _init_source() để mở nguồn
            if self.active_source_type == "none" or (self.cap is None and self.active_source_type != "synthetic"):
                if not self._init_source():
                    time.sleep(self.reconnect_interval)
                    continue
                last_reprobe_time = time.monotonic()

            # Tự phục hồi (Self-healing): Nếu đang dùng nguồn dự phòng, cứ mỗi reprobe_interval giây
            # lại thử kiểm tra xem ESP32-CAM đã hoạt động trở lại chưa để chuyển về camera chính.
            if (
                not self.is_simulation
                and self.active_source_type in ("synthetic", "webcam", "video")
                and (time.monotonic() - last_reprobe_time) >= self.reprobe_interval
            ):
                last_reprobe_time = time.monotonic()
                cap_esp32, probed_frame = self._try_open_esp32(discovery_timeout=1.0)
                if cap_esp32 is not None and probed_frame is not None:
                    self._release_cap()
                    self.cap = cap_esp32
                    self.active_source_type = "esp32"
                    consecutive_failures = 0
                    logger.info("Recovered primary ESP32 stream from '%s' fallback!", self.stream_url)
                    with self._lock:
                        self._latest_frame = probed_frame
                        self._latest_ret = True
                    continue

            # Đọc 1 khung hình mới tùy theo loại nguồn đang dùng
            if self.active_source_type == "synthetic":
                frame = self._generate_synthetic_frame()
                ret = True
                time.sleep(0.033)  # Nghỉ 0.033 giây để tạo tốc độ khoảng 30 khung hình/giây (30 FPS)
            else:
                ret, frame = self.cap.read()
                if not ret or frame is None or frame.size == 0:
                    consecutive_failures += 1
                    logger.warning("Frame read failure count: %d", consecutive_failures)

                    # Nếu đang phát file video mà chạy hết phim -> tua lại về khung hình số 0 để phát lặp
                    if self.active_source_type == "video" and self.cap is not None:
                        self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                        continue

                    # Nếu đọc lỗi liên tiếp 5 lần -> coi như rớt kết nối, reset để mở lại nguồn
                    if consecutive_failures >= 5:
                        logger.error("Too many frame failures (%d). Re-initializing source.", consecutive_failures)
                        self.active_source_type = "none"
                        self._release_cap()
                        consecutive_failures = 0
                        time.sleep(self.reconnect_interval)
                    continue
                else:
                    consecutive_failures = 0

                # Nếu lắp camera bị ngược -> đọc biến CAMERA_FLIP (-1: xoay 180°, 0: lật dọc, 1: lật ngang)
                flip_env = os.getenv("CAMERA_FLIP", "").strip()
                if flip_env in ("-1", "0", "1"):
                    # cv2.flip(): lật ảnh lại cho đúng chiều nhìn
                    frame = cv2.flip(frame, int(flip_env))

            # Khóa lại rồi cập nhật khung hình mới nhất để bên ngoài gọi read_frame() lấy ra
            with self._lock:
                self._latest_frame = frame
                self._latest_ret = ret

    # =========================================================================
    # KHỐI 6: Hàm _generate_synthetic_frame — Tự vẽ khung hình mô phỏng
    # - Chức năng: Vẽ 1 khung ảnh 640x480 có kẻ sẵn lưới 6 ô, kèm 1 hình người
    #   màu xanh lá (cho chế độ AI giả lập) và 1 chấm tròn vàng (cho chế độ lọc màu)
    #   tự di chuyển qua lại khắp 6 ô.
    # - Kết quả khi chạy: Trả về mảng ảnh màu BGR kích thước 640x480.
    # =========================================================================
    def _generate_synthetic_frame(self) -> np.ndarray:
        """Generates a 640x480 synthetic frame with 3x2 grid lines matching the warped canvas and a moving target."""
        width, height = 640, 480
        # np.zeros(): tạo tờ giấy trắng (toàn số 0 = màu đen) kích thước 480x640, 3 kênh màu
        frame = np.zeros((height, width, 3), dtype=np.uint8)
        frame[:] = (46, 26, 26)  # Tô nền màu xanh tím đậm

        # cv2.line / cv2.rectangle: kẻ các đường chia 6 ô đúng kích thước bàn 600x400 (x=300; y=133, 266)
        cv2.line(frame, (300, 0), (300, 400), (80, 80, 80), 1)
        cv2.line(frame, (0, 133), (600, 133), (80, 80, 80), 1)
        cv2.line(frame, (0, 266), (600, 266), (80, 80, 80), 1)
        cv2.rectangle(frame, (0, 0), (599, 399), (100, 100, 100), 1)

        # Dùng hàm sin/cos theo bước đếm _sim_step để vị trí (cx, cy) di chuyển vòng quanh qua đủ 6 ô
        self._sim_step += 1
        cx = int(300 + 180 * math.sin(self._sim_step * 0.05))
        cy = int(180 + 135 * math.cos(self._sim_step * 0.03))

        # Vẽ hình người giả màu xanh lá (đầu tròn + thân chữ nhật) để test chế độ AI giả lập
        cv2.circle(frame, (cx, cy - 30), 15, (0, 255, 0), -1)  # Đầu màu xanh lá
        cv2.rectangle(frame, (cx - 20, cy - 15), (cx + 20, cy + 40), (0, 255, 0), -1)  # Thân màu xanh lá

        # Vẽ chấm tròn màu vàng bán kính 16 px (diện tích ~804 px > ngưỡng 500) để test chế độ lọc màu
        cv2.circle(frame, (cx, cy + 12), 16, (0, 255, 255), -1)

        # cv2.putText(): in chữ thông báo chế độ mô phỏng và số bước hiện tại lên góc ảnh
        cv2.putText(frame, "SIMULATION MODE - SYNTHETIC STREAM", (20, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        cv2.putText(frame, f"Step: {self._sim_step}", (20, 360),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)

        return frame

    # =========================================================================
    # KHỐI 7: Hỗ trợ cú pháp "with VisionStream() as stream:"
    # - Chức năng: Tự động gọi start() khi vào khối with và tự gọi stop() khi
    #   thoát ra, giúp không bao giờ quên tắt camera.
    # - Kết quả khi chạy: Quản lý vòng đời camera gọn gàng, an toàn.
    # =========================================================================
    def __enter__(self) -> "VisionStream":
        return self.start()

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.stop()
