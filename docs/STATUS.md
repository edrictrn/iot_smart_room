# Trạng thái kiểm chứng Smart Room - 05/12/2026

Kiến trúc: một YoloUNO + Mac Python Gateway. Thiết bị cloud đang dùng: `SmartRoom-room`.

| Hạng mục | Trạng thái | Bằng chứng |
|---|---|---|
| DHT20 I2C1 | Đã đọc thật trong firmware chính | `evidence/room-serial.log`, 13/13 mẫu hợp lệ |
| Chu kỳ lấy mẫu | Trung bình 5000 ms; min 4998, max 5002 ms, 12 khoảng | Timestamp nhận Serial trên Mac; chưa phải phép đo bằng thiết bị thời gian chuyên dụng |
| Nhiệt độ / độ ẩm | 28.43-28.48 °C; 44.58-47.17 %RH trong phiên trên | `evidence/room-serial-samples.csv` |
| Wi-Fi và API board | Đã đọc thật từ Mac, đúng node `room` | `evidence/live-api-before-rewire.json` |
| Gateway lấy DHT20 thật | Đạt trước khi chuyển lại dây PIR/LDR | API cùng bootId với board; không dùng simulator |
| MANUAL trên gateway | Người dùng xác nhận D13 bật/tắt đúng hai chu kỳ; lần đầu có ACK timeout, giữ nguyên log để đối chiếu | `evidence/manual-real-acks.json` (có timeout), `evidence/manual-retest.json` và sự kiện SQLite; cần video |
| LCD | Đã phát hiện địa chỉ 0x21; người dùng thấy P đổi 0 sang 1 trên LCD | `evidence/room-final-serial.log`; chờ ảnh LCD thực |
| PIR AUTO | Đã ghi PIR lên 1 và LED bật ở AUTO; đã ghi tự tắt sau 29.998 giây từ cạnh PIR xuống 0 | `evidence/room-final-serial.log`, `evidence/room-auto-hold.log`; 1 phép đo giữ đèn, còn cần video |
| LDR | Đã thử che/mở: che 1974-1993 ADC; mở 3635-3658 ADC | `evidence/ldr-covered.json`, `evidence/ldr-uncovered.json`; ADC tương đối, không phải lux |
| Web trực tiếp trên YoloUNO | API hoạt động; chờ xác nhận trang và điều khiển qua trình duyệt | Đăng nhập room bằng LAN_PASSWORD trong cấu hình riêng |
| CoreIOT telemetry / RPC / alarm / notification | Đã chạy thật, alarm tạo và tự đóng | Ảnh dashboard, alarm, Web notification và log RPC trong `evidence/` |
| AI | Đã train/evaluate baseline và suy luận cloud thật | `AI_OTA.md`, dataset, model, ảnh AI cloud |
| OTA | Đã nâng 1.2.0→1.2.1 qua mạng, cloud UPDATED | Binary không nhúng secrets; bootId đổi, DHT20 và điều khiển sau OTA đạt |

## Bằng chứng và nguồn

- Đề chính thức: `Project_Annoucement_IoT.pdf`, ngày 27/10/2026, trang 1-4; bảng công nghệ trang 2, cách tính điểm và bài nộp trang 3.
- Mẫu: `IoTReport_Template.docx`. File `The Scoring Criteria (Rubrics).pdf` là bảng đánh giá poster/thuyết trình khác; không dùng thay bảng mã T01-T15 của đề IoT.
- Log thực được giữ nguyên. Log kiểm thử mô phỏng có nhãn riêng.
- Thông số board trên công cụ build là preset DevKitC; không phải phép đo dung lượng flash thật của YoloUNO.

## Phần cần hoàn tất trước khi nộp

1. Quay video 5-10 phút và ảnh mạch/LCD; kiểm tra web trực tiếp trên board bằng trình duyệt.
2. Các bước CoreIOT, AI và OTA đã chạy và có ảnh/log; quay lại trong video liên tục.
3. Điền mã lớp, mã nhóm, thành viên/MSSV/email, phân công đúng thực tế, tỷ lệ tổng 100%.
4. Điền link GitHub, video và dashboard; cấp quyền giảng viên nếu cần. Không tạo lịch sử đóng góp giả.
5. Chốt bảng tự chấm theo bằng chứng. Xuất `[ClassCode]_[GroupCode]_IoTReport.pdf` sau khi điền thông tin nhóm.
