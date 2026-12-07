# Trợ lý tiếng Việt trên Mac Gateway

Luồng: micro MacBook → nhận dạng giọng nói của trình duyệt → văn bản → Qwen3 0.6B chạy bằng Ollama trên Mac → Gateway → YoloUNO. Không cần micro trên Yolo và không phải nạp lại firmware.

LLM thực hiện phân tích ngữ nghĩa để chọn ý định; không phải bộ khớp từ khóa giả LLM. Gateway đọc số đo thật và tạo câu trả lời từ dữ liệu đó. Với điều khiển, backend chỉ nhận các ý định bật/tắt 4 LED hoặc chuyển AUTO/MANUAL, kiểm tra điều kiện, nhận ACK và đọc lại trạng thái. Không cho model chạy shell, cấu hình Wi-Fi, OTA hay điều khiển relay. Các chặn phủ định/trích dẫn/hẹn giờ là kiểm tra bổ sung trước khi chạy thao tác, không thay thế suy luận LLM.

## Sử dụng

1. Mở Chrome tại `http://127.0.0.1:8080`, tải lại trang, kéo đến **Trợ lý Smart Room**.
2. Chờ **Sẵn sàng · qwen3:0.6b chạy trên Mac**.
3. Nhấn **Micro**, cho phép truy cập micro nếu trình duyệt/macOS hỏi, nói một yêu cầu.
4. Kiểm tra văn bản được nhận dạng, sửa nếu cần, rồi nhấn **Gửi**.
5. Có thể chọn **Đọc phản hồi qua loa**. Có thể nhập chữ nếu nhận dạng không hoạt động.

Câu thử: “Nhiệt độ phòng hiện tại bao nhiêu?”, “Phòng hiện tại thế nào?”, “Bật đèn giúp tôi”, “Tắt đèn giúp tôi”, “Cho đèn tự động lại”, “Vì sao AI báo bất thường?”.

Qwen3 0.6B là bản nhẹ để demo; khả năng hiểu diễn đạt tự do có giới hạn. Lượt thử định tuyến 17 câu có 15 câu khớp ý định mong đợi, trước kiểm tra bảo vệ. Trường hợp hiểu nhầm chuyển AUTO thành MANUAL bị backend từ chối. Nếu không hiểu, dùng câu ngắn rõ ràng; không coi kết quả vài câu thử là độ chính xác tổng quát. Chưa hỗ trợ hẹn giờ hay điều khiển OUT1.

## Khởi động lại

Trên máy hiện tại có launcher `outputs/StartSmartRoom.command` trong workspace Codex, khởi động Ollama và Gateway nếu chưa chạy. Model được lưu trong `work/ollama-models`, runtime trong `work/ollama-runtime` của cùng workspace, không nằm trong Git.

Trên máy khác: cài Ollama từ nguồn chính hãng, chạy `ollama serve`, rồi `ollama pull qwen3:0.6b`. Điền cấu hình riêng `gateway/config.json`:

```json
"assistant": {
  "enabled": true,
  "baseUrl": "http://127.0.0.1:11434",
  "model": "qwen3:0.6b"
}
```

Chạy Gateway từ thư mục gốc dự án bằng `python3 gateway/app.py`. API Ollama và Gateway chỉ lắng nghe localhost. Không cần API key. LLM chạy trên Mac; nhận dạng giọng nói tùy trình duyệt và có thể gửi âm thanh tới dịch vụ nhận dạng, nên chưa tuyên bố toàn bộ luồng voice hoạt động offline.

## Kiểm chứng

- Model thật tải thành công: qwen3:0.6b, digest `7df6b6e09427a769808717c0a93cadc4ae99ed4eb8bf5ca557c90846becea435`, 522653767 bytes.
- Lượt thật qua Ollama → Gateway → Yolo: 6/6 yêu cầu kiểm tra đạt, gồm đọc nhiệt độ, bật/tắt LED, AUTO, từ chối phủ định và relay. Người dùng xác nhận “Có, LED bật/tắt đúng”.
- Ô chat đã thử trên trình duyệt, hiển thị câu trả lời nhiệt độ từ dữ liệu thật.
- 11 kiểm thử trợ lý dùng LLM giả lập để kiểm tra giới hạn thao tác, lỗi, ACK/readback và dữ liệu thật; 8 kiểm thử gateway offline, 4 integration đạt.
- N01: LLM đã suy luận và điều khiển thiết bị thật. N02: giao diện nhận dạng/đọc giọng nói đã có; còn chờ người dùng nói thật qua mic và xác nhận âm thanh. Không tính thử nhập chữ là thử giọng nói.
- Bằng chứng cục bộ: `outputs/llm-live-verification.json`, `outputs/llm-router-fewshot.json`, `outputs/llm-download.log` trong workspace Codex.

Nguồn: [Ollama macOS](https://docs.ollama.com/macos), [Chat API](https://docs.ollama.com/api/chat), [Web Speech Recognition](https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition).

## Widget trên dashboard CoreIOT

Đã thêm RPC `assistantStatus` và `assistantChat` vào gateway. Widget Control/RPC gửi `{message}` tới thiết bị SmartRoom-room bằng two-way RPC, nhận lại câu trả lời có ACK/readback. Không gọi localhost từ dashboard, không thêm CORS hoặc mở cổng public. Mã widget và gói import nằm trong `coreiot/assistant-widget/`; bản giao người dùng ở `outputs/coreiot-assistant/` trong workspace Codex, có HUONG-DAN.txt. Người dùng chọn tự nhập widget; chưa lưu widget vào tài khoản CoreIOT và chưa xác nhận end-to-end từ dashboard/micro. Kiểm tra RPC, lỗi và JavaScript phía widget đã đạt; sau khi nhập cần kiểm tra câu hỏi bằng chữ rồi micro.
