# Lịch sử Phiên bản (Changelog) — StudyPath AI

## v2.0.0 — Bản nâng cấp toàn diện
- Refactor toàn bộ mã nguồn thành `frontend/`, `backend/`, `machine-learning/`, `infrastructure/`, `tests/`, `docs/`.
- Thiết kế schema chuẩn hóa **38 bảng** với **Alembic migration**.
- Hỗ trợ đa trường, đa khoa, đa ngành, **56 môn học mẫu** (16 nhóm ngành), tự nhập môn/chủ đề tùy ý.
- Hỗ trợ thang điểm **4, 10, 20, 100**, điểm chữ và mô phỏng điểm cần đạt.
- Gỡ bỏ giới hạn cứng `failures <= 3` và bật cảnh báo **Out-of-Distribution**.
- Mở rộng ngân hàng câu hỏi lên **112 câu hỏi** thuộc **15 môn học**.
- Giao diện mới React JSX + Vite + Tailwind + Recharts + Dark/Light Mode + Stepper 5 bước phân tích AI.
- Siết chặt tự đăng ký chỉ tạo `STUDENT`, bổ sung xác nhận mật khẩu.
- Bổ sung 4 biểu đồ ML mới (`correlation_heatmap.png`, `score_distribution.png`, `feature_importance.png`, `decision_tree.png`).
- Bổ sung script Windows: `START_WINDOWS.bat`, `START_DOCKER.bat`, `STOP_DOCKER.bat`, `RUN_TESTS.bat`, `TRAIN_MODEL.bat`.

## v1.0.0 — Snapshot gốc
- Bản đầu tiên gồm `app.py`, `main.jsx`, `train.py`, `practice.py`, 1 môn Toán và 8 câu hỏi mẫu.
