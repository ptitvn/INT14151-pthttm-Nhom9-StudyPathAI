# 08 · Phương pháp Machine Learning & 09 · So sánh Mô hình

Kết quả thực nghiệm thật trích xuất trực tiếp từ `machine-learning/reports/metrics.json` (phiên bản `20261221-211716-79b8`):

- **Dataset:** UCI Student Performance (`student-mat.csv`, 395 bản ghi, 33 cột gốc)
- **Chia dữ liệu:** Stratified 80/20 (Train = 316, Test = 79, `random_state=42`)
- **Tiêu chí lựa chọn (cố định trước):** F1 trung bình trên **5-fold Stratified Cross-Validation** của tập train.

| Mô hình | F1 CV (5-fold) | Accuracy Test | Precision | Recall | F1 Test | ROC-AUC | Train (ms) | Infer (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Logistic Regression | 81.89% | 91.14% | 88.00% | 84.62% | 86.27% | 97.90% | 3.83 | 2.54 |
| Decision Tree | 84.51% | 89.87% | 82.14% | 88.46% | 85.19% | 97.28% | 2.55 | 1.93 |
| **XGBoost ★** | **86.38%** | **91.14%** | **85.19%** | **88.46%** | **86.79%** | **98.26%** | 8.45 | 2.55 |
| K-Means + Logistic | 83.82% | 91.14% | 88.00% | 84.62% | 86.27% | 97.75% | 13.03 | 3.04 |

Biểu đồ thực tế đã lưu tại `machine-learning/reports/`:
- `model_comparison.png`
- `confusion_matrices.png`
- `roc_curves.png`
- `boxplots_iqr.png`
