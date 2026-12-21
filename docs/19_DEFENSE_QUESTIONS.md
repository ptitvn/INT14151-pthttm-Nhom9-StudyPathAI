# 19 · Bộ 42 Câu hỏi & Trả lời Bảo vệ Cuối kỳ (Đề tài 13 · Nhóm 9)

1. **AI nằm ở đâu trong dự án?**  
   AI (Machine Learning) nằm ở `machine-learning/`: huấn luyện 4 mô hình phân loại có giám sát và bán kết hợp (`Logistic Regression`, `Decision Tree`, `XGBoost`, `K-Means + Logistic`) trên dữ liệu UCI để dự đoán nguy cơ chưa đạt môn (`G3 < 10/20`). Phần lập lịch học tập sử dụng thuật toán lập lịch theo ràng buộc ngày thi và quy tắc (rule-based).

2. **Tại sao nhóm sử dụng Python cho Backend và ML?**  
   Hệ sinh thái khoa học dữ liệu và ML phong phú (Pandas, NumPy, Scikit-learn, XGBoost, Joblib, Matplotlib, Seaborn) kết hợp FastAPI hiệu năng cao, tự sinh tài liệu Swagger (`/docs`).

3. **Tại sao không sử dụng ChatGPT/Gemini API?**  
   Đề bài yêu cầu tự xây dựng và đánh giá mô hình ML thực nghiệm (CLO1), chi phí vận hành 0 đồng, không phụ thuộc Internet hay API trả phí, và đảm bảo tính tái lập kết quả.

4. **4 mô hình trong đề tài là gì?**  
   Logistic Regression (baseline), Decision Tree, XGBoost, và K-Means kết hợp Logistic Regression.

5. **Tại sao chọn Logistic Regression làm baseline?**  
   Đơn giản, nhanh, ít tham số, dễ giải thích và cho xác suất mượt — là chuẩn đối chiếu trước khi thử các mô hình phi tuyến phức tạp hơn.

6. **Decision Tree hoạt động như thế nào?**  
   Chia không gian đặc trưng theo các ngưỡng `if-else` sao cho giảm tối đa độ hỗn loạn Gini/Entropy tại mỗi nút.

7. **XGBoost hoạt động như thế nào?**  
   Là thuật toán Gradient Boosting: xây dựng tuần tự nhiều cây quyết định nông (`max_depth=3`), mỗi cây mới tập trung sửa sai số phần dư của tổng các cây trước.

8. **K-Means khác Classification như thế nào?**  
   K-Means là học **không giám sát** (chỉ gom cụm theo khoảng cách, không có nhãn). Do đó nhóm KHÔNG lấy nhãn cụm K-Means để tính Accuracy trực tiếp, mà biến **khoảng cách tới 3 tâm cụm** thành đặc trưng đầu vào cho `LogisticRegression`.

9. **Tại sao phải chuẩn hóa dữ liệu (`StandardScaler`)?**  
   Các đặc trưng có thang đo khác nhau (`G1/G2` từ 0–20, `absences` từ 0–75). Logistic Regression và K-Means dựa trên khoảng cách/độ lớn trọng số nên cần chuẩn hóa về mean 0, std 1.

10. **Data Leakage (rò rỉ dữ liệu) là gì?**  
    Là khi thông tin của tập kiểm thử (hoặc nhãn tương lai như `G3`) lọt vào quá trình huấn luyện hoặc tiền xử lý, làm điểm đánh giá cao giả tạo.

11. **Nhóm tránh Data Leakage bằng cách nào?**  
    Loại bỏ `G3` khỏi đầu vào `X`; chia `train_test_split` trước; đặt toàn bộ `SimpleImputer`, `StandardScaler`, `KMeans` vào `Pipeline` để `fit` riêng bên trong từng fold CV.

12. **Overfitting là gì và cách kiểm soát?**  
    Là mô hình học quá sát dữ liệu train nhưng kém trên dữ liệu mới. Nhóm kiểm soát bằng giới hạn `max_depth`, `min_samples_leaf`, `subsample`, và đánh giá bằng 5-fold Stratified CV.

13. **Accuracy khác F1-score như thế nào?**  
    Accuracy đo tỷ lệ đúng chung (dễ đánh lừa khi mất cân bằng lớp). F1-score là trung bình điều hòa của Precision và Recall, cân bằng giữa báo nhầm (FP) và bỏ sót sinh viên nguy cơ (FN).

14. **ROC-AUC có ý nghĩa gì?**  
    Đo khả năng phân tách hai lớp của mô hình trên mọi ngưỡng quyết định (0.5 là đoán ngẫu nhiên, 1.0 là phân tách hoàn hảo).

15. **Tiêu chí chọn mô hình cuối cùng của nhóm là gì?**  
    Cố định trước là **F1 trung bình trên 5-fold Stratified Cross-Validation** của tập train. Không chọn mô hình bằng cách nhìn đi nhìn lại tập test.

16. **Mô hình nào được chọn thực tế?**  
    Trên lần chạy mới nhất của `student-mat.csv`, **XGBoost** đạt F1 CV cao nhất (**86,38%**), tiếp theo là Decision Tree (84,51%), K-Means + Logistic (83,82%), Logistic Regression (81,89%).

17. **Dữ liệu lấy từ đâu và có giấy phép gì?**  
    Dataset công khai **UCI Student Performance** (`student-mat.csv`, 395 dòng, 33 cột, P. Cortez 2008), giấy phép **CC BY 4.0**, DOI `10.24432/C5TG7T`.

18. **Tại sao có 382 sinh viên trùng giữa `student-mat.csv` và `student-por.csv`?**  
    Theo tài liệu gốc UCI (`student.txt`), 382 học sinh học cả hai môn. Nếu gộp tùy tiện rồi chia ngẫu nhiên sẽ gây rò rỉ sinh viên giữa train và test, nên nhóm huấn luyện tách biệt trên `student-mat.csv`.

19. **Mô hình có áp dụng chính xác cho mọi ngành đại học Việt Nam không?**  
    **Chưa.** Dataset gốc là học sinh THPT môn Toán ở Bồ Đào Nha. Website vẫn hỗ trợ quản lý đa trường/đa ngành, nhưng đối với môn khác hệ thống luôn gắn nhãn phân biệt và cảnh báo rõ phạm vi tham khảo.

20. **Nếu sinh viên trượt 5 hoặc 10 lần thì hệ thống xử lý thế nào?**  
    Hệ thống **không giới hạn cứng ở 3 lần** và không tự sửa 5 thành 3. Giá trị thực tế được lưu nguyên vẹn vào database; vì dataset gốc chỉ có `failures` từ 0–3 nên predictor bật cờ `out_of_distribution = true` và cảnh báo người dùng.

21. **Nếu sinh viên nhập điểm vượt thang hoặc số lần chưa đạt âm thì sao?**  
    Pydantic schema và frontend validation đều từ chối (HTTP 400/422) với thông báo tiếng Việt có dấu rõ ràng.

22. **Tại sao điểm chưa nhập không bị coi là 0?**  
    Nếu coi điểm trống là 0 sẽ làm sai lệch nghiêm trọng GPA hiện tại của sinh viên đang học dở kỳ. Hệ thống chỉ tính TB trên trọng số đã nhập và chỉ xuất tổng kết chính thức khi tổng trọng số = 100%.

23. **Vì sao sinh viên không thấy Confusion Matrix hay tên thuật toán?**  
    Để tối ưu trải nghiệm người dùng học tập: sinh viên chỉ cần hiểu điểm mạnh, điểm yếu, yếu tố liên quan và việc cần làm. Toàn bộ chỉ số kỹ thuật ML đặt ở trang Quản trị (`/admin/models`).

24. **Lộ trình học tập cá nhân hóa hoạt động thế nào?**  
    Thuật toán lập lịch tính số buổi học thực tế từ hôm nay đến ngày thi (bỏ qua ngày bận, không xếp ngày quá khứ), phân bổ chủ đề, thêm buổi ôn tập/kiểm tra thử và cảnh báo nếu quỹ giờ ít hơn mức khuyến nghị.

25. **Vector Database (pgvector) nằm ở đâu?**  
    Được dùng trong tìm kiếm câu hỏi tương tự (`find_similar_question_ids` trong `vector_search.py`). Khi chạy PostgreSQL + `PGVECTOR=1`, dữ liệu vector lưu trong bảng `question_vectors` và truy vấn bằng toán tử `<=>` (Cosine distance). Khi chạy SQLite Quick Demo có fallback Cosine bằng Python.

26. **Tại sao không lưu đáp án đúng về Frontend khi làm bài kiểm tra?**  
    Để chống gian lận (mở DevTools xem JSON). Endpoint `/api/quizzes/start` chỉ trả câu hỏi & lựa chọn; đáp án và giải thích chỉ trả sau khi nộp bài qua `/api/quizzes/{id}/submit`.

27. **MLOps nằm ở đâu trong dự án?**  
    Model Registry có versioning trong `machine-learning/models/registry/`, experiment tracking bằng **MLflow**, pipeline tái lập bằng **DVC** (`dvc.yaml` + `params.yaml`), và quality gate (`CV F1 >= 0.65`) khi huấn luyện lại bằng background job.

28. **DVC có tác dụng gì?**  
    Quản lý phiên bản dataset, tham số (`params.yaml`) và các bước chạy pipeline để tái tạo lại chính xác kết quả thực nghiệm.

29. **Hệ thống có những vai trò nào và phân quyền ra sao?**  
    4 vai trò: `STUDENT` (chỉ truy cập dữ liệu của mình), `LECTURER` (chỉ lớp mình phụ trách), `ADVISOR` (chỉ sinh viên được phân công), `ADMIN` (toàn quyền). Mọi kiểm tra đều thực thi tại Backend.

30. **Người dùng có thể tự đăng ký quyền Admin không?**  
    Không. Endpoint `/api/auth/register` chỉ chấp nhận `STUDENT`, `LECTURER`, `ADVISOR`; trong đó `LECTURER` và `ADVISOR` ở trạng thái `PENDING` cho tới khi Admin phê duyệt.

31. **Mật khẩu được bảo mật như thế nào?**  
    Băm bằng **PBKDF2-HMAC-SHA256** (310.000 vòng, có salt ngẫu nhiên riêng cho từng mật khẩu). Session token cũng được băm SHA-256 trước khi lưu vào bảng `user_sessions`.

32. **Chống CSRF bằng cách nào?**  
    Cookie `HttpOnly` + `SameSite=Lax` kết hợp bắt buộc header `X-Study: 1` cho mọi yêu cầu ghi dữ liệu (`/api/*` non-GET).

33. **Docker Compose gồm những dịch vụ nào?**  
    `db` (PostgreSQL 17 + pgvector), `backend` (FastAPI), `frontend` (Nginx + React build), cùng các profile tùy chọn: `mlflow`, `mailpit`, `prometheus`, `grafana`.

34. **Kubernetes có tác dụng gì?**  
    Quản lý triển khai container tự động, tự khởi động lại khi lỗi (`livenessProbe`), chỉ nhận traffic khi sẵn sàng (`readinessProbe`), quản lý cấu hình qua `ConfigMap`/`Secret` và mở rộng tự động.

35. **Horizontal Pod Autoscaler (HPA) hoạt động thế nào?**  
    File `infrastructure/kubernetes/k8s.yaml` cấu hình HPA từ 1 đến 4 Pod `study-backend` dựa trên mức CPU mục tiêu **60%** thông qua Metrics Server.

36. **Monitoring theo dõi những chỉ số nào?**  
    Endpoint `/metrics` xuất theo chuẩn Prometheus: số lượng request theo method/path/status (`study_requests_total`), độ trễ (`study_duration_seconds`), số lượt dự đoán AI (`study_predictions_total`), độ trễ inference (`study_inference_seconds`), và phiên bản mô hình đang chạy (`study_active_model_info`).

37. **GitHub Actions kiểm tra những gì?**  
    File `.github/workflows/ci.yml` tự động: build React frontend, kiểm tra Alembic migration, huấn luyện & kiểm định 4 mô hình ML, chạy Pytest, build cả 2 Docker image và hỗ trợ self-hosted deploy khi `LOCAL_DEPLOY=yes`.

38. **Alembic có vai trò gì?**  
    Quản lý migration schema database có phiên bản (`backend/migrations/`), không xóa dữ liệu khi khởi động lại app.

39. **Cách chạy lại dự án sau khi tắt máy?**  
    Nhấp đúp `START_WINDOWS.bat` (chế độ Quick Demo) hoặc chạy `docker compose up -d` (chế độ Full System).

40. **Tại sao có thể chạy Quick Demo bằng SQLite?**  
    Giúp bất kỳ sinh viên hoặc giảng viên nào tải về trên Windows 11 đều mở được ngay mà không cần cài Docker, còn chế độ đầy đủ vẫn dùng PostgreSQL + pgvector đúng yêu cầu CLO2.

41. **Sự khác biệt giữa tương quan và nhân quả trong dự đoán điểm là gì?**  
    Điểm giữa kỳ cao thường đi kèm điểm cuối kỳ cao (tương quan), nhưng mô hình không khẳng định một yếu tố đơn lẻ (như chỉ tăng số giờ tự học) chắc chắn làm tăng điểm.

42. **Hướng phát triển tiếp theo là gì?**  
    Thu thập dữ liệu đại học Việt Nam được phép và ẩn danh, hiệu chuẩn xác suất (Platt/Isotonic Calibration), tách train/test theo nhóm sinh viên (GroupKFold) và thử nghiệm A/B hiệu quả thực tế của lộ trình học tập.
