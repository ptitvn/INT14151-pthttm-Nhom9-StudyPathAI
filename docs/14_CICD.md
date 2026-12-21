# 14 · CI/CD (GitHub Actions)

File workflow: `.github/workflows/ci.yml`.

1. **`frontend-build`**: Node 22 → `npm install` → `vite build` → upload artifact `frontend-dist`.
2. **`backend-and-ml`**: Python 3.12 → cài `backend/requirements.txt` → kiểm tra `alembic upgrade head` → huấn luyện 4 mô hình ML → chạy `pytest backend/tests/test_api.py -v` → upload `ml-reports`.
3. **`docker-build`**: Build cả `Dockerfile.backend` và `Dockerfile.frontend`.
4. **`local-deploy`**: Chỉ chạy khi push nhánh `main`, có biến repository `LOCAL_DEPLOY=yes` và self-hosted runner tin cậy mang nhãn `study-demo`.
