# Hiệu chuẩn baseline trước khi quay

1. Cố định cảm biến ở vị trí và ánh sáng sẽ dùng trong demo. Không che LDR, không làm ấm DHT20. ADC phải nằm giữa 5 và 4090; gần 4095 là bão hòa. Nếu ADC không phù hợp, chỉnh vị trí/ánh sáng rồi mới bắt đầu.
2. Từ thư mục gốc dự án, trong khi gateway đang chạy: `python3 ai/calibrate.py`. Thu 50 mẫu duy nhất từ board thật, khoảng 4 phút: 30 train và 20 validation. Giữ nguyên điều kiện phòng. Công cụ từ chối mẫu cũ/không hợp lệ, ADC sát giới hạn và việc reboot giữa phiên; lỗi hoặc ngắt trước khi đủ mẫu sẽ giữ model cũ.
3. Công cụ lưu CSV, model mới và model cũ trong `docs/evidence/ai-calibration/`, rồi cập nhật `ai/model.json`. Model mới chưa có độ chính xác test; kết quả 18/18 của model trước không chuyển sang model mới. Ngưỡng mới bằng max(3, percentile 95 của score validation), có sàn để tránh ngưỡng quá nhỏ khi số đo ít dao động. Đây là dung sai kỹ thuật, không phải bảo đảm tỷ lệ báo sai.
4. Dừng gateway bằng Ctrl+C ở terminal đang chạy, rồi khởi động lại từ thư mục gốc bằng `python3 gateway/app.py`. Không nạp lại firmware, không thay token.
5. Xác nhận AI bình thường khi không che trong ít nhất 30 giây. Sau đó thực hiện test riêng: che LDR 15–20 giây, xác nhận bất thường trên gateway/CoreIOT; bỏ tay, đợi trở lại bình thường. Nếu lệch, kiểm tra feature/điểm, không tăng ngưỡng tùy ý để che lỗi.

Giữ nguyên vị trí và ánh sáng khi quay. Đổi điều kiện phòng có thể khiến baseline cũ không còn phù hợp; ghi lại điều kiện và hiệu chuẩn lại nếu đó là trạng thái bình thường mới. Đây là mô hình phát hiện lệch so với baseline trên ba cảm biến, không phải bộ phân loại riêng hành động che LDR.
