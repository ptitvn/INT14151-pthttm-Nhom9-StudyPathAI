# Báo cáo kỹ thuật • StudyPath AI

## 1. Câu hỏi nghiên cứu

Sau hai đợt kiểm tra, có thể nhận diện người cần hỗ trợ trước kỳ cuối hay không? Đề tài dùng một học phần Toán để giới hạn phạm vi. Hệ thống phân loại nguy cơ chưa đạt, đề xuất công việc cụ thể và cho phép cố vấn can thiệp. Đây là bản minh họa cho lớp đại học. Chưa có kết quả đo trên dữ liệu sinh viên PTIT.

## 2. Dữ liệu

P. Cortez (2008), [Student Performance, UCI Machine Learning Repository](https://doi.org/10.24432/C5TG7T), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Nguồn gốc là hai trường trung học ở Bồ Đào Nha. Dữ liệu kèm dự án được chuyển từ student-mat.csv, đổi dấu phân cách và chỉ giữ 5 cột số trên toàn bộ 395 dòng. Dữ liệu demo tài khoản sinh viên do chương trình tạo riêng.

| Cột | Ý nghĩa |
|---|---|
| G1, G2 | Điểm hai đợt trên 20. Website nhận trên 10 và nhân đôi |
| studytime | Mức giờ tự học tuần 1–4. Dưới 2, từ 2 đến dưới 5, 5 đến 10, trên 10 |
| failures | Số lần chưa đạt trước đây theo mã 0–3 của tập con |
| G3 | Điểm cuối trên 20. Quy ước G3 < 10 là lớp dương, chỉ dùng để tạo nhãn |

Không có ô trống. Không xóa dòng trùng sau rút gọn vì nhiều người có thể có cùng điểm và mức học. Không dùng G3 để dự báo chính nó. Không dùng thông tin nhạy cảm hoặc số lần vắng cả năm. Điểm G2 có tương quan mạnh với G3 nên chỉ dùng mô hình sau đợt 2.

## 3. CLO1 • Thực nghiệm

Chia phân tầng 80/20 với seed 42. Dùng 316 dòng huấn luyện và 79 dòng kiểm thử. So sánh bằng F1 trung bình trên 5 phần phân tầng trong tập huấn luyện. Cố định lựa chọn trước khi đánh giá tập kiểm thử. Việc chuẩn hóa và K-Means nằm trong pipeline của từng lượt, tránh học thông tin từ phần kiểm định.

| Phương pháp | F1 kiểm định | Accuracy test | Precision | Recall | F1 test |
|---|---:|---:|---:|---:|---:|
| Logistic Regression | 83,89% | 92,41% | 88,46% | 88,46% | 88,46% |
| Decision Tree | 87,93% | 89,87% | 82,14% | 88,46% | 85,19% |
| XGBoost | 85,93% | 89,87% | 82,14% | 88,46% | 85,19% |
| K-Means + Logistic | 83,29% | 94,94% | 95,83% | 88,46% | 92,00% |

Điểm gốc và mã băm dữ liệu nằm trong results.json. Cây sâu tối đa 4, mỗi lá ít nhất 9 dòng, có F1 kiểm định cao nhất. K-Means thêm khoảng cách đến 3 tâm vào các đặc trưng chuẩn hóa. Logistic thực hiện bước phân loại. XGBoost kết hợp 45 cây sâu tối đa 3. Logistic độc lập là mốc so sánh theo bài thực hành.

| Decision Tree | Dự đoán đạt | Dự đoán chưa đạt |
|---|---:|---:|
| Thực tế đạt | 48 | 5 |
| Thực tế chưa đạt | 3 | 23 |

Mô hình phát hiện 23/26 trường hợp cần hỗ trợ, bỏ sót 3 và báo nhầm 5. Precision = 23/28. Recall = 23/26. F1 = 2 × Precision × Recall / (Precision + Recall). Dù K-Means + Logistic đạt F1 test cao hơn ở lần chia này, đổi mô hình vì điểm test sẽ làm sai quy trình đánh giá độc lập. Tập kiểm thử nhỏ nên thứ hạng có thể đổi ở lần chia khác.

## 4. Từ dự đoán đến lộ trình

Điểm rủi ro của cây là tỷ lệ lớp dương tại lá, làm tròn theo phần trăm. Giá trị 0 hoặc 100 không đảm bảo kết quả thực tế. Ngưỡng giao diện do nhóm đề xuất là dưới 25 ổn định, 25–49 theo dõi, từ 50 cần hỗ trợ. Mức hiện tại theo G2 trên 10 dùng quy tắc dưới 5, từ 5 đến dưới 8, từ 8 trở lên. Cả hai chỉ là chỉ dấu tư vấn.

Sinh viên chọn chủ đề. Điểm giảm kích hoạt bước phân tích lỗi. Rủi ro cao hoặc từng trượt dẫn tới gợi ý gặp cố vấn. Mức tự học quyết định khối lượng. Tuần 3 phân nhánh cơ bản hoặc vận dụng. Tuần 4 gợi ý mục tiêu tự đánh giá. Khi cố vấn thay đổi nhiệm vụ, trạng thái hoàn thành tuần đó được đặt lại. Bài tự kiểm tra gồm 8 câu minh họa trên 4 chủ đề. Điểm tự kiểm tra không tham gia huấn luyện. Vector gồm 4 chiều mã chủ đề nhân 2, điểm G2/10 và rủi ro/100. pgvector tìm khoảng cách Euclid nhỏ nhất, SQLite dùng phép tính tương đương bằng Python.

## 5. CLO2 • Kiến trúc và vận hành

React gửi JSON đến FastAPI cùng nguồn. Backend xác thực cookie, kiểm tra vai trò, gọi mô hình cục bộ và ghi giao dịch qua SQLAlchemy. Bảng users lưu hồ sơ và mật khẩu đã băm có salt. sessions lưu mã phiên dạng băm và thời hạn 8 giờ. assessments lưu đầu vào, điểm rủi ro, lộ trình, tiến độ, nhận xét và phiên bản. practice là kho vector tùy chọn. Mỗi Pod dùng chung PostgreSQL và cùng mô hình đã đóng gói trong image. HPA điều chỉnh số Pod web. Prometheus thu metrics HTTP và Grafana hiển thị tải, độ trễ, RAM, CPU. Test tự động kiểm tra phân quyền và F1 kiểm định tối thiểu 0,65 cho từng mô hình.

## 6. Giới hạn và hướng phát triển

Phạm vi một lớp, một môn. Cố vấn nhìn thấy tất cả hồ sơ của lớp demo. Excel đọc một hồ sơ ở dòng 2. CSV xuất lịch sử. Bài tự kiểm tra không phải kỳ thi bảo mật. Mẫu UCI khác bối cảnh Việt Nam. Cần thu thập dữ liệu được phép, tách theo sinh viên và thời gian, hiệu chuẩn điểm rủi ro, đánh giá sai số theo nhóm và thử nghiệm hiệu quả lộ trình trước khi áp dụng thực tế. Không dùng kết quả để quyết định điểm, kỷ luật hay học bổng.
