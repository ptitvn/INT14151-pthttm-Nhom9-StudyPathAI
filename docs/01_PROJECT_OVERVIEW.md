# 01 · Tổng quan Dự án StudyPath AI

- **Môn học:** Phát triển các hệ thống thông minh (`INT14151`)
- **Đề tài 13:** Hệ thống Gợi ý Lộ trình Học tập và Phân loại Trình độ Sinh viên
- **Nhóm thực hiện:** Nhóm 9 (4 thành viên)
- **Mục tiêu:** Nền tảng hỗ trợ học tập mở dành cho sinh viên mọi trường đại học, cao đẳng, học viện và mọi ngành học — chi phí vận hành 0 đồng.
- **Slogan:** *"Hiểu năng lực, định hướng tương lai."*

## Vấn đề giải quyết so với bản gốc
1. Tái cấu trúc từ 2 file monolithic (`app.py`, `main.jsx`) thành kiến trúc module rõ ràng (`frontend/`, `backend/`, `machine-learning/`, `infrastructure/`, `tests/`, `docs/`).
2. Mở rộng từ 1 môn Toán / 4 chủ đề thành nền tảng đa trường, đa khoa, đa ngành với 56 môn học mẫu minh họa và hỗ trợ tự nhập môn/chủ đề tùy ý.
3. Gỡ bỏ giới hạn cứng `failures <= 3`: lưu nguyên giá trị thực tế (`0, 3, 5, 10...`) và bật cảnh báo Out-of-Distribution minh bạch.
4. Bổ sung đầy đủ 4 vai trò (`STUDENT`, `LECTURER`, `ADVISOR`, `ADMIN`) với phân quyền chặt tại backend.
5. Tách thông tin kỹ thuật ML (Confusion Matrix, CV F1, 4 mô hình) sang khu vực Quản trị; trang Sinh viên tập trung vào điểm mạnh/yếu, yếu tố liên quan và lộ trình hành động.
