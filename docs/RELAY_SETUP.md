# YoloUNO + Tasmota ESP32-C3 relay

Trạng thái 05/12/2026: gateway đã tích hợp hai board thật. YoloUNO mới chạy Smart Room 1.2.1 và DHT20/LCD thật, IP tại phiên thử 10.127.9.63. Tasmota YD-ESP32-C3-4IN4OUT ở 10.127.21.238, firmware 16.0.0.7. IP có thể đổi theo DHCP; cấu hình thật nằm trong gateway/config.json và không được đưa lên Git.

## Kết nối và điều khiển

Mac và hai board dùng cùng Wi-Fi. DHT20 I2C1, LCD I2C2, PIR D5-D6, LDR A0-A1 giữ trên YoloUNO. Không nối GPIO giữa hai board. Tasmota giữ firmware sẵn có; adapter dùng HTTP Commands chính thức, chỉ được thay đổi kênh `channel` trong cấu hình (phiên này OUT1). OUT2–OUT4 được đọc để đối chiếu, không được điều khiển trong lần thử.

Mẫu gateway/config.two-board.example.json có room và relay. Sao chép thông tin relay vào cấu hình riêng, điền URL thật, giữ token/password của room; không thay toàn bộ file cấu hình riêng bằng mẫu trống. Nếu Tasmota có WebPassword, điền webUser/webPassword trong cấu hình riêng. Không cấp firmware SmartRoom-room cho Tasmota: OTA worker của giao thức này bị loại khỏi luồng OTA Arduino.

Gateway ở http://127.0.0.1:8080 có thẻ relay riêng. MANUAL cho bật/tắt OUT1; Theo YoloUNO đồng bộ OUT1 theo trạng thái D13 đã xác nhận, gồm cả AUTO theo PIR và MANUAL trên YoloUNO. Theo YoloUNO chỉ bật được khi nguồn room đang kết nối và PIR đã ổn định; lúc nguồn stale, gateway yêu cầu OUT1 tắt nếu Tasmota còn truy cập được. Mất nguồn/đóng gateway không phải bảo đảm cắt relay: đây chưa phải hệ thống an toàn cho tải quan trọng. Sau restart gateway, chế độ relay mặc định MANUAL và không tự sửa đầu ra.

## Bằng chứng và giới hạn

- `relay-manual-test.json`: OUT1 OFF/ON/OFF qua adapter gateway, có ACK và đọc lại State, ba kênh khác giữ nguyên; sau test đã khôi phục trạng thái ban đầu.
- `two-board-follow-test.json`: lệnh tới YoloUNO rồi OUT1 được Tasmota xác nhận OFF/ON/OFF; thời gian host quan sát 2648.6/2238.3/2675.5 ms. Đây là ba lượt quan sát gồm polling, không phải độ trễ vật lý của tiếp điểm hay độ trễ cloud.
- `two-board-pir-live.jsonl`: bản ghi quan sát AUTO thật; chu kỳ bắt đầu khi đèn đã bật, có đoạn tự tắt, chưa phải phép đo đầy đủ cạnh PIR lên.
- Người dùng chưa thấy/nghe relay vật lý khi board chỉ cắm USB. Không lấy POWER1=ON làm bằng chứng tiếp điểm đã đóng.
- Sơ đồ chính hãng có đường logic 5V từ USB riêng với cuộn relay 5V-1; GPIO template hiện đúng OUT1–OUT4 là GPIO4–GPIO7. Cần cấp nguồn DC đúng ngõ/cực rồi kiểm tra tiếng relay/đèn báo. Board người dùng ghi DC 7–45V; nguồn có sẵn là 12VDC 2A. Hướng dẫn hãng trong repo ghi 9–24VDC; 12V thuộc cả hai dải, nhưng phải đối chiếu đúng phần cứng và cực trước khi cắm. Chưa nối tải vào cọc relay.
- Hiện để relay MANUAL/OUT1 OFF chờ xác định cực nguồn; room vẫn AUTO.
- Số đo board mới khác điều kiện model AI cũ; cảnh báo lệch baseline không được diễn giải thành lỗi phần cứng. Cần hiệu chuẩn lại sau khi cố định vị trí, không gán chỉ số đánh giá model cũ cho board mới.

Kiểm thử: `python3 tools/check_relay.py` (6 tests mô phỏng Tasmota, không điều khiển phần cứng); `python3 tools/check_offline.py` (7); `python3 tools/check.py` (4 HTTP loopback). Các kiểm thử này không thay chứng kiến relay vật lý.

Nguồn: [HTTP Commands](https://tasmota.github.io/docs/Commands/), [VCC-GND README](https://github.com/vcc-gnd/YD-ESP32-C3-4IN4OUT/blob/main/Readme.md), [schematic](https://github.com/vcc-gnd/YD-ESP32-C3-4IN4OUT/blob/main/YD-ESP32-C3-4IN4OUT-SCH.pdf).
