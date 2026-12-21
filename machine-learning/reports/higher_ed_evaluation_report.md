# Báo cáo Đánh giá Dữ liệu Giáo dục Đại học (UCI #697) — StudyPath AI v2.2

- **Thời gian đánh giá (UTC):** 2026-12-21T15:24:22.739073+00:00
- **Dataset:** `uci_higher_ed_dropout.csv` (4,424 sinh viên đại học, 37 thuộc tính gốc)
- **Nguồn:** UCI ML Repository #697 — Predict Students' Dropout and Academic Success (Realinho et al., 2021)
- **Giấy phép:** CC BY 4.0 (DOI: 10.24432/C5MC89)
- **SHA-256:** `3ef126de5cefff26eb11fbb4237f1a1401cb64b488e2f1d598c23cedeb4c45ae`
- **Thí nghiệm chính (tránh rò rỉ HK2):** Dropout = 1 (1.421 sinh viên); Graduate = 0 (2.209 sinh viên); loại 794 Enrolled chưa rõ kết quả cuối
- **Đặc trưng sử dụng (HK1):** `Admission grade, Curricular units 1st sem (credited), Curricular units 1st sem (enrolled), Curricular units 1st sem (evaluations), Curricular units 1st sem (approved), Curricular units 1st sem (grade), Curricular units 1st sem (without evaluations)`
- **Chia dữ liệu:** Stratified 80/20 (Train = 2,904, Test = 726, `random_state=42`)
- **Tiêu chí chọn mô hình:** F1 trung bình trên 5-fold Stratified CV (tập Train)
- **Mô hình đạt CV F1 cao nhất:** **Logistic Regression**

| Mô hình | CV F1 (5-fold) | Accuracy | Precision | Recall | F1 Test | ROC-AUC | Train (ms) | Infer (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Logistic Regression ★ | 80.63% | 84.57% | 78.48% | 83.45% | 80.89% | 91.38% | 6.74 | 1.413 |
| Decision Tree | 78.64% | 83.06% | 74.92% | 85.21% | 79.74% | 90.43% | 7.39 | 1.619 |
| XGBoost | 80.51% | 87.33% | 86.09% | 80.63% | 83.27% | 92.59% | 42.06 | 3.277 |
| K-Means + Logistic | 80.29% | 84.02% | 77.63% | 83.10% | 80.27% | 91.84% | 77.86 | 2.211 |

## Đối chiếu tham khảo (Toàn bộ 4.424 SV, đặc trưng HK1+HK2)

| Mô hình | CV F1 | Accuracy | F1 Test | ROC-AUC |
|---|---:|---:|---:|---:|
| Logistic Regression | 78.50% | 87.23% | 80.21% | 92.17% |
| Decision Tree | 75.93% | 85.99% | 78.25% | 90.84% |
| XGBoost | 78.41% | 88.47% | 80.75% | 92.51% |
| K-Means + Logistic | 77.86% | 86.89% | 80.20% | 92.26% |

## Ghi chú khoa học & Phân biệt bài toán

- **KHÔNG đánh đồng dự báo bỏ học (Dropout) với dự báo chưa đạt môn (`G3 < 10`).** Hai thí nghiệm được chạy và lưu hoàn toàn độc lập.
- Thí nghiệm chính loại 794 sinh viên đang học (`Enrolled`) vì chưa rõ kết quả cuối, và **chỉ dùng điểm đầu vào + kết quả Học kỳ 1** để tránh rò rỉ dữ liệu Học kỳ 2.
- Toàn bộ `SimpleImputer`, `StandardScaler`, `KMeans` được `fit` bên trong từng fold CV và chỉ trên tập Train.
- Do dữ liệu đến từ một trường đại học tại Bồ Đào Nha, khi triển khai thực tế tại Việt Nam cần hiệu chỉnh lại trên dữ liệu nội bộ của từng trường.
