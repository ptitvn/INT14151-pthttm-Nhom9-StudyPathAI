# 03 · Kiến trúc Hệ thống

```mermaid
flowchart LR
    U[Trình duyệt / Mobile] --> FE[Frontend React JSX + Vite + Tailwind]
    FE -->|REST JSON + Cookie + X-Study| BE[Backend FastAPI]
    BE --> DB[(PostgreSQL 17 + pgvector / SQLite)]
    BE --> ML[ML Inference & Registry]
    BE --> M[/metrics Prometheus/]
    M --> P[Prometheus]
    P --> G[Grafana]
    TR[Training Pipeline + DVC] --> REG[Model Registry]
    TR --> MLF[MLflow Tracking]
    REG --> ML
```

- **Frontend (`frontend/`):** React 19 (JSX), Vite 6, Tailwind CSS, React Router, Recharts, Lucide React.
- **Backend (`backend/`):** FastAPI theo mô hình phân lớp (`api/`, `core/`, `database/`, `models/`, `schemas/`, `services/`).
- **ML (`machine-learning/`):** Tiền xử lý tách biệt chống Data Leakage, 4 mô hình, đánh giá tự động và xuất báo cáo/biểu đồ.
- **Hạ tầng (`infrastructure/`):** Docker Compose đa dịch vụ, Nginx reverse proxy, Kubernetes + HPA, Prometheus & Grafana.
