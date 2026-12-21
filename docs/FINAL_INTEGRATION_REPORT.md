# StudyPath AI v2.2 Final — Báo cáo Tích hợp Cuối cùng

- **Môn học:** Phát triển các hệ thống thông minh (`INT14151`)
- **Nhóm thực hiện:** Nhóm 9 (4 thành viên)
- **Đề tài:** 13 — Hệ thống Gợi ý Lộ trình Học tập và Phân loại Trình độ Sinh viên
- **Phiên bản:** `2.2 Final` (nhánh `feature/final-integration-v2.2`)
- **Ngày tích hợp:** 2026-12-21

---

## 1. Bảng so sánh StudyPath (chính) và StudyPath2 (bổ sung)

Kết quả đối chiếu đệ quy toàn bộ mã nguồn (bỏ qua `.git`, `.venv`, `node_modules`, `dist`, `*.db`, `registry`):
- **File giống hệt:** 99 file
- **File khác biệt:** 54 file
- **Chỉ có ở `StudyPath` (chính v2.1):** 15 file
- **Chỉ có ở `StudyPath2` (bổ sung):** 12 file

| Hạng mục | Chỉ có ở `StudyPath` (giữ nguyên) | Chỉ có ở `StudyPath2` | Xử lý tích hợp |
|---|---|---|---|
| **Database & Migration** | `a91c3e2b7f10` (`status`/`version`, `question_snapshot`, `support_plans`, `simulation_scenarios`) | `21_questions.py` | **Giữ `a91c3e2b7f10`** để không xung đột Alembic head hoặc mất dữ liệu `study.db` hiện có. |
| **Font offline** | Chưa bundle font cục bộ | `@fontsource/be-vietnam-pro` + `BeVietnamPro-LICENSE.txt` | **Tích hợp** vào `frontend/package.json` và `frontend/src/main.jsx` (hỗ trợ demo 100% offline). |
| **File mẫu CSV câu hỏi** | Sinh động qua API `/api/questions/template` | `frontend/public/mau-cau-hoi.csv` | **Tích hợp** thêm bản tĩnh vào `frontend/public/`. |
| **Bảo mật pgvector** | `find_similar_question_ids` chưa lọc `allowed` trong nhánh PostgreSQL | `WHERE question_id = ANY(:allowed)` | **Tích hợp** để đảm bảo phân quyền chặt chẽ cả trên PostgreSQL/pgvector. |
| **Giao diện AI & Staff** | `SimulatorPage.jsx`, `EarlyWarningPage.jsx` tách riêng, `QuestionBankPage.jsx` đầy đủ 6 KPI/phân trang/bulk/export | `Intelligence.jsx` (gộp) | **Giữ kiến trúc tách module** của `StudyPath`; **bổ sung** card `HigherEdExperiment` vào `AdminModelsPage.jsx`. |
| **Thực nghiệm UCI #697** | `uci_higher_ed_dropout.csv` (4.424 SV, HK1+HK2) | `semester1.csv` + `university.py` (loại 794 `Enrolled`, chỉ dùng HK1) | **Kết hợp:** giữ `train_higher_ed.py` chạy **thí nghiệm chính sạch HK1-only** (loại 794 `Enrolled`, tránh rò rỉ HK2) + bảng tham chiếu HK1+HK2. |
| **Tài liệu bảo vệ** | `HIEU_DU_AN_TU_DAU.md`, `AI_HOAT_DONG_NHU_THE_NAO.md`, `KICH_BAN_DEMO_NHOM_9.md`, `CAU_HOI_BAO_VE.md` | `DOC_TRUOC.txt`, `FINAL_REPORT.md` cập nhật | **Giữ toàn bộ** tài liệu tiếng Việt và bổ sung `FINAL_INTEGRATION_REPORT.md`, `INSTALL_WINDOWS.md`, `TEAM_ASSIGNMENT.md`. |

---

## 2. Kết quả huấn luyện AI thực tế (v2.2 Final)

### A. Bài toán chính: Dự báo nguy cơ chưa đạt môn (UCI Student Performance — Math, `student-mat.csv`)
- **Phiên bản Model Registry đang active:** `20261221-222412-58f8`
- **Số mẫu:** 395 (Train 316 / Test 79, Stratified 80/20, 5-fold Stratified CV)
- **Tiêu chí chọn mô hình (cố định trước):** F1 trung bình trên 5-fold Stratified CV → **`XGBoost`**

| Mô hình | F1 CV (5-fold) | Accuracy | Precision | Recall | F1 Test | ROC-AUC | Train (ms) | Infer (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Logistic Regression | 81.89% | 91.14% | 88.00% | 84.62% | 86.27% | 97.90% | 2.93 | 1.425 |
| Decision Tree | 84.51% | 89.87% | 82.14% | 88.46% | 85.19% | 97.28% | 2.80 | 1.360 |
| **XGBoost ★** | **86.38%** | **91.14%** | **85.19%** | **88.46%** | **86.79%** | **98.26%** | **7.26** | **2.057** |
| K-Means + Logistic | 83.82% | 91.14% | 88.00% | 84.62% | 86.27% | 97.75% | 12.13 | 3.007 |

### B. Thí nghiệm độc lập: Dự báo bỏ học đại học sau Học kỳ 1 (UCI #697)
- **Nguồn:** Realinho et al. (2021), CC BY 4.0, DOI `10.24432/C5MC89`
- **Quy mô:** 4.424 sinh viên đại học → **loại 794 `Enrolled`** (chưa rõ kết quả cuối) → còn **3.630 mẫu** (Train 2.904 / Test 726), **chỉ dùng điểm đầu vào + 6 đặc trưng Học kỳ 1** (không dùng HK2).
- **Lưu ý:** Không đánh đồng dự báo bỏ học (Dropout) với dự báo chưa đạt môn (`G3 < 10`).

| Mô hình | F1 CV (5-fold) | Accuracy | F1 Test | ROC-AUC |
|---|---:|---:|---:|---:|
| **Logistic Regression ★** | **80.63%** | 84.57% | 80.89% | 91.38% |
| XGBoost | 80.51% | 87.33% | 83.27% | 92.59% |
| K-Means + Logistic | 80.29% | 84.02% | 80.27% | 91.84% |
| Decision Tree | 78.64% | 83.06% | 79.74% | 90.43% |

---

## 3. Kết quả kiểm thử thực tế (v2.2 Final)
- **Alembic Migration trên bản sao `study.db`:** PASS (`a91c3e2b7f10 (head)`)
- **Frontend Production Build (`npm run build`):** PASS (2.700 modules, bundle sẵn font offline `be-vietnam-pro` woff2)
- **Backend Pytest (`backend/tests/test_api.py`):** PASS (9/9 tests)
- **ML Retraining (`train_all.py` + `train_higher_ed.py`):** PASS
- **Playwright Browser E2E (`tests/e2e/test_responsive.py`):** PASS (4 vai trò, 8 viewport 360–1920px, Light/Dark, Explainability, Simulator, Early Warning, Question Bank)
- **Docker Compose Config (`docker compose config -q`):** PASS
