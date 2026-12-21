# 11 · MLOps Pipeline (MLflow, DVC, Model Registry)

- **Model Registry:** `machine-learning/models/registry/<version>/` chứa 4 file `.pkl`, `report.json`, và con trỏ `current`. Admin có thể xem lịch sử, kích hoạt lại phiên bản cũ hoặc kích hoạt huấn luyện lại (background job có quality gate `CV F1 >= 0.65`).
- **MLflow Tracking:** `LOG_MLFLOW=1 python machine-learning/training/train_all.py` tự động ghi parameters, metrics và tag `selected` vào experiment `StudyPath-Student-Performance`. Khi chạy Compose profile `full`, MLflow server chạy tại `http://127.0.0.1:5000`.
- **DVC Pipeline:** `machine-learning/dvc.yaml` và `machine-learning/params.yaml` quản lý tái lập quy trình huấn luyện & xuất báo cáo.
