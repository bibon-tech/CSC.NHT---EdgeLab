"""
EcoZone AI Smart Energy Management System
Camera Calibration Tool (Requirement R6)

Captures camera frame, prompts user to click 4 corners of physical table (TL, TR, BR, BL),
computes 3x3 Homography Matrix mapping to 600x400, and saves to perspective_matrix.npy.
Supports interactive GUI and non-interactive headless CLI modes.
"""

# ==============================================================================
# FILE: calibration.py
# MỤC ĐÍCH: Công cụ hiệu chuẩn góc nhìn camera (chạy bằng cửa sổ OpenCV hoặc dòng lệnh).
#
# - Ngoài đời, camera thường gắn nghiêng nên cái bàn hình chữ nhật trong ảnh sẽ bị méo
#   thành hình thang (phía xa nhỏ lại, phía gần to ra).
# - Chương trình này cho bạn chấm 4 góc của mặt bàn (Trên-Trái -> Trên-Phải -> Dưới-Phải -> Dưới-Trái),
#   rồi dùng toán học tính ra "ma trận biến đổi phối cảnh 3x3" (Homography Matrix) để "kéo phẳng"
#   cái bàn méo đó thành hình chữ nhật vuông vức 600x400 pixel (như nhìn thẳng từ trên trần xuống),
#   sau đó lưu vào file `perspective_matrix.npy` cho hệ thống chính sử dụng!
# ==============================================================================

# ==============================================================================
# [KHỐI 1: NẠP THƯ VIỆN & CÀI ĐẶT TỌA ĐỘ 4 GÓC MẪU]
# Chức năng: Nạp công cụ đọc tham số dòng lệnh (argparse), tính toán mảng số (numpy),
#            xử lý ảnh (cv2 - OpenCV), lấy kích thước đích 600x400 từ config.py,
#            và khai báo sẵn 4 góc mặc định + 4 góc đích của khung hình phẳng 600x400.
# Khi chạy: Chuẩn bị sẵn các hằng số DEFAULT_POINTS và BASE_DST_POINTS.
# ==============================================================================
import argparse   # Thư viện đọc các tùy chọn gõ thêm sau lệnh chạy (vd: --headless, --points, --source)
import sys        # Thư viện thoát chương trình kèm mã lỗi (sys.exit)
import time       # Thư viện tạm dừng (time.sleep) khi chờ camera gửi khung hình
import numpy as np  # Thư viện tính toán ma trận và lưu/đọc file .npy
import cv2        # Thư viện OpenCV chuyên xử lý hình ảnh, mở cửa sổ hiển thị và tính ma trận phối cảnh
from pathlib import Path

# Thử lấy cấu hình từ config.py; nếu chạy độc lập không thấy config.py thì dùng giá trị dự phòng
try:
    import config
    WARP_WIDTH = getattr(config, "WARP_WIDTH", 600)
    WARP_HEIGHT = getattr(config, "WARP_HEIGHT", 400)
    ESP32_STREAM_URL = getattr(config, "ESP32_STREAM_URL", "http://172.20.10.2:81/stream")
    PERSPECTIVE_MATRIX_PATH = getattr(config, "PERSPECTIVE_MATRIX_PATH", "perspective_matrix.npy")
except ImportError:
    WARP_WIDTH = 600
    WARP_HEIGHT = 400
    ESP32_STREAM_URL = "http://172.20.10.2:81/stream"
    PERSPECTIVE_MATRIX_PATH = "perspective_matrix.npy"

# np.float32(...): Tạo mảng số thực 32-bit (định dạng bắt buộc mà hàm tính phối cảnh OpenCV yêu cầu)
# 4 góc bàn mặc định khi chạy chế độ không màn hình (headless): Trên-Trái, Trên-Phải, Dưới-Phải, Dưới-Trái
DEFAULT_POINTS = np.float32([[50, 50], [550, 50], [550, 350], [50, 350]])

# 4 góc đích của tấm ảnh phẳng sau khi nắn (hình chữ nhật 600x400):
# [0,0] = Trên-Trái, [600,0] = Trên-Phải, [600,400] = Dưới-Phải, [0,400] = Dưới-Trái
BASE_DST_POINTS = np.float32([
    [0, 0],
    [WARP_WIDTH, 0],
    [WARP_WIDTH, WARP_HEIGHT],
    [0, WARP_HEIGHT]
])


# ==============================================================================
# [KHỐI 2: HÀM LẤY 1 TẤM ẢNH TỪ CAMERA — acquire_frame()]
# Chức năng: Chụp 1 khung hình để người dùng chấm 4 góc bàn, thử theo 3 tầng dự phòng:
#   - Tầng 1: Lấy từ lớp `VisionStream` của dự án (kết nối camera ESP32).
#   - Tầng 2: Nếu tầng 1 không được, thử mở trực tiếp bằng `cv2.VideoCapture` (link ESP32 hoặc webcam 0).
#   - Tầng 3: Nếu không có camera nào (hoặc chạy `--headless`), tự vẽ 1 tấm ảnh lưới mẫu 640x480.
# Khi chạy: Luôn trả về một mảng ảnh NumPy (frame) hợp lệ để bước chấm góc không bao giờ bị lỗi.
# ==============================================================================
def acquire_frame(source: str = None, headless: bool = False) -> np.ndarray:
    """
    Frame acquisition with 3-tier fallback hierarchy:
    Tier 1: core.vision_stream.VisionStream
    Tier 2: OpenCV cv2.VideoCapture (CLI source, config URL, webcam 0)
    Tier 3: Synthetic 640x480 calibration image
    """
    if not headless:
        # --- Tầng 1: Thử lấy ảnh qua VisionStream của dự án ---
        try:
            from core.vision_stream import VisionStream
            stream_url = source or ESP32_STREAM_URL
            vs = VisionStream(stream_url=stream_url, is_simulation=False)
            vs.start()  # Bắt đầu luồng nền đọc video từ camera
            # Thử đọc tối đa 25 lần (mỗi lần cách nhau 0.1 giây = tối đa 2.5 giây)
            for _ in range(25):
                ret, frame = vs.read_frame()
                if ret and frame is not None and frame.size > 0:
                    vs.stop()  # Lấy được ảnh rồi thì dừng luồng camera ngay
                    print(f"[calibration] Acquired frame via VisionStream (source type: {vs.get_source_type()})")
                    return frame
                time.sleep(0.1)
            vs.stop()
        except Exception as err:
            print(f"[calibration] VisionStream acquisition attempt notice: {err}")

        # --- Tầng 2: Thử mở trực tiếp bằng cv2.VideoCapture (link nguồn -> link ESP32 -> webcam số 0) ---
        sources_to_try = []
        if source:
            sources_to_try.append(source)
        if ESP32_STREAM_URL and ESP32_STREAM_URL not in sources_to_try:
            sources_to_try.append(ESP32_STREAM_URL)
        sources_to_try.append(0)  # Số 0 đại diện cho webcam gắn sẵn trên laptop

        for src in sources_to_try:
            try:
                # cv2.VideoCapture(...): Mở kết nối tới luồng video hoặc webcam
                cap = cv2.VideoCapture(src if isinstance(src, int) or (isinstance(src, str) and not src.isdigit()) else int(src))
                if cap.isOpened():
                    ret, frame = cap.read()  # Chụp 1 tấm ảnh
                    cap.release()            # Đóng kết nối camera ngay sau khi chụp xong
                    if ret and frame is not None and frame.size > 0:
                        print(f"[calibration] Acquired frame via cv2.VideoCapture({src})")
                        return frame
            except Exception as err:
                print(f"[calibration] cv2.VideoCapture({src}) failed: {err}")

    # --- Tầng 3: Tự vẽ tấm ảnh giả lập 640x480 có kẻ sẵn lưới 3 hàng x 2 cột ---
    print("[calibration] Using synthetic 640x480 test image for calibration.")
    # np.zeros((480, 640, 3), dtype=np.uint8): Tạo bức ảnh đen kích thước cao 480, rộng 640, 3 kênh màu BGR
    synthetic = np.zeros((480, 640, 3), dtype=np.uint8)
    synthetic[:] = (40, 40, 50)  # Tô nền màu xám xanh tối
    # cv2.rectangle / cv2.line / cv2.putText: Vẽ khung hình chữ nhật, đường kẻ lưới và chữ tiêu đề lên ảnh
    cv2.rectangle(synthetic, (50, 50), (550, 350), (200, 200, 200), 2)
    # Kẻ lưới 3 Hàng x 2 Cột bên trong khung bàn
    cv2.line(synthetic, (300, 50), (300, 350), (100, 100, 100), 1)
    cv2.line(synthetic, (50, 150), (550, 150), (100, 100, 100), 1)
    cv2.line(synthetic, (50, 250), (550, 250), (100, 100, 100), 1)
    cv2.putText(synthetic, "CALIBRATION TEST FRAME (640x480)", (120, 35),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
    return synthetic


# ==============================================================================
# [KHỐI 3: CỬA SỔ TƯƠNG TÁC CHẤM 4 GÓC BẰNG CHUỘT — run_interactive_calibration()]
# Chức năng: Mở cửa sổ hình ảnh OpenCV để người dùng dùng chuột trái click chọn đúng 4 góc bàn.
#            Hỗ trợ phím tắt:
#              - 'r': Xóa các điểm đã chấm để chọn lại từ đầu.
#              - 't': Xoay góc ánh xạ 90 độ (0°, 90°, 180°, 270°) nếu camera lắp xoay ngang/ngược.
#              - 'q' hoặc ESC: Hủy và thoát.
#              - ENTER (hoặc Space): Xác nhận sau khi đã chấm đủ 4 điểm.
# Khi chạy: Mở cửa sổ hiển thị trực tiếp các chấm xanh, đường nối vàng và trả về (mảng 4 điểm, góc xoay).
# ==============================================================================
def run_interactive_calibration(frame: np.ndarray) -> tuple[np.ndarray, int]:
    """
    Opens an interactive OpenCV GUI window titled 'Camera Calibration - EcoZone AI'.
    Registers mouse callback for picking 4 corners.
    Handles 'r' to reset, 't' to toggle rotation, 'q'/ESC to cancel, ENTER to confirm.
    Returns (src_points, rotation_index).
    """
    clicked_points = []
    point_labels = ["1: Top-Left", "2: Top-Right", "3: Bottom-Right", "4: Bottom-Left"]
    rotation_index = 0  # 0 = 0°, 1 = 90°, 2 = 180°, 3 = 270°

    # Hàm bắt sự kiện chuột: mỗi khi bấm chuột trái (EVENT_LBUTTONDOWN) và chưa đủ 4 điểm -> lưu tọa độ (x, y)
    def mouse_callback(event, x, y, flags, param):
        if event == cv2.EVENT_LBUTTONDOWN and len(clicked_points) < 4:
            clicked_points.append((x, y))
            lbl = point_labels[len(clicked_points) - 1]
            print(f"[calibration] Point {len(clicked_points)} selected ({lbl}): ({x}, {y})")

    win_name = "Camera Calibration - EcoZone AI"
    # cv2.namedWindow(...): Tạo cửa sổ giao diện mới mang tên win_name
    cv2.namedWindow(win_name, cv2.WINDOW_AUTOSIZE)
    # cv2.setMouseCallback(...): Gắn hàm mouse_callback vào cửa sổ để lắng nghe cú click chuột
    cv2.setMouseCallback(win_name, mouse_callback)

    display_frame = frame.copy()

    print("[calibration] Interactive window open. Click 4 points in order:")
    print("  1: Top-Left -> 2: Top-Right -> 3: Bottom-Right -> 4: Bottom-Left")
    print("  Press 'r' to reset, 't' to rotate mapping 90deg, 'q'/ESC to cancel, ENTER to confirm.")

    # Vòng lặp vẽ giao diện liên tục cho đến khi người dùng bấm ENTER xác nhận hoặc bấm q để hủy
    while True:
        # frame.copy(): Luôn vẽ lên bản sao sạch để không bị đè chữ/chấm cũ lên ảnh gốc
        draw_frame = display_frame.copy()

        # Vẽ từng chấm tròn xanh lá + viền trắng + số thứ tự (1..4) tại các điểm đã click
        for idx, (px, py) in enumerate(clicked_points):
            cv2.circle(draw_frame, (px, py), 6, (0, 255, 0), -1)
            cv2.circle(draw_frame, (px, py), 8, (255, 255, 255), 1)
            cv2.putText(draw_frame, f"{idx+1}", (px + 10, py - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

        # Nếu đã chấm từ 2 điểm trở lên -> dùng cv2.polylines() vẽ đường viền vàng nối các điểm lại
        if len(clicked_points) > 1:
            pts_array = np.array(clicked_points, dtype=np.int32).reshape((-1, 1, 2))
            cv2.polylines(draw_frame, [pts_array], isClosed=(len(clicked_points) == 4), color=(0, 255, 255), thickness=2)

        # Hiện dòng chữ hướng dẫn ở góc trên bên trái ảnh
        if len(clicked_points) < 4:
            next_step = point_labels[len(clicked_points)]
            cv2.putText(draw_frame, f"Click point: {next_step}", (20, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        else:
            rot_deg = rotation_index * 90
            cv2.putText(draw_frame, f"4 points ok! Rotation: {rot_deg}deg. Press 't' to rotate, ENTER confirm", (20, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

            # Hiện trước tọa độ đích mà mỗi góc sẽ biến tới (vd ->(0,0), ->(600,0)...) để kiểm tra chiều xoay
            colors = [(0, 0, 255), (0, 255, 0), (255, 0, 0), (0, 255, 255)] # Hệ màu BGR
            for i in range(4):
                px, py = clicked_points[i]
                map_idx = (i + rotation_index) % 4
                dst_pt = BASE_DST_POINTS[map_idx]
                cv2.putText(draw_frame, f"->({int(dst_pt[0])},{int(dst_pt[1])})", (px + 10, py + 20),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, colors[map_idx], 2)

        # cv2.imshow(...): Hiển thị khung hình vừa vẽ lên cửa sổ
        cv2.imshow(win_name, draw_frame)
        # cv2.waitKey(30): Chờ 30 mili-giây xem người dùng có nhấn phím nào không
        key = cv2.waitKey(30) & 0xFF

        if key in (13, 10, 32):  # Mã phím 13/10 = ENTER, 32 = phím cách (Space)
            if len(clicked_points) == 4:
                print(f"[calibration] Confirmed. Applying rotation: {rotation_index * 90} degrees.")
                break
        elif key in (ord('r'), ord('R')):  # Phím 'r': xóa hết điểm đã chấm để làm lại
            clicked_points.clear()
        elif key in (ord('t'), ord('T')):  # Phím 't': xoay thêm 90 độ theo vòng tròn 0->1->2->3->0
            rotation_index = (rotation_index + 1) % 4
            print(f"[calibration] Toggled mapping rotation to {rotation_index * 90} degrees.")
        elif key in (ord('q'), ord('Q'), 27):  # Phím 'q' hoặc ESC (27): đóng cửa sổ và thoát
            cv2.destroyAllWindows()
            sys.exit(1)

    # cv2.destroyAllWindows(): Đóng sạch cửa sổ OpenCV sau khi đã chọn xong
    cv2.destroyAllWindows()
    return np.float32(clicked_points), rotation_index


# ==============================================================================
# [KHỐI 4: ĐỌC THAM SỐ DÒNG LỆNH — parse_args()]
# Chức năng: Cho phép điều khiển calibration.py từ cửa sổ dòng lệnh (Terminal) bằng các cờ:
#            `--headless`, `--points x1,y1,...`, `--source <url>`, `--output <file.npy>`.
# Khi chạy: Trả về đối tượng chứa các tùy chọn người dùng đã truyền vào.
# ==============================================================================
def parse_args():
    parser = argparse.ArgumentParser(description="EcoZone AI Camera Calibration Tool")
    parser.add_argument("--headless", action="store_true", help="Run in headless non-interactive mode")
    parser.add_argument("--points", type=str, help="Comma-separated 8 floats: x1,y1,x2,y2,x3,y3,x4,y4")
    parser.add_argument("--source", type=str, help="Video stream URL, video file path, or camera index")
    parser.add_argument("--output", type=str, default=PERSPECTIVE_MATRIX_PATH, help="Output numpy file path")
    return parser.parse_args()


# ==============================================================================
# [KHỐI 5: HÀM CHÍNH TÍNH & LƯU MA TRẬN PHỐI CẢNH — main()]
# Chức năng: Gom toàn bộ quy trình hiệu chuẩn thành 4 bước rõ ràng:
#   1. Lấy 4 tọa độ góc bàn (từ --points, hoặc từ chuột người dùng, hoặc dùng mặc định khi headless).
#   2. Xoay mảng điểm đích theo góc đã chọn bằng `np.roll(...)`.
#   3. Tính ma trận phối cảnh 3x3 bằng `cv2.getPerspectiveTransform(src_pts, dst_pts)`.
#   4. Lưu ra file `.npy` bằng `np.save(...)`, rồi nạp ngược lại (`np.load`) kiểm tra kích thước (3, 3)
#      để chắc chắn file lưu không bị lỗi.
# Khi chạy: Tạo ra file `perspective_matrix.npy`, in ma trận 3x3 ra màn hình và trả về 0 (thành công).
# ==============================================================================
def main():
    args = parse_args()

    # Bước 1: Xác định 4 điểm góc nguồn (src_pts)
    src_pts = None
    rotation_index = 0

    if args.points:
        try:
            # Tách chuỗi "x1,y1,x2,y2,x3,y3,x4,y4" thành 8 số thực rồi xếp thành bảng 4 dòng x 2 cột
            coords = [float(p.strip()) for p in args.points.split(",")]
            if len(coords) != 8:
                raise ValueError("Expected exactly 8 comma-separated float numbers")
            src_pts = np.float32(coords).reshape((4, 2))
            print(f"[calibration] Using CLI provided points:\n{src_pts}")
        except Exception as err:
            print(f"[calibration] ERROR parsing --points: {err}")
            sys.exit(1)

    if src_pts is None and not args.headless:
        frame = acquire_frame(source=args.source, headless=False)
        try:
            src_pts, rotation_index = run_interactive_calibration(frame)
        except (cv2.error, Exception) as err:
            print(f"[calibration] GUI window creation failed ({err}). Falling back to defaults.")
            src_pts = DEFAULT_POINTS.copy()

    if src_pts is None:
        print("[calibration] Headless mode active. Using default table corners:")
        src_pts = DEFAULT_POINTS.copy()

    # Bước 2: np.roll(...): Dịch vòng thứ tự 4 góc đích để xoay bức ảnh đầu ra 0°/90°/180°/270°
    dst_pts = np.roll(BASE_DST_POINTS, -rotation_index, axis=0)

    # Bước 3: cv2.getPerspectiveTransform(src_pts, dst_pts):
    # Giải hệ phương trình toán học để tìm ma trận biến đổi phối cảnh M (cỡ 3x3)
    # giúp biến đúng 4 điểm góc méo (src_pts) thành 4 góc vuông vức 600x400 (dst_pts).
    print(f"[calibration] Computing Homography matrix with rotation {rotation_index*90}deg...")
    print(f"[calibration] Mapping source points to destination:\n{dst_pts}")
    M = cv2.getPerspectiveTransform(src_pts, dst_pts)

    # Bước 4: np.save(...): Lưu ma trận M xuống ổ cứng thành file .npy
    output_path = args.output
    np.save(output_path, M)

    # Kiểm chứng lại: Đọc ngược file vừa lưu bằng np.load() và kiểm tra đúng cỡ (3, 3)
    try:
        reloaded_M = np.load(output_path)
        assert reloaded_M.shape == (3, 3), f"Matrix shape mismatch: {reloaded_M.shape}"
        print(f"[calibration] SUCCESS: Perspective matrix calculated and saved to '{output_path}'")
        print(f"[calibration] Matrix shape: {reloaded_M.shape}, dtype: {reloaded_M.dtype}")
        print("[calibration] Homography Matrix M:")
        print(reloaded_M)
        return 0
    except Exception as err:
        print(f"[calibration] ERROR verifying saved matrix: {err}")
        return 1


# Chỉ chạy hàm main() khi người dùng chạy trực tiếp file `python calibration.py`
if __name__ == "__main__":
    sys.exit(main())
