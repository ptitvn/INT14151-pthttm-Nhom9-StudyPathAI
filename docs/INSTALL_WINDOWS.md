# Hướng dẫn cài đặt và chạy trên Windows 11 (StudyPath AI v2.2 Final)

## Cách 1: Chạy nhanh bằng SQLite (Khuyến nghị khi demo tại lớp)
1. Cài **Python 3.12 x64** (tích chọn *Add Python to PATH*).
2. Nhấp đúp **`START_WINDOWS.bat`** (hoặc chạy `.\START_WINDOWS.bat` trong PowerShell).
3. Script tự động:
   - Tạo môi trường ảo `.venv` và cài đặt thư viện Python.
   - Sử dụng bản giao diện React đã build sẵn (kèm font tiếng Việt offline **Be Vietnam Pro**).
   - Huấn luyện 4 mô hình ML nếu chưa có `machine-learning/models/registry/current`.
   - Khởi tạo database SQLite `study.db` (121 câu hỏi mẫu trên 15 môn học, 56 môn thuộc 16 nhóm ngành).
4. Mở trình duyệt tại: **`http://127.0.0.1:8000`**
5. Nhấn `Ctrl + C` trong cửa sổ terminal để dừng server.

## Cách 2: Chạy đầy đủ với Docker Compose (PostgreSQL 17 + pgvector)
1. Mở **Docker Desktop**.
2. Chạy **`START_DOCKER.bat`** hoặc:
   ```powershell
   copy .env.example .env
   docker compose up -d --build
   # Bật thêm MLflow + Mailpit + Prometheus + Grafana:
   docker compose --profile full up -d --build
   ```
3. Truy cập:
   - Giao diện Web: `http://127.0.0.1:5173`
   - API Swagger Docs: `http://127.0.0.1:8000/docs`
   - MLflow (profile `full`): `http://127.0.0.1:5000`
   - Prometheus / Grafana (profile `full`): `http://127.0.0.1:9090` / `http://127.0.0.1:3000`

## Tài khoản Demo (Mật khẩu chung: `Study@123`)
- **Sinh viên:** `sinhvien` (hoặc `minhkhoa`, `baotram`)
- **Giảng viên:** `giangvien`
- **Cố vấn học tập:** `covan`
- **Quản trị viên (Admin):** `admin`

## Chạy kiểm thử tự động
- Nhấp đúp **`RUN_TESTS.bat`** hoặc chạy:
  ```powershell
  .\.venv\Scripts\python.exe -m pytest backend\tests\test_api.py -v
  .\.venv\Scripts\python.exe tests\e2e\test_responsive.py
  ```
- Huấn luyện lại 4 mô hình AI & báo cáo UCI #697: **`TRAIN_MODEL.bat`**
