# 02 · Yêu cầu Hệ thống (Functional & Non-Functional)

## Yêu cầu chức năng chính
- **Đa trường, đa ngành, đa môn:** Không phụ thuộc PTIT hay một môn duy nhất; hỗ trợ tự nhập trường/khoa/ngành/môn/chủ đề.
- **4 vai trò RBAC:** `STUDENT`, `LECTURER`, `ADVISOR`, `ADMIN` kiểm tra chặt tại Backend.
- **Quản lý điểm & GPA:** Hỗ trợ thang 4, 10, 100, chữ; trọng số tùy chỉnh (kiểm tra tổng 100%); không coi điểm trống là 0.
- **Không giới hạn cứng `failures <= 3`:** Hỗ trợ số nguyên không âm bất kỳ, lưu đúng giá trị thực và bật cảnh báo OOD.
- **Phân tích ML & So sánh 4 mô hình:** Logistic Regression, Decision Tree, XGBoost, K-Means + Logistic.
- **Lộ trình thích ứng & Lịch học:** 7/14/30/60 ngày hoặc theo ngày thi, cảnh báo tính khả thi, Pomodoro Timer.
- **Ngân hàng câu hỏi & Kiểm tra:** CRUD, import Excel/CSV, không lộ đáp án trước khi nộp, tìm câu hỏi tương tự bằng pgvector.

## Yêu cầu phi chức năng
- Chi phí vận hành nội bộ **0 đồng**, không dùng API AI trả phí.
- Giao diện 100% tiếng Việt có dấu (UTF-8), hỗ trợ Light/Dark mode và responsive 8 viewport.
- Bảo mật: PBKDF2-HMAC-SHA256, cookie HttpOnly, CSRF `X-Study`, rate limiting, không commit secrets.
