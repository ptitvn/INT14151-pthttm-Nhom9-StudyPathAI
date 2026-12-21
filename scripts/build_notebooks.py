"""Generate and execute all 8 StudyPath AI Jupyter Notebooks with Vietnamese explanations."""

from pathlib import Path
import nbformat as nbf
from nbconvert.preprocessors import ExecutePreprocessor

ROOT = Path(__file__).resolve().parents[1]
NB_DIR = ROOT / "machine-learning" / "notebooks"
NB_DIR.mkdir(parents=True, exist_ok=True)

NOTEBOOKS = {
    "01_Data_Exploration.ipynb": [
        ("md", "# 01 · Khám phá dữ liệu (EDA) — StudyPath AI\n\n**Nguồn dữ liệu:** UCI Student Performance (`student-mat.csv`), P. Cortez (2008), giấy phép CC BY 4.0, DOI: `10.24432/C5TG7T`.\n\n**Lưu ý:** Đây là dữ liệu học sinh THPT môn Toán tại Bồ Đào Nha (395 bản ghi, 33 cột). Dùng để minh họa thực nghiệm, không đại diện trực tiếp cho sinh viên đại học Việt Nam."),
        ("code", "import pandas as pd\nimport matplotlib.pyplot as plt\nimport seaborn as sns\n\ndf = pd.read_csv('../datasets/student-mat.csv', sep=';')\nprint('Kích thước dữ liệu:', df.shape)\nprint(df[['G1', 'G2', 'studytime', 'failures', 'absences', 'G3']].head())"),
        ("code", "print('--- Thông tin kiểu dữ liệu ---')\ndf[['G1', 'G2', 'studytime', 'failures', 'absences', 'G3']].info()\nprint('\\n--- Thống kê mô tả ---')\nprint(df[['G1', 'G2', 'studytime', 'failures', 'absences', 'G3']].describe().round(2))"),
        ("code", "print('Số ô thiếu toàn bộ bảng:', df.isna().sum().sum())\nprint('Số dòng trùng lặp hoàn toàn:', df.duplicated().sum())\ny = (df['G3'] < 10).astype(int)\nprint('\\nPhân bố nhãn (1 = nguy cơ G3 < 10, 0 = đạt):')\nprint(y.value_counts())\nprint('Tỷ lệ nguy cơ:', round(y.mean() * 100, 2), '%')"),
        ("code", "fig, axes = plt.subplots(1, 3, figsize=(14, 4))\nsns.histplot(df['G3'], bins=20, kde=True, ax=axes[0], color='#4f46e5')\naxes[0].axvline(10, color='red', linestyle='--', label='Ngưỡng đạt (10/20)')\naxes[0].set_title('Phân phối điểm cuối kỳ G3')\naxes[0].legend()\n\nsns.countplot(x='failures', data=df, ax=axes[1], color='#f59e0b')\naxes[1].set_title('Số lần chưa đạt trước đây (failures)')\n\nsns.boxplot(y=df['absences'], ax=axes[2], color='#10b981')\naxes[2].set_title('Boxplot số buổi vắng (absences)')\nplt.tight_layout()\nplt.show()"),
        ("md", "## Nhận xét\n- Không có giá trị thiếu (`missing = 0`) và không có dòng trùng lặp hoàn toàn.\n- Giá trị `failures` trong dataset UCI gốc chỉ nằm trong khoảng `0–3`, do đó khi sinh viên nhập giá trị `> 3` trên web, hệ thống phải cảnh báo **Out-of-Distribution**.\n- `G3` chỉ được dùng để tạo nhãn (`G3 < 10`), tuyệt đối **không đưa vào tập đặc trưng `X`**."),
    ],
    "02_Data_Preprocessing.ipynb": [
        ("md", "# 02 · Tiền xử lý dữ liệu & Tránh Data Leakage\n\nQuy trình chuẩn:\n1. Chọn đặc trưng có sẵn trước kỳ thi cuối kỳ (`G1, G2, studytime, failures, absences`).\n2. Phân tích ngoại lai bằng IQR.\n3. Chia Train/Test **trước khi** `fit` `SimpleImputer` và `StandardScaler` để tránh **Data Leakage**.\n4. Sử dụng `Pipeline` của Scikit-learn."),
        ("code", "import pandas as pd\nimport numpy as np\nimport matplotlib.pyplot as plt\nimport seaborn as sns\nfrom sklearn.model_selection import train_test_split\nfrom sklearn.preprocessing import StandardScaler\nfrom sklearn.impute import SimpleImputer\nfrom sklearn.pipeline import Pipeline\n\ndf = pd.read_csv('../datasets/student-mat.csv', sep=';')\nFEATURES = ['G1', 'G2', 'studytime', 'failures', 'absences']\nX = df[FEATURES].copy()\ny = (df['G3'] < 10).astype(int)\nassert 'G3' not in X.columns\nprint('Đã tách X (không chứa G3) và y thành công!')"),
        ("code", "print('--- Phân tích ngoại lai bằng IQR ---')\nfor col in FEATURES:\n    q1, q3 = X[col].quantile([0.25, 0.75])\n    iqr = q3 - q1\n    lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr\n    n_out = ((X[col] < lo) | (X[col] > hi)).sum()\n    print(f'{col:10s}: Q1={q1:.1f}, Q3={q3:.1f}, IQR={iqr:.1f}, Ngưỡng=[{lo:.1f}, {hi:.1f}], Ngoại lai={n_out}')"),
        ("code", "# Chia dữ liệu TRƯỚC khi chuẩn hóa\nX_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)\nprep = Pipeline([('imputer', SimpleImputer(strategy='median')), ('scaler', StandardScaler())])\nX_train_scaled = prep.fit_transform(X_train)\nX_test_scaled = prep.transform(X_test)\nprint('Train shape:', X_train_scaled.shape, '| Test shape:', X_test_scaled.shape)\nprint('Mean sau chuẩn hóa (Train):', np.round(X_train_scaled.mean(axis=0), 4))\nprint('Std sau chuẩn hóa (Train):', np.round(X_train_scaled.std(axis=0), 4))"),
        ("code", "fig, axes = plt.subplots(1, 5, figsize=(15, 3.5))\nfor ax, col in zip(axes, FEATURES):\n    sns.boxplot(y=X_train[col], ax=ax, color='#6366f1')\n    ax.set_title(col)\nplt.tight_layout()\nplt.show()"),
        ("md", "## Nhận xét\n- Việc gọi `fit_transform` trên tập **Train** và chỉ gọi `transform` trên tập **Test** đảm bảo thông tin phân phối của Test không bị rò rỉ.\n- Với `absences` có một số ngoại lai lớn (> 20 buổi), giữ nguyên giá trị thực vì đây là hành vi vắng học có thật, không phải lỗi nhập liệu."),
    ],
    "03_Logistic_Regression.ipynb": [
        ("md", "# 03 · Mô hình Baseline: Logistic Regression\n\nLogistic Regression dự đoán xác suất thuộc lớp nguy cơ (1):\n$$P(y=1|x) = \\sigma(w^T x + b) = \\frac{1}{1 + e^{-(w^T x + b)}}$$\nCần `StandardScaler` để các đặc trưng có cùng thang đo."),
        ("code", "import pandas as pd\nfrom sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score\nfrom sklearn.pipeline import Pipeline\nfrom sklearn.preprocessing import StandardScaler\nfrom sklearn.linear_model import LogisticRegression\nfrom sklearn.metrics import classification_report, confusion_matrix, roc_auc_score\n\ndf = pd.read_csv('../datasets/student-mat.csv', sep=';')\nFEATURES = ['G1', 'G2', 'studytime', 'failures', 'absences']\nX, y = df[FEATURES], (df['G3'] < 10).astype(int)\nX_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)\n\npipe = Pipeline([('scaler', StandardScaler()), ('clf', LogisticRegression(max_iter=1000, random_state=42))])\ncv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)\ncv_f1 = cross_val_score(pipe, X_train, y_train, cv=cv, scoring='f1')\nprint(f'F1 CV 5-fold: {cv_f1.mean():.4f} ± {cv_f1.std():.4f}')\n\npipe.fit(X_train, y_train)\npreds = pipe.predict(X_test)\nprobs = pipe.predict_proba(X_test)[:, 1]\nprint('\\nROC-AUC Test:', round(roc_auc_score(y_test, probs), 4))\nprint(classification_report(y_test, preds, target_names=['Đạt', 'Nguy cơ']))\nprint('Confusion Matrix:\\n', confusion_matrix(y_test, preds))"),
        ("md", "## Ưu điểm & Nhược điểm\n- **Ưu điểm:** Đơn giản, nhanh, dễ giải thích hệ số, xác suất mượt.\n- **Nhược điểm:** Chỉ mô hình hóa ranh giới quyết định tuyến tính."),
    ],
    "04_Decision_Tree.ipynb": [
        ("md", "# 04 · Mô hình Decision Tree Classifier\n\nCây quyết định học các ngưỡng `if-else` từ dữ liệu nhằm tối thiểu hóa độ hỗn loạn Gini/Entropy."),
        ("code", "import pandas as pd\nfrom sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score\nfrom sklearn.tree import DecisionTreeClassifier, export_text\nfrom sklearn.metrics import classification_report, confusion_matrix, roc_auc_score\n\ndf = pd.read_csv('../datasets/student-mat.csv', sep=';')\nFEATURES = ['G1', 'G2', 'studytime', 'failures', 'absences']\nX, y = df[FEATURES], (df['G3'] < 10).astype(int)\nX_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)\n\ndt = DecisionTreeClassifier(max_depth=4, min_samples_leaf=9, random_state=42)\ncv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)\ncv_f1 = cross_val_score(dt, X_train, y_train, cv=cv, scoring='f1')\nprint(f'F1 CV 5-fold: {cv_f1.mean():.4f} ± {cv_f1.std():.4f}')\n\ndt.fit(X_train, y_train)\npreds = dt.predict(X_test)\nprobs = dt.predict_proba(X_test)[:, 1]\nprint('ROC-AUC Test:', round(roc_auc_score(y_test, probs), 4))\nprint(classification_report(y_test, preds, target_names=['Đạt', 'Nguy cơ']))\nprint('\\n--- Luật cây quyết định ---')\nprint(export_text(dt, feature_names=FEATURES))"),
        ("md", "## Ưu điểm & Nhược điểm\n- **Ưu điểm:** Dễ đọc, trực quan hóa thành luật rõ ràng, không cần chuẩn hóa.\n- **Nhược điểm:** Dễ quá khớp nếu sâu quá; xác suất ở các lá rời rạc."),
    ],
    "05_XGBoost.ipynb": [
        ("md", "# 05 · Mô hình XGBoost (Gradient Boosting)\n\nXGBoost xây dựng tuần tự nhiều cây quyết định nông, mỗi cây sau sửa sai số của tập hợp cây trước."),
        ("code", "import pandas as pd\nfrom xgboost import XGBClassifier\nfrom sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score\nfrom sklearn.metrics import classification_report, confusion_matrix, roc_auc_score\n\ndf = pd.read_csv('../datasets/student-mat.csv', sep=';')\nFEATURES = ['G1', 'G2', 'studytime', 'failures', 'absences']\nX, y = df[FEATURES], (df['G3'] < 10).astype(int)\nX_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)\n\nxgb = XGBClassifier(n_estimators=45, max_depth=3, learning_rate=0.08, subsample=0.9, colsample_bytree=0.9, eval_metric='logloss', n_jobs=1, random_state=42)\ncv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)\ncv_f1 = cross_val_score(xgb, X_train, y_train, cv=cv, scoring='f1')\nprint(f'F1 CV 5-fold: {cv_f1.mean():.4f} ± {cv_f1.std():.4f}')\n\nxgb.fit(X_train, y_train)\npreds = xgb.predict(X_test)\nprobs = xgb.predict_proba(X_test)[:, 1]\nprint('ROC-AUC Test:', round(roc_auc_score(y_test, probs), 4))\nprint(classification_report(y_test, preds, target_names=['Đạt', 'Nguy cơ']))\nprint('Độ quan trọng đặc trưng:', dict(zip(FEATURES, xgb.feature_importances_.round(3))))"),
        ("md", "## Ưu điểm & Nhược điểm\n- **Ưu điểm:** Khả năng tổng quát hóa tốt trên dữ liệu bảng.\n- **Nhược điểm:** Khó giải thích từng bước hơn một cây đơn, cần kiểm soát siêu tham số để tránh overfitting."),
    ],
    "06_KMeans_Classification.ipynb": [
        ("md", "# 06 · K-Means kết hợp Logistic Regression\n\nK-Means là thuật toán **học không giám sát** nên KHÔNG dùng nhãn trực tiếp để tính Accuracy. Ta dùng khoảng cách từ mỗi điểm đến 3 tâm cụm K-Means (được `fit` trong pipeline từng fold) làm đặc trưng bổ sung cho `LogisticRegression`."),
        ("code", "import sys\nfrom pathlib import Path\nimport pandas as pd\nfrom sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score\nfrom sklearn.metrics import classification_report, roc_auc_score\n\nsys.path.insert(0, str(Path('..').resolve()))\nfrom training.train_all import build_candidates\n\ndf = pd.read_csv('../datasets/student-mat.csv', sep=';')\nFEATURES = ['G1', 'G2', 'studytime', 'failures', 'absences']\nX, y = df[FEATURES], (df['G3'] < 10).astype(int)\nX_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)\n\npipe = build_candidates()['K-Means + Logistic']\ncv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)\ncv_f1 = cross_val_score(pipe, X_train, y_train, cv=cv, scoring='f1')\nprint(f'F1 CV 5-fold: {cv_f1.mean():.4f} ± {cv_f1.std():.4f}')\n\npipe.fit(X_train, y_train)\npreds = pipe.predict(X_test)\nprobs = pipe.predict_proba(X_test)[:, 1]\nprint('ROC-AUC Test:', round(roc_auc_score(y_test, probs), 4))\nprint(classification_report(y_test, preds, target_names=['Đạt', 'Nguy cơ']))"),
        ("md", "## Nhận xét\n- K-Means giúp mô hình phân loại nắm thêm thông tin cấu trúc cụm trong không gian đặc trưng.\n- Toàn bộ `StandardScaler` và `KMeans` đều nằm trong `Pipeline` nên không rò rỉ dữ liệu."),
    ],
    "07_Model_Comparison.ipynb": [
        ("md", "# 07 · So sánh tổng hợp 4 mô hình\n\nĐọc trực tiếp báo cáo thực nghiệm `../reports/comparison.csv` được sinh ra bởi `training/train_all.py`. Tiêu chí chọn mô hình được cố định trước là **F1 trung bình trên 5-fold Stratified CV** trên tập train (không nhìn tập test để chọn)."),
        ("code", "import json\nimport pandas as pd\nfrom pathlib import Path\n\ndf_cmp = pd.read_csv('../reports/comparison.csv')\nprint(df_cmp.to_string(index=False))\nmetrics = json.loads(Path('../reports/metrics.json').read_text(encoding='utf-8'))\nprint('\\nMô hình được chọn theo F1 CV:', metrics['best'])\nprint('Phiên bản:', metrics['version'])"),
        ("code", "from IPython.display import Image, display\nfor name in ['model_comparison.png', 'confusion_matrices.png', 'roc_curves.png']:\n    p = Path('../reports') / name\n    if p.exists():\n        display(Image(filename=str(p)))"),
        ("md", "## Kết luận\nMô hình được lựa chọn tự động theo **F1 CV cao nhất** trên tập huấn luyện. Tập kiểm thử chỉ dùng để báo cáo khách quan."),
    ],
    "08_Prediction_Demo.ipynb": [
        ("md", "# 08 · Demo dự đoán dữ liệu mới & Cảnh báo Out-of-Distribution\n\nKiểm thử dự đoán thực tế với cả giá trị `failures = 0`, `failures = 3` (trong miền huấn luyện) và `failures = 5`, `failures = 10` (ngoài miền huấn luyện)."),
        ("code", "import sys\nfrom pathlib import Path\nsys.path.insert(0, str(Path('..').resolve()))\nfrom inference.predictor import predict_risk\n\ncases = [\n    ('Ổn định', 16, 17, 3, 0, 0),\n    ('Cần hỗ trợ (failures=3)', 10, 9, 1, 3, 4),\n    ('Ngoài miền (failures=5)', 10, 9, 2, 5, 2),\n    ('Ngoài miền (failures=10)', 12, 11, 2, 10, 1),\n]\nfor label, g1, g2, st, f, ab in cases:\n    res = predict_risk(g1, g2, st, f, ab)\n    print(f'=== {label} ===')\n    print(f\"  Rủi ro: {res['risk_score']}% | Mức độ: {res['risk_level']} | OOD: {res['out_of_distribution']}\")\n    for w in res['warnings']:\n        print('  [CẢNH BÁO]', w)"),
        ("md", "## Nhận xét\nHệ thống không tự ý cắt giảm `failures = 5` thành `3`, mà giữ nguyên dữ liệu thực tế và hiển thị cảnh báo **Out-of-Distribution** rõ ràng cho người dùng."),
    ],
}

def main():
    ep = ExecutePreprocessor(timeout=120, kernel_name="python3")
    for fname, cells in NOTEBOOKS.items():
        nb = nbf.v4.new_notebook()
        nb.cells = [
            nbf.v4.new_markdown_cell(src) if kind == "md" else nbf.v4.new_code_cell(src)
            for kind, src in cells
        ]
        nb.metadata["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
        out_path = NB_DIR / fname
        ep.preprocess(nb, {"metadata": {"path": str(NB_DIR)}})
        with open(out_path, "w", encoding="utf-8") as f:
            nbf.write(nb, f)
        print("EXECUTED OK:", fname)

if __name__ == "__main__":
    main()
