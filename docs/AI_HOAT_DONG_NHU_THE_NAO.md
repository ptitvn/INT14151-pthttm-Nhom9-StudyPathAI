# AI Hoạt Động Như Thế Nào Trong StudyPath AI v2.1?

## 1. AI nằm ở đâu & Vì sao không cần ChatGPT vẫn là AI?
AI trong môn **Phát triển các hệ thống thông minh (INT14151)** tập trung vào **Học máy (Machine Learning)** được tự huấn luyện từ dữ liệu thật. Thay vì gọi API trả phí bên ngoài, nhóm tự xây dựng trọn vẹn pipeline Python (`Scikit-learn` + `XGBoost`) chạy hoàn toàn nội bộ với chi phí 0 đồng, tái lập được kết quả và giải thích được từng con số trước hội đồng.

## 2. Dữ liệu huấn luyện, Feature và Target
- **Nguồn dữ liệu thật:** `machine-learning/datasets/student-mat.csv` (UCI Student Performance, P. Cortez 2008, **395 bản ghi, 33 cột gốc**, giấy phép CC BY 4.0, DOI `10.24432/C5TG7T`).
- **5 đặc trưng đầu vào (`CORE_FEATURES` trong `machine-learning/preprocessing/preprocess.py`):**
  1. `G1` — điểm giai đoạn 1 (0–20)
  2. `G2` — điểm giai đoạn 2 / giữa kỳ (0–20)
  3. `studytime` — mức giờ tự học tuần (1–4)
  4. `failures` — số lần chưa đạt trước đây
  5. `absences` — số buổi vắng
- **Biến mục tiêu (`y`):** `G3 < 10` (`1` = nguy cơ chưa đạt, `0` = đạt). `G3` **tuyệt đối không đưa vào `X`** để tránh Data Leakage.

## 3. 4 thuật toán & Cách chọn mô hình tốt nhất
Hàm `build_candidates()` và `train_all()` trong `machine-learning/training/train_all.py`:
1. **Logistic Regression (Baseline):** Chuẩn hóa `StandardScaler` + phân loại tuyến tính.
2. **Decision Tree (`max_depth=4, min_samples_leaf=9`):** Học luật ngưỡng `if-else` trực quan.
3. **XGBoost (`n_estimators=45, max_depth=3, lr=0.08`):** Gradient Boosting kết hợp nhiều cây nông sửa sai số tuần tự.
4. **K-Means + Logistic Regression:** Dùng lớp `KMeansDistanceTransformer` (3 tâm cụm fit bên trong pipeline từng fold) tạo thêm 3 đặc trưng khoảng cách cho Logistic phân loại.

- **Cách chọn mô hình:** Cố định tiêu chí trước là **F1 trung bình trên 5-fold Stratified Cross-Validation** của tập train (316 dòng). **Không nhìn tập test (79 dòng) để chọn.**
- **Kết quả thực tế:** **XGBoost** đạt F1 CV cao nhất (**86.38%**), Accuracy Test **91.14%**, F1 Test **86.79%**, ROC-AUC **98.26%**.

## 4. `model.predict_proba()` & AI Explainability hoạt động thế nào?
Trong `machine-learning/inference/predictor.py`:
- Hàm `predict_risk()` gọi `model.predict_proba(frame)[0, 1]` để lấy xác suất ước tính thuộc lớp nguy cơ (nhân 100 làm chỉ số rủi ro tham khảo).
- Hàm `_explain_prediction()` giải thích **theo đúng thuật toán đang chạy**:
  - **XGBoost:** dùng `clf.get_booster().predict(DMatrix, pred_contribs=True)` tính **TreeSHAP cục bộ** cho đúng hồ sơ của sinh viên (giá trị dương = kéo tăng rủi ro, âm = giảm rủi ro).
  - **Decision Tree:** trích xuất `clf.decision_path()` thật.
  - **Logistic / K-Means + Logistic:** tính đóng góp tuyến tính `coef_ × z` và khoảng cách cụm.
- **Phân biệt minh bạch:**
  - *Machine Learning thật:* Dự đoán rủi ro (`predict_risk`), Giải thích cục bộ (`_explain_prediction`), What-If Simulator (`POST /api/ai/simulate`).
  - *Quy tắc nghiệp vụ (Rule-based):* Nâng cảnh báo khi `failures >= 3`, phân tích điểm mạnh/yếu (`analyze_strengths_weaknesses`), thuật toán lập lịch học (`generate_personalized_schedule`), ưu tiên câu hỏi sai/chưa làm (`start_quiz`).

## 5. AI What-If Simulator hoạt động thế nào?
Endpoint `POST /api/ai/simulate` trong `backend/app/api/ai.py` nhận hai điểm dữ liệu `baseline` và `simulated`, chạy qua **cùng hàm `predict_risk()` và cùng phiên bản model active**, trả về chênh lệch thực tế (`delta_risk`) mà **không ghi đè điểm thật** và **không tạo assessment mới**. Nếu kéo slider mà kết quả không đổi, hệ thống giải thích minh bạch rằng giá trị mới vẫn thuộc cùng vùng phân chia của mô hình.

## 6. Giới hạn hiện tại của AI
- Tập huấn luyện là học sinh THPT môn Toán ở Bồ Đào Nha (395 dòng), chưa phải dữ liệu đại học Việt Nam đa ngành.
- `failures > 3` nằm ngoài miền huấn luyện UCI (0–3) nên luôn bật cờ `out_of_distribution = true` kèm cảnh báo rõ ràng.
- Điểm rủi ro chưa hiệu chuẩn xác suất và không chứng minh quan hệ nhân quả.
