# Smart Room Monitoring & Automation

Đồ án môn Internet of Things, HCMUT. Một YoloUNO đo môi trường theo chu kỳ 5 giây và dùng PIR để bật LED trong chế độ AUTO. Python Gateway thu thập dữ liệu từ YoloUNO, điều khiển theo xác nhận của ESP32 và chuyển dữ liệu lên CoreIOT qua HTTPS. Kiến trúc dùng YoloUNO → Mac chạy Python Gateway → CoreIOT. Bài tập yêu cầu nhiều thiết bị phối hợp. Phương án dùng YoloUNO và máy tính làm hai thiết bị thực hiện hai vai trò. Xác nhận với giảng viên xem lớp có yêu cầu riêng về số lượng node nhúng hay không.

## 1. Kiểm tra USB trước, sau đó đấu dây

Cắm YoloUNO bằng cáp USB truyền dữ liệu. Chạy `ls /dev/cu.*` trên Mac trước và sau khi cắm. Chọn cổng mới xuất hiện, thường là `/dev/cu.usbmodem…` hoặc `/dev/cu.usbserial…`. Nếu chưa có cảm biến, bạn vẫn có thể kiểm tra nạp firmware và log `BOOT node=room` qua USB. DHT20 chưa gắn sẽ cho `valid=0`, đó là trạng thái dự kiến.

| Kết nối | YoloUNO |
|---|---|
| DHT20 | Cổng đỏ I2C1: SDA → GPIO11, SCL → GPIO12, địa chỉ `0x38`, nguồn và GND theo giắc module |
| LDR | Module cắm cổng analog A0-A1, tín hiệu A0 → GPIO1 |
| PIR | Cổng digital D5-D6, tín hiệu D5 → GPIO8 |
| Đèn phòng hiện tại | Module 4 LED RGB WS2812 cắm D3–D4, dữ liệu D3 → GPIO6; firmware 1.3.1 |
| LCD1602 | I2C2, chung SDA11/SCL12 với DHT20; tự dò 0x21/0x27/0x3F |

Xác nhận sơ đồ pin đúng phiên bản board và module trước khi cấp nguồn. Tên cổng in trên board có thể khác số GPIO. Với PIR, kiểm tra mức OUT tương thích 3,3 V và thời gian ổn định theo model. Cầu chia LDR dùng nguồn 3,3 V để giới hạn điện áp tại ADC, giá trị là ADC thô theo thang 0–4095.

## 2. Firmware và USB

Nếu Mac đã cài PlatformIO qua VS Code nhưng Terminal chưa nhận lệnh `pio`, dùng executable `$HOME/.platformio/penv/bin/pio` thay cho `pio`. Dự án dùng platform Espressif32 8.0.0 (Arduino 3.3.12). Preset ESP32-S3 DevKitC trong file build nhắm ESP32-S3, native USB CDC và phân vùng OTA nằm trong 4 MB đầu. Kiểm tra đúng cấu hình flash của kit trước khi nạp. Firmware duy nhất dùng môi trường `room`.

```bash
cd firmware
cp include/config.example.h include/config.h
# Điền Wi-Fi 2.4 GHz và LAN_PASSWORD (ít nhất 8 ký tự).
pio run -e room
pio device list
pio run -e room -t upload --upload-port /dev/cu.usbmodemXXXX
pio device monitor --port /dev/cu.usbmodemXXXX --baud 115200
```

Sau khi nạp, ghi IP của YoloUNO từ log `LAN http://…`. Nên giữ IP bằng DHCP reservation. Nếu không thấy cổng USB, kiểm tra dây truyền dữ liệu và thủ tục BOOT/RESET của kit. Mặc định PIR ổn định 60 giây. Đèn giữ 30 giây kể từ lần chuyển động cuối. Cả hai thời gian có thể sửa trong `include/config.h`.

DHT20 dùng I²C 100 kHz theo chương trình test đã chạy thành công trên I2C1. Firmware đọc mỗi 5 giây, kiểm tra trạng thái busy/calibrated và CRC của khung 7 byte. Khi đọc lỗi, `dhtValid=false`, `temperature` và `humidity` trả về `null` trong API. Log thành công có dạng `SAMPLE seq=1 sensor=DHT20 valid=1 temp=… humidity=… adc=…`. Nếu có `no_response_at_0x38`, kiểm tra giắc DHT20 ở I2C1. Có thể đổi `DHT20_SDA` và `DHT20_SCL` trong `include/config.h` nếu đổi cổng.

Trên cùng Wi-Fi, mở IP node trong trình duyệt, đăng nhập tên `room` và mật khẩu LAN của node. Trang node room đổi AUTO/MANUAL và điều khiển LED. Firmware vẫn xử lý đèn khi gateway hoặc Internet mất kết nối.

## 3. Gateway

Python 3.10+ dùng thư viện chuẩn. Quay lại thư mục gốc dự án.

```bash
cp gateway/config.example.json gateway/config.json
# Thay IP và mật khẩu LAN ở mục `nodes.room`.
python3 gateway/app.py
```

Mở `http://127.0.0.1:8080`. Mặc định dashboard chỉ mở trên máy PC gateway. Giữ các node HTTP trong mạng lab tin cậy và dùng HTTPS cho CoreIOT. Dashboard PC hiển thị kết nối, số đo, lệnh điều khiển và nhật ký. Link CSV xuất các mẫu DHT hợp lệ, đã loại trùng theo node, lần boot và số thứ tự mẫu. Khi node ngoại tuyến, gateway không xếp hàng lệnh điều khiển và sẽ đồng bộ trạng thái hiện tại sau khi kết nối lại.

## 4. CoreIOT, AI và OTA

- CoreIOT Dashboard, RuleChain, thông báo và OTA. [Hướng dẫn cấu hình](coreiot/README.md)
- Train mô hình bất thường sau khi có dữ liệu thật. Xuất CSV từ gateway và gán `split=train` hoặc `split=validation` cho các phiên bình thường, `label=normal`. Dùng phiên đo độc lập cho `split=test`, gán nhãn theo thao tác thí nghiệm đã ghi là `normal` hoặc `anomaly`. Không gán nhãn bằng đầu ra mô hình.
- Chạy `python3 ai/train.py samples.csv --node room --output ai/model.json`. Đặt `modelPath` trong cấu hình gateway thành đường dẫn file và `modelNode` trùng node đã train. Gateway gửi `anomalyScore` và `anomaly` lên CoreIOT. Nên lưu các phiên dài hơn mức tối thiểu và thử bất thường ở ánh sáng, nhiệt độ hoặc độ ẩm.
- Wi-Fi, mật khẩu LAN, access token và CSV đo thật để ngoài repository công khai. Cấu hình mẫu để trống bí mật.

## 5. Demo không cần kit

Nếu muốn kiểm thử giao diện trước khi có phần cứng, mở hai Terminal tại thư mục dự án.

```bash
python3 tools/simulate.py
```

Chạy lệnh gateway mà chương trình in ra ở Terminal thứ hai, rồi mở `http://127.0.0.1:8080`. Dữ liệu và trạng thái demo là mô phỏng. Chạy `python3 tools/check_offline.py` để kiểm tra logic gateway không mở socket, hoặc `python3 tools/check.py` để kiểm thử HTTP loopback trên máy cho phép mở cổng.

## 6. Báo cáo, minh chứng và nộp bài

- [Kịch bản demo và checklist](docs/DEMO.md)
- [Bảng ghi số đo](docs/measurements.csv)
- Dùng mẫu báo cáo của môn để điền mã lớp, mã nhóm, phân công, link repository và video. Khi nộp, xuất `[ClassCode]_[GroupCode]_IoTReport.pdf`. Giữ báo cáo đúng trạng thái đã kiểm chứng và đính kèm bằng chứng cho từng mã tự chấm.
- Tạo repository của nhóm trên GitHub. Mỗi thành viên commit phần mình đã kiểm tra và chỉnh sửa. Cấp quyền giảng viên nếu repository riêng tư.

## 7. Tiến độ demo và công cụ bằng chứng

Xem [trạng thái đã kiểm chứng](docs/STATUS.md), [bảng tự chấm T01-T15/N01-N07](docs/SELF_ASSESSMENT.md) và [kịch bản demo](docs/DEMO.md). DHT20 đã đọc thật trong firmware chính; các mục cloud chỉ được đánh dấu đạt sau khi thử trên tenant.

Cắm dây khi đã rút USB: DHT20 → I2C1, LCD → I2C2, PIR → D5-D6, LDR → A0-A1. Các cổng I2C đỏ dùng chung bus; không cắm PIR digital hoặc LDR analog vào đó. Firmware 1.2.1 hiển thị nhiệt độ/ẩm và trạng thái đèn trên LCD nếu tìm thấy module. `L` là đèn, `P` là PIR; `P:--` là giai đoạn ổn định ban đầu. AUTO dùng PIR, LDR hiện dùng để theo dõi ánh sáng.

Từ gốc dự án, lưu Serial thật bằng Python của PlatformIO (có pyserial):

```bash
~/.platformio/penv/bin/python tools/capture_serial.py --port /dev/cu.usbmodem2101 --seconds 65
python3 tools/verify_live.py
# Lệnh dưới chuyển MANUAL, bật/tắt LED demo rồi trả AUTO:
python3 tools/verify_live.py --control
node tools/check_rules.js
```

`verify_live.py` lưu ACK từ API; cần quay LED vật lý để xác nhận đèn sáng thật. Timestamp Serial là thời điểm Mac nhận dòng log. Gateway ghi `cloud_telemetry` khi HTTP upload được server chấp nhận; vẫn cần kiểm tra Latest telemetry/dashboard để xác nhận dữ liệu được lưu và hiển thị. Chỉ chạy một chương trình chiếm cổng Serial tại một thời điểm.

## 8. Kết quả AI và OTA đã chạy thật (05/12/2026)

Phiên AI đầu tiên dùng `ai/model.json`: mô hình baseline thống kê học từ 30 mẫu bình thường, chọn ngưỡng bằng 20 mẫu validation, kiểm tra trên 9 mẫu bình thường và 9 mẫu che LDR giữ riêng. Kết quả phiên demo: TP=9, TN=9, FP=0, FN=0. Đây là tập nhỏ trong một phòng; không suy ra độ chính xác tổng quát. Suy luận trực tiếp `anomaly=false → true → false` đã được lưu trên gateway và CoreIOT; xem [bằng chứng AI/OTA](docs/AI_OTA.md).

YoloUNO đã nâng qua mạng từ 1.2.0 lên 1.2.1. Bản bootstrap được nạp USB để lưu cấu hình Wi-Fi/LAN vào NVS; gói 1.2.1 tải từ CoreIOT không nhúng các mật khẩu này. Gateway và ESP32 kiểm tra SHA-256, sau reboot đổi bootId, vẫn đọc DHT20 hợp lệ; cloud đã hiện `fw_state=UPDATED`. Bốn lệnh điều khiển sau OTA đều có ACK và đã trả AUTO. Giữ USB làm nguồn không có nghĩa là nạp qua USB.

Build gói tiếp theo bằng `python3 tools/build_ota_payload.py --version 1.2.2 --pio /đường/dẫn/pio --output /thư/mục/gói`. Công cụ tạm bỏ secrets khi build, khôi phục cấu hình riêng và quét binary. Chỉ dùng gói này với board đã provision NVS. Không nạp lại USB để chứng minh OTA.

## 9. GitHub và cấu hình trên máy mới

Repository: https://github.com/edrictrn/iot_smart_room

Wi-Fi/password/token, SQLite, file build và model runtime không nằm trong Git. Sau khi clone, tạo `firmware/include/config.h` từ `config.example.h` và `gateway/config.json` từ `config.example.json`, rồi điền cấu hình riêng. Chạy gateway từ thư mục gốc dự án. Với model, có thể dùng `ai/model.demo.json` để tham khảo phiên thử cũ; nên thu baseline tại vị trí quay bằng `python3 ai/calibrate.py` theo [hướng dẫn hiệu chuẩn](ai/README.md).

Sau khi đổi ánh sáng/vị trí, model đang chạy đã được hiệu chuẩn lại với 30 mẫu train + 20 validation mới (mã `normal-baseline-20261205T043401Z`). Dữ liệu và model lịch sử nằm trong `docs/evidence/ai-calibration/`. Kết quả test 18/18 trước đó thuộc model cũ; chưa dùng làm kết quả đánh giá model mới. Chỉ clone/push mã nguồn không tự cấu hình Wi-Fi hay khởi động gateway trên máy khác. Các bản Word/PDF cũ được giữ cục bộ, chờ hoàn thiện báo cáo và thông tin nhóm.

## 10. Node relay ESP32-C3 bổ sung

Gateway hỗ trợ thêm YD-ESP32-C3-4IN4OUT chạy Tasmota bên cạnh YoloUNO, dùng mẫu `gateway/config.two-board.example.json`. Có MANUAL OUT1 hoặc Theo YoloUNO (đồng bộ theo D13/PIR), không cần nối GPIO giữa các board. Đã kiểm tra luồng phần mềm trên hai board thật; relay vật lý đang chờ cấp nguồn DC đúng ngõ/cực vì USB chỉ đang chạy phần logic. Xem [hướng dẫn và trạng thái kiểm chứng relay](docs/RELAY_SETUP.md). Phần một-board và bằng chứng trước đó là phiên ban đầu; board YoloUNO mới được nạp lại 1.2.1 bằng USB trong phiên tích hợp này, không tính lần nạp đó là OTA.

### LED ngoài D3–D4 (phiên hiện tại)

Ảnh module thực tế xác nhận loại 4 LED RGB WS2812. Firmware 1.3.1 dùng Adafruit NeoPixel để gửi dữ liệu 800 kHz tại D3/GPIO6: bật cả 4 LED màu trắng với độ sáng 32/255, tắt bằng cách gửi màu đen. Bản 1.3.0 trước đó dùng digitalWrite cho LED đơn nên không phù hợp module này; bằng chứng không sáng được giữ nguyên. PIR giữ D5–D6, LDR giữ A0–A1. MANUAL và AUTO vẫn dùng cùng lệnh `setMode`/`setLed`. OUT1 để trống, đường điều khiển trực tiếp relay trong firmware đang tắt. OTA tự động trên gateway đã bật lại, kèm kiểm tra chỉ nhận phiên bản x.y.z mới hơn phiên bản đang chạy. Gói cloud cũ hơn bị bỏ qua; gán SmartRoom-room 1.3.2 để nâng cấp. Các bằng chứng D13 ở phiên trước được giữ nguyên theo thời điểm đo.

Module và giao thức: [OhStem 4 LED RGB WS2812](https://ohstem.vn/san-pham/module-4-led-rgb/). Không dùng cấp HIGH/LOW đơn thuần để điều khiển module RGB này.

## 11. Trợ lý LLM và micro MacBook

Đã tích hợp Qwen3 0.6B chạy cục bộ bằng Ollama. Web Gateway có ô chat, nút micro tiếng Việt và tùy chọn đọc phản hồi. Đã kiểm tra LLM thật đọc số đo, bật/tắt 4 LED và chuyển AUTO với ACK/readback; người dùng thấy LED bật/tắt đúng. Giọng nói qua micro thật còn chờ xác nhận riêng. Hướng dẫn và giới hạn: [ASSISTANT.md](docs/ASSISTANT.md). Không cần thêm linh kiện hay nạp firmware cho tính năng này.

Trợ lý có gói widget CoreIOT trong `coreiot/assistant-widget/`, dùng RPC `assistantChat`/`assistantStatus` tới SmartRoom-room. Chọn Target device đúng, nhập bundle vào Widgets library rồi thêm vào dashboard. Người dùng đang tự nhập; chưa đánh dấu đường dashboard trợ lý đạt trước khi thử.

### Cấu hình OTA hiện tại — 07/12/2026

Đã OTA thật lên 1.3.2 trên YoloUNO tại http://10.127.8.149. Gói đã gán trên CoreIOT có Title `Update`; cấu hình riêng gateway hiện dùng firmwareTitle=`Update` cho khớp. Gateway nhận Title chính `Update` và hai tên cũ `SmartRoom-room`, `Smart_Room Update` qua `firmwareTitleAliases`; tải binary bằng đúng Title được gán. Gói khác tên bị ghi log và bỏ qua. Phiên bản phải mới hơn bản đang chạy. Tên file binary không bắt buộc giống Title; phải kiểm tra đúng checksum. Xem STATUS.md để đối chiếu log UPDATED thật.
