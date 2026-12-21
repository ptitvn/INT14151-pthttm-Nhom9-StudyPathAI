# 12 · Triển khai bằng Docker & Docker Compose

- `infrastructure/docker/Dockerfile.backend`: Python 3.12-slim, cài dependencies, chạy huấn luyện ML khi build, chạy user non-root `study`, có `HEALTHCHECK`.
- `infrastructure/docker/Dockerfile.frontend`: Multi-stage build Node 22 (`vite build`) -> Nginx 1.27 Alpine reverse proxy sang backend.
- `compose.yaml`:
  - Mặc định: `db` (PostgreSQL 17 + pgvector), `backend`, `frontend`.
  - Profile `monitor`: thêm `prometheus` (9090) và `grafana` (3000).
  - Profile `mlops`: thêm `mlflow` (5000) và `mailpit` (8025).
  - Profile `full`: chạy toàn bộ dịch vụ.

```bash
docker compose up -d --build
docker compose --profile full up -d --build
```
