# Phân công nhiệm vụ Nhóm 9 — StudyPath AI v2.2 Final

**Học phần:** Phát triển các hệ thống thông minh (`INT14151`) · **Đề tài 13** · **Số lượng:** 4 thành viên

| Thành viên | Vai trò chính | Phạm vi mã nguồn phụ trách | Nội dung trình bày bảo vệ |
|---|---|---|---|
| **Thành viên 1** | ML & Data Engineering | `machine-learning/datasets/`, `preprocessing/`, `notebooks/01–02`, `train_higher_ed.py` | Nguồn dữ liệu UCI Math & UCI #697, xử lý thiếu/ngoại lai IQR, chống Data Leakage, loại 794 `Enrolled`. |
| **Thành viên 2** | Modeling & Explainable AI | `machine-learning/training/train_all.py`, `inference/predictor.py`, `notebooks/03–08` | So sánh 4 mô hình (Logistic Regression, Decision Tree, XGBoost, K-Means + Logistic), tiêu chí CV F1, TreeSHAP & What-If Simulator. |
| **Thành viên 3** | Backend, Database & MLOps | `backend/app/`, `backend/migrations/`, `infrastructure/`, `.github/workflows/ci.yml` | FastAPI, RBAC 4 vai trò, Alembic, PostgreSQL/pgvector (`WHERE question_id = ANY(:allowed)`), Docker Compose, CI/CD. |
| **Thành viên 4** | Frontend UI/UX & Testing | `frontend/src/`, `tests/e2e/`, `docs/` | React JSX + Tailwind + font offline Be Vietnam Pro, 4 dashboard theo vai trò, Ngân hàng câu hỏi CRUD, Playwright E2E. |
