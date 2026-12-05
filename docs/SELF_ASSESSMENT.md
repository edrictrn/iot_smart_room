# Bảng tự chấm theo mã công nghệ

Nguồn: đề IoT ngày 27/10/2026, §3.1-3.4, trang 2-3. Trạng thái tại 05/12/2026; điểm tối đa của mã không đồng nghĩa điểm đã đạt.

| Mã | Công nghệ | Điểm tối đa | Trạng thái | Minh chứng / còn thiếu |
|---|---|---:|---|---|
| T01 | I2C trên Tasmota | 0.5 | Không yêu cầu điểm | Arduino DHT20 không phải Tasmota |
| T02 | Modbus RS485 | 1.0 | Không triển khai | Không có RS485 |
| T03 | Cảm biến qua BLE | 1.5 | Không triển khai | Không có BLE |
| T04 | TinyML trên board | 1.0 | Không triển khai | Ưu tiên demo cơ bản |
| T05 | Thu thập, train, xuất TinyML | 1.0 | Không triển khai | Công cụ AI gateway không tự đáp ứng TinyML |
| T06 | ESP-NOW | 1.5 | Không triển khai | Node dùng Wi-Fi HTTP |
| T07 | Web trên thiết bị | 1.0 | Một phần, chờ demo trình duyệt | Firmware/API thật; chờ ảnh trang, điều khiển và LED vật lý |
| T08 | PC gateway nối CoreIOT hai chiều | 1.0 | Đã chạy thật | Latest telemetry và 5 RPC dashboard có ACK; `coreiot-rpc-after-111.json` |
| T09 | AI trên gateway gửi kết quả | 1.0 | Đã chạy baseline thống kê | Train 30/validation 20/test 18 thật; cloud có anomaly/score/model; không phải TinyML, cần giảng viên xác nhận mô hình đáp ứng T09 |
| T10 | Giao diện gateway giám sát/điều khiển | 1.0 | Đã chạy thật | Ảnh gateway, ACK board, người dùng xác nhận D13; video còn thiếu |
| T11 | Template, dashboard giám sát/điều khiển từ xa | 1.0 | Đã chạy thật | Template từ dashboard LAB1 của tài khoản; dashboard Smart Room riêng và 5 RPC đạt |
| T12 | RuleChain thông minh | 1.0 | Đã chạy thật | Profile riêng, lọc telemetry, tạo/đóng alarm thật; demo >28/≤27.5 °C |
| T13 | Thông báo khi vượt ngưỡng | 0.5 | Đã chạy thật | Web notification lúc 10:57 ngày 05/12/2026; alarm tự đóng |
| T14 | OTA firmware | 2.0 | Đã chạy thật | CoreIOT → gateway → Wi-Fi YoloUNO 1.2.0→1.2.1; SHA-256, bootId mới, UPDATED; USB chỉ bootstrap |
| T15 | Cloud IoT Gateway đồng bộ local gateway | 2.0 | Không triển khai | HTTP Device API thông thường không tự đáp ứng T15 |

## Mã nâng cao

| Mã | Công nghệ | Điểm tối đa | Trạng thái |
|---|---|---:|---|
| N01 | Trợ lý LLM | 1.0 | Không triển khai |
| N02 | Voice/audio | 1.0 | Không triển khai |
| N03 | LVGL | 1.0 | Không triển khai |
| N04 | AI trên GPU thiết bị | 1.0 | Không triển khai |
| N05 | Ứng dụng di động riêng | 1.0 | Không triển khai |
| N06 | Dashboard riêng phát hiện và ghi sự kiện | 1.0 | Có UI và event log; chưa yêu cầu điểm khi chưa có demo phát hiện/ghi sự kiện thật |
| N07 | ThingsBoard tự triển khai | 1.0 | Không triển khai |

Các mã đã có demo thật T08 + T10 + T11 + T12 + T13 + T14 có trọng số tối đa 6.5. T09 bổ sung tối đa 1.0 nếu giảng viên chấp nhận baseline thống kê là mô hình AI; T07 còn thiếu demo trình duyệt trực tiếp. Hiện chưa tự nhận trọn điểm cho mã nào còn thiếu kiểm tra. Tổng = min(8, tổng công nghệ) + báo cáo (tối đa 2) + min(1, nâng cao), giới hạn 10. Điểm cuối cùng do giảng viên đánh giá.

T01 không được suy ra từ việc DHT20 dùng I2C; T15 không được suy ra từ việc gateway gửi HTTP lên một device cloud. Đề yêu cầu nhiều thiết bị hoạt động cùng nhau; kiến trúc hiện có một board và một Mac, cần xác nhận cách tính thiết bị với giảng viên nếu lớp yêu cầu nhiều node nhúng.
