// ============================================================================
// FILE: esp32_cam_server.ino
// MỤC ĐÍCH: Chương trình chính chạy trên chip ESP32-S3 Camera của dự án EcoZone AI.
//
// TÓM TẮT HOẠT ĐỘNG (dễ hiểu cho học sinh lớp 9):
// 1. Khi bật điện, ESP32 khởi động "con mắt" camera trước và tự chụp thử để chắc chắn hoạt động.
// 2. Sau đó ESP32 kết nối vào mạng WiFi (giống như điện thoại bắt WiFi).
// 3. Tiếp theo nó mở một "trang web phát video trực tiếp" tại cổng 81 (http://<IP>:81/stream).
// 4. Trong lúc chạy, cứ mỗi 2 giây nó lại dùng "loa phát thanh" (UDP) hô to địa chỉ IP của mình
//    ra toàn mạng để máy tính Raspberry Pi tự tìm thấy mà không cần người dùng gõ IP thủ công.
// ============================================================================

// ============================================================================
// [KHỐI 1: NẠP THƯ VIỆN & KHAI BÁO BIẾN DÙNG CHUNG]
// Chức năng: Mang các "bộ công cụ" có sẵn (WiFi, Camera, Web Server, nén ảnh...) vào chương trình,
//            và tạo sẵn các biến/cấu trúc dùng chung cho toàn bộ file.
// Khi chạy: Chưa in ra gì cả, nhưng chuẩn bị sẵn mọi công cụ và vùng nhớ để các hàm phía dưới dùng.
// ============================================================================
#include <WiFi.h>            // Thư viện giúp ESP32 kết nối và quản lý mạng WiFi
#include <WiFiUdp.h>         // Thư viện gửi/nhận tin nhắn nhanh kiểu UDP (dùng làm "loa phát thanh" báo IP)
#include "esp_camera.h"      // Thư viện điều khiển phần cứng mắt camera của ESP32
#include "esp_http_server.h" // Thư viện tạo máy chủ Web (HTTP Server) ngay bên trong ESP32
#include "lwip/sockets.h"    // Thư viện điều chỉnh kết nối mạng mức thấp (dùng để đặt thời gian chờ gửi)
#include "img_converters.h"  // Thư viện chuyển đổi định dạng ảnh (nén ảnh thô sang JPEG bằng phần mềm)
#include "driver/gpio.h"     // Thư viện đọc trực tiếp tín hiệu điện (0V / 3.3V) trên các chân cắm GPIO
#include "config.h"          // File cấu hình riêng của dự án (WiFi, chân camera, độ phân giải...)

// --- Biến cho tính năng tự động tìm kiếm qua mạng (UDP Auto-Discovery) ---
WiFiUDP udp;                       // Đối tượng "chiếc loa" dùng để phát gói tin UDP ra mạng
const int UDP_PORT = 12345;        // Cổng (kênh tần số) phát thanh: Raspberry Pi cũng sẽ lắng nghe ở kênh 12345
unsigned long lastBroadcastTime = 0; // Ghi nhớ thời điểm (tính bằng mili-giây) lần gần nhất đã phát IP

// --- Định nghĩa ranh giới cho luồng video MJPEG ---
// Giải thích: Video MJPEG giống như một "cuốn sách lật" (flipbook) gồm hàng loạt ảnh JPEG gửi nối tiếp nhau.
// Để trình duyệt biết ảnh này kết thúc ở đâu và ảnh tiếp theo bắt đầu từ đâu, ta chèn 1 chuỗi chữ đặc biệt
// gọi là "ranh giới" (PART_BOUNDARY) vào giữa các tấm ảnh.
#define PART_BOUNDARY "123456789000000000000987654321"
static const char* _STREAM_CONTENT_TYPE = "multipart/x-mixed-replace;boundary=" PART_BOUNDARY; // Báo trình duyệt: "Tôi sắp gửi nhiều phần thay thế liên tục, ngăn cách bằng PART_BOUNDARY"
static const char* _STREAM_BOUNDARY = "\r\n--" PART_BOUNDARY "\r\n";                           // Dòng vạch ngăn cách giữa 2 tấm ảnh
static const char* _STREAM_PART = "Content-Type: image/jpeg\r\nContent-Length: %u\r\n\r\n";    // Nhãn dán trước mỗi ảnh: báo đây là ảnh JPEG và nặng bao nhiêu byte (%u)

httpd_handle_t stream_httpd = NULL; // Biến giữ "tay cầm" quản lý máy chủ Web phát video (ban đầu rỗng = NULL)

// Cấu trúc CameraProfile: Giống như một "phiếu thực đơn" chứa trọn bộ thông số để thử khởi động camera.
// Vì sao cần? Một số mạch camera khác nhau có thể kén tốc độ xung nhịp hoặc định dạng ảnh,
// nên ta tạo nhiều "gói cấu hình" để ESP32 tự thử từ gói xịn nhất đến gói an toàn nhất.
struct CameraProfile {
  const char* name;               // Tên gọi dễ nhớ của gói cấu hình (để in ra màn hình theo dõi)
  pixformat_t pixel_format;       // Định dạng màu ảnh (JPEG nén sẵn hay RGB565 thô)
  framesize_t init_frame_size;    // Kích thước khung hình dùng lúc cấp phát bộ nhớ ban đầu
  framesize_t target_frame_size;  // Kích thước khung hình thật sự muốn quay sau khi khởi động xong
  int xclk_freq_hz;               // Tốc độ xung nhịp gửi cho camera (Hz), ví dụ 10.000.000 Hz = 10MHz
  int jpeg_quality;               // Chất lượng nén JPEG (số nhỏ = nét hơn)
  int fb_count;                   // Số bộ đệm khung hình (1 hoặc 2)
  camera_grab_mode_t grab_mode;   // Cách lấy ảnh vào bộ đệm (ví dụ: lấy khi bộ đệm trống)
};

// ============================================================================
// [KHỐI 2: HÀM CHẨN ĐOÁN TÍN HIỆU CHÂN CAMERA - logSyncPinDiagnostics()]
// Chức năng: Khi camera chụp thất bại, hàm này sẽ "nghe lén" 3 chân đồng bộ (VSYNC, HREF, PCLK)
//            trong vòng 50 mili-giây để đếm xem tín hiệu điện có đang nhấp nháy hay đứng im.
// Khi chạy: In ra màn hình Serial dòng:
//           "[DIAG] 50ms pin toggles: VSYNC(6)=... HREF(7)=... PCLK(13)=..."
//           -> Nếu các số đều bằng 0: dây cáp camera bị lỏng hoặc camera chưa có điện/xung nhịp.
//           -> Nếu số lớn hơn 0: mắt camera vẫn đang gửi tín hiệu điện bình thường.
// ============================================================================
static void logSyncPinDiagnostics() {
  // gpio_get_level(...): Đọc mức điện áp hiện tại ở chân cắm (trả về 0 nếu mức thấp 0V, 1 nếu mức cao 3.3V).
  // Vì sao gọi: Lấy trạng thái ban đầu làm mốc để so sánh xem lát nữa chân có đổi trạng thái không.
  int prev_vsync = gpio_get_level((gpio_num_t)VSYNC_GPIO_NUM);
  int prev_href  = gpio_get_level((gpio_num_t)HREF_GPIO_NUM);
  int prev_pclk  = gpio_get_level((gpio_num_t)PCLK_GPIO_NUM);

  // Các biến đếm số lần đổi trạng thái (0->1 hoặc 1->0) của từng chân
  uint32_t vsync_toggles = 0;
  uint32_t href_toggles  = 0;
  uint32_t pclk_toggles  = 0;

  // micros(): Trả về số micro-giây (1/1.000.000 giây) kể từ lúc ESP32 bật nguồn.
  // Vì sao dùng micros(): Để đo chính xác khoảng thời gian 50.000 micro-giây (= 50 mili-giây).
  unsigned long start_us = micros();
  while ((unsigned long)(micros() - start_us) < 50000UL) {
    // Liên tục đọc trạng thái mới của 3 chân đồng bộ
    int vsync = gpio_get_level((gpio_num_t)VSYNC_GPIO_NUM);
    int href  = gpio_get_level((gpio_num_t)HREF_GPIO_NUM);
    int pclk  = gpio_get_level((gpio_num_t)PCLK_GPIO_NUM);

    // Nếu trạng thái mới khác trạng thái cũ -> tăng biến đếm thêm 1 và cập nhật mốc cũ
    if (vsync != prev_vsync) {
      vsync_toggles++;
      prev_vsync = vsync;
    }
    if (href != prev_href) {
      href_toggles++;
      prev_href = href;
    }
    if (pclk != prev_pclk) {
      pclk_toggles++;
      prev_pclk = pclk;
    }
  }

  // Serial.printf(...): In chữ có chèn số (%d là số nguyên có dấu, %u là số nguyên dương) ra máy tính qua cáp USB.
  // Vì sao gọi: Giúp người lập trình nhìn thấy ngay số lần nhấp nháy của từng chân để sửa lỗi phần cứng.
  Serial.printf("[DIAG] 50ms pin toggles: VSYNC(%d)=%u HREF(%d)=%u PCLK(%d)=%u\n",
                VSYNC_GPIO_NUM, (unsigned)vsync_toggles,
                HREF_GPIO_NUM, (unsigned)href_toggles,
                PCLK_GPIO_NUM, (unsigned)pclk_toggles);
}

// ============================================================================
// [KHỐI 3: HÀM PHÁT LUỒNG VIDEO TRỰC TIẾP - stream_handler()]
// Chức năng: Tự động chạy mỗi khi có ai đó (trình duyệt web hoặc Raspberry Pi) mở link
//            http://<IP>:81/stream. Hàm này sẽ liên tục chụp ảnh từ camera và gửi đi
//            từng tấm một để tạo thành video trực tiếp (MJPEG).
//            Hỗ trợ cả ảnh JPEG có sẵn từ camera lẫn ảnh thô (RGB565) rồi nén JPEG bằng phần mềm.
// Khi chạy:
//   - Trên máy tính/Raspberry Pi: Hiện hình ảnh video trực tiếp liên tục.
//   - Trên Serial Monitor: In "[STREAM] MJPEG stream client connected." khi có người xem,
//     và in "[STREAM] MJPEG stream client disconnected." khi người xem tắt đi.
// ============================================================================
static esp_err_t stream_handler(httpd_req_t *req) {
  camera_fb_t * fb = NULL;   // Con trỏ trỏ tới "tấm ảnh" (Frame Buffer) lấy từ camera
  esp_err_t res = ESP_OK;    // Biến lưu trạng thái gửi mạng (ESP_OK nghĩa là thành công)
  size_t _jpg_buf_len = 0;   // Dung lượng (tính bằng byte) của tấm ảnh JPEG chuẩn bị gửi
  uint8_t * _jpg_buf = NULL; // Con trỏ trỏ tới vùng nhớ chứa dữ liệu ảnh JPEG
  char part_buf[128];        // Mảng ký tự tạm (tối đa 128 chữ) để soạn tiêu đề thông báo dung lượng ảnh

  // httpd_resp_set_type(...): Thiết lập loại dữ liệu trả về cho trình duyệt.
  // Vì sao gọi: Báo cho trình duyệt hiểu đây là luồng video nhiều khung hình nối tiếp (MJPEG),
  // không phải trang web chữ thông thường. Nếu lỗi thì dừng luôn.
  res = httpd_resp_set_type(req, _STREAM_CONTENT_TYPE);
  if (res != ESP_OK) {
    return res;
  }

  // httpd_resp_set_hdr(...): Thêm dòng tiêu đề HTTP CORS ("Access-Control-Allow-Origin: *").
  // Vì sao gọi: Cho phép mọi trang web khác (ví dụ giao diện Dashboard của EcoZone AI) được quyền
  // nhúng và xem video từ ESP32 mà không bị trình duyệt chặn vì lý do bảo mật khác tên miền.
  httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");

  // --- Cài đặt thời gian chờ tối đa (Timeout) cho kết nối mạng ---
  // httpd_req_to_sockfd(req): Lấy mã số đường ống kết nối mạng (socket) của người đang xem.
  // setsockopt(..., SO_SNDTIMEO, ...): Đặt giới hạn chờ gửi là 3 giây.
  // Vì sao gọi: Nếu người xem bị rút dây mạng hoặc mất WiFi đột ngột, sau 3 giây gửi không được
  // ESP32 sẽ tự ngắt kết nối này để không bị "đứng hình" mãi mãi, nhường chỗ cho người xem mới.
  int sockfd = httpd_req_to_sockfd(req);
  if (sockfd >= 0) {
    struct timeval snd_timeout = { .tv_sec = 3, .tv_usec = 0 };
    setsockopt(sockfd, SOL_SOCKET, SO_SNDTIMEO, &snd_timeout, sizeof(snd_timeout));
  }

  // Serial.println(...): In một dòng thông báo ra màn hình Serial rồi tự xuống dòng.
  Serial.println("[STREAM] MJPEG stream client connected.");

  // Vòng lặp vô tận: Liên tục chụp ảnh -> đóng gói -> gửi đi -> dọn bộ nhớ cho đến khi người xem ngắt kết nối
  while (true) {
    fb = NULL;
    _jpg_buf = NULL;
    _jpg_buf_len = 0;

    // --- Bước A: Chụp 1 khung hình từ camera (thử tối đa 5 lần nếu camera đang bận) ---
    for (int retry = 0; retry < 5; retry++) {
      // esp_camera_fb_get(): Lấy 1 tấm ảnh mới nhất từ bộ nhớ đệm của camera.
      // Vì sao gọi: Đây là lệnh chính để thu hình ảnh về.
      fb = esp_camera_fb_get();
      if (fb) {
        break; // Chụp được ảnh rồi thì thoát vòng lặp thử lại ngay!
      }
      // vTaskDelay(pdMS_TO_TICKS(40)): Tạm nghỉ 40 mili-giây theo lịch của hệ điều hành FreeRTOS.
      // Vì sao gọi: Cho camera có chút thời gian chụp xong ảnh, đồng thời không làm nghẽn CPU.
      vTaskDelay(pdMS_TO_TICKS(40));
    }

    // Nếu thử 5 lần vẫn không có ảnh -> báo lỗi và thoát khỏi vòng lặp phát video
    if (!fb) {
      Serial.println("[STREAM_ERROR] Camera capture failed after 5 attempts!");
      res = ESP_FAIL;
      break;
    }

    // --- Bước B: Đảm bảo ảnh ở định dạng JPEG ---
    if (fb->format != PIXFORMAT_JPEG) {
      // Nếu camera đang chạy chế độ ảnh thô (RGB565/YUV422 - chưa nén JPEG):
      // frame2jpg(fb, 80, &_jpg_buf, &_jpg_buf_len): Dùng CPU nén ảnh thô thành ảnh JPEG (chất lượng 80%).
      // Vì sao gọi: Trình duyệt web chỉ hiểu ảnh JPEG trong luồng MJPEG, không tự hiển thị ảnh RGB565 được.
      bool jpeg_converted = frame2jpg(fb, 80, &_jpg_buf, &_jpg_buf_len);
      // esp_camera_fb_return(fb): Trả lại vùng nhớ ảnh thô cho camera ngay vì đã chuyển sang _jpg_buf rồi.
      esp_camera_fb_return(fb);
      fb = NULL;
      if (!jpeg_converted) {
        Serial.println("[STREAM_ERROR] Soft-JPEG conversion failed!");
        if (_jpg_buf) {
          // free(_jpg_buf): Xóa vùng nhớ tạm nếu lỡ cấp phát trước khi lỗi để tránh rò rỉ RAM.
          free(_jpg_buf);
          _jpg_buf = NULL;
        }
        res = ESP_FAIL;
        break;
      }
    } else {
      // Nếu camera đã tự nén sẵn thành JPEG bằng phần cứng -> dùng trực tiếp luôn, cực nhanh!
      _jpg_buf_len = fb->len;
      _jpg_buf = fb->buf;
    }

    // --- Bước C: Gửi tấm ảnh qua mạng theo đúng quy chuẩn MJPEG (gồm 3 mảnh nhỏ) ---
    // httpd_resp_send_chunk(...): Gửi từng mảnh dữ liệu (chunk) qua kết nối HTTP đang mở.
    // strlen(...): Đếm số ký tự của chuỗi vạch ngăn cách.
    // Mảnh 1: Gửi vạch ngăn cách báo hiệu bắt đầu tấm ảnh mới
    res = httpd_resp_send_chunk(req, _STREAM_BOUNDARY, strlen(_STREAM_BOUNDARY));
    if (res == ESP_OK) {
      // snprintf(...): Ghép con số dung lượng ảnh (_jpg_buf_len) vào khuôn mẫu _STREAM_PART và lưu vào part_buf.
      // Mảnh 2: Gửi tiêu đề báo định dạng JPEG và kích thước ảnh (byte)
      size_t hlen = snprintf(part_buf, sizeof(part_buf), _STREAM_PART, _jpg_buf_len);
      res = httpd_resp_send_chunk(req, part_buf, hlen);
    }
    if (res == ESP_OK) {
      // Mảnh 3: Gửi toàn bộ dữ liệu hình ảnh thực sự
      res = httpd_resp_send_chunk(req, (const char *)_jpg_buf, _jpg_buf_len);
    }

    // --- Bước D: QUẢN LÝ BỘ NHỚ CỰC KỲ QUAN TRỌNG ---
    // Sau khi gửi xong ảnh, BẮT BUỘC phải trả lại bộ nhớ. Nếu quên, chỉ sau vài giây
    // ESP32 sẽ hết sạch RAM và bị treo/sập nguồn!
    if (fb) {
      esp_camera_fb_return(fb); // Trả vùng nhớ về cho camera để nó chụp tấm tiếp theo
      fb = NULL;
      _jpg_buf = NULL;
    } else if (_jpg_buf) {
      free(_jpg_buf); // Giải phóng vùng nhớ RAM mà hàm frame2jpg đã xin cấp phát
      _jpg_buf = NULL;
    }

    // Nếu việc gửi mảnh nào đó bị lỗi (người xem đã đóng trình duyệt hoặc rớt mạng) -> dừng vòng lặp
    if (res != ESP_OK) {
      break;
    }

    // vTaskDelay(pdMS_TO_TICKS(10)): Nghỉ 10 mili-giây để nhường CPU cho các việc khác (như giữ WiFi)
    // và tránh bị "chó canh gác" (Task Watchdog - TWDT) tưởng chương trình bị treo rồi tự khởi động lại.
    vTaskDelay(pdMS_TO_TICKS(10));
  }

  Serial.println("[STREAM] MJPEG stream client disconnected.");
  return res;
}

// ============================================================================
// [KHỐI 4: HÀM KHỞI ĐỘNG CAMERA THÔNG MINH (TỰ THỬ 5 PHƯƠNG ÁN) - initCamera()]
// Chức năng: Tự động kiểm tra bộ nhớ PSRAM, sau đó lần lượt thử 5 gói cấu hình camera
//            từ tốt nhất (JPEG 640x480) đến dự phòng an toàn nhất (RGB565 240x240 + nén mềm).
//            Ở mỗi phương án, hàm sẽ TỰ CHỤP THỬ 1 tấm ảnh thật để chắc chắn camera chạy ngon.
// Khi chạy:
//   - In thông tin bộ nhớ PSRAM và từng phương án đang thử ra Serial Monitor.
//   - Nếu có phương án chụp thử thành công: In tên phương án đang dùng + dung lượng ảnh (byte)
//     và trả về true (Thành công).
//   - Nếu cả 5 phương án đều thất bại: In lỗi và trả về false (để setup() khởi động lại ESP32).
// ============================================================================
bool initCamera() {
  // Serial.setDebugOutput(true): Tạm thời bật chế độ in log chi tiết của hệ thống bên dưới.
  // Vì sao gọi: Nếu camera bị lỗi (tràn bộ đệm FB-OVF, thiếu đuôi ảnh NO-EOI...), ta sẽ thấy rõ nguyên nhân.
  Serial.setDebugOutput(true);

  // psramFound(): Kiểm tra xem bo mạch ESP32-S3 có chip RAM mở rộng (PSRAM) hay không.
  // ESP.getPsramSize() / ESP.getFreePsram(): Lấy tổng dung lượng và dung lượng còn trống của PSRAM (byte).
  // Vì sao gọi: Ảnh camera rất nặng, có PSRAM (thường 8MB) thì mới lưu mượt nhiều khung hình lớn được.
  bool hasPsram = psramFound();
  Serial.printf("[CAMERA] PSRAM found=%s | Total=%u bytes | Free=%u bytes\n",
                hasPsram ? "YES" : "NO", (unsigned)ESP.getPsramSize(), (unsigned)ESP.getFreePsram());

  // Danh sách 5 "phương án" cấu hình camera sắp xếp từ ưu tiên cao nhất (số 1) đến dự phòng cuối cùng (số 5)
  const CameraProfile profiles[] = {
    {
      // Phương án 1 (Tốt nhất): Cấp vùng nhớ lớn UXGA trước, sau đó quay JPEG theo cấu hình config.h (640x480) ở 10MHz
      "PSRAM UXGA-buf -> Config JPEG 10MHz",
      PIXFORMAT_JPEG, FRAMESIZE_UXGA, CAM_FRAMESIZE,
      10000000, CAM_JPEG_QUALITY, CAM_FB_COUNT, CAMERA_GRAB_WHEN_EMPTY
    },
    {
      // Phương án 2: Hạ độ phân giải xuống QVGA (320x240) JPEG ở 10MHz nếu 640x480 không ổn
      "PSRAM UXGA-buf -> QVGA JPEG 10MHz",
      PIXFORMAT_JPEG, FRAMESIZE_UXGA, FRAMESIZE_QVGA,
      10000000, 10, 2, CAMERA_GRAB_WHEN_EMPTY
    },
    {
      // Phương án 3: Giảm tốc độ xung nhịp xuống 6MHz và dùng 1 bộ đệm cho siêu ổn định
      "PSRAM UXGA-buf -> QVGA JPEG 6MHz",
      PIXFORMAT_JPEG, FRAMESIZE_UXGA, FRAMESIZE_QVGA,
      6000000, 12, 1, CAMERA_GRAB_WHEN_EMPTY
    },
    {
      // Phương án 4 (Dự phòng nén mềm): Chụp ảnh thô RGB565 (320x240) rồi dùng CPU nén sang JPEG
      "PSRAM QVGA RGB565 10MHz + SoftJPEG",
      PIXFORMAT_RGB565, FRAMESIZE_QVGA, FRAMESIZE_QVGA,
      10000000, 12, 2, CAMERA_GRAB_WHEN_EMPTY
    },
    {
      // Phương án 5 (Dự phòng cuối cùng): Ảnh vuông nhỏ 240x240 RGB565 ở 8MHz + nén mềm
      "PSRAM 240x240 RGB565 8MHz + SoftJPEG",
      PIXFORMAT_RGB565, FRAMESIZE_240X240, FRAMESIZE_240X240,
      8000000, 12, 2, CAMERA_GRAB_WHEN_EMPTY
    }
  };

  // Tính tổng số phương án có trong mảng (tổng kích thước mảng chia cho kích thước 1 phần tử = 5)
  const int numProfiles = sizeof(profiles) / sizeof(profiles[0]);

  // Vòng lặp thử lần lượt từng phương án từ 0 đến 4
  for (int i = 0; i < numProfiles; i++) {
    const CameraProfile& p = profiles[i];
    Serial.printf("[CAMERA] Testing profile [%d/%d]: %s...\n", i + 1, numProfiles, p.name);

    // --- Bước 1: Điền toàn bộ sơ đồ chân cắm (từ config.h) và thông số phương án vào biến config ---
    camera_config_t config = {};
    config.ledc_channel = LEDC_CHANNEL_0; // Kênh phát xung nhịp cho camera
    config.ledc_timer   = LEDC_TIMER_0;   // Bộ đếm thời gian tạo xung nhịp
    config.pin_d0       = Y2_GPIO_NUM;    // 8 chân truyền dữ liệu hình ảnh
    config.pin_d1       = Y3_GPIO_NUM;
    config.pin_d2       = Y4_GPIO_NUM;
    config.pin_d3       = Y5_GPIO_NUM;
    config.pin_d4       = Y6_GPIO_NUM;
    config.pin_d5       = Y7_GPIO_NUM;
    config.pin_d6       = Y8_GPIO_NUM;
    config.pin_d7       = Y9_GPIO_NUM;
    config.pin_xclk     = XCLK_GPIO_NUM;  // Chân xung nhịp chính
    config.pin_pclk     = PCLK_GPIO_NUM;  // Chân xung điểm ảnh
    config.pin_vsync    = VSYNC_GPIO_NUM; // Chân đồng bộ dọc (báo ảnh mới)
    config.pin_href     = HREF_GPIO_NUM;  // Chân đồng bộ ngang (báo dòng mới)
    config.pin_sccb_sda = SIOD_GPIO_NUM;  // Chân dữ liệu cài đặt cảm biến
    config.pin_sccb_scl = SIOC_GPIO_NUM;  // Chân xung nhịp cài đặt cảm biến
    config.pin_pwdn     = PWDN_GPIO_NUM;  // Chân nguồn
    config.pin_reset    = RESET_GPIO_NUM; // Chân reset
    config.xclk_freq_hz = p.xclk_freq_hz;
    config.pixel_format = p.pixel_format;
    config.frame_size   = p.init_frame_size;
    config.jpeg_quality = p.jpeg_quality;
    config.fb_count     = p.fb_count;
    config.grab_mode    = p.grab_mode;
    // Nếu có PSRAM thì lưu ảnh vào PSRAM (rộng rãi), nếu không thì đành lưu vào DRAM trong chip
    config.fb_location  = hasPsram ? CAMERA_FB_IN_PSRAM : CAMERA_FB_IN_DRAM;

    // --- Bước 2: Gửi lệnh khởi động phần cứng camera ---
    // esp_camera_init(&config): Khởi động chip camera với bảng cấu hình vừa điền.
    // Vì sao gọi: Kích hoạt chân cắm, cấp xung nhịp và cấp phát bộ nhớ đệm cho camera.
    esp_err_t err = esp_camera_init(&config);
    if (err != ESP_OK) {
      Serial.printf("[CAMERA_WARN] Profile \"%s\" init failed with error 0x%x\n", p.name, err);
      continue; // Nếu khởi động lỗi -> bỏ qua, nhảy sang thử phương án tiếp theo
    }

    // --- Bước 3: Tinh chỉnh cảm biến camera (độ sáng, màu sắc, lật ảnh, cỡ ảnh thực tế) ---
    // esp_camera_sensor_get(): Lấy bộ điều khiển trực tiếp của con mắt cảm biến camera.
    sensor_t * s = esp_camera_sensor_get();
    if (s != NULL) {
      Serial.printf("[CAMERA] Sensor PID: 0x%x\n", s->id.PID); // In mã nhận diện loại mắt camera (ví dụ OV2640, OV3660)
      // Nếu đúng là dòng cảm biến OV3660 (thường hơi tối và màu đậm) -> tăng sáng lên 1, giảm độ rực màu xuống -2
      if (s->id.PID == OV3660_PID) {
        s->set_brightness(s, 1);  // Chỉnh độ sáng
        s->set_saturation(s, -2); // Chỉnh độ bão hòa màu
      }
      s->set_vflip(s, CAM_VFLIP);     // Áp dụng cài đặt lật dọc ảnh từ config.h
      s->set_hmirror(s, CAM_HMIRROR); // Áp dụng cài đặt lật ngang ảnh từ config.h
      // Nếu lúc đầu mượn kích thước UXGA để cấp bộ nhớ rộng, giờ đổi về đúng kích thước mục tiêu (VD: VGA 640x480)
      if (p.pixel_format == PIXFORMAT_JPEG && p.target_frame_size != p.init_frame_size) {
        s->set_framesize(s, p.target_frame_size);
      }
    }

    // delay(300): Dừng chương trình chờ 300 mili-giây (0.3 giây).
    // Vì sao gọi: Để mạch tạo xung (PLL) và tín hiệu VSYNC bên trong mắt camera kịp ổn định trước khi chụp.
    delay(300);

    // --- Bước 4: Tự chụp thử 1 tấm ảnh thật (Self-test) để kiểm chứng ---
    camera_fb_t * fb = NULL;
    for (int retry = 0; retry < 4; retry++) {
      fb = esp_camera_fb_get(); // Thử chụp 1 tấm
      if (fb) {
        break; // Có ảnh rồi thì thoát vòng lặp
      }
      delay(100); // Chưa có ảnh thì chờ 0.1 giây rồi thử lại
    }

    if (fb) {
      size_t verified_bytes = fb->len;
      bool capture_ok = true;

      // Nếu phương án đang thử là ảnh thô (RGB565), test luôn hàm nén mềm frame2jpg xem có chạy tốt không
      if (fb->format != PIXFORMAT_JPEG) {
        uint8_t * test_jpg_buf = NULL;
        size_t test_jpg_len = 0;
        capture_ok = frame2jpg(fb, 80, &test_jpg_buf, &test_jpg_len);
        verified_bytes = test_jpg_len;
        if (test_jpg_buf) {
          free(test_jpg_buf); // Giải phóng ngay bộ nhớ ảnh test sau khi kiểm tra xong
          test_jpg_buf = NULL;
        }
      }

      // Trả lại bộ nhớ khung hình sau khi chụp thử
      esp_camera_fb_return(fb);
      fb = NULL;

      // Nếu chụp ngon lành và ảnh có dung lượng > 0 byte -> CHỐT PHƯƠNG ÁN NÀY!
      if (capture_ok && verified_bytes > 0) {
        Serial.printf("[CAMERA] Active profile: \"%s\" | Frame verified: %u bytes\n",
                      p.name, (unsigned)verified_bytes);
        Serial.setDebugOutput(false); // Tắt bớt log debug cho màn hình gọn gàng
        return true; // Báo thành công!
      }

      Serial.printf("[CAMERA_WARN] Profile \"%s\" Soft-JPEG verification failed.\n", p.name);
    } else {
      // Nếu thử 4 lần vẫn không chụp được -> gọi hàm đo tín hiệu 3 chân đồng bộ để kiểm tra dây cáp
      Serial.printf("[CAMERA_WARN] Profile \"%s\" live capture timed out.\n", p.name);
      logSyncPinDiagnostics();
    }

    // esp_camera_deinit(): Tắt hẳn camera và trả lại toàn bộ bộ nhớ trước khi quay vòng lặp thử phương án kế tiếp.
    // Vì sao gọi: Nếu không tắt sạch, lần gọi esp_camera_init() tiếp theo sẽ bị đụng độ tài nguyên và lỗi.
    esp_camera_deinit();
  }

  // Chạy hết 5 phương án mà vẫn không được -> báo lỗi nghiêm trọng và trả về false
  Serial.println("[CAMERA_ERROR] All camera initialization profiles failed!");
  Serial.setDebugOutput(false);
  return false;
}

// ============================================================================
// [KHỐI 5: HÀM KẾT NỐI WIFI - setupWiFi()]
// Chức năng: Kết nối ESP32 vào mạng WiFi đã cài trong config.h (hoặc wifi_secrets.h).
//            Nếu đợi quá 20 giây mà không vào được, nó sẽ tự động quét tất cả mạng WiFi 2.4GHz
//            xung quanh để chỉ ra lý do (sai tên, yếu sóng, hay phát nhầm sóng 5GHz), rồi khởi động lại.
// Khi chạy:
//   - Đang kết nối: In dấu chấm "....." mỗi 0.5 giây.
//   - Thành công: In ra địa chỉ IP của ESP32 và đường link xem video (vd: http://192.168.1.50:81/stream).
//   - Thất bại: Liệt kê danh sách các WiFi quét được, gợi ý cách sửa, rồi tự Reboot sau 5 giây.
// ============================================================================
void setupWiFi() {
  Serial.print("[WIFI] Connecting to network: ");
  Serial.println(WIFI_SSID);

  // WiFi.mode(WIFI_STA): Đặt ESP32 ở chế độ Station (trạm thu WiFi, giống như điện thoại/laptop).
  // Vì sao gọi: Để ESP32 đi kết nối vào cục phát WiFi (Router/Hotspot), không tự phát WiFi riêng.
  WiFi.mode(WIFI_STA);

  // WiFi.setSleep(false): Tắt chế độ ngủ tiết kiệm điện của chip WiFi.
  // Vì sao gọi: Khi phát video trực tiếp cần gửi dữ liệu liên tục; nếu để WiFi tự ngủ sẽ bị giật lag và rớt hình.
  WiFi.setSleep(false);

  // WiFi.begin(...): Bắt đầu gửi yêu cầu đăng nhập vào mạng WiFi bằng tên và mật khẩu.
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  // millis(): Trả về số mili-giây kể từ lúc bật nguồn. Dùng làm mốc bấm giờ để tính thời gian chờ.
  unsigned long startAttemptTime = millis();

  // Vòng lặp chờ: Chừng nào CHƯA kết nối được (WiFi.status() != WL_CONNECTED) VÀ chưa quá 20 giây
  while (WiFi.status() != WL_CONNECTED && (millis() - startAttemptTime < WIFI_TIMEOUT_MS)) {
    delay(500);        // Chờ 0.5 giây
    Serial.print("."); // In thêm 1 dấu chấm để người dùng biết máy vẫn đang chạy chứ không bị treo
  }

  // Kiểm tra lại: Nếu hết 20 giây mà vẫn chưa kết nối được WiFi
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("\n[WIFI_ERROR] WiFi connection failed or timed out!");
    Serial.println("[WIFI] Running diagnostic 2.4GHz scan...");

    // WiFi.scanNetworks(): Quét tất cả các mạng WiFi băng tần 2.4GHz ở gần đó và trả về số lượng mạng tìm thấy.
    // Vì sao gọi: Giúp kiểm tra xem mạng WiFi mục tiêu có thực sự xuất hiện không (lưu ý ESP32 không bắt được 5GHz).
    int n = WiFi.scanNetworks();
    if (n == 0) {
      Serial.println("[WIFI] No 2.4GHz networks found! Check ESP32 antenna.");
    } else {
      Serial.printf("[WIFI] Found %d networks nearby:\n", n);
      bool foundTarget = false;
      for (int i = 0; i < n; ++i) {
        // WiFi.SSID(i): Lấy tên của mạng WiFi thứ i.
        // WiFi.RSSI(i): Lấy độ mạnh tín hiệu (tính bằng dBm, số càng gần 0 sóng càng khỏe, vd -50 mạnh hơn -85).
        String ssid = WiFi.SSID(i);
        Serial.printf("  [%d] \"%s\" (Signal: %d dBm)\n", i + 1, ssid.c_str(), WiFi.RSSI(i));
        if (ssid == WIFI_SSID) {
          foundTarget = true; // Tìm thấy đúng tên mạng mình cần kết nối (có thể bị sai mật khẩu)
        }
      }
      if (!foundTarget) {
        // Nếu quét không thấy tên mạng -> nhắc người dùng bật chế độ 2.4GHz trên điện thoại/router
        Serial.printf("[WIFI_WARNING] Target \"%s\" was NOT FOUND in 2.4GHz scan!\n", WIFI_SSID);
        Serial.println("[TIP] Turn ON 'Maximize Compatibility' (iPhone) or set AP Band to 2.4GHz (Android).");
      }
    }
    Serial.println("[SYSTEM] Rebooting ESP32 in 5 seconds...");
    delay(5000);   // Đợi 5 giây cho người dùng kịp đọc thông báo lỗi
    ESP.restart(); // Tự khởi động lại toàn bộ chip ESP32 để thử lại từ đầu
  }

  // Nếu kết nối thành công -> in địa chỉ IP và đường dẫn xem video trực tiếp
  // WiFi.localIP(): Lấy địa chỉ IP mà bộ phát WiFi vừa cấp cho ESP32 (ví dụ: 192.168.1.105).
  Serial.println("\n[WIFI] Connected successfully!");
  Serial.print("[WIFI] IP Address: ");
  Serial.println(WiFi.localIP());
  Serial.printf("[WIFI] Stream Endpoint: http://%s:%d/stream\n", WiFi.localIP().toString().c_str(), STREAM_SERVER_PORT);
}

// ============================================================================
// [KHỐI 6: HÀM KHỞI ĐỘNG MÁY CHỦ WEB PHÁT VIDEO - startStreamServer()]
// Chức năng: Mở một máy chủ Web nhỏ ngay trên ESP32 ở cổng 81 và đăng ký đường dẫn "/stream".
//            Mỗi khi có yêu cầu truy cập "/stream", máy chủ sẽ tự động gọi hàm stream_handler().
// Khi chạy:
//   - Thành công: In "[SERVER] Server started successfully. Stream available at http://<IP>:81/stream".
//   - Thất bại: In báo lỗi và tự khởi động lại ESP32 sau 5 giây.
// ============================================================================
void startStreamServer() {
  // HTTPD_DEFAULT_CONFIG(): Tạo sẵn bảng cấu hình mặc định chuẩn của máy chủ Web ESP32.
  httpd_config_t config = HTTPD_DEFAULT_CONFIG();
  config.server_port = STREAM_SERVER_PORT;         // Đặt cổng hoạt động là 81 (từ config.h)
  config.ctrl_port   = STREAM_SERVER_PORT + 32688; // Cổng điều khiển nội bộ = 32769 (tránh trùng với máy chủ cổng 80 nếu có)
  config.lru_purge_enable = true;                  // Tự động đá kết nối cũ nhất bị treo ra ngoài nếu hết chỗ chứa kết nối mới

  // Khai báo "biển chỉ dẫn" đường dẫn URL:
  // Nếu ai đó gửi yêu cầu đọc (HTTP_GET) vào địa chỉ "/stream" -> giao cho hàm stream_handler xử lý!
  httpd_uri_t stream_uri = {
    .uri       = "/stream",
    .method    = HTTP_GET,
    .handler   = stream_handler,
    .user_ctx  = NULL
  };

  Serial.printf("[SERVER] Starting HTTP Stream Server on port %d...\n", config.server_port);

  // httpd_start(&stream_httpd, &config): Chính thức bật máy chủ Web lên.
  // Vì sao gọi: Để ESP32 bắt đầu lắng nghe các yêu cầu xem video gửi tới cổng 81.
  if (httpd_start(&stream_httpd, &config) == ESP_OK) {
    // httpd_register_uri_handler(...): Gắn đường dẫn "/stream" vừa tạo ở trên vào máy chủ Web.
    httpd_register_uri_handler(stream_httpd, &stream_uri);
    Serial.printf("[SERVER] Server started successfully. Stream available at http://%s:%d/stream\n",
                  WiFi.localIP().toString().c_str(), STREAM_SERVER_PORT);
  } else {
    // Nếu không bật được máy chủ Web -> báo lỗi và khởi động lại ESP32 sau 5 giây
    Serial.println("[SERVER_ERROR] Error starting HTTP stream server!");
    Serial.println("[SYSTEM] Rebooting ESP32 in 5 seconds...");
    delay(5000);
    ESP.restart();
  }
}

// ============================================================================
// [KHỐI 7: HÀM KHỞI ĐỘNG CHÍNH - setup()]
// Chức năng: Trong lập trình Arduino/ESP32, hàm setup() luôn chạy ĐẦU TIÊN và chỉ chạy
//            DUY NHẤT 1 LẦN khi cấp điện hoặc bấm nút Reset.
//            Thứ tự khởi động rất quan trọng:
//            (1) Bật Camera TRƯỚC -> (2) Kết nối WiFi -> (3) Mở Web Server -> (4) Mở loa UDP.
// Khi chạy: Lần lượt thực hiện 4 bước khởi động và in log quá trình lên Serial Monitor.
//           Khi xong xuôi sẽ in "=== Initialization Complete. System Running ===".
// ============================================================================
void setup() {
  // Serial.begin(115200): Mở cổng giao tiếp USB về máy tính với tốc độ 115.200 bit/giây.
  // Vì sao gọi: Để ta có thể đọc được tất cả các dòng chữ Serial.println/printf trên màn hình máy tính.
  Serial.begin(115200);
  Serial.setDebugOutput(false); // Tắt bớt tin nhắn hệ thống rườm rà lúc mới bật máy
  Serial.println("\n=== EcoZone AI ESP32-S3 Camera Server Starting ===");

  // Bước 1: Khởi động Camera TRƯỚC TIÊN!
  // Vì sao phải bật trước WiFi? Vì camera cần vùng nhớ DMA liền mạch, sạch sẽ;
  // nếu bật WiFi trước, WiFi sẽ chiếm rải rác bộ nhớ làm camera dễ bị lỗi không đủ chỗ.
  if (!initCamera()) {
    Serial.println("[CRITICAL] Camera initialization failed! Rebooting in 5 seconds...");
    delay(5000);
    ESP.restart(); // Nếu camera không chạy thì khởi động lại luôn để thử lại
  }

  // Bước 2: Kết nối vào mạng WiFi
  setupWiFi();

  // Bước 3: Bật máy chủ Web phát luồng video trực tiếp ở cổng 81
  startStreamServer();

  // Bước 4: udp.begin(UDP_PORT) - Mở cổng UDP 12345 để chuẩn bị phát loa thông báo IP
  udp.begin(UDP_PORT);

  Serial.println("=== Initialization Complete. System Running ===");
}

// ============================================================================
// [KHỐI 8: VÒNG LẶP CHÍNH CHẠY MÃI MÃI - loop()]
// Chức năng: Sau khi setup() chạy xong, hàm loop() sẽ lặp đi lặp lại liên tục không ngừng nghỉ.
//            Nó làm 2 việc nền (song song với việc phát video):
//            1. Canh chừng WiFi: nếu lỡ rớt mạng thì tự động kết nối lại.
//            2. Nếu mạng đang khỏe: cứ mỗi 2 giây lại phát loa UDP thông báo địa chỉ IP của mình
//               ("ECOZONE_CAM:<IP>") cho tất cả thiết bị trong cùng mạng WiFi nghe thấy.
// Khi chạy:
//   - Nếu mất WiFi: In "[WIFI_WARNING] WiFi lost connection!..." và tự kết nối lại.
//   - Nếu có WiFi: Raspberry Pi ở cùng mạng sẽ tự động bắt được tín hiệu "ECOZONE_CAM:192.168.x.x"
//     và tự kết nối vào luồng video mà không cần người dùng gõ tay địa chỉ IP!
// ============================================================================
void loop() {
  if (WiFi.status() != WL_CONNECTED) {
    // Trường hợp bị rớt mạng WiFi giữa chừng
    Serial.println("[WIFI_WARNING] WiFi lost connection! Attempting reconnection...");
    WiFi.reconnect(); // Thử kết nối lại vào mạng WiFi trước đó
    delay(5000);      // Chờ 5 giây để WiFi có thời gian kết nối lại trước khi kiểm tra tiếp
  } else {
    // Trường hợp WiFi đang kết nối ổn định:
    // Kiểm tra xem đã trôi qua hơn 2000 mili-giây (2 giây) kể từ lần phát loa trước chưa
    if (millis() - lastBroadcastTime > 2000) {
      // udp.beginPacket("255.255.255.255", UDP_PORT): Mở một gói tin phát quảng bá (Broadcast).
      // Địa chỉ đặc biệt "255.255.255.255" nghĩa là: "Gửi tới TẤT CẢ mọi máy trong cùng mạng WiFi này!"
      udp.beginPacket("255.255.255.255", UDP_PORT);
      udp.print("ECOZONE_CAM:");  // Ghi từ khóa nhận diện để Raspberry Pi biết đây là camera của EcoZone AI
      udp.print(WiFi.localIP());  // Ghi kèm địa chỉ IP hiện tại của ESP32 (VD: 192.168.1.50)
      udp.endPacket();            // Đóng gói và chính thức bấm nút gửi đi!
      lastBroadcastTime = millis(); // Lưu lại mốc thời gian vừa gửi để đếm tiếp 2 giây sau
    }
  }
  // delay(10): Cho CPU nghỉ ngơi 10 mili-giây ở cuối mỗi vòng lặp.
  // Vì sao gọi: Giúp chip đỡ tốn điện/nóng máy và tránh kích hoạt bộ chống treo (Watchdog).
  delay(10);
}
