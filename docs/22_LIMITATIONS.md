# 22 · Các Hạn chế Hiện tại & Hướng Phát triển

1. **Dữ liệu huấn luyện ML:** Mô hình thực nghiệm hiện huấn luyện trên UCI Student Performance (`student-mat.csv`, 395 học sinh THPT môn Toán ở Bồ Đào Nha). Chưa có tập dữ liệu đại học Việt Nam đa ngành được phép công bố để kiểm chứng thực tế.
2. **Giá trị `failures > 3`:** Được lưu đầy đủ và không bị cắt về 3, nhưng vì tập huấn luyện gốc chỉ có `failures ∈ [0, 3]` nên xác suất ở vùng > 3 luôn kèm cảnh báo **Out-of-Distribution**.
3. **Hiệu chuẩn xác suất:** Điểm rủi ro chưa được hiệu chuẩn (Platt Scaling / Isotonic Calibration); không nên hiểu là xác suất trượt môn tuyệt đối.
4. **Hạ tầng Demo local:** Chưa kiểm thử triển khai thực tế trên Minikube/cluster Kubernetes hay gửi email qua SMTP server ngoài (có hỗ trợ cấu hình Mailpit local).
5. **Tài khoản mẫu:** Chỉ sử dụng khi `DEMO=1`. Khi triển khai công cộng bắt buộc đặt `DEMO=0`, bật HTTPS, cấu hình `SECRET_KEY` ngẫu nhiên và giới hạn truy cập `/metrics`.
