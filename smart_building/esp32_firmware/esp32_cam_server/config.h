// ============================================================================
// FILE: config.h
// MỤC ĐÍCH: Bảng cài đặt tổng (giống như menu Cài đặt trên điện thoại) cho
//           mạch ESP32-S3 Camera: chỉnh WiFi, cổng mạng, sơ đồ chân cắm camera
//           và chất lượng hình ảnh.
// ============================================================================

// [KHỐI CODE: Bảo vệ chống nạp trùng file (Include Guard)]
// Chức năng: Đảm bảo file config.h chỉ được nạp 1 lần duy nhất khi biên dịch chương trình.
#ifndef CONFIG_H
#define CONFIG_H

// ============================================================================
// [KHỐI 1: CẤU HÌNH WIFI & CỔNG MẠNG]
// Chức năng: Tự động tìm mật khẩu WiFi thật; nếu chưa có thì dùng giá trị dự phòng
//            để code không bị lỗi biên dịch. Đồng thời đặt cổng phát video và thời gian chờ.
// Khi chạy: Chương trình sẽ biết chính xác cần kết nối vào WiFi nào, đợi tối đa bao lâu
//           và mở luồng video ở cổng số mấy.
// ============================================================================

// __has_include("wifi_secrets.h"): Hàm kiểm tra của trình biên dịch.
// Tác dụng: Kiểm tra xem trong thư mục có tồn tại file chứa mật khẩu thật "wifi_secrets.h" không.
// Vì sao: Nếu có thì nạp vào dùng ngay; nếu chưa tạo file đó thì bỏ qua để không bị báo lỗi thiếu file.
#if __has_include("wifi_secrets.h")
  #include "wifi_secrets.h"
#endif

// Nếu chưa có WIFI_SSID (tức là chưa có file wifi_secrets.h), tự tạo giá trị mặc định
#ifndef WIFI_SSID
  #define WIFI_SSID         "YOUR_WIFI_SSID"
#endif

// Tương tự, nếu chưa có WIFI_PASSWORD thì dùng mật khẩu mẫu mặc định
#ifndef WIFI_PASSWORD
  #define WIFI_PASSWORD     "YOUR_WIFI_PASSWORD"
#endif

#define STREAM_SERVER_PORT 81    // Cổng mạng (Port) để phát video trực tiếp (ví dụ: http://<IP>:81/stream)
#define WIFI_TIMEOUT_MS   20000  // Thời gian chờ kết nối WiFi tối đa: 20.000 mili-giây = 20 giây

// ============================================================================
// [KHỐI 2: KHAI BÁO LOẠI MẠCH & SƠ ĐỒ CHÂN CẮM CAMERA (PINOUT)]
// Chức năng: Báo cho chip ESP32-S3 biết từng sợi dây của mắt camera đang nối vào
//            chân số mấy (GPIO) trên bo mạch. Giống như bản đồ chỉ đường để chip
//            biết dây nào gửi dữ liệu ảnh, dây nào gửi nhịp đồng hồ.
// Khi chạy: Driver camera sẽ dùng đúng các số chân này để đọc hình ảnh. Nếu sai dù chỉ
//           1 chân, camera sẽ không chụp được ảnh (màn hình đen hoặc báo lỗi khởi động).
// ============================================================================

// Đánh dấu chọn đúng loại bo mạch đang dùng: Freenove ESP32-S3 WROOM CAM (Kit V2)
#define CAMERA_MODEL_FREENOVE_ESP32S3_CAM

// defined(...): Hàm kiểm tra xem tên bo mạch ở trên đã được chọn hay chưa
#if defined(CAMERA_MODEL_FREENOVE_ESP32S3_CAM)
  // --- Nhóm chân điều khiển nguồn và khởi động lại ---
  #define PWDN_GPIO_NUM     -1   // Chân tắt nguồn camera (-1 nghĩa là không dùng, camera luôn được cấp điện)
  #define RESET_GPIO_NUM    -1   // Chân nút Reset riêng của camera (-1 nghĩa là không dùng)

  // --- Chân nhịp đồng hồ chính ---
  #define XCLK_GPIO_NUM     15   // Chân phát xung nhịp (như nhịp tim) từ ESP32 sang giúp camera hoạt động

  // --- Nhóm 2 chân giao tiếp cài đặt (chuẩn SCCB / I2C) ---
  // Dùng để ESP32 "nói chuyện" với camera (ví dụ: bảo camera tăng độ sáng, lật ảnh, đổi độ phân giải)
  #define SIOD_GPIO_NUM      4   // Dây truyền dữ liệu cài đặt (SDA)
  #define SIOC_GPIO_NUM      5   // Dây nhịp đồng hồ cho đường cài đặt (SCL)

  // --- Nhóm 8 chân truyền dữ liệu hình ảnh song song (D0 -> D7 tương ứng Y2 -> Y9) ---
  // Giống như đường cao tốc 8 làn xe: mỗi nhịp gửi được cùng lúc 8 bit (1 byte) màu sắc của điểm ảnh
  #define Y9_GPIO_NUM       16   // Làn dữ liệu bit số 7 (cao nhất)
  #define Y8_GPIO_NUM       17   // Làn dữ liệu bit số 6
  #define Y7_GPIO_NUM       18   // Làn dữ liệu bit số 5
  #define Y6_GPIO_NUM       12   // Làn dữ liệu bit số 4
  #define Y5_GPIO_NUM       10   // Làn dữ liệu bit số 3
  #define Y4_GPIO_NUM        8   // Làn dữ liệu bit số 2
  #define Y3_GPIO_NUM        9   // Làn dữ liệu bit số 1
  #define Y2_GPIO_NUM       11   // Làn dữ liệu bit số 0 (thấp nhất)

  // --- Nhóm 3 chân đồng bộ khung hình (báo hiệu ranh giới của ảnh) ---
  #define VSYNC_GPIO_NUM     6   // Báo hiệu: "Bắt đầu một tấm ảnh mới!" (Vertical Sync)
  #define HREF_GPIO_NUM      7   // Báo hiệu: "Đang gửi một dòng điểm ảnh ngang hợp lệ!" (Horizontal Reference)
  #define PCLK_GPIO_NUM     13   // Báo hiệu: "Mỗi nhịp nháy là 1 điểm ảnh mới sẵn sàng đọc!" (Pixel Clock)
#else
  // #error: Lệnh cố tình dừng quá trình biên dịch và báo lỗi đỏ nếu người dùng quên chọn loại mạch camera
  #error "Camera model not selected or unsupported!"
#endif

// ============================================================================
// [KHỐI 3: CẤU HÌNH HIỆU NĂNG & CHẤT LƯỢNG HÌNH ẢNH CAMERA]
// Chức năng: Quyết định ảnh quay ra to hay nhỏ, nét hay mờ, mượt hay giật và có cần
//            lật ngược lại cho đúng chiều nhìn hay không.
// Khi chạy: Camera sẽ xuất ra khung hình chuẩn 640x480, độ nén vừa phải để truyền qua
//           WiFi nhanh, và tự xoay đúng chiều theo cách gắn camera trên mô hình.
// ============================================================================

#define CAM_FRAMESIZE    FRAMESIZE_VGA  // Kích thước ảnh: VGA = rộng 640 pixel x cao 480 pixel
#define CAM_JPEG_QUALITY 12             // Độ nén JPEG (từ 0 đến 63): SỐ CÀNG NHỎ ẢNH CÀNG NÉT nhưng càng nặng.
                                        // Mức 12 là điểm cân bằng tốt: ảnh rõ mà gửi qua WiFi vẫn rất nhanh.
#define CAM_FB_COUNT     2              // Số lượng bộ nhớ đệm khung hình (Frame Buffer) trong PSRAM = 2.
                                        // Dùng 2 bộ nhớ (Double Buffering): trong lúc gửi tấm 1 đi thì camera
                                        // đã chụp sẵn tấm 2, giúp video mượt hơn hẳn.
#define CAM_VFLIP        1              // Lật dọc ảnh (trên <-> dưới): 1 = có lật, 0 = giữ nguyên
#define CAM_HMIRROR      1              // Lật ngang ảnh (trái <-> phải như soi gương): 1 = có lật, 0 = giữ nguyên

// Kết thúc file config.h
#endif // CONFIG_H
