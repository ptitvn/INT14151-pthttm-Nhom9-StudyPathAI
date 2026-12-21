# 06 · Mô tả Dataset Thực tế

- **Tên dataset:** Student Performance Data Set (`student-mat.csv`)
- **Tác giả:** P. Cortez & A. Silva (2008)
- **Nguồn chính thức:** UCI Machine Learning Repository — https://doi.org/10.24432/C5TG7T
- **Giấy phép:** Creative Commons Attribution 4.0 International (CC BY 4.0)
- **Số lượng bản ghi:** 395 học sinh (`student-mat.csv`), 649 học sinh (`student-por.csv`)
- **Số lượng thuộc tính:** 33 cột gốc
- **Đặc trưng sử dụng trong mô hình chính (có sẵn trước kỳ thi cuối kỳ):**
  - `G1`: Điểm giai đoạn 1 (0–20)
  - `G2`: Điểm giai đoạn 2 (0–20)
  - `studytime`: Mức tự học hàng tuần (1: <2g, 2: 2–5g, 3: 5–10g, 4: >10g)
  - `failures`: Số lần chưa đạt lớp trước đó (trong dataset gốc chỉ có 0–3)
  - `absences`: Số buổi nghỉ học (0–75)
- **Biến mục tiêu:** `G3 < 10` (1 = nguy cơ chưa đạt, 0 = đạt). `G3` **tuyệt đối không dùng làm đầu vào**.
- **Lưu ý trùng lặp:** Tài liệu gốc (`student.txt`) ghi nhận 382 học sinh xuất hiện ở cả hai tập Math và Portuguese. Vì vậy nhóm huấn luyện tách riêng trên `student-mat.csv`.
- **Hạn chế:** Dữ liệu học sinh THPT Bồ Đào Nha; chưa phải dữ liệu sinh viên đại học Việt Nam.
