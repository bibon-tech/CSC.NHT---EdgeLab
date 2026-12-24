"""
Perspective Transform & Spatial Zone Mapper Module for EcoZone AI.
Provides Homography warping to 600x400 top-down view and zone ID lookup.
"""

# =============================================================================
# KHỐI 1: Nhập thư viện và đọc cài đặt kích thước bàn mô hình
# - Chức năng: Nạp các thư viện toán học, xử lý ảnh và đọc kích thước mặt bàn
#   (600x400 pixel, chia làm 3 hàng x 2 cột = 6 ô) từ file config.py.
# - Vì sao có nhiều lớp try/except: Dù chạy file từ thư mục nào, chương trình
#   cũng tìm được config.py; nếu không thấy thì tự dùng số mặc định để không bị lỗi.
# - Kết quả khi chạy: Có sẵn các hằng số WARP_WIDTH=600, WARP_HEIGHT=400,
#   GRID_ROWS=3, GRID_COLS=2, CELL_WIDTH=300, CELL_HEIGHT=133 và đường dẫn ma trận.
# =============================================================================
import math       # Dùng để làm tròn xuống (floor) và kiểm tra số lỗi (NaN/vô cực)
import logging    # Dùng để in thông báo nhật ký ra màn hình theo mức độ (info, warning...)
import threading  # Dùng để tạo khóa an toàn (RLock) khi nhiều luồng chạy cùng lúc
from typing import Optional, Tuple
import numpy as np  # Thư viện tính toán mảng và ma trận số
import cv2          # Thư viện OpenCV chuyên xử lý hình ảnh

try:
    import config
    # getattr(config, "TÊN", mặc_định): lấy giá trị từ config.py, không có thì lấy giá trị mặc định
    WARP_WIDTH = getattr(config, "WARP_WIDTH", 600)
    WARP_HEIGHT = getattr(config, "WARP_HEIGHT", 400)
    GRID_ROWS = getattr(config, "GRID_ROWS", 3)
    GRID_COLS = getattr(config, "GRID_COLS", 2)
    CELL_WIDTH = getattr(config, "CELL_WIDTH", 300)
    CELL_HEIGHT = getattr(config, "CELL_HEIGHT", 133)
    MATRIX_PATH = getattr(config, "PERSPECTIVE_MATRIX_PATH", "perspective_matrix.npy")
except ImportError:
    try:
        from .. import config  # type: ignore
        WARP_WIDTH = getattr(config, "WARP_WIDTH", 600)
        WARP_HEIGHT = getattr(config, "WARP_HEIGHT", 400)
        GRID_ROWS = getattr(config, "GRID_ROWS", 3)
        GRID_COLS = getattr(config, "GRID_COLS", 2)
        CELL_WIDTH = getattr(config, "CELL_WIDTH", 300)
        CELL_HEIGHT = getattr(config, "CELL_HEIGHT", 133)
        MATRIX_PATH = getattr(config, "PERSPECTIVE_MATRIX_PATH", "perspective_matrix.npy")
    except ImportError:
        # Không tìm thấy config.py -> dùng giá trị chuẩn của bàn 30x40cm (600x400 px)
        WARP_WIDTH = 600
        WARP_HEIGHT = 400
        GRID_ROWS = 3
        GRID_COLS = 2
        CELL_WIDTH = 300
        CELL_HEIGHT = 133
        MATRIX_PATH = "perspective_matrix.npy"

# logging.getLogger(__name__): tạo bộ ghi nhật ký gắn với tên file hiện tại để dễ tìm lỗi
logger = logging.getLogger(__name__)


# =============================================================================
# KHỐI 2: Hàm get_zone_id — Tìm xem tọa độ (x, y) nằm ở ô số mấy (0 đến 5)
# - Chức năng: Nhận tọa độ chân người/đáy cốc trên mặt bàn phẳng 600x400, chia
#   cho kích thước mỗi ô (300x133) để biết nó thuộc hàng nào, cột nào, từ đó
#   suy ra mã ô từ 0 đến 5.
# - Kết quả khi chạy: Trả về 1 số nguyên duy nhất từ 0 đến 5 (luôn hợp lệ, kể cả
#   khi tọa độ đầu vào bị âm, quá lớn, hoặc bị lỗi None/NaN).
# =============================================================================
def get_zone_id(
    x_center: float,
    y_max: float,
    grid_rows: int = GRID_ROWS,
    grid_cols: int = GRID_COLS,
    cell_width: int = CELL_WIDTH,
    cell_height: int = CELL_HEIGHT,
) -> int:
    """
    Calculate the occupied zone ID (0..5) for a given bounding box anchor point (x_center, y_max).
    Maps pixel coordinates in 600x400 warped canvas to a 3-row x 2-column grid.

    Grid Layout:
        Zone 0: Row 0, Col 0 (Top-Left / Row0-Left)       [0..300, 0..133]
        Zone 1: Row 0, Col 1 (Top-Right / Row0-Right)     [300..600, 0..133]
        Zone 2: Row 1, Col 0 (Middle-Left / Row1-Left)    [0..300, 133..266]
        Zone 3: Row 1, Col 1 (Middle-Right / Row1-Right)  [300..600, 133..266]
        Zone 4: Row 2, Col 0 (Bottom-Left / Row2-Left)    [0..300, 266..400]
        Zone 5: Row 2, Col 1 (Bottom-Right / Row2-Right)  [300..600, 266..400]

    Formula:
        col = floor(x_center / cell_width), clamped to [0, grid_cols - 1] (i.e. [0, 1])
        row = floor(y_max / cell_height), clamped to [0, grid_rows - 1] (i.e. [0, 2])
        zone_id = row * grid_cols + col, clamped to [0, grid_rows * grid_cols - 1] (i.e. [0, 5])
    """
    # Bước 1: Kiểm tra dữ liệu đầu vào có bị thiếu (None) hoặc kích thước ô <= 0 không
    # Vì sao: Tránh lỗi chia cho 0 hoặc lỗi kiểu dữ liệu làm sập chương trình.
    if x_center is None or y_max is None:
        return 0

    if cell_width <= 0 or cell_height <= 0 or grid_rows <= 0 or grid_cols <= 0:
        return 0

    # Bước 2: Ép x_center, y_max sang số thực (float) để tính toán được
    try:
        x = float(x_center)
        y = float(y_max)
    except (ValueError, TypeError):
        return 0

    # math.isnan(): kiểm tra xem số có bị lỗi "Not a Number" (không phải số) hay không
    if math.isnan(x) or math.isnan(y):
        return 0

    # Bước 3: Tính số cột (col: 0 là bên trái, 1 là bên phải)
    # math.isinf(): kiểm tra số vô cực để không bị lỗi khi gọi math.floor()
    # math.floor(x / 300): chia lấy phần nguyên làm tròn xuống (vd: x=150 -> 0, x=450 -> 1)
    if math.isinf(x):
        col = 0 if x < 0 else grid_cols - 1
    else:
        col = int(math.floor(x / float(cell_width)))

    # Bước 4: Tính số hàng (row: 0 là hàng trên, 1 là hàng giữa, 2 là hàng dưới)
    if math.isinf(y):
        row = 0 if y < 0 else grid_rows - 1
    else:
        row = int(math.floor(y / float(cell_height)))

    # Bước 5: "Kẹp" (clamp) cột vào [0..1] và hàng vào [0..2] bằng max/min
    # Vì sao: Nếu điểm hơi bị tràn ra mép ngoài bàn (vd x=-5 hay y=410) thì vẫn ép vào ô gần nhất.
    col_clamped = max(0, min(grid_cols - 1, col))
    row_clamped = max(0, min(grid_rows - 1, row))

    # Bước 6: Quy đổi (hàng, cột) thành số thứ tự ô từ 0 đến 5
    # Công thức: zone_id = hàng * 2 + cột (vd: hàng 1, cột 1 -> 1*2 + 1 = ô số 3)
    zone_id = row_clamped * grid_cols + col_clamped
    max_zone = grid_rows * grid_cols - 1
    return max(0, min(max_zone, zone_id))


# =============================================================================
# KHỐI 3: Lớp PerspectiveTransformer — "Bẻ thẳng" góc nhìn camera bị nghiêng
# - Chức năng: Camera thường đặt nghiêng nhìn chéo xuống bàn (hình thang). Lớp
#   này dùng ma trận 3x3 (Homography) để duỗi thẳng hình thang đó thành hình chữ
#   nhật phẳng 600x400 nhìn thẳng từ trên xuống (giống bản đồ).
# - Kết quả khi chạy: Có thể bẻ thẳng cả tấm ảnh (warp) hoặc đổi tọa độ từng
#   điểm (transform_point / transform_points) sang hệ tọa độ mặt bàn 600x400.
# =============================================================================
class PerspectiveTransformer:
    """
    Handles loading the 3x3 Homography perspective matrix and warping input frames to 600x400.
    Falls back to 3x3 identity matrix if matrix file is missing or invalid.
    """

    def __init__(self, matrix_path: Optional[str] = None) -> None:
        # Lưu đường dẫn file ma trận đã hiệu chỉnh (perspective_matrix.npy)
        self.matrix_path = matrix_path if matrix_path is not None else MATRIX_PATH
        self.output_size = (WARP_WIDTH, WARP_HEIGHT)
        # threading.RLock(): tạo ổ khóa an toàn để đọc/ghi ma trận không bị đụng độ giữa các luồng
        self._lock = threading.RLock()
        # Gọi hàm _load_matrix để nạp bảng ma trận 3x3 vào bộ nhớ
        self.M = self._load_matrix(self.matrix_path)

    # -------------------------------------------------------------------------
    # Khối thuộc tính matrix (đọc/ghi an toàn):
    # - Chức năng: Cho phép lấy hoặc thay mới ma trận 3x3 từ bên ngoài mà vẫn
    #   kiểm tra đúng kích thước (3, 3) và có khóa bảo vệ.
    # - Kết quả khi chạy: Trả về ma trận 3x3 hiện tại hoặc cập nhật self.M mới.
    # -------------------------------------------------------------------------
    @property
    def matrix(self) -> np.ndarray:
        """Alias for self.M providing thread-safe access to the 3x3 transform matrix."""
        with self._lock:
            return self.M

    @matrix.setter
    def matrix(self, val: np.ndarray) -> None:
        # np.asarray(..., dtype=np.float32): chuyển dữ liệu đưa vào thành mảng số thực 32-bit
        arr = np.asarray(val, dtype=np.float32)
        if arr.shape != (3, 3):
            raise ValueError(f"Expected 3x3 transformation matrix, got {arr.shape}")
        with self._lock:
            self.M = arr

    # -------------------------------------------------------------------------
    # Hàm _load_matrix: Đọc file ma trận 3x3 từ ổ cứng
    # - Chức năng: Mở file .npy chứa ma trận bẻ góc nhìn đã lưu lúc căn chỉnh.
    # - Vì sao có np.eye(3): Nếu chưa căn chỉnh (chưa có file), nó dùng ma trận
    #   đơn vị (nhân vào giữ nguyên ảnh) để chương trình vẫn chạy được.
    # - Kết quả khi chạy: Trả về mảng numpy kích thước (3, 3) kiểu float32.
    # -------------------------------------------------------------------------
    def _load_matrix(self, path: str) -> np.ndarray:
        try:
            # np.load(path): đọc mảng số đã lưu từ file .npy
            M = np.load(path)
            if isinstance(M, np.ndarray) and M.shape == (3, 3):
                logger.info("Successfully loaded perspective matrix from %s", path)
                return M.astype(np.float32)
            else:
                logger.warning("Invalid matrix shape in %s. Using identity matrix fallback.", path)
        except Exception as e:
            logger.warning("Could not load perspective matrix from %s (%s). Using identity matrix fallback.", path, e)

        # np.eye(3): tạo ma trận đơn vị 3x3 (đường chéo toàn số 1, còn lại số 0)
        return np.eye(3, dtype=np.float32)

    # -------------------------------------------------------------------------
    # Hàm warp: Bẻ thẳng toàn bộ 1 khung hình camera thành góc nhìn từ trên xuống
    # - Chức năng: Nhận ảnh camera gốc và duỗi thành ảnh phẳng 600x400.
    # - Kết quả khi chạy: Trả về bức ảnh BGR mới có kích thước 600x400 pixel.
    # -------------------------------------------------------------------------
    def warp(self, frame: np.ndarray) -> np.ndarray:
        """
        Warps incoming BGR frame to 600x400 perspective canvas.
        Returns 600x400 BGR numpy array.
        """
        # Nếu ảnh đầu vào rỗng thì trả về ảnh đen 600x400 để không bị lỗi
        if frame is None or frame.size == 0:
            return np.zeros((self.output_size[1], self.output_size[0], 3), dtype=np.uint8)

        with self._lock:
            # .copy(): chép riêng 1 bản ma trận để tính toán an toàn ngoài khóa
            M_local = self.M.copy()
        # cv2.warpPerspective(): hàm của OpenCV dùng ma trận 3x3 để kéo giãn/bẻ thẳng ảnh
        return cv2.warpPerspective(frame, M_local, self.output_size)

    # -------------------------------------------------------------------------
    # Hàm transform_point: Quy đổi tọa độ của 1 điểm duy nhất (x, y)
    # - Chức năng: Dùng khi AI phát hiện người trên ảnh gốc (640x480) rồi chỉ
    #   cần đổi tọa độ bàn chân sang bản đồ phẳng 600x400 (nhanh hơn bẻ cả ảnh).
    # - Kết quả khi chạy: Trả về cặp tọa độ mới (warped_x, warped_y) trên bản đồ.
    # -------------------------------------------------------------------------
    def transform_point(self, x: float, y: float) -> Tuple[float, float]:
        """
        Transforms a single 2D coordinate pair (x, y) through the 3x3 homography matrix.
        Returns (warped_x, warped_y).
        """
        try:
            px = float(x)
            py = float(y)
        except (ValueError, TypeError):
            return (0.0, 0.0)

        with self._lock:
            M_local = self.M.copy()

        # Biến điểm (x, y) thành vector 3 số [x, y, 1] để nhân được với ma trận 3x3
        vec = np.array([px, py, 1.0], dtype=np.float32)
        # Toán tử "@": nhân ma trận 3x3 với vector 3x1
        transformed = M_local @ vec
        # Chia cho hệ số tỉ lệ w (phép chiếu phối cảnh) để ra tọa độ 2D thật
        w = transformed[2]
        if abs(w) > 1e-7:
            return (float(transformed[0] / w), float(transformed[1] / w))
        return (float(transformed[0]), float(transformed[1]))

    # -------------------------------------------------------------------------
    # Hàm transform_points: Quy đổi cùng lúc nhiều điểm (N điểm)
    # - Chức năng: Giống transform_point nhưng xử lý cả danh sách điểm trong 1 lần.
    # - Kết quả khi chạy: Trả về mảng (N, 2) chứa tọa độ mới của tất cả các điểm.
    # -------------------------------------------------------------------------
    def transform_points(self, points: np.ndarray) -> np.ndarray:
        """
        Transforms an array of 2D points with shape (N, 2) through the homography matrix.
        Returns warped points with shape (N, 2).
        """
        if points is None or len(points) == 0:
            return np.empty((0, 2), dtype=np.float32)
        with self._lock:
            M_local = self.M.copy()
        # reshape(-1, 1, 2): xếp lại hình dạng mảng theo đúng chuẩn OpenCV yêu cầu
        pts = np.asarray(points, dtype=np.float32).reshape(-1, 1, 2)
        # cv2.perspectiveTransform(): biến đổi phối cảnh cho hàng loạt điểm cùng lúc
        warped = cv2.perspectiveTransform(pts, M_local)
        return warped.reshape(-1, 2)
