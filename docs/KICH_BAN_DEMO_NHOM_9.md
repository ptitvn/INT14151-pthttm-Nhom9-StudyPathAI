# Kịch bản Demo Nhóm 9 — StudyPath AI v2.1 (12–15 phút)

## Thành viên 1 — Lê Trung Đông (3–4 phút): Kiến trúc, Backend, DB & DevOps
1. Giới thiệu bài toán & kiến trúc v2.1 (`frontend/`, `backend/`, `machine-learning/`, `infrastructure/`).
2. Mở Swagger `/docs`, trình bày 40 bảng chuẩn hóa + Alembic migration (`backend/migrations/versions/`).
3. Trình diễn phân quyền 4 vai trò (tự đăng ký chỉ tạo `STUDENT`, bảo mật cookie + `X-Study` + PBKDF2).
4. Mở GitHub Actions (`.github/workflows/ci.yml` tích xanh trên `main`, bao gồm Docker Compose + PostgreSQL + pgvector test) và `/metrics`.

## Thành viên 2 (3 phút): Dataset, Tiền xử lý & 2 Mô hình đầu
1. Mở `machine-learning/notebooks/01_Data_Exploration.ipynb` và `02_Data_Preprocessing.ipynb`.
2. Giải thích nguồn UCI `student-mat.csv` (395 dòng, 33 cột, CC BY 4.0), không dùng `G3` làm đầu vào, chia Train/Test trước khi `StandardScaler` để chống Data Leakage.
3. Trình bày `03_Logistic_Regression.ipynb` (baseline) và `04_Decision_Tree.ipynb` cùng biểu đồ `boxplots_iqr.png`, `correlation_heatmap.png`, `decision_tree.png`.

## Thành viên 3 (3–4 phút): XGBoost, K-Means + Logistic, Explainability & MLOps
1. Đăng nhập tài khoản **Admin (`admin` / `Study@123`)** → mở **Quản trị Mô hình AI** (`/admin/models`).
2. So sánh 4 mô hình theo **F1 CV 5-fold**, giải thích vì sao chọn **XGBoost (86.38% CV, 98.26% ROC-AUC)**, chỉ rõ Ma trận nhầm lẫn và Model Registry.
3. Giải thích cơ chế **TreeSHAP (`pred_contribs=True`)** trong `predictor.py`, phân biệt Local Explanation vs Global Importance vs Rule-based.

## Thành viên 4 (3–4 phút): Trải nghiệm Sinh viên, What-If Simulator, Giảng viên & Cố vấn
1. Đăng nhập **Sinh viên (`sinhvien` / `Study@123`)**:
   - Dashboard với **AI Insights** (từ DB thật) & bật/tắt **Dark Mode**.
   - Mở **Phân tích AI** (`/student/analysis`): bấm *"AI hoạt động như thế nào?"*, chạy Stepper 4 bước với `failures = 5` để thấy **cảnh báo OOD** và **biểu đồ TreeSHAP cục bộ**.
   - Mở **Mô phỏng cải thiện** (`/student/simulator`): kéo slider tăng điểm G2 & giờ tự học để thấy mô hình dự đoán giảm rủi ro theo thời gian thực.
   - Làm nhanh 1 bài kiểm tra (`/student/quizzes`) → xác nhận không lộ đáp án trước khi nộp → bấm *"Cập nhật lộ trình từ chủ đề yếu"*.
2. Đăng nhập **Giảng viên (`giangvien` / `Study@123`)**: mở **Cảnh báo học tập** (`/lecturer/early-warning`) và **Ngân hàng câu hỏi** (`/lecturer/questions` — bấm Sửa câu hỏi để thấy phát hiện câu hỏi tương tự!).
3. Đăng nhập **Cố vấn (`covan` / `Study@123`)**: mở **Kế hoạch hỗ trợ** (`/advisor`), tạo kế hoạch và đổi trạng thái theo dõi.
