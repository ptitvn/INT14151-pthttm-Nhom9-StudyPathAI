# Báo cáo Đánh giá Dữ liệu Giáo dục Đại học — StudyPath AI v2.1

- **Thời gian đánh giá (UTC):** 2026-12-21T15:02:41.455745+00:00
- **Dataset:** `uci_higher_ed_dropout.csv` (4,424 sinh viên đại học, 37 thuộc tính gốc)
- **Nguồn:** UCI ML Repository #697 — Predict Students' Dropout and Academic Success (Realinho et al., 2021)
- **Giấy phép:** CC BY 4.0 (DOI: 10.24432/C5MC89)
- **SHA-256:** `3ef126de5cefff26eb11fbb4237f1a1401cb64b488e2f1d598c23cedeb4c45ae`
- **Nhãn mục tiêu:** Dropout = 1 (1,421 sinh viên); Graduate/Enrolled = 0 (3,003 sinh viên)
- **Chia dữ liệu:** Stratified 80/20 (Train = 3,539, Test = 885, `random_state=42`)
- **Tiêu chí chọn mô hình:** F1 trung bình trên 5-fold Stratified CV (tập Train)
- **Mô hình đạt CV F1 cao nhất:** **Logistic Regression**

| Mô hình | CV F1 (5-fold) | Accuracy | Precision | Recall | F1 Test | ROC-AUC | Train (ms) | Infer (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Logistic Regression ★ | 78.50% | 87.23% | 79.79% | 80.63% | 80.21% | 92.17% | 11.67 | 1.995 |
| Decision Tree | 75.93% | 85.99% | 77.97% | 78.52% | 78.25% | 90.84% | 14.85 | 1.984 |
| XGBoost | 78.41% | 88.47% | 86.99% | 75.35% | 80.75% | 92.51% | 54.49 | 3.209 |
| K-Means + Logistic | 77.80% | 86.89% | 77.81% | 82.75% | 80.20% | 92.26% | 94.10 | 2.380 |

## Ghi chú phương pháp & Phạm vi áp dụng

- Pipeline này chạy **tách biệt hoàn toàn** với `student-mat.csv` (không gộp dataset có đặc trưng và định nghĩa target khác nhau).
- Toàn bộ `SimpleImputer`, `StandardScaler`, `KMeans` được `fit` bên trong từng fold CV và chỉ trên tập Train (tránh Data Leakage).
- Kết quả chứng minh 4 thuật toán của Đề tài 13 hoạt động hiệu quả trên dữ liệu sinh viên đại học quy mô lớn (4.424 sinh viên, 17 ngành học).
- Do dữ liệu đến từ một trường đại học tại Bồ Đào Nha, khi áp dụng thực tế cho sinh viên Việt Nam vẫn cần hiệu chỉnh lại trên dữ liệu nội bộ của từng trường.
