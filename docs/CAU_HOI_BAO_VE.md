# Bộ 52 Câu hỏi & Trả lời Bảo vệ Đồ án (StudyPath AI v2.1)

## A. Kiến thức Python, Pandas & Tiền xử lý (1–10)
1. **Tại sao chọn Python?** Hệ sinh thái ML/Data chuẩn ngành (`pandas`, `scikit-learn`, `xgboost`) và FastAPI hiệu năng cao.
2. **Pandas làm gì trong dự án?** Đọc CSV (`read_csv`), thống kê (`describe`), kiểm tra missing/duplicate, tính phân vị IQR và tạo `DataFrame` cho inference (`preprocess.py`, `predictor.py`).
3. **Cách xử lý dữ liệu thiếu (missing values)?** Dùng `SimpleImputer(strategy="median")` cho biến số và `most_frequent` cho biến phân loại bên trong `Pipeline`.
4. **Phát hiện ngoại lai bằng IQR như thế nào?** Tính $Q_1, Q_3, IQR = Q_3 - Q_1$, ngưỡng $[Q_1 - 1.5\cdot IQR,\; Q_3 + 1.5\cdot IQR]$ và trực quan hóa bằng `boxplots_iqr.png`.
5. **Tại sao giữ lại ngoại lai ở `absences`?** Vì sinh viên nghỉ nhiều buổi là hành vi có thật, không phải lỗi đo đạc.
6. **Vì sao phải dùng `StandardScaler`?** Logistic Regression và K-Means nhạy với độ lớn thang đo (`absences` 0–75 vs `studytime` 1–4); chuẩn hóa đưa về mean 0, std 1.
7. **Decision Tree và XGBoost có cần `StandardScaler` không?** Không bắt buộc vì cây chia theo thứ tự ngưỡng, nên trong `build_candidates()` ta để `scale=False`.
8. **Data Leakage là gì?** Rò rỉ thông tin từ tập test hoặc nhãn tương lai (`G3`) vào quá trình huấn luyện/chuẩn hóa.
9. **Nhóm chống Data Leakage bằng cách nào?** Không đưa `G3` vào `X`; chia `train_test_split` trước; bọc toàn bộ `Imputer`, `Scaler`, `KMeans` trong `sklearn.pipeline.Pipeline`.
10. **Vì sao không gộp `student-mat.csv` và `student-por.csv` rồi chia ngẫu nhiên?** Vì có hàng trăm học sinh trùng lặp giữa 2 file; chia ngẫu nhiên sẽ làm cùng một học sinh xuất hiện ở cả train và test.

## B. Machine Learning & 4 Thuật toán (11–24)
11. **AI nằm ở đâu trong dự án?** Huấn luyện 4 mô hình phân loại (`train_all.py`), dự đoán rủi ro + giải thích TreeSHAP (`predictor.py`), và What-If Simulator (`POST /api/ai/simulate`).
12. **Vì sao không cần ChatGPT vẫn là AI?** Machine Learning phân loại có giám sát trên dữ liệu thực là cốt lõi của hệ thống thông minh học phần INT14151, không phụ thuộc API trả phí.
13. **Tại sao dùng 4 thuật toán?** Để đối chiếu khoa học giữa mô hình tuyến tính (Logistic), cây đơn (Decision Tree), tăng cường độ dốc (XGBoost), và kết hợp phân cụm không giám sát (K-Means + Logistic).
14. **Vai trò của Logistic Regression?** Là mô hình baseline đơn giản, nhanh, dễ giải thích.
15. **Decision Tree chia nút theo tiêu chí nào?** Giảm tối đa độ hỗn loạn Gini Impurity, giới hạn `max_depth=4`, `min_samples_leaf=9` để tránh overfitting.
16. **XGBoost hoạt động thế nào?** Xây dựng tuần tự 45 cây nông (`max_depth=3`), mỗi cây mới sửa sai số phần dư của tổng các cây trước bằng tối ưu hóa gradient.
17. **Tại sao không dùng K-Means trực tiếp để tính Accuracy?** K-Means là học không giám sát (không dùng nhãn); nhóm dùng khoảng cách đến 3 tâm cụm làm đặc trưng bổ sung cho Logistic Regression (`KMeansDistanceTransformer`).
18. **Overfitting là gì và kiểm soát ra sao?** Mô hình thuộc lòng dữ liệu train nhưng kém trên dữ liệu mới; kiểm soát bằng `max_depth`, `min_samples_leaf`, `subsample`, và 5-fold Stratified CV.
19. **Tại sao dùng StratifiedKFold?** Bảo toàn tỷ lệ lớp nguy cơ (~33%) đồng đều ở cả 5 fold.
20. **Accuracy khác Precision, Recall, F1 như thế nào?** Precision = $TP/(TP+FP)$ (ít báo nhầm), Recall = $TP/(TP+FN)$ (ít bỏ sót), F1 = trung bình điều hòa của Precision và Recall.
21. **ROC-AUC đo điều gì?** Khả năng phân tách hai lớp của mô hình trên mọi ngưỡng xác suất (XGBoost đạt 98.26%).
22. **Tại sao chọn XGBoost mà không chọn theo điểm Test?** Quy tắc cố định trước là chọn theo **F1 CV 5-fold trên tập train** (XGBoost đạt 86.38% cao nhất).
23. **`predict_proba()` trả về gì?** Xác suất ước tính thuộc lớp 0 (đạt) và lớp 1 (nguy cơ); nhóm lấy cột `[0, 1]` và nhấn mạnh đây là điểm tham khảo chưa hiệu chuẩn.
24. **Biến thể 17 đặc trưng mở rộng cho kết quả ra sao?** F1 CV của XGBoost Full (84.87%) thấp hơn bản 5 đặc trưng cốt lõi (86.38%) do tập mẫu nhỏ (395 dòng) dễ nhiễu khi nhiều chiều.

## C. AI Explainability, What-If & Hạn chế (25–34)
25. **AI Explainability trong v2.1 hoạt động thế nào?** Với XGBoost, gọi `pred_contribs=True` để trích xuất **TreeSHAP cục bộ** thật cho từng sinh viên; với Decision Tree trích `decision_path()`; với Logistic tính `coef_ × z`.
26. **Khác biệt giữa Global Importance và Local Explanation?** Global đo mức dùng đặc trưng trên toàn tập huấn luyện; Local giải thích vì sao **hồ sơ cụ thể này** có rủi ro cao hay thấp.
27. **What-If Simulator (`POST /api/ai/simulate`) có bịa số liệu không?** Không. Backend gọi thẳng `predict_risk()` trên cùng model active cho cả `baseline` và `simulated`, không ghi đè điểm thật và không tạo assessment mới.
28. **Tại sao kéo slider đôi khi rủi ro không đổi?** Vì mô hình dạng cây chia không gian thành các vùng ngưỡng rời rạc; thay đổi nhỏ trong cùng vùng cho ra cùng dự đoán (UI hiển thị `same_region_note` giải thích rõ).
29. **Nếu sinh viên nhập `failures = 5` hoặc `10` thì sao?** Không bị cắt về 3; hệ thống lưu nguyên giá trị thực và bật cảnh báo **Out-of-Distribution** vì tập UCI chỉ có `0–3`.
30. **Chức năng nào là ML, chức năng nào là Rule-based?** Dự đoán rủi ro, TreeSHAP, What-If là **ML**; lập lịch học, nâng cảnh báo khi `failures >= 3`, gợi ý hành động và chọn câu hỏi sai/chưa làm là **Rule-based**.
31. **Tương quan khác nhân quả thế nào?** Điểm G2 cao đi kèm G3 cao là tương quan lịch sử; mô hình không khẳng định thay đổi một biến đơn lẻ chắc chắn tạo ra điểm cuối kỳ tương ứng.
32. **Mô hình có áp dụng chuẩn cho mọi sinh viên đại học VN chưa?** Chưa — dataset gốc là THPT Bồ Đào Nha; hệ thống luôn hiển thị cảnh báo phạm vi với môn ngoài Toán.
33. **Có dùng AI để tự động đánh trượt sinh viên không?** Tuyệt đối không; chỉ dùng làm cảnh báo hỗ trợ học tập sớm.
34. **Hướng phát triển tiếp theo của phần AI?** Thu thập dữ liệu đại học Việt Nam được phép và ẩn danh, áp dụng GroupKFold theo sinh viên, và hiệu chuẩn xác suất (Platt/Isotonic Calibration).

## D. Backend, Database, Frontend & Bảo mật (35–44)
35. **Kiến trúc Backend được tổ chức thế nào?** Phân lớp rõ trong `backend/app/`: `api/`, `core/`, `database/`, `models/`, `schemas/`, `services/`, `migrations/`.
36. **Database có bao nhiêu bảng và quản lý migration ra sao?** 40 bảng chuẩn hóa (PK, FK, Index, Unique, Check, timestamps), quản lý bằng Alembic (`d22c80fceace` → `a91c3e2b7f10`).
37. **Khi giảng viên sửa câu hỏi, lịch sử bài thi đã nộp có bị sai lệch không?** Không — khi nộp bài, `submit_quiz()` lưu `question_snapshot` (nội dung + đáp án tại thời điểm làm bài) vào `quiz_answers`.
38. **Phát hiện câu hỏi tương tự hoạt động ra sao?** Tính Cosine Similarity trên vectơ khái niệm (`vector_search.py`), hỗ trợ PostgreSQL `pgvector` (và fallback Python khi dùng SQLite), debounce 500ms và loại trừ chính câu đang sửa (`exclude_id`).
39. **Làm sao chống gian lận khi làm bài kiểm tra?** Endpoint `/api/quizzes/start` không trả `is_correct` hay `explanation`; chấm điểm hoàn toàn tại backend khi nộp bài.
40. **Phân quyền 4 vai trò bảo vệ dữ liệu ra sao?** Kiểm tra ở mọi endpoint: `STUDENT` chỉ thấy dữ liệu của mình, `LECTURER` chỉ thấy lớp mình phụ trách, `ADVISOR` chỉ thấy sinh viên được phân công, `ADMIN` quản trị hệ thống.
41. **Người dùng có tự đăng ký quyền Admin/Giảng viên được không?** Không — `/api/auth/register` luôn gán `role = "STUDENT"`.
42. **Mật khẩu và phiên đăng nhập được bảo mật thế nào?** PBKDF2-HMAC-SHA256 (310.000 vòng + salt ngẫu nhiên); session token băm SHA-256 lưu DB; cookie `HttpOnly` + `SameSite=Lax` + CSRF header `X-Study: 1`.
43. **Vì sao điểm chưa nhập không bị tính là 0?** Tránh làm tụt GPA giả khi sinh viên đang học dở kỳ (`grading.py` chỉ tính trên trọng số đã nhập và chỉ xuất tổng kết khi tổng = 100%).
44. **Frontend dùng công nghệ gì?** React 19 (JSX, không dùng TSX), Vite 6, Tailwind CSS, React Router, Recharts, Lucide React, Light/Dark Mode, responsive 360px–1920px.

## E. MLOps, DevOps, Docker, CI/CD & K8s (45–52)
45. **MLOps nằm ở đâu trong dự án?** Model Registry có versioning + quality gate (`CV F1 >= 0.65`), MLflow tracking (`LOG_MLFLOW=1`), DVC pipeline (`dvc.yaml`, `params.yaml`), và background retraining job.
46. **Docker Compose gồm những dịch vụ nào?** `db` (PostgreSQL 17 + pgvector), `backend` (FastAPI), `frontend` (Nginx SPA + API proxy), cùng các profile `mlflow`, `mailpit`, `prometheus`, `grafana`.
47. **GitHub Actions kiểm tra những gì?** Build frontend, kiểm tra Alembic migration, huấn luyện 4 mô hình ML, Pytest SQLite, build Docker images, chạy Docker Compose + Health check + **Alembic & Pytest trực tiếp trên PostgreSQL + pgvector**.
48. **Prometheus & Grafana theo dõi chỉ số nào?** Số request (`study_requests_total`), độ trễ (`study_duration_seconds`), số lượt dự đoán (`study_predictions_total`), độ trễ inference (`study_inference_seconds`), phiên bản model active (`study_active_model_info`).
49. **Kubernetes HPA hoạt động thế nào?** `infrastructure/kubernetes/k8s.yaml` cấu hình `autoscaling/v2` mở rộng `study-backend` từ 1 đến 4 Pod khi CPU vượt 60%.
50. **Readiness Probe khác Liveness Probe thế nào?** Readiness kiểm tra Pod đã sẵn sàng nhận traffic chưa; Liveness kiểm tra Pod có bị treo để Kubernetes khởi động lại.
51. **Vì sao hỗ trợ cả SQLite lẫn PostgreSQL?** SQLite giúp chạy Quick Demo 1-click trên Windows 11 (`START_WINDOWS.bat`), còn PostgreSQL + pgvector phục vụ triển khai chuẩn hệ thống (Docker/K8s).
52. **Làm sao tránh lộ secrets trên GitHub?** Dùng `.env.example`, chặn `.env`, `*.db`, `.venv/`, `node_modules/`, `registry/`, `mlruns/` trong `.gitignore`, và luôn rà `git diff --cached` trước khi commit.
