# 15 · Giám sát (Prometheus & Grafana)

Backend xuất metrics tại endpoint **`/metrics`** theo chuẩn Prometheus:
- `study_requests_total` (`method`, `path`, `status`)
- `study_duration_seconds` (Histogram độ trễ request)
- `study_predictions_total` (`model_version`, `risk_level`, `ood`)
- `study_inference_seconds` (Histogram thời gian dự đoán ML)
- `study_active_model_info` (`version`, `name`)

Cấu hình scrape tại `infrastructure/prometheus/prometheus.yml` (chu kỳ 5 giây). Dashboard Grafana có sẵn tại `infrastructure/grafana/dashboard/study.json`.
