// ============================================================================
// FILE: wifi_secrets.example.h
// MỤC ĐÍCH: File mẫu để lưu tên WiFi và mật khẩu WiFi của bạn một cách an toàn.
//
// TẠI SAO PHẢI TÁCH RA FILE RIÊNG?
// - KHÔNG nên để lộ mật khẩu WiFi thật.
// - File mẫu này chỉ chứa chữ giả ("YOUR_WIFI_SSID"). Khi sử dụng thật, bạn sẽ
//   tạo một bản sao tên là "wifi_secrets.h" và điền WiFi thật vào đó.
//   (File "wifi_secrets.h" đã được ẩn trong .gitignore để không bị tải lên mạng).
// ============================================================================

// [KHỐI CODE: Bảo vệ chống nạp trùng file (Include Guard)]
// Chức năng: Giống như dán nhãn "đã đọc rồi" lên tệp này. Nếu nhiều file khác nhau
// cùng gọi tệp này, trình biên dịch sẽ chỉ đọc đúng 1 lần duy nhất để tránh báo lỗi trùng tên.
// - #ifndef WIFI_SECRETS_H : "Nếu tên WIFI_SECRETS_H chưa được đánh dấu..."
// - #define WIFI_SECRETS_H : "...thì đánh dấu ngay bây giờ và đọc phần code bên dưới."
#ifndef WIFI_SECRETS_H
#define WIFI_SECRETS_H

// [KHỐI CODE: Khai báo thông tin đăng nhập WiFi]
// Chức năng: Tạo 2 "từ khóa thay thế" (macro) để phần code chính lấy dùng khi kết nối mạng.
// Khi biên dịch: Mọi chỗ ghi WIFI_SSID sẽ tự động biến thành tên WiFi, và WIFI_PASSWORD thành mật khẩu.
#define WIFI_SSID "YOUR_WIFI_SSID"         // Thay bằng tên mạng WiFi 2.4GHz nhà bạn (nhớ giữ dấu ngoặc kép)
#define WIFI_PASSWORD "YOUR_WIFI_PASSWORD" // Thay bằng mật khẩu WiFi tương ứng

// Kết thúc khối bảo vệ chống nạp trùng file (#ifndef ở trên)
#endif
