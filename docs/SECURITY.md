# Chính sách Bảo mật & Quyền riêng tư — StudyPath AI v2.0

- **Xác thực:** Mật khẩu băm PBKDF2-HMAC-SHA256 (310.000 vòng, salt ngẫu nhiên); session token băm SHA-256 lưu trong `user_sessions`, thời hạn 8 giờ.
- **Đăng ký an toàn:** Tự đăng ký luôn gán vai trò `STUDENT`. Không cho phép tự đăng ký quyền `ADMIN`, `LECTURER`, `ADVISOR`.
- **CSRF & Cookies:** Cookie `HttpOnly`, `SameSite=Lax` kết hợp bắt buộc header `X-Study: 1` cho mọi request ghi `/api/*`.
- **RBAC Backend:** Kiểm tra quyền sở hữu ở từng endpoint — sinh viên chỉ truy cập dữ liệu của chính mình, giảng viên chỉ truy cập lớp phụ trách, cố vấn chỉ truy cập sinh viên được phân công.
- **Chống gian lận bài kiểm tra:** Không trả `is_correct` hay `explanation` trước khi nộp bài.
- **Chống CSV Formula Injection:** Mọi ô xuất CSV đều đi qua `sanitize_csv_cell()`.
- **Upload an toàn:** Giới hạn dung lượng tối đa 5MB (ảnh đại diện 2MB), kiểm tra zip bomb cho Excel, không nạp file pickle từ người dùng.
- **Rate Limiting:** Áp dụng cho đăng nhập, đăng ký, quên mật khẩu và dự đoán AI.
- **Secrets:** Dùng `.env.example`, tuyệt đối không commit `.env`, API key hoặc credentials thật.
- **Chế độ Demo:** Khi triển khai thật phải đặt `DEMO=0`, bật `HTTPS=1` và thay `SECRET_KEY`.
