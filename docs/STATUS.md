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

## Bổ sung node relay (phiên sau)

Đã chuyển sang YoloUNO mới + ESP32-C3 Tasmota + Mac Gateway. YoloUNO mới đọc DHT20 thật; firmware mô phỏng trước khi nạp được lưu rõ nhãn riêng. Adapter OUT1 có ACK/readback và ba lượt đồng bộ D13 qua gateway đạt. Chưa xác nhận relay vật lý đóng/ngắt: người dùng chỉ cắm USB, chưa nghe/thấy OUT1 hoạt động; đang xác định nguồn DC 12V 2A và cực cổng DC 7–45V của board. Đầu ra hiện MANUAL/OFF. Hướng dẫn và bằng chứng: `RELAY_SETUP.md`; báo cáo Word/PDF chưa cập nhật theo yêu cầu làm sau của người dùng.

## LED ngoài D3–D4, firmware 1.3.0

Đã build room thành công và nạp qua OTA LAN vào YoloUNO mới. GPIO6 (D3) là đầu ra đèn, API báo ledPin=6, relayDirectEnabled=false. Hai chu kỳ MANUAL có ACK và readback đổi đúng; Serial ghi PIR lên 1 và LED state=1 mode=AUTO. Tuy nhiên người dùng xác nhận LED ngoài chưa sáng ở cả MANUAL lẫn AUTO: kiểm thử vật lý chưa đạt, đang chờ kiểm tra dây/giắc/module. Không coi ACK là bằng chứng LED đã sáng. Gateway OTA tự động tạm tắt để gói cloud 1.2.1 không ghi đè firmware mới; chưa cập nhật nhãn dashboard đang triển khai trên cloud. OUT1 để trống, không điều khiển trong phiên này.

## Xác định lại module LED qua IMG_2339.JPG

Module hiện tại là 4 LED RGB WS2812, không phải LED đơn trong ảnh trước. Bản 1.3.1 đã build room thành công, thêm Adafruit NeoPixel 1.15.6, điều khiển 4 pixel GRB/800kHz ở GPIO6, độ sáng 32/255, trắng khi bật và đen khi tắt. Các ghi nhận GPIO ACK nhưng module không sáng ở bản 1.3.0 vẫn là thất bại vật lý, không xóa hoặc đổi nhãn thành đạt. Đang nạp và chờ xác nhận ánh sáng thật trên module.

Người dùng đã xác nhận “Cả 4 LED đã sáng” sau khi nạp 1.3.1. Serial báo `LIGHT driver=WS2812 pin=6 count=4 brightness=32`, LCD phát hiện 0x21, DHT20 valid=1 ~22.4°C/39.2%RH. API đọc lại đúng phiên bản/loại/số LED và hai chu kỳ MANUAL. AUTO đang kiểm tra riêng; chưa đánh dấu đạt trước khi có quan sát PIR/tự tắt.

AUTO trên API thật đã ghi được chuyển động 0→1, LED 0→1, sau PIR xuống 0 đèn giữ sáng rồi về 0 sau khoảng 30 giây. Đã ghi thêm một chu kỳ PIR lên/xuống tiếp theo. Xác nhận nhìn trực tiếp AUTO của người dùng vẫn đang chờ; xác nhận nhìn trực tiếp cả 4 LED sáng ở MANUAL đã có. Firmware cuối để AUTO, OUT1 không tham gia.

Người dùng xác nhận AUTO trên module RGB: “Bật rồi tự tắt đúng”. Cả MANUAL và AUTO của 4 LED RGB trên firmware 1.3.1 đã được kiểm tra thực tế.

## Bật lại OTA tự động

Gateway otaEnabled=true, thêm kiểm tra chỉ cài bản x.y.z mới hơn phiên bản đang chạy; không tự nạp lùi. Kiểm thử 8 offline + 4 integration đạt, gồm 8 trường hợp so sánh phiên bản. Tại lúc bật lại, CoreIOT còn gán 1.2.1 và Yolo đang chạy 1.3.1; gateway sẽ bỏ qua gói cũ. File gói 1.3.2 đã build riêng, chưa được gán trên cloud trong bước này.

## N01 LLM / N02 Voice

Ollama và Qwen3 0.6B đã tải/chạy thật trên Mac. Trợ lý trên Gateway phân tích ý định tiếng Việt, lấy số đo thật, chỉ điều khiển 4 LED Yolo với ACK/readback. Thử thật 6/6 yêu cầu đạt, người dùng xác nhận LED bật/tắt. Ô chat kiểm tra trên trình duyệt đạt. Model nhỏ có giới hạn ngôn ngữ; có chặn phủ định/trích dẫn/hẹn giờ/relay. Đã thêm micro và đọc phản hồi, chưa xác nhận lời nói thật/âm thanh: N02 đang chờ kiểm tra. Xem ASSISTANT.md.

## OTA thật trên board mới — 07/12/2026

Gateway đã đổi room URL sang http://10.127.8.149. Gói cloud có Title `Update`, Version `1.3.2`; đã tải và xác minh SHA-256 khớp binary 1.3.2 đã build. Sửa cấu hình riêng firmwareTitle từ SmartRoom-room sang Update để khớp gói đang được gán. Lượt OTA thật ghi DOWNLOADING → VERIFIED → UPDATING → UPDATED; board đổi 1.3.1→1.3.2, bootId 1411465078→3464673194, DHT20 valid, về AUTO sau reboot. Cloud client attribute xác nhận current_fw_version=1.3.2. Bằng chứng: evidence/ota-new-board-20261207.json và evidence/ota-new-board-cloud-20261207.json. Các gói sau trên máy hiện tại phải có Title Update và phiên bản x.y.z mới hơn; không tự nạp lùi.

## Chuẩn bị quay lại OTA — 07/12/2026

Theo yêu cầu người dùng, đã nạp lại 1.3.1 bằng USB tại /dev/cu.usbmodem2101, flash hash verified; board bootId=730420990, DHT20 valid. Đồng bộ current_fw_version=1.3.1 và fw_state=IDLE lên CoreIOT theo số đo/API thật. Gateway vẫn chạy, otaEnabled=false tạm thời để giữ board ở 1.3.1; khi người dùng sẵn sàng quay mới bật OTA lại để gói Update 1.3.2 đã gán được cài. Bản 1.3.1 USB là build hiện tại có thêm log IP/Wi-Fi định kỳ, không phải minh chứng OTA hạ phiên bản.

### OTA title alias fix — 07/12/2026 15:15

Gateway nhận Update và hai tên gói cũ qua allowlist firmwareTitleAliases; dùng Title được gán để tải đúng payload, vẫn chặn downgrade và xác minh SHA-256. 11 offline + 4 integration tests pass. OTA thật: 1.3.1 bootId 730420990 → 1.3.2 bootId 1921802263; DHT20 hợp lệ, AUTO, cloud current_fw_version=1.3.2, log UPDATED lúc 15:15:06. Bằng chứng: docs/evidence/ota-title-fix-20261207.json và ota-title-fix-cloud-20261207.json. OTA tiếp tục bật.
