# StudyPath AI · Đề tài 13 · INT14151

Website hỗ trợ học tập môn Toán cho một lớp demo. Sinh viên đánh giá sau hai đợt điểm. Cố vấn theo dõi trường hợp cần hỗ trợ và thay đổi lộ trình. Quản trị viên theo dõi phiên bản mô hình, đổi vai trò. Xem BAO_CAO.md để hiểu thuật toán, DEMO.md để tập trình bày.

## Chạy nhanh trên Windows 11

1. Cài [Python 3.12 x64](https://www.python.org/downloads/windows/) và chọn Add Python to PATH. Kiểm tra bằng lệnh `py -3.12 --version`.
2. Giải nén toàn bộ vào thư mục có quyền ghi, ví dụ D:\StudyPath. Không chạy từ bên trong ZIP.
3. Nhấp đúp START_WINDOWS.bat. Lần đầu cần Internet để tải thư viện. Script tạo .venv, tự huấn luyện khi chưa có registry/current và mở http://127.0.0.1:8000. Giữ cửa sổ lệnh mở. Nếu trình duyệt không tự bật, mở địa chỉ trên khi thấy Application startup complete.
4. Chọn một vai trò trên màn hình. Dừng bằng Ctrl+C. Chạy lại cùng file khi cần. Giao diện đã biên dịch, không cần Node hay API key cho cách này. Dữ liệu cục bộ trong study.db (SQLite).

Nếu chạy thủ công trong PowerShell tại thư mục có app.py

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe start.py
```

Nếu thiếu DLL của XGBoost trên Windows, kiểm tra Microsoft Visual C++ Redistributable x64. Nếu cổng 8000 bận, dùng `.\.venv\Scripts\python.exe -m uvicorn app:app --port 8010` và mở http://127.0.0.1:8010. Nếu mở bằng VS Code, chọn interpreter trong .venv. Để chạy notebook cài thêm ipykernel trong môi trường này. Trên Linux dùng Python 3.12, python -m venv .venv và source .venv/bin/activate rồi pip install -r requirements.txt và python start.py.

## Tài khoản demo

Mật khẩu chung `Study@123`. Sinh viên dong, mai, an, linh. Cố vấn gv. Quản trị admin. Tài khoản đăng ký mới luôn là sinh viên. Không dùng dữ liệu cá nhân thật. Demo mặc định có nút vào nhanh và tài khoản chung. Chỉ chạy cục bộ. DEMO=0 ẩn nút và bỏ tạo tài khoản mẫu nhưng không xóa tài khoản đã có. Trước khi mở mạng công cộng phải bỏ thông tin demo, cấp tài khoản riêng, đổi mật khẩu, giới hạn truy cập metrics, thêm HTTPS, giới hạn tần suất và dung lượng request tại proxy.

## Bản PostgreSQL theo đề bài

Dùng Docker Desktop chế độ Linux containers. Dừng bản chạy nhanh trước vì trùng cổng. Chạy các lệnh ở thư mục gốc.

```sh
docker compose up -d --build
docker compose logs -f web
```

Mở http://127.0.0.1:8000, API docs tại /docs. Khi gọi API ghi từ công cụ ngoài cần cookie đăng nhập và header X-Study có giá trị 1. Docker dùng PostgreSQL 17 và pgvector. Hai chế độ lưu DB riêng. Ctrl+C dừng xem log. Dùng docker compose down để dừng, giữ lại volume pg.

Giám sát tùy chọn bằng `docker compose --profile monitor up -d`. Grafana tại http://127.0.0.1:3000, đăng nhập admin / demo_local, tìm dashboard StudyPath AI. Prometheus tại http://127.0.0.1:9090. Đợi 1 phút để có dữ liệu. Dừng bằng `docker compose --profile monitor down`.

## Phát triển và kiểm thử

- main.jsx là React, static/style.css là giao diện. Sau khi sửa JSX chạy `npm ci` rồi `npm run build` (Node 22). FastAPI phục vụ luôn thư mục static.
- app.py quản lý REST, cookie, SQLAlchemy, phân quyền và lập kế hoạch. practice.py tìm câu hỏi. data/math.csv là dữ liệu rút gọn. train.py thực nghiệm và lưu mô hình. StudyPath.ipynb chứa kết quả từng bước.
- Chạy `python train.py` rồi khởi động lại API. Mỗi lần tạo thư mục phiên bản trong registry, gồm report.json và 4 pipeline. Đổi registry/current về tên phiên bản cũ do nhóm tự huấn luyện để quay lại. Chỉ nạp tệp joblib đáng tin cậy. Docker huấn luyện khi build image.
- Muốn theo dõi thêm trên MLflow, cài mlflow trong môi trường riêng có requirements.txt, chạy python train.py, python log_mlflow.py và mlflow ui tại cùng thư mục. Mở http://127.0.0.1:5000. Kho phiên bản tích hợp vẫn chạy khi không cài MLflow.
- Kiểm thử API và mô hình bằng `python -m unittest -v`. Mặc định dùng SQLite tạm. Khi đặt DATABASE_URL, chỉ dùng DB thử nghiệm riêng vì test ghi dữ liệu và tạo tài khoản. Chuỗi mẫu postgresql+psycopg://study:demo_local@localhost:5432/study. Bật PGVECTOR=1 khi PostgreSQL đã cài extension. Không khai báo PGVECTOR cho SQLite.
- Kiểm thử UI trên DB demo riêng, cổng 8190 trống. Cài playwright, chạy `python -m playwright install chromium` rồi `python tests/browser.py`. Kịch bản tạo bản đánh giá và nhận xét mẫu.
- .github/workflows/study.yml tự build React, huấn luyện, kiểm thử, lưu artifact, build và chạy Compose thử trên runner. CD chỉ bật cho push nhánh main khi có biến LOCAL_DEPLOY=yes và runner Linux riêng gắn nhãn study-demo có Docker Compose. Dùng repo riêng và runner tin cậy. Không cần CD để chạy cục bộ.

## Kubernetes và HPA trên Minikube

Máy cần Docker, kubectl, Minikube và dung lượng trống. Dừng web cổng 8000 trước. Chạy trong cluster thử riêng.

```sh
minikube start --cpus=3 --memory=6144
minikube addons enable metrics-server
minikube image build -t studypath:local .
kubectl apply -f ops/k8s.yaml
kubectl rollout status deployment/study-web --timeout=300s
kubectl port-forward service/study-web 8000:8000
```

Mở cửa sổ khác chạy `kubectl get hpa -w`. Để tạo tải nội bộ có giới hạn, chạy lệnh dưới ở cửa sổ thứ ba trong cluster demo. Dừng bằng Ctrl+C. Kiểm tra kubectl top pods nếu HPA chưa nhận metrics. Tăng số Pod phụ thuộc tải thật, không đảm bảo số lượng cố định.

```sh
kubectl run study-load --rm -it --restart=Never --image=busybox:1.36 -- sh -c 'for i in 1 2 3 4; do (for j in $(seq 1 2000); do wget -qO /dev/null http://study-web:8000/health; done) & done; wait'
```

Dòng tạo tải dùng Bash. HPA theo CPU mục tiêu 60%, 1–4 Pod. Cấu hình local có mật khẩu mẫu. Sao lưu trước khi gỡ PVC. Các manifest chỉ dành cho demo. Chưa triển khai lên máy chủ công cộng.
