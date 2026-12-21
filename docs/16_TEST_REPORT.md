# 16 · Báo cáo Kiểm thử Thực tế — StudyPath AI

## 1. Kiểm thử Backend & ML (Pytest)
- Lệnh: `.\.venv\Scripts\pytest.exe backend\tests\test_api.py -v`
- Kết quả: **6 passed, 0 failed** (13.98s)
- Các case đã kiểm chứng thực tế:
  - `test_health_and_ml_models` — PASS (4 mô hình, `CV F1 > 0.65`, không có `G3` trong `features`, chọn đúng mô hình theo CV F1).
  - `test_failures_no_hard_cap_and_ood_detection` — PASS (`failures = 0, 3, 5, 10`, cờ OOD bật đúng khi `> 3`).
  - `test_seed_catalog_50_plus_subjects` — PASS (56 môn học mẫu thuộc 16 nhóm ngành).
  - `test_register_onboarding_custom_uni_and_isolation` — PASS (tự nhập trường chưa tồn tại, môn/chủ đề tự nhập, trọng số ≠ 100% bị từ chối HTTP 400, điểm vượt thang bị từ chối HTTP 400, điểm trống không biến thành 0, `failures = 5` được lưu nguyên vẹn, `failures = -1` bị từ chối HTTP 422, lộ trình không khả thi trả `is_feasible = false`, sinh viên B không sửa/xem được dữ liệu sinh viên A).
  - `test_quiz_no_answer_leakage_before_submit` — PASS (không có `is_correct` hay `explanation` trước khi nộp bài).
  - `test_rbac_lecturer_advisor_admin` — PASS (giảng viên/cố vấn mới phải chờ Admin duyệt, giảng viên không xem được lớp người khác, cố vấn chỉ xem sinh viên được phân công, `/metrics` hoạt động).

## 2. Kiểm thử Alembic Migration
- Lệnh: `alembic revision --autogenerate -m "initial_studypath_v2_schema"` & `alembic upgrade head`
- Kết quả: **PASS** (38 bảng chuẩn hóa được tạo đầy đủ index, foreign key, unique & check constraints).

## 3. Kiểm thử Jupyter Notebooks
- Lệnh: `.\.venv\Scripts\python.exe scripts\build_notebooks.py` (`ExecutePreprocessor`)
- Kết quả: **PASS 8/8 notebook** (`01_Data_Exploration.ipynb` → `08_Prediction_Demo.ipynb`) thực thi thật không lỗi.

## 4. Kiểm thử Frontend Build
- Lệnh: `npm run build` (Vite 6.4.6)
- Kết quả: **PASS** (2693 modules, tạo `frontend/dist/index.html`, CSS, JS sạch sẽ).

## 5. Kiểm thử E2E & Responsive (Playwright + Chrome thật)
- Lệnh: `.\.venv\Scripts\python.exe tests\e2e\test_responsive.py`
- Kết quả: **E2E_ALL_PASS**
  - Landing Page responsive: **8/8 viewports PASS** (`1920x1080`, `1536x864`, `1440x900`, `1366x768`, `1024x768`, `768x1024`, `390x844`, `375x812`).
  - Student Dashboard responsive: **8/8 viewports PASS**.
  - Student Analysis (`failures=5`, cảnh báo OOD, không lộ tên thuật toán/Confusion Matrix): **PASS**.
  - Các trang Sinh viên (`subjects`, `plans`, `schedule`, `quizzes`): **PASS**.
  - Admin ML Model Comparison (`Logistic Regression`, `Decision Tree`, `XGBoost`, `K-Means + Logistic`): **PASS**.
- Ghi nhận bug UI khi rà ảnh chụp màn hình: thanh progress rủi ro của `failures=5` (`1.9%`) từng hiển thị màu xanh lá bên cạnh nhãn đỏ *Cần hỗ trợ*. Đã sửa trong `AnalysisPage.jsx` để tô màu đỏ theo `risk_level` kèm ghi chú rõ ràng.

## 6. Kiểm thử Tải (Locust headless local)
- Cấu hình: `10` người dùng đồng thời, ramp `5/s`, thời lượng `8s` trên `http://127.0.0.1:8199` (SQLite local, single uvicorn worker).
- Kết quả thực tế:
  - `GET /health`: 19 reqs, median **7 ms**, p95 **42 ms**, 0% lỗi.
  - `GET /api/student/dashboard`: 13 reqs, median **33 ms**, avg **50 ms**, p95 **180 ms**, 0% lỗi.
  - `POST /api/assessments/analyze`: 9 reqs, median **23 ms**, avg **24 ms**, max **38 ms**, 1 lỗi 401 (11.11%).
  - `GET /api/subjects?scope=shared`: 11 reqs, median **130 ms**, avg **171 ms**, 1 lỗi 401 (9.09%).
  - `POST /api/auth/login`: 10 reqs, median **710 ms**, 0% lỗi (PBKDF2 310k vòng bảo mật).
  - Tổng hợp: **62 reqs**, **9.84 req/s**, median **31 ms**, **2 lỗi 401 (3.23%)** trong pha khởi động đồng thời.
- **Mức 50 / 100 users, Docker Compose full stack & Minikube HPA:** `NOT TESTED` trong phiên này.
