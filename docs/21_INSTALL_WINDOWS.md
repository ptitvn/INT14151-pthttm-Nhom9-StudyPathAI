# 21 · Hướng dẫn Cài đặt & Chạy trên Windows 11

## Yêu cầu
- Windows 11 (64-bit)
- Python 3.12 x64 (hoặc `uv`)
- Node.js 22 (chỉ cần nếu bạn sửa mã React trong `frontend/` — bản build sẵn đã có trong `frontend/dist/`)
- Docker Desktop (chỉ cần cho chế độ Full System PostgreSQL + pgvector + Monitoring)

## Chạy nhanh (Quick Demo — 1 click)
1. Nhấp đúp **`START_WINDOWS.bat`** tại thư mục gốc dự án.
2. Lần đầu chạy, script sẽ tự:
   - Tạo `.venv` Python 3.12.
   - Cài thư viện từ `backend/requirements.txt`.
   - Build giao diện React nếu thiếu `frontend/dist/index.html`.
   - Huấn luyện 4 mô hình ML vào `machine-learning/models/registry/`.
   - Khởi tạo SQLite `study.db` với 56 môn học mẫu và tài khoản demo.
3. Mở trình duyệt tại **`http://127.0.0.1:8000`**.

## Chạy lại sau khi tắt máy
Chỉ cần nhấp đúp **`START_WINDOWS.bat`** — không cần cài lại thư viện nếu đã có `.venv/ready_v2`.

## Xử lý lỗi thường gặp
- **Không tìm thấy `py`:** Cài Python 3.12 x64 và tích *Add Python to PATH*, hoặc dùng `uv venv --python 3.12 .venv`.
- **Cổng 8000 đang bận:** Đổi cổng khi chạy thủ công:
  ```powershell
  .\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --port 8010
  ```
- **Lỗi DLL XGBoost:** Cài *Microsoft Visual C++ 2015–2022 Redistributable (x64)*.
