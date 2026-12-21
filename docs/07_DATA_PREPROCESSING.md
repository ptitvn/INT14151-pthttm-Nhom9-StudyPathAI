# 07 · Quy trình Tiền xử lý Dữ liệu

Thực thi trong `machine-learning/preprocessing/preprocess.py` và minh họa chi tiết trong `machine-learning/notebooks/02_Data_Preprocessing.ipynb`:
1. Đọc CSV bằng Pandas (`sep=';'` cho file UCI gốc).
2. Kiểm tra `head()`, `info()`, `describe()`, missing values, duplicate rows.
3. Phân tích ngoại lai bằng phương pháp **IQR** ($[Q_1 - 1.5 \cdot IQR,\; Q_3 + 1.5 \cdot IQR]$) và trực quan hóa **Boxplot**.
4. Tách `X` (5 đặc trưng: `G1, G2, studytime, failures, absences`) và nhãn `y = (G3 < 10).astype(int)` — **không đưa `G3` vào `X`**.
5. **Chia Train/Test (80/20 Stratified, `random_state=42`) TRƯỚC khi `fit` bất kỳ bộ tiền xử lý nào** để tránh Data Leakage.
6. Sử dụng `Pipeline` (`SimpleImputer` + `StandardScaler` cho mô hình tuyến tính/K-Means).
7. Với biến thể mở rộng 33 cột, sử dụng `ColumnTransformer` + `OneHotEncoder(handle_unknown="ignore")`.
