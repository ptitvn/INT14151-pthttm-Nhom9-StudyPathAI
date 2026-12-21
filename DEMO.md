# Kịch bản bảo vệ 4 người • khoảng 5 phút

1. Thành viên 1 trình bày dữ liệu. Mở StudyPath.ipynb trong VS Code, cho xem 5 dòng đầu. Giải thích G3 chỉ tạo nhãn. Nêu nguồn UCI và giới hạn áp dụng tại PTIT.
2. Thành viên 2 mở Mô hình AI. Chọn lần lượt 4 dòng. Giải thích lý do chọn cây theo F1 kiểm định. Chỉ vào ô 3 trường hợp bị bỏ sót. Nếu cô hỏi vì sao không dùng duy nhất Accuracy, giải thích cần cân bằng báo nhầm và bỏ sót.
3. Thành viên 3 vào Sinh viên, Đánh giá mới, bấm Thử hồ sơ cần hỗ trợ, chọn Đạo hàm rồi Phân tích & lập lộ trình. Đánh dấu tuần 1, trả lời câu hỏi, xem Lịch sử. Thử hồ sơ có điểm cao hơn để so sánh. Điểm mô hình có thể giữ nguyên nếu hai hồ sơ thuộc cùng lá.
4. Đông phụ trách tích hợp và vận hành. Dùng hồ sơ cần hỗ trợ làm lần nhập cuối. Mở cửa sổ ẩn danh bằng tài khoản Cố vấn, lọc Cần hỗ trợ, chọn Đông và ghi nhận xét. Tải lại trang sinh viên để thấy thay đổi. Mở Quản trị, Hệ thống, kiểm tra phiên bản và /metrics. Nếu hạ tầng đã sẵn sàng, trình bày Grafana và HPA theo README.

## Câu hỏi nhanh

- AI nằm ở đâu? train.py học từ các kết quả cũ. app.py dùng predict_proba cho bản ghi mới. Phần mô tả nhiệm vụ dựa trên quy tắc và cho phép cố vấn sửa.
- Vì sao có K-Means mà vẫn cần Logistic? K-Means mô tả khoảng cách đến nhóm người có hồ sơ tương tự. Logistic học quan hệ giữa các đặc trưng và nhãn đạt hay chưa đạt.
- Nếu tăng giờ học mà điểm rủi ro không đổi? Cây chỉ dùng một số ngưỡng để chia. Dữ liệu quan sát không chứng minh tăng giờ học sẽ gây ra thay đổi điểm.
- Làm sao chạy khi mất mạng? Cài trước thư viện và chạy thử START_WINDOWS.bat. Dữ liệu, mã React đã build, mô hình và DB demo đều ở máy. Cần tải image trước nếu dùng Docker.
- Vì sao bản nhanh dùng SQLite? Tiện mở trên laptop. Khi trình bày yêu cầu PostgreSQL, dùng cấu hình Docker và kiểm tra trước buổi thi.
