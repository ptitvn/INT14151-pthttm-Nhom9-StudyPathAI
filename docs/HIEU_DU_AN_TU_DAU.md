# Hiểu Dự án StudyPath AI v2.1 Từ Đầu (Dành cho Sinh viên Bảo vệ)

## 1. Dự án giải quyết vấn đề gì?
Sinh viên thường chỉ nhận ra mình có nguy cơ trượt môn khi kỳ thi cuối kỳ đã cận kề, khó ước lượng điểm cuối kỳ cần đạt, thiếu lộ trình ôn tập vừa sức theo ngày thi, còn giảng viên và cố vấn thiếu công cụ phát hiện sớm sinh viên cần hỗ trợ. **StudyPath AI v2.1** giải quyết bài toán này cho **mọi trường đại học, cao đẳng, học viện và mọi ngành học** với chi phí vận hành nội bộ **0 đồng**.

## 2. Ai là người sử dụng & Nghiệp vụ chính?
- **Sinh viên (`STUDENT`):**
  - Tự đăng ký → Hoàn tất hồ sơ học tập (tự nhập trường/ngành) → Chọn hoặc tự thêm môn học, đầu điểm & trọng số → Tính GPA & điểm cuối kỳ cần đạt → Dùng **Phân tích AI** (`/student/analysis`) → Dùng **Mô phỏng cải thiện (What-If)** (`/student/simulator`) → Tạo lộ trình học tập theo ngày thi & Pomodoro Timer → Làm bài kiểm tra thích ứng và cập nhật chủ đề yếu vào lộ trình.
- **Giảng viên (`LECTURER`):**
  - Tạo lớp học (có mã tham gia), duyệt sinh viên vào lớp phụ trách → Xem **Phân tích lớp & Cảnh báo học tập AI** (`/lecturer/early-warning`) → Gửi nhận xét hỗ trợ hoặc chuyển cảnh báo sang cố vấn → Quản lý đầy đủ **Ngân hàng câu hỏi** (`/lecturer/questions`: thêm, sửa, sao chép, phân trang, xuất/nhập CSV, phát hiện câu hỏi tương tự).
- **Cố vấn học tập (`ADVISOR`):**
  - Chỉ xem sinh viên được phân công → Lọc sinh viên có nguy cơ → Gửi nhận xét tư vấn → Lập & theo dõi **Kế hoạch hỗ trợ** (`/advisor`, có 5 trạng thái lưu DB và theo dõi rủi ro trước/sau can thiệp).
- **Quản trị viên (`ADMIN`):**
  - Quản lý người dùng & cấp vai trò → Quản lý danh mục → Theo dõi, so sánh **4 mô hình ML**, kích hoạt/rollback phiên bản, chạy huấn luyện lại bằng background job (`/admin/models`) → Xem Audit Log & Prometheus `/metrics`.

## 3. Luồng dữ liệu toàn hệ thống
1. **Frontend (`frontend/src/`):** React JSX gọi REST API qua `apiFetch()` trong `frontend/src/services/api.js` (tự gửi cookie `sid` + header chống CSRF `X-Study: 1`).
2. **Backend (`backend/app/`):** FastAPI định tuyến qua 7 router (`auth.py`, `catalog.py`, `academic.py`, `ai.py`, `quizzes.py`, `staff.py`, `admin.py`), kiểm tra quyền bằng `deps.py`, validate bằng `schemas/__init__.py`.
3. **Machine Learning (`machine-learning/`):** `ai.py` gọi `predict_risk()` trong `machine-learning/inference/predictor.py` → nạp pipeline đã huấn luyện từ `machine-learning/models/registry/current` → trả về xác suất rủi ro, cảnh báo OOD và giải thích cục bộ TreeSHAP/DecisionPath/Coef.
4. **Database (40 bảng chuẩn hóa):** PostgreSQL 17 + pgvector (chế độ Docker) hoặc SQLite `study.db` (chế độ Quick Demo), quản lý phiên bản schema bằng Alembic (`backend/migrations/versions/`).
5. **MLOps & DevOps:** MLflow tracking (`LOG_MLFLOW=1`), DVC (`dvc.yaml`), Docker Compose (`compose.yaml`), Kubernetes + HPA (`infrastructure/kubernetes/k8s.yaml`), Prometheus + Grafana (`infrastructure/prometheus/`, `infrastructure/grafana/`), và GitHub Actions (`.github/workflows/ci.yml`).
