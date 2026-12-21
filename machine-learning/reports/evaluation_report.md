# Báo cáo Đánh giá Thực nghiệm Mô hình ML — StudyPath AI

- **Phiên bản:** `20261221-222412-58f8`
- **Thời gian huấn luyện (UTC):** 2026-12-21T15:24:13.276342+00:00
- **Dataset:** `student-mat.csv` (395 bản ghi, 33 cột gốc)
- **Nguồn:** UCI Student Performance (P. Cortez, 2008, CC BY 4.0, DOI 10.24432/C5TG7T)
- **SHA-256:** `36f9658aaf1ab1a5017a7d7f13b755036ba0f3bda8e2791756d4167b0d12511d`
- **Số bản ghi trùng sinh viên giữa Math & Portuguese:** 366
- **Đặc trưng đầu vào:** `G1, G2, studytime, failures, absences`
- **Nhãn mục tiêu:** `G3 < 10` (nguy cơ chưa đạt = 1; đạt = 0)
- **Chia dữ liệu:** Stratified 80/20 (Train = 316, Test = 79, random_state = 42)
- **Tiêu chí chọn mô hình (cố định trước):** **F1 trung bình trên 5-fold Stratified CV** trên tập train.
- **Mô hình được chọn:** **XGBoost**

| Mô hình | F1 CV (5-fold) | Accuracy | Precision | Recall | F1 Test | ROC-AUC | Train (ms) | Infer (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Logistic Regression | 81.89% | 91.14% | 88.00% | 84.62% | 86.27% | 97.90% | 2.92 | 1.425 |
| Decision Tree | 84.51% | 89.87% | 82.14% | 88.46% | 85.19% | 97.28% | 2.80 | 1.360 |
| XGBoost ★ | 86.38% | 91.14% | 85.19% | 88.46% | 86.79% | 98.26% | 7.26 | 2.057 |
| K-Means + Logistic | 83.82% | 91.14% | 88.00% | 84.62% | 86.27% | 97.75% | 12.13 | 3.007 |

## Biến thể đặc trưng mở rộng (tham khảo nghiên cứu)

So sánh mô hình sử dụng thêm thuộc tính học tập & hỗ trợ (`schoolsup`, `paid`, `higher`, `internet`, `activities`, `age`, `goout`, `freetime`, `health`, `Medu`, `Fedu`):

| Mô hình | F1 CV | Accuracy | F1 Test | ROC-AUC |
|---|---:|---:|---:|---:|
| Logistic Regression (Full) | 83.12% | 92.41% | 88.46% | 97.75% |
| Decision Tree (Full) | 80.85% | 89.87% | 85.19% | 92.05% |
| XGBoost (Full) | 84.87% | 89.87% | 85.19% | 96.66% |

## Lưu ý khoa học & Hạn chế

- Không sử dụng `G3` làm đặc trưng đầu vào (tránh rò rỉ dữ liệu).
- Toàn bộ bộ tiền xử lý (`SimpleImputer`, `StandardScaler`, `KMeans`) đều được `fit` bên trong từng fold CV và chỉ trên tập train.
- Mô hình được huấn luyện trên dữ liệu học sinh THPT Bồ Đào Nha (395 bản ghi). Không khẳng định đã kiểm chứng cho sinh viên đại học Việt Nam hoặc mọi ngành học.
- Khi người dùng nhập `failures > 3` hoặc giá trị ngoài miền huấn luyện, hệ thống cảnh báo **Out-of-Distribution** thay vì giả định độ tin cậy cao.