# AI Gateway và OTA - bằng chứng ngày 05/12/2026

## Hiệu chuẩn sau khi thay module LDR - 05/12/2026 14:44

Model đang dùng đã đổi thành `normal-baseline-20261205T073947Z`, thu 50 mẫu thật qua Wi-Fi: 30 train + 20 validation, LDR mean 3799.033 ADC, temperature mean 23.433 °C, humidity mean 41.73 %RH, threshold 3.0. Phiên này áp dụng sau khi người dùng thay module LDR. Dữ liệu/model cũ được giữ riêng; chưa có test bất thường có nhãn cho model mới nên không chuyển chỉ số 18/18 của model đầu sang phiên này. Xem các file `evidence/ai-calibration/20261205T073947Z-*`.

Hai board có thể dùng nguồn riêng và giao tiếp Wi-Fi. YoloUNO tự đọc cảm biến/LCD và xử lý AUTO cục bộ khi ở chế độ AUTO. AI, CoreIOT, OTA và việc chuyển lệnh giữa YoloUNO và Tasmota vẫn do Mac Gateway thực hiện. Khi Mac tắt/ngủ hoặc gateway dừng, chưa có luồng trực tiếp YoloUNO→Tasmota; relay không được bảo đảm tự tắt và có thể giữ trạng thái cuối. Gateway khởi động lại mặc định đặt chế độ điều khiển relay MANUAL, không tự gửi lệnh sửa trạng thái ngõ ra.

## Baseline lịch sử trước khi thay module LDR

Model đã được hiệu chuẩn lại tại vị trí cố định bằng 50 mẫu mới: 30 train + 20 validation, mã `normal-baseline-20261205T043401Z`, LDR train mean 3802.467 ADC, threshold 3.872222. Gateway và CoreIOT đã xác nhận model mới với anomaly=false khi ánh sáng ở baseline. Xem `ai/README.md` và `evidence/ai-calibration/` để chạy lại. Model mới chưa có đánh giá test có nhãn; các chỉ số 18/18 dưới đây thuộc phiên model cũ, không chuyển sang model mới.

## AI đã thực hiện - phiên model đầu tiên

Mô hình one-class baseline thống kê học mean/std từ 30 mẫu thật, dùng scale floor cho từng cảm biến; score là max absolute z-score của temperature/humidity/lightRaw. Ngưỡng 4.885427 chọn từ percentile 95 của 20 mẫu validation bình thường. Tập test 18 mẫu riêng gồm 9 bình thường và 9 che LDR, cho TP=9, TN=9, FP=0, FN=0 (precision/recall/F1/accuracy=1 trong phiên này). Không dùng test để chọn ngưỡng hoặc train lại.

Train/validation/test bình thường lấy theo thời gian từ 11:02 đến trước 11:07 giờ Việt Nam; tập bất thường từ 11:07:20–11:08:20, khi người dùng xác nhận che LDR. Chỉ có một phòng, các khoảng thời gian liền kề, chưa đánh giá nhiều ngày/phòng. Che cảm biến là tình huống thử, chưa phải bộ nhãn đầy đủ về sự cố trong sử dụng thực. Không dùng kết quả nhỏ này làm cam kết độ chính xác tổng quát.

Lần thử trực tiếp thứ hai không dùng train: 11:14:10.819 gateway ghi anomaly=true score=86.534; CoreIOT hiển thị true/87.889 lúc 11:14:31; khi bỏ tay, 11:14:56.296 ghi false/1.153. Timestamp gateway là giờ UTC trong JSON, ở đây đã cộng UTC+7. Không suy ra độ trễ toàn tuyến từ hai timestamp khác clock.

- Dữ liệu: `evidence/ai-labeled-real.csv`, nguồn/nhãn `ai-provenance.json`.
- Model và kết quả: `evidence/ai-model.json`; bản chạy lại `ai/model.demo.json`.
- Ảnh cloud `evidence/ai-cloud.jpg`; gateway `evidence/gateway-ai.jpg`.
- Train lại: `python3 ai/train.py docs/evidence/ai-labeled-real.csv --node room --output ai/model.json`.
- `gateway/config.json`: `modelPath` là `ai/model.json`, `modelNode` là `room`. Restart gateway sau khi đổi model. Ngưỡng học phụ thuộc vị trí/ánh sáng; cần thu lại baseline khi đổi phòng.

## OTA đã thực hiện

1.2.0 được provision qua USB để bật OTA và ghi SSID/mật khẩu Wi-Fi/LAN vào Preferences/NVS. Gói 1.2.1 build bằng `tools/build_ota_payload.py`: các hằng secrets để trống, quét binary xác nhận không có secrets cấu hình, sử dụng NVS sẵn có trên board. NVS hiện chưa mã hóa; SHA-256 kiểm tra tính toàn vẹn, chưa thay chữ ký số firmware.

Gói SmartRoom-room 1.2.1 có 1,092,144 byte; SHA-256 `db5b461af9b2d3c25d3ca746e60e5c2913ee17dbf50ebd50d255ad79af5ab8c5`. CoreIOT gán riêng cho SmartRoom-room thuộc Smart Room Node; các thiết bị LAB1 và Root Rule Chain không đổi.

| Mốc | Giờ Việt Nam 05/12/2026 | Quan sát |
|---|---|---|
| DOWNLOADING | 11:13:37.891 | Gateway tải HTTPS từ CoreIOT |
| VERIFIED | 11:13:39.007 | SHA-256 đúng trước khi gửi LAN |
| UPDATING | 11:13:47.297 | Board ACK sau khi kiểm tra hash và ghi phân vùng OTA |
| UPDATED | 11:14:17.730 | Gateway quan sát board báo 1.2.1 |
| Cloud UPDATED | 11:16:33 | Sau sửa bản tin status qua bộ lọc, CoreIOT lưu current_fw_version=1.2.1 |

Một lần quan sát từ bắt đầu download đến gateway xác nhận version mới: 39.839 giây. Khoảng này bao gồm chu kỳ kiểm tra 30 giây, không phải thời gian ghi flash thuần. Chưa đo chính xác thời điểm nhấn gán trên cloud. BootId trước 3297114251, sau 962242726. Sau OTA, DHT20 hợp lệ và bốn lệnh MANUAL/LED on/LED off/AUTO đều có ACK; board ở AUTO.

Lần chạy đầu, OTA status riêng không có nodeId/dhtValid nên bị bộ lọc telemetry phòng loại, trong khi cập nhật firmware vẫn thành công. Đã sửa `ota_state` gửi kèm định danh và trạng thái cảm biến; giữ log gốc và xác nhận cloud UPDATED thật, không thay log lỗi bằng log sạch.

Bằng chứng: `ota-before.json`, `ota-after.json`, `ai-ota-events.json`, `ota-package-metadata.json`, `ota-control-retest.json`, ảnh `ota-cloud.jpg`. Nguồn giao thức: [ThingsBoard OTA](https://thingsboard.io/docs/user-guide/ota-updates/).

## Chạy lại OTA

Giữ cùng GPIO và cấu hình provision. Build phiên bản mới bằng `python3 tools/build_ota_payload.py --version 1.2.2 --pio /đường/dẫn/pio --output /thư/mục/gói`. Trên CoreIOT, thêm firmware đúng title SmartRoom-room/version mới/profile Smart Room Node; dùng SHA-256 từ JSON bên cạnh binary, rồi gán cho device SmartRoom-room. Gateway cần `otaEnabled=true` và token đúng; kiểm tra UPDATED, fwVersion, bootId và số đo sau reboot. Không nạp gói secret-free lên board chưa provision NVS; phục hồi bằng USB với config.h riêng nếu cần.

## Baseline vị trí cuối cùng, có module 4 RGB

Model `normal-rgb4-final-position-20261205T082822Z`: 30 train (15 LED tắt, 15 bật), 20 validation (10 tắt, 10 bật), 12 normal holdout riêng (6 tắt, 6 bật). Thu thật từ YoloUNO, mẫu duy nhất theo bootId/sampleSeq, loại hai mẫu đầu sau mỗi lần chuyển LED. Giữ ngưỡng 3.0 theo chính sách max(3, percentile95 validation); 0/12 false positives trên holdout bình thường. Chưa đo recall với thiếu sáng/bất thường và không công bố accuracy tổng. Mean T=22.2333°C, RH=39.1433%, LDR=3755.9667 ADC; scale 0.5/1/12. Các lượt bị gián đoạn không thay model; 50 mẫu train/validation hợp lệ được giữ để tiếp tục 12 holdout.
