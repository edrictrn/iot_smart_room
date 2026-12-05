# Thứ tự chạy demo cơ bản

1. Rút USB khi đổi dây: DHT20/I2C1, LCD/I2C2, PIR/D5-D6, LDR/A0-A1. Đèn demo là LED D13 trên board.
2. Build/nạp `room`; lưu log `SAMPLE ... sensor=DHT20 valid=1`, LCD detected và LAN IP. Đợi PIR ổn định 60 giây.
3. Mở web board và gateway. Che LDR 10 giây rồi mở lại 10 giây; ghi ADC thực và hình hiển thị LCD.
4. AUTO: giữ người yên để PIR xuống 0, vẫy tay để PIR lên 1 và D13 bật. Sau lần phát hiện cuối, đợi 30 giây và ghi thời điểm tắt; không dùng chuyển động tự phát làm phép đo kiểm soát.
5. MANUAL: trên web board và gateway, bật/tắt D13. Quay cả đèn và giao diện; kiểm tra lệnh setLed bị từ chối trong AUTO.
6. CoreIOT: xác nhận Latest telemetry tăng sampleSeq, kiểm tra dashboard, MANUAL/LED RPC có ACK từ board.
7. Alarm: ghi ngưỡng trigger/clear thực tế. Dùng nhiệt độ cảm biến thật; nếu hạ ngưỡng cho phòng thì sửa cả trigger và clear, ghi lại cấu hình và thử một chu kỳ tạo/xóa. Payload test chỉ chứng minh script, không chứng minh cảnh báo thật.
8. Chụp dashboard, RuleChain, alarm và Web notification đã đến tài khoản. Chốt nhật ký trạng thái và bảng tự chấm trước khi quay video.

AI và OTA chỉ xem xét sau khi 1-8 đạt. Xem `STATUS.md` để phân biệt đã chạy thật, kiểm thử cục bộ và còn chờ.

# Kịch bản video và minh chứng

| Thời gian | Cảnh cần quay | Bằng chứng |
|---|---|---|
| 0:00–0:50 | Giới thiệu tên nhóm, bài toán, YoloUNO, Mac gateway và sơ đồ dữ liệu hai chiều | Ảnh toàn bộ mạch đi kèm chú thích YoloUNO và Mac gateway |
| 0:50–1:45 | YoloUNO gửi nhiệt độ, ẩm, ADC. Che mặt cảm biến LDR bằng tay để thấy số đo LDR thay đổi | Log Serial SAMPLE, trạng thái room trên gateway và CoreIOT |
| 1:45–2:40 | Room ở AUTO. Kích PIR, xem LED bật và đợi tắt sau thời gian giữ kể từ lần kích cuối | Quay đồng hồ và trạng thái PIR/LED trong cùng cảnh |
| 2:40–3:40 | Trên web ESP32 và trên gateway, đổi MANUAL, bật/tắt LED rồi về AUTO | Xác nhận lệnh và log đổi trạng thái |
| 3:40–4:40 | Trên CoreIOT, chuyển MANUAL, gửi lệnh bật/tắt. Quay dashboard, LED vật lý và ACK | T11, T08, ảnh widget và log RPC |
| 4:40–5:40 | Tăng nhiệt độ qua ngưỡng, mở thông báo và bảng alarm, rồi cho nhiệt độ hạ | T12, T13, ảnh RuleChain và thời gian nhận thông báo |
| 5:40–6:30 | Ngắt gateway hoặc Wi-Fi có kiểm soát, chứng minh đèn AUTO vẫn chạy, sau đó nối lại | Gateway báo mất kết nối và đồng bộ sau phục hồi |
| 6:30–8:00 | Nếu đã hoàn thành, trình bày kết quả AI và OTA. Chốt số đo thực và các giới hạn | CSV, confusion matrix, hai phiên bản firmware và log SHA-256 |

## Đo thử

- **F01–F03.** Cho YoloUNO và Mac gateway hoạt động, ghi ít nhất 10 lần độ trễ từ sự kiện lấy mẫu đến lúc dashboard hiển thị. Dùng cùng một camera quay log Serial và dashboard để cùng mốc thời gian. Đo chu kỳ lấy mẫu bằng log Serial.
- **F02.** Ghi 10 lần kích PIR, đo từ cạnh OUT (hoặc thời điểm log phát hiện) đến lúc LED bật. Đo thời gian giữ từ lần phát hiện cuối đến lúc LED tắt. Thời gian giữ mức cao của PIR có thể ảnh hưởng mốc bắt đầu đo.
- **F04, F06, F07.** Mỗi giao diện gửi 10 lệnh bật/tắt trong MANUAL. Ghi thời gian ra lệnh đến xác nhận, kèm trạng thái LED vật lý. Thử gửi lệnh LED trong AUTO và kiểm tra bị từ chối.
- **F05.** Đo từ mẫu đầu tiên vượt ngưỡng đến thông báo. Thử trường hợp dưới ngưỡng, vượt ngưỡng lặp lại và giảm xuống ngưỡng xóa.
- **Khôi phục.** Ghi thời điểm ngắt/kết nối lại, thời điểm gateway báo offline và thời điểm nhận trạng thái sau kết nối. Ghi rõ thử ngắt node, gateway hay Internet.
- **F08–F09.** Thêm confusion matrix trên tập test độc lập nếu AI đã chạy. Với OTA, lưu gói và checksum, phiên bản trước/sau, thời gian gán gói đến lúc node báo phiên bản mới.
- Sau mỗi nhóm phép đo, báo cáo số lần thử, trung bình, nhỏ nhất, lớn nhất và đối chiếu mục tiêu. Cất ảnh, log và clip gốc theo mã ca kiểm thử.

## Phần AI và OTA bổ sung

- Mở gateway: chỉ điểm AI/ngưỡng và firmware 1.2.1. Che LDR 15–20 giây, xem anomaly đổi false→true trên gateway và Latest telemetry CoreIOT; bỏ tay và xem trở lại false. Không dùng thao tác demo làm train lại.
- Trình bày 30 train / 20 validation / 18 test và giới hạn một phòng; không gọi kết quả nhỏ này là độ chính xác thực tế tổng quát.
- OTA: quay version hiện tại, build một version mới bằng công cụ secret-free, upload/gán đúng device; quay download/hash/boot/version và UPDATED. Đợi PIR ổn định 60 giây sau reboot trước thử AUTO. Không dùng USB upload trong đoạn chứng minh OTA.
- Bằng chứng lần đã chạy: `AI_OTA.md`. Tổng video yêu cầu 5–10 phút; chọn phần trình bày và cắt thời gian chờ có ghi chú, không đổi nhãn kết quả.
