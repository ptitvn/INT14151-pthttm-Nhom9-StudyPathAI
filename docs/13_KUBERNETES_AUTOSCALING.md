# 13 · Triển khai Kubernetes & Horizontal Pod Autoscaler

File manifest: `infrastructure/kubernetes/k8s.yaml` gồm:
- `ConfigMap` (`studypath-config`) và `Secret` (`studypath-secret` mẫu cho môi trường demo).
- `PersistentVolumeClaim` (1Gi) cho PostgreSQL 17 + pgvector.
- `Deployment` & `Service` cho `study-db` và `study-backend` (có `initContainer` chờ DB, `readinessProbe`, `livenessProbe`, `requests/limits`).
- `HorizontalPodAutoscaler` (`autoscaling/v2`): tự mở rộng từ **1 đến 4 Pod** khi CPU trung bình vượt **60%**.

## Chạy thử trên Minikube
```bash
minikube start --cpus=3 --memory=6144
minikube addons enable metrics-server
docker build -f infrastructure/docker/Dockerfile.backend -t studypath-backend:local .
minikube image load studypath-backend:local
kubectl apply -f infrastructure/kubernetes/k8s.yaml
kubectl get hpa -w
```
