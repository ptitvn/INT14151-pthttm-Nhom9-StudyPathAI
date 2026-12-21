# 09 · So sánh 4 Mô hình & Quyết định Lựa chọn

Xem bảng số liệu đầy đủ và biểu đồ tại [`08_MACHINE_LEARNING.md`](08_MACHINE_LEARNING.md) và `machine-learning/reports/evaluation_report.md`.

**Mô hình được lựa chọn:** **XGBoost** (F1 CV 5-fold cao nhất: **86.38%**, đồng thời đạt F1 Test **86.79%** và ROC-AUC **98.26%**).

Quyết định lựa chọn dựa hoàn toàn vào điểm **Cross-Validation trên tập Train**, không dùng tập Test để chọn mô hình.
