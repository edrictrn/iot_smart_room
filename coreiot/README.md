# Cấu hình CoreIOT

Các bước dưới đây dùng một device profile và một alias cho YoloUNO. Tên mục có thể khác theo tenant. Ba file JavaScript trong thư mục này là script cho từng rule node.

## 1. Profile và thiết bị

1. Đăng nhập cổng CoreIOT của lớp. Tạo thiết bị thử riêng trong tenant nhóm.
2. Tạo profile `Smart Room Node` với transport mặc định. Tạo một device `SmartRoom-room` dùng profile này.
3. Chép Access Token của thiết bị vào `gateway/config.json` ở mục `nodes.room.cloudToken`. `coreiotUrl` là URL gốc HTTPS của tenant.
4. Kiểm tra trang Latest telemetry. Thiết bị phải hiện đúng `nodeId`, `nodeOnline` và `sampleSeq` tăng. Nếu chỉ thấy trạng thái, kiểm tra `dhtValid` và log USB. Số 0 không được dùng thay lỗi DHT.
5. Nếu gateway báo HTTP 401 hoặc 403, kiểm tra token và quyền tenant. Nếu toàn bộ `/api/v1` trả 404, kiểm tra URL gốc và HTTP transport với giảng viên trước khi chấm thử RPC hay OTA.

## 2. Dashboard và RPC

Tạo dashboard `Smart Room`. Tạo alias `Room` trỏ tới `SmartRoom-room`. Cấu hình các widget sau và lưu làm dashboard mẫu của nhóm.

| Widget | Alias | Key hoặc hành vi |
|---|---|---|
| Timeseries chart | Room | `temperature`, `humidity`, `lightRaw` |
| Latest values | Room | `nodeOnline`, `dhtValid`, `lightRaw`, `fwVersion`, `pirReady` nếu có |
| Latest actuator values | Room | `mode`, `led`, `motion` |
| Bốn nút RPC | Room | AUTO, MANUAL, Bật LED, Tắt LED |
| Alarm table | Room | Alarm type `ROOM_HIGH_TEMPERATURE` |

Đặt lệnh gửi hai chiều, timeout widget khoảng 20 giây. Widget cần truyền đúng **kiểu dữ liệu JSON**, bao gồm dấu ngoặc kép quanh chuỗi mode trong trường JSON.

| Nút | Method | Params |
|---|---|---|
| AUTO | `setMode` | `"AUTO"` |
| MANUAL | `setMode` | `"MANUAL"` |
| Bật LED | `setLed` | `true` |
| Tắt LED | `setLed` | `false` |

Nếu bản widget chỉ nhập được tên phương thức và không cấu hình được tham số, dùng các phương thức `roomAuto`, `roomManual`, `roomLedOn`, `roomLedOff` với params `null`. Gateway quy đổi bốn phương thức này về cùng logic điều khiển. Phản hồi thành công có `ok: true` và trạng thái `mode`, `led` nhận từ ESP32. Widget trạng thái hiển thị telemetry `led` do ESP32 báo lại. Khi `nodeOnline=false` hoặc `dhtValid=false`, coi số đo cũ trong Latest Values là đã cũ.

## 3. RuleChain và thông báo

1. Tạo rule chain cho Smart Room. Dùng profile để định tuyến nếu tenant hỗ trợ. Nếu không, dùng một nhánh trong root chain, chỉ nối telemetry của thiết bị dự án. Giữ nhánh mặc định cho những thiết bị khác và các bản tin hệ thống, gồm trạng thái OTA không có `nodeId`.
2. Nối nhánh telemetry phòng sang script filter `Accept Room Telemetry`, nội dung từ `accept-telemetry.js`. Nhánh `True` nối `Save Timeseries` một lần và nối các filter cảnh báo. Nhánh `False` nối `Log` để chụp bằng chứng bản tin bị loại. Chỉ bật debug trong lúc đo thử.
3. Nối filter `high-temperature.js` nhánh `True` đến `Create Alarm`, type `ROOM_HIGH_TEMPERATURE`, severity `WARNING`. Nối filter `clear-temperature.js` nhánh `True` đến `Clear Alarm`, cùng type.
4. Dùng Notification Center nếu tenant hỗ trợ. Chọn trigger **Alarm created**, lọc loại alarm trên, chọn người nhận đã đăng nhập và kênh Web. Nếu dùng rule node gửi tin, nối từ quan hệ **Created**, tránh gửi lại mỗi lần alarm được cập nhật. Email chỉ cấu hình nếu tenant đã có kênh gửi.
5. Để thử trên mạch, thay đổi nhiệt độ cảm biến từ dưới 33 °C lên trên 35 °C rồi cho hạ. Chụp RuleChain, bảng alarm, hộp thông báo và kết quả sau khi alarm được xóa. Có thể hạ ngưỡng thử cho phù hợp nhiệt độ phòng và ghi ngưỡng thực tế.

Mẫu telemetry mô phỏng cho chức năng kiểm thử script trong CoreIOT:

```json
{"nodeId":"room","nodeOnline":true,"dhtValid":true,"temperature":36.0,"humidity":62,"lightRaw":1520,"mode":"AUTO","led":true}
```

## 4. OTA tùy chọn

1. Nạp firmware gốc qua USB với `ALLOW_OTA=true`. Bật `otaEnabled` trong cấu hình gateway. Giữ cấu hình Wi-Fi/GPIO giống nhau giữa hai phiên bản.
2. Đổi `FW_VERSION` trong bản cấu hình riêng thành phiên bản mới, ví dụ `1.0.1`. Build đúng môi trường tương ứng. Lấy `firmware/.pio/build/room/firmware.bin`. File có thể chứa thông tin Wi-Fi và mật khẩu LAN. Chỉ tải lên tenant được cấp cho nhóm.
3. Tạo gói Firmware trong mục OTA Updates nếu tenant có mục này. Dùng title `SmartRoom-room` đúng cấu hình, version giống bản build và checksum SHA-256. Gán gói cho device `SmartRoom-room`.
4. Gateway kiểm tra metadata mỗi 30 giây, tải qua HTTPS, xác minh SHA-256 và gửi sang node trong LAN. ESP32 xác minh lại checksum, ghi phân vùng OTA và khởi động lại. Kiểm tra Serial `BOOT`, telemetry `fwVersion` và `fw_state`. Sau lỗi, bỏ gán và chọn bản build đúng hoặc khởi động lại gateway để chạy lại lần thử.
5. Nếu tenant không có OTA hoặc không phục vụ gói qua HTTP Device API, ghi F09 là chưa xác minh hoặc chưa triển khai trên CoreIOT. Đo từ lúc gán gói đến lúc gateway nhận được phiên bản mới.

## Tài liệu giao diện và giao thức

- [CoreIOT Documentation](https://coreiot.io/docs/)
- [CoreIOT RPC](https://coreiot.io/docs/dieu-khien-thiet-bi-voi-rpc/)
- [CoreIOT Validate incoming telemetry](https://coreiot.io/docs/validate-incoming-telemetry/)
- [ThingsBoard HTTP RPC](https://thingsboard.io/docs/reference/http-api/rpc/)
- [ThingsBoard OTA](https://thingsboard.io/docs/user-guide/ota-updates/)

## 5. Tenant đã kiểm chứng

Dashboard: https://app.coreiot.io/dashboards/ed425c50-f05d-11f1-8f3c-9d5fb269b645 . RuleChain hoạt động: https://app.coreiot.io/ruleChains/9690d6f0-f05f-11f1-8f3c-9d5fb269b645 . JSON mẫu dashboard/rule chain có trong thư mục này. Chain riêng được gán qua profile, giữ Root và LAB1 nguyên trạng. Active demo >28 °C / ≤27.5 °C; 35/33 °C là script production chưa dùng trong lần báo động thật.

Thiết bị đã nhận AI telemetry và OTA 1.2.1 thật. Gói OTA không nhúng mật khẩu, dùng NVS đã provision; xem `docs/AI_OTA.md`. Bản tin fw_state cần có nodeId/nodeOnline/dhtValid và observations hợp lệ để bộ lọc Accept Room Telemetry lưu. Không bỏ qua bộ lọc để sửa riêng trạng thái OTA.
