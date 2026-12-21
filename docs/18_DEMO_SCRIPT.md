# 18 · Kịch bản Demo Bảo vệ (~7 phút)

1. **Giới thiệu tổng quan (Trang chủ `/`):** Nêu slogan *"Hiểu năng lực, định hướng tương lai."*, khả năng dùng độc lập cho mọi trường & mọi ngành học, chi phí 0 đồng.
2. **Đăng ký / Onboarding:** Trình diễn tự nhập một trường đại học và ngành học mới chưa có sẵn trong danh sách.
3. **Sinh viên (`sinhvien` / `Study@123`):**
   - Xem Dashboard với GPA, môn học, cảnh báo, biểu đồ Recharts và công việc hôm nay.
   - Mở **Môn học & Điểm**: lọc 56 môn thuộc 16 nhóm ngành, thử **Mô phỏng điểm cuối kỳ cần đạt**.
   - Mở **Phân tích năng lực**: nhập `failures = 5` để chứng minh hệ thống **không cắt về 3**, lưu nguyên 5 và hiển thị **cảnh báo Out-of-Distribution** (không lộ tên thuật toán/Confusion Matrix cho sinh viên).
   - Mở **Lộ trình học tập**: tạo lộ trình ngắn hạn 2 ngày / 0.5g để thấy **cảnh báo tính khả thi**.
   - Mở **Kiểm tra & Luyện tập**: làm quiz, kiểm tra Network tab xác nhận **không lộ đáp án trước khi nộp**.
4. **Giảng viên (`giangvien` / `Study@123`):** Xem lớp `IT201-DEMO`, mã tham gia `SPAI09`, xuất báo cáo CSV.
5. **Cố vấn (`covan` / `Study@123`):** Lọc sinh viên có nguy cơ, gửi nhận xét tư vấn cho sinh viên được phân công.
6. **Quản trị (`admin` / `Study@123`):** Mở **Quản trị Mô hình AI** — trình diễn bảng so sánh 4 mô hình, Ma trận nhầm lẫn, lý do chọn XGBoost theo F1 CV (86.38%), Model Registry và Audit Log.
7. **MLOps / DevOps:** Mở `machine-learning/notebooks/` (8 notebook đã chạy thật), `/metrics`, `compose.yaml`, `infrastructure/kubernetes/k8s.yaml` và `.github/workflows/ci.yml`.
