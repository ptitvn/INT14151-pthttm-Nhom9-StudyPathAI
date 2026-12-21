# Đối chiếu Yêu cầu CLO1 & CLO2 — StudyPath AI v2.0

## CLO1 — Học máy & Phân tích dữ liệu
| Tiêu chí | Triển khai thực tế | File / Module | Trạng thái |
|---|---|---|---|
| Dataset thật có nguồn & giấy phép | UCI `student-mat.csv` (395 dòng, 33 cột, CC BY 4.0) | `machine-learning/datasets/` | PASS |
| EDA, missing, IQR boxplot, correlation | Có biểu đồ & notebook thực thi thật | `notebooks/01–02`, `reports/` | PASS |
| Tránh Data Leakage | Loại `G3`, split trước khi fit scaler/KMeans trong `Pipeline` | `preprocessing/preprocess.py` | PASS |
| 4 mô hình bắt buộc | Logistic, Decision Tree, XGBoost, K-Means + Logistic | `training/train_all.py` | PASS |
| Không chọn model theo tập test | Chọn theo F1 trung bình 5-fold Stratified CV | `training/train_all.py` | PASS |
| 8 biểu đồ trực quan | So sánh, Confusion Matrix, ROC, IQR, Correlation, Distribution, Feature Importance, Decision Tree | `machine-learning/reports/*.png` | PASS |
| Cảnh báo `failures > 3` (OOD) | Không cắt về 3, lưu đúng giá trị thực, bật cảnh báo | `inference/predictor.py` | PASS |

## CLO2 — MLOps, DevOps & Kiến trúc hệ thống
| Tiêu chí | Triển khai thực tế | File / Module | Trạng thái |
|---|---|---|---|
| REST API + PostgreSQL + Alembic | FastAPI phân lớp, 38 bảng chuẩn hóa | `backend/app/`, `backend/migrations/` | PASS |
| Model Registry & Versioning | Lưu `.pkl` + `report.json` + con trỏ `current`, quality gate `CV >= 0.65` | `machine-learning/models/registry/` | PASS |
| MLflow Tracking | `LOG_MLFLOW=1` ghi experiment thật | `training/train_all.py` | PASS |
| DVC Pipeline | Khai báo stages & params tái lập | `machine-learning/dvc.yaml`, `params.yaml` | PASS |
| pgvector Similarity Search | Cosine similarity trên PostgreSQL pgvector (fallback Python cho SQLite) | `backend/app/services/vector_search.py` | PASS |
| Docker & Compose | `Dockerfile.backend`, `Dockerfile.frontend`, `compose.yaml` | `infrastructure/docker/` | NOT TESTED (chưa chạy `up --build`) |
| Kubernetes & HPA | ConfigMap, Secret, PVC, Probes, HPA 1–4 Pod | `infrastructure/kubernetes/k8s.yaml` | NOT TESTED (chưa có Minikube) |
| CI/CD GitHub Actions | Build FE, Migration, Train ML, Pytest, Docker build | `.github/workflows/ci.yml` | NOT TESTED (chưa kích hoạt run trên GitHub) |
| Monitoring Prometheus/Grafana | Endpoint `/metrics`, scrape config, dashboard JSON | `core/metrics.py`, `infrastructure/grafana/` | PASS (`/metrics` đã test) |
