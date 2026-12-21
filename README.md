# StudyPath AI v2.2 Final — Hệ thống Gợi ý Lộ trình Học tập và Phân loại Trình độ Sinh viên

**Môn học:** Phát triển các hệ thống thông minh (`INT14151`) · **Nhóm 9** · **Đề tài 13** · **Phiên bản:** `2.2 Final`  
**Slogan:** *"Hiểu năng lực, định hướng tương lai."*

Nền tảng hỗ trợ học tập thông minh dành cho **sinh viên thuộc tất cả các trường đại học, cao đẳng, học viện và mọi ngành học** — chạy nội bộ với **chi phí vận hành 0 đồng**, font tiếng Việt **Be Vietnam Pro offline**, không sử dụng API AI trả phí.

## Khởi động nhanh (2 chế độ)

### Chế độ 1 — Quick Demo (Windows 11)
Nhấp đúp **`START_WINDOWS.bat`** (hoặc chạy từ PowerShell):
```powershell
.\START_WINDOWS.bat
```
Script tự kiểm tra Python 3.12, tạo `.venv`, cài dependencies, build React nếu thiếu, tự huấn luyện 4 mô hình ML nếu chưa có `registry/current`, khởi tạo SQLite `study.db` và mở **`http://127.0.0.1:8000`**.

### Chế độ 2 — Full System (Docker Compose + PostgreSQL + pgvector + MLflow + Prometheus + Grafana)
```bash
cp .env.example .env
docker compose up -d --build
# Bật thêm giám sát + MLflow + Mailpit:
docker compose --profile full up -d --build
```
- **Frontend:** `http://127.0.0.1:5173` (Nginx proxy sang backend)
- **Backend API & Swagger:** `http://127.0.0.1:8000/docs`
- **MLflow (profile `full`):** `http://127.0.0.1:5000`
- **Mailpit (profile `full`):** `http://127.0.0.1:8025`
- **Prometheus (profile `monitor`/`full`):** `http://127.0.0.1:9090`
- **Grafana (profile `monitor`/`full`):** `http://127.0.0.1:3000`

## Tài khoản Demo (chỉ bật khi `DEMO=1`)
| Vai trò | Tên đăng nhập | Mật khẩu |
|---|---|---|
| Sinh viên | `sinhvien` (hoặc `minhkhoa`, `baotram`) | `Study@123` |
| Giảng viên | `giangvien` | `Study@123` |
| Cố vấn học tập | `covan` | `Study@123` |
| Quản trị viên | `admin` | `Study@123` |

## Cấu trúc thư mục
- `frontend/` — React 19 (JSX), Vite 6, Tailwind CSS, React Router, Recharts, Lucide React
- `backend/` — FastAPI, SQLAlchemy 2 (38 bảng chuẩn hóa), Alembic, Pydantic v2, RBAC 4 vai trò
- `machine-learning/` — Dataset UCI gốc, tiền xử lý chống Data Leakage, 8 Jupyter Notebook, 4 mô hình ML, Model Registry, DVC pipeline
- `infrastructure/` — Dockerfile Frontend/Backend, Nginx, Kubernetes + HPA, Prometheus
- `tests/` — Playwright E2E (8 viewports) & Locust load testing
- `docs/` — 22 tài liệu kỹ thuật, kịch bản demo, 42 câu hỏi bảo vệ và `FINAL_REPORT.md`

## Kiểm thử nhanh
```powershell
.\.venv\Scripts\pytest.exe backend\tests\test_api.py -v
.\.venv\Scripts\python.exe tests\e2e\test_responsive.py
```

## Tài liệu chi tiết
Xem thư mục [`docs/`](docs/) và báo cáo tổng kết [`docs/FINAL_REPORT.md`](docs/FINAL_REPORT.md).
