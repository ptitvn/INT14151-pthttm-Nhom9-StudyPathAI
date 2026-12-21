# Báo cáo Tổng kết Dự án — StudyPath AI (v2.0)

**Học phần:** Phát triển các hệ thống thông minh (`INT14151`) · **Nhóm 9** · **Đề tài 13**  
**Tên đề tài:** Hệ thống Gợi ý Lộ trình Học tập và Phân loại Trình độ Sinh viên  
**Repository:** https://github.com/ptitvn/INT14151-pthttm-Nhom9-StudyPathAI.git

## 1. Tóm tắt kết quả theo trạng thái
| Hạng mục | Trạng thái | Ghi chú thực tế |
|---|---|---|
| Refactor cấu trúc module (`frontend/`, `backend/`, `machine-learning/`, `infrastructure/`, `tests/`, `docs/`) | PASS | Sạch sẽ, dễ chia 4 thành viên |
| Database 38 bảng + Alembic migration | PASS | `alembic upgrade head` thành công |
| Xác thực, RBAC 4 vai trò, Onboarding đa trường/ngành | PASS | Đã kiểm chứng qua Pytest |
| Sửa lỗi giới hạn `failures <= 3` + cảnh báo OOD | PASS | Hỗ trợ 0, 3, 5, 10+, từ chối số âm |
| 56 môn học mẫu (16 nhóm ngành) + GPA linh hoạt | PASS | Không coi điểm trống là 0 |
| 4 mô hình ML + Dataset UCI gốc (`student-mat.csv`, 395 dòng, 33 cột) | PASS | Chọn XGBoost theo F1 CV = 86.38% |
| 8 Jupyter Notebooks (`01` → `08`) thực thi thật | PASS | Có output & biểu đồ nhúng |
| Frontend React JSX + Vite + Tailwind + Recharts | PASS | Build thành công 2693 modules |
| E2E Playwright + Responsive 8 viewport | PASS | Không tràn ngang trên Chrome thật |
| Locust Load Test (10 users, 8s local) | PASS | 9.84 req/s, median 31 ms (xem `16_TEST_REPORT.md`) |
| Docker Compose full build & run thực tế | NOT TESTED | Đã cập nhật `Dockerfile` & `compose.yaml` nhưng chưa chạy `up --build` |
| Kubernetes / Minikube HPA thực tế | NOT TESTED | Đã viết manifest chuẩn `infrastructure/kubernetes/k8s.yaml` |
| Locust 50 / 100 users | NOT TESTED | Mới chạy thực tế mức 10 users trên SQLite local |
| GitHub Actions CI run trên GitHub | NOT TESTED | Đã tạo `.github/workflows/ci.yml` |
| Email SMTP thực tế | NOT TESTED | Có tích hợp Mailpit optional trong `compose.yaml` |

## 2. Kết quả thực nghiệm 4 mô hình ML (`student-mat.csv`)
| Mô hình | F1 CV (5-fold) | Accuracy | Precision | Recall | F1 Test | ROC-AUC |
|---|---:|---:|---:|---:|---:|---:|
| Logistic Regression | 81.89% | 91.14% | 88.00% | 84.62% | 86.27% | 97.90% |
| Decision Tree | 84.51% | 89.87% | 82.14% | 88.46% | 85.19% | 97.28% |
| **XGBoost ★** | **86.38%** | **91.14%** | **85.19%** | **88.46%** | **86.79%** | **98.26%** |
| K-Means + Logistic | 83.82% | 91.14% | 88.00% | 84.62% | 86.27% | 97.75% |

## 3. Tài khoản Demo (`DEMO=1`)
- Mật khẩu chung: `Study@123`
- `sinhvien` (hoặc `minhkhoa`, `baotram`) — Sinh viên
- `giangvien` — Giảng viên
- `covan` — Cố vấn học tập
- `admin` — Quản trị viên

## 4. Hạn chế chính
Xem chi tiết tại [`docs/22_LIMITATIONS.md`](22_LIMITATIONS.md).
