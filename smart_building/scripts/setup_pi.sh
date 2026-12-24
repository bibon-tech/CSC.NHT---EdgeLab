#!/usr/bin/env bash
# ==============================================================================
# FILE: scripts/setup_pi.sh
# MỤC ĐÍCH: Kịch bản cài đặt tự động "1 chạm" cho Raspberry Pi 4 (Debian Trixie 64-bit).
#
# GIẢI THÍCH DỄ HIỂU (Học sinh lớp 9):
# - Thay vì phải gõ tay hàng chục câu lệnh cài đặt phức tạp trên Raspberry Pi,
#   bạn chỉ cần chạy đúng file này 1 lần.
# - Nó sẽ tự làm đủ 6 việc theo thứ tự:
#   [0/5] Nếu code đang nằm ở thẻ nhớ /boot -> tự chép sang thư mục chính (giữ lại .venv và file hiệu chuẩn).
#   [1/5] Cập nhật kho phần mềm Linux và cài thư viện điều khiển chân GPIO.
#   [2/5] Tạo "phòng riêng" Python (.venv) để cài thư viện không đụng chạm hệ thống.
#   [3/5] Cài đặt toàn bộ thư viện Python dành riêng cho Raspberry Pi (requirements-pi.txt).
#   [4/5] Kiểm tra mô hình AI OpenVINO (YOLOv8n); nếu thiếu thì tự chạy setup_model.py để tạo.
#   [5/5] Cài và bật dịch vụ chạy ngầm `ecozone.service` để máy tự chạy mỗi khi bật nguồn.
# ==============================================================================

# set -e: Quy tắc an toàn — nếu bất kỳ câu lệnh nào bên dưới bị lỗi, DỪNG NGAY LẬP TỨC
# thay vì chạy cố dẫn đến hỏng cài đặt.
set -e

# ==============================================================================
# [KHỐI 1: XÁC ĐỊNH VỊ TRÍ THƯ MỤC & TÊN NGƯỜI DÙNG]
# Chức năng: Tự tìm ra đường dẫn thật của file script này và thư mục cha (smart_building),
#            đồng thời chọn đúng tài khoản người dùng trên Raspberry Pi (mặc định csc_admin).
# Khi chạy: Tạo sẵn các biến SCRIPT_DIR, APP_DIR, TARGET_USER, TARGET_BASE, TARGET_DIR.
# ==============================================================================
# dirname "${BASH_SOURCE[0]}": Lấy tên thư mục chứa chính file setup_pi.sh này.
# cd ... && pwd: Nhảy vào thư mục đó rồi in đường dẫn tuyệt đối đầy đủ.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

TARGET_USER="csc_admin"
# id "${TARGET_USER}": Kiểm tra xem tài khoản `csc_admin` có tồn tại trên máy không.
# Nếu không tồn tại (`!`), tự lấy tên tài khoản người đang gõ lệnh sudo (${SUDO_USER}) hoặc $(whoami).
if ! id "${TARGET_USER}" >/dev/null 2>&1; then
    TARGET_USER="${SUDO_USER:-$(whoami)}"
fi
TARGET_BASE="/home/${TARGET_USER}/CSC_EdgeLab"
TARGET_DIR="${TARGET_BASE}/smart_building"

# ==============================================================================
# [KHỐI 2 — BƯỚC 0/5: TỰ ĐỘNG SAO CHÉP NẾU CODE ĐANG NẰM Ở PHÂN VÙNG /boot]
# Chức năng: Nhiều bạn chép code từ Windows vào phân vùng /boot trên thẻ nhớ SD.
#            Khối này sẽ tự chép code vào /home/<user>/CSC_EdgeLab/smart_building,
#            đồng thời KHÉO LÉO bảo toàn thư mục `.venv` và file hiệu chuẩn camera
#            `perspective_matrix.npy` cũ (nếu có) để đỡ phải cài lại từ đầu!
# Khi chạy: Nếu đang ở /boot -> in "=== [0/5] Boot partition detected...", sao chép xong
#           và cập nhật APP_DIR sang thư mục mới. Nếu không ở /boot -> bỏ qua khối này.
# ==============================================================================
case "${APP_DIR}" in
    /boot*)
        echo "=== [0/5] Boot partition detected (${APP_DIR}). Copying to ${TARGET_DIR} ==="
        # mkdir -p: Tạo thư mục đích (và các thư mục cha nếu chưa có).
        mkdir -p "${TARGET_BASE}"
        # rm -rf: Xóa sạch bản sao lưu tạm cũ trong /tmp (nếu có từ lần trước).
        rm -rf /tmp/ecozone_venv_backup /tmp/ecozone_matrix_backup.npy
        # Nếu đã có môi trường ảo .venv cũ -> tạm cất vào /tmp để không bị xóa mất
        if [ -d "${TARGET_DIR}/.venv" ]; then
            echo "Preserving existing .venv during update..."
            mv "${TARGET_DIR}/.venv" /tmp/ecozone_venv_backup
        fi
        # Nếu đã có file ma trận hiệu chuẩn camera cũ -> tạm sao lưu vào /tmp
        if [ -f "${TARGET_DIR}/perspective_matrix.npy" ]; then
            echo "Preserving existing perspective_matrix.npy calibration during update..."
            cp "${TARGET_DIR}/perspective_matrix.npy" /tmp/ecozone_matrix_backup.npy
        fi
        # Xóa thư mục code cũ rồi chép toàn bộ code mới từ /boot sang
        rm -rf "${TARGET_DIR}"
        cp -r "${APP_DIR}" "${TARGET_DIR}"
        rm -rf "${TARGET_DIR}/.venv"
        # Trả lại .venv và file hiệu chuẩn camera đã sao lưu về đúng chỗ cũ
        if [ -d /tmp/ecozone_venv_backup ]; then
            mv /tmp/ecozone_venv_backup "${TARGET_DIR}/.venv"
        fi
        if [ -f /tmp/ecozone_matrix_backup.npy ]; then
            mv /tmp/ecozone_matrix_backup.npy "${TARGET_DIR}/perspective_matrix.npy"
        fi
        # chown -R: Trao lại quyền sở hữu thư mục cho người dùng TARGET_USER.
        chown -R "${TARGET_USER}:${TARGET_USER}" "${TARGET_BASE}" 2>/dev/null || true
        # chmod +x: Cấp quyền "được phép chạy như chương trình" cho tất cả file .sh trong scripts/.
        chmod +x "${TARGET_DIR}/scripts/"*.sh 2>/dev/null || true
        APP_DIR="${TARGET_DIR}"
        SCRIPT_DIR="${APP_DIR}/scripts"
        ;;
esac

# ==============================================================================
# [KHỐI 3 — BƯỚC 1/5: CÀI ĐẶT GÓI PHẦN MỀM HỆ THỐNG (APT)]
# Chức năng: Cập nhật danh sách phần mềm của Raspberry Pi OS và cài các công cụ hệ thống
#            cần thiết để Python tạo môi trường ảo và điều khiển chân GPIO hiện đại (libgpiod / lgpio).
# Khi chạy: In "=== [1/5]..." và tải/cài các gói hệ thống qua mạng Internet.
# ==============================================================================
echo "=== [1/5] Updating APT package repositories and installing system dependencies ==="
# sudo apt update: Làm mới danh sách các phiên bản phần mềm mới nhất trên kho Debian.
sudo apt update
# sudo apt install -y ...: Tự động cài đặt (không hỏi Yes/No) python3-venv, pip, trình biên dịch gcc
# và thư viện GPIO hiện đại (gpiod, liblgpio-dev). Nếu gói mới không có thì dùng phương án dự phòng (`||`) cài libgpiod2.
sudo apt install -y python3-venv python3-pip gpiod swig python3-dev gcc liblgpio-dev || sudo apt install -y python3-venv python3-pip libgpiod2

# ==============================================================================
# [KHỐI 4 — BƯỚC 2/5: TẠO & KÍCH HOẠT MÔI TRƯỜNG ẢO PYTHON (.venv)]
# Chức năng: Tạo một "căn phòng Python độc lập" (.venv) ngay trong thư mục dự án,
#            rồi bước vào trong đó và nâng cấp công cụ cài thư viện `pip` lên bản mới nhất.
# Khi chạy: Xuất hiện thư mục `.venv/` (nếu chưa có) và pip được cập nhật mới nhất.
# ==============================================================================
echo "=== [2/5] Setting up Python virtual environment ==="
if [ ! -d "${APP_DIR}/.venv" ]; then
    # python3 -m venv: Tạo môi trường ảo Python mới.
    python3 -m venv "${APP_DIR}/.venv"
    echo "Virtual environment created at ${APP_DIR}/.venv"
fi
# source .../activate: Kích hoạt môi trường ảo (từ dòng này trở đi, lệnh `pip` và `python`
# sẽ dùng bản bên trong `.venv`, không đụng vào Python gốc của hệ điều hành).
source "${APP_DIR}/.venv/bin/activate"
pip install --upgrade pip

# ==============================================================================
# [KHỐI 5 — BƯỚC 3/5: CÀI ĐẶT THƯ VIỆN PYTHON CHO RASPBERRY PI]
# Chức năng: Đọc danh sách trong `requirements-pi.txt` và cài toàn bộ thư viện cần thiết
#            (Flask, OpenCV bản nhẹ không giao diện, OpenVINO, rpi-lgpio, adafruit-dht...).
# Khi chạy: Cài xong toàn bộ thư viện Python vào trong `.venv`.
# ==============================================================================
echo "=== [3/5] Installing Raspberry Pi specific Python dependencies ==="
pip install -r "${APP_DIR}/requirements-pi.txt"

# ==============================================================================
# [KHỐI 6 — BƯỚC 4/5: KIỂM TRA MÔ HÌNH AI NHẬN DIỆN NGƯỜI (OPENVINO YOLOv8n)]
# Chức năng: Kiểm tra xem 2 file bộ não AI (`yolov8n.xml` và `yolov8n.bin`) đã có sẵn chưa.
#            Nếu thiếu, tự động chạy `setup_model.py` để tải và chuyển đổi sang định dạng OpenVINO.
# Khi chạy: Báo đã tìm thấy model hoặc chạy kịch bản tạo model tự động.
# ==============================================================================
echo "=== [4/5] Checking OpenVINO IR Model files ==="
MODEL_XML="${APP_DIR}/models/yolov8n_openvino_model/yolov8n.xml"
MODEL_BIN="${APP_DIR}/models/yolov8n_openvino_model/yolov8n.bin"

if [ -f "$MODEL_XML" ] && [ -f "$MODEL_BIN" ]; then
    echo "OpenVINO IR model files found at ${MODEL_XML}"
else
    echo "WARNING: Model files missing! Attempting setup via setup_model.py..."
    python "${APP_DIR}/setup_model.py" || echo "Model setup script finished. Verify model files."
fi

# id -u: Kiểm tra xem script có đang chạy dưới quyền quản trị tối cao (root = 0) không.
# Nếu có, trả lại quyền sở hữu thư mục cho người dùng bình thường (TARGET_USER) để đỡ bị lỗi quyền truy cập.
if [ "$(id -u)" -eq 0 ]; then
    chown -R "${TARGET_USER}:${TARGET_USER}" "${TARGET_BASE}" 2>/dev/null || true
fi

# ==============================================================================
# [KHỐI 7 — BƯỚC 5/5: CÀI ĐẶT & BẬT DỊCH VỤ CHẠY NGẦM (SYSTEMD)]
# Chức năng: Chép file `ecozone.service` vào thư mục hệ thống `/etc/systemd/system/`,
#            tự sửa tên người dùng nếu không phải `csc_admin`, sau đó bật dịch vụ chạy ngay!
# Khi chạy: EcoZone AI bắt đầu chạy ngầm ngay lập tức, in trạng thái hoạt động (active/running)
#           và in dòng cuối "Deployment setup complete!".
# ==============================================================================
echo "=== [5/5] Installing and activating EcoZone AI systemd background service ==="
SERVICE_SRC="${SCRIPT_DIR}/ecozone.service"
SERVICE_DST="/etc/systemd/system/ecozone.service"
if [ "${TARGET_USER}" = "csc_admin" ]; then
    # Nếu đúng tên người dùng csc_admin -> chép nguyên file dịch vụ vào hệ thống
    sudo cp "${SERVICE_SRC}" "${SERVICE_DST}"
else
    # sed: Công cụ tự động "Tìm và Thay thế" chữ `/home/csc_admin` và `User=csc_admin` bằng tên user thật.
    # tee: Ghi nội dung đã sửa đó vào file đích `/etc/systemd/system/ecozone.service` bằng quyền sudo.
    sed "s|/home/csc_admin|/home/${TARGET_USER}|g; s|^User=csc_admin$|User=${TARGET_USER}|g" "${SERVICE_SRC}" | sudo tee "${SERVICE_DST}" >/dev/null
fi
# systemctl daemon-reload: Bảo hệ điều hành đọc lại danh sách dịch vụ mới vừa chép vào.
sudo systemctl daemon-reload
# systemctl enable: Đăng ký cho EcoZone AI TỰ ĐỘNG CHẠY mỗi khi bật nguồn Raspberry Pi.
sudo systemctl enable ecozone.service
# systemctl restart: Khởi động (hoặc khởi động lại) EcoZone AI ngay bây giờ.
sudo systemctl restart ecozone.service
# systemctl --no-pager status: In bảng trạng thái xem chương trình đã chạy xanh (active) chưa.
sudo systemctl --no-pager status ecozone.service || true
echo "Deployment setup complete!"
