# 05 · Tài liệu REST API

Mọi endpoint chi tiết và thử trực tiếp có tại **Swagger UI: `http://127.0.0.1:8000/docs`**.

> Lưu ý bảo mật: Mọi request ghi dữ liệu (`POST/PUT/DELETE`) tới `/api/*` bắt buộc header `X-Study: 1`.

| Nhóm | Endpoint chính | Mô tả |
|---|---|---|
| Hệ thống | `GET /health`, `GET /metrics` | Health check & Prometheus metrics |
| Xác thực | `POST /api/auth/register`, `login`, `logout`, `change-password`, `forgot-password`, `reset-password`, `GET /api/auth/me`, `PUT /api/auth/profile`, `GET/DELETE /api/auth/sessions`, `POST /api/auth/avatar` | Xác thực, onboarding, quản lý phiên |
| Danh mục | `GET/POST /api/catalog/universities`, `majors`, `GET /api/catalog/major-groups`, `terms` | Autocomplete & tự thêm trường/ngành |
| Môn học & Điểm | `GET/POST /api/subjects`, `POST /api/subjects/import`, `GET/POST/PUT/DELETE /api/enrollments`, `PUT /api/enrollments/{id}/grades`, `GET /api/gpa/simulate`, `GET /api/enrollments/export` | Quản lý đa ngành & GPA |
| AI & Lộ trình | `GET /api/student/dashboard`, `POST /api/assessments/analyze`, `GET /api/assessments/history`, `GET/POST/DELETE /api/plans`, `GET/POST/PUT/DELETE /api/tasks`, `POST /api/study-sessions` | Đánh giá năng lực, lịch học, Pomodoro |
| Kiểm tra | `GET/POST/DELETE /api/questions`, `POST /api/questions/import`, `GET /api/questions/similar`, `POST /api/quizzes/start`, `POST /api/quizzes/{id}/submit`, `GET /api/quizzes/attempts` | Ngân hàng câu hỏi, pgvector, chấm tự động |
| GV & Cố vấn | `GET/POST /api/lecturer/classes`, `PUT /api/lecturer/classes/{id}/members/{sid}`, `GET /api/advisor/students`, `POST /api/advisor/feedback` | Phân quyền theo lớp & sinh viên được gán |
| Quản trị | `GET /api/admin/overview`, `GET/PUT /api/admin/users`, `GET /api/admin/models`, `POST /api/admin/models/retrain`, `POST /api/admin/models/{ver}/activate`, `GET /api/admin/audit-logs` | Quản trị người dùng, Model Registry, Audit |
