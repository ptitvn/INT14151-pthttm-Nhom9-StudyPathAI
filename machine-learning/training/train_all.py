"""Train and evaluate the 4 required ML models with leak-free pipelines and full tracking."""

import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import csv
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.cluster import KMeans
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline, make_union
from sklearn.tree import DecisionTreeClassifier
from threadpoolctl import threadpool_limits
from xgboost import XGBClassifier

ROOT_DIR = Path(__file__).resolve().parents[2]
ML_DIR = ROOT_DIR / "machine-learning"
if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))

from preprocessing.preprocess import (
    CORE_FEATURES,
    DATASETS_DIR,
    EXTENDED_CAT_FEATURES,
    EXTENDED_NUM_FEATURES,
    REGISTRY_DIR,
    REPORTS_DIR,
    count_overlapping_students,
    load_uci_dataset,
    make_core_preprocessor,
    make_extended_preprocessor,
    prepare_core_data,
    validate_dataframe,
)


class KMeansDistanceTransformer(BaseEstimator, TransformerMixin):
    """Append distances to K-Means cluster centers inside the CV pipeline."""

    def __init__(self, n_clusters: int = 3, random_state: int = 42):
        self.n_clusters = n_clusters
        self.random_state = random_state

    def fit(self, X, y=None):
        self.kmeans_ = KMeans(n_clusters=self.n_clusters, n_init=10, random_state=self.random_state)
        self.kmeans_.fit(X)
        return self

    def transform(self, X):
        return self.kmeans_.transform(X)


def build_candidates(random_state: int = 42) -> dict[str, Pipeline]:
    return {
        "Logistic Regression": Pipeline([
            ("prep", make_core_preprocessor(scale=True)),
            ("clf", LogisticRegression(max_iter=1000, random_state=random_state)),
        ]),
        "Decision Tree": Pipeline([
            ("prep", make_core_preprocessor(scale=False)),
            ("clf", DecisionTreeClassifier(max_depth=4, min_samples_leaf=9, random_state=random_state)),
        ]),
        "XGBoost": Pipeline([
            ("prep", make_core_preprocessor(scale=False)),
            ("clf", XGBClassifier(
                n_estimators=45,
                max_depth=3,
                learning_rate=0.08,
                subsample=0.9,
                colsample_bytree=0.9,
                eval_metric="logloss",
                n_jobs=1,
                random_state=random_state,
            )),
        ]),
        "K-Means + Logistic": Pipeline([
            ("prep", make_core_preprocessor(scale=True)),
            ("features", make_union(
                make_core_preprocessor(scale=False),
                KMeansDistanceTransformer(n_clusters=3, random_state=random_state),
            )),
            ("clf", LogisticRegression(max_iter=1000, random_state=random_state)),
        ]),
    }


def _generate_charts(df: pd.DataFrame, report: dict, roc_data: dict, reports_dir: Path, fitted_models: dict | None = None) -> None:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import seaborn as sns
        from sklearn.tree import plot_tree

        sns.set_theme(style="whitegrid")
        reports_dir.mkdir(parents=True, exist_ok=True)

        # 1. Model comparison bar chart
        rows = report["rows"]
        names = [r["name"] for r in rows]
        metrics_to_plot = [
            ("cv", "F1 CV (5-fold)"),
            ("accuracy", "Accuracy Test"),
            ("precision", "Precision Test"),
            ("recall", "Recall Test"),
            ("f1", "F1 Test"),
            ("roc_auc", "ROC-AUC Test"),
        ]
        x = np.arange(len(names))
        width = 0.13
        fig, ax = plt.subplots(figsize=(11, 5.5))
        colors = ["#4f46e5", "#0ea5e9", "#10b981", "#f59e0b", "#ef4444", "#8b5cf6"]
        for i, (key, label) in enumerate(metrics_to_plot):
            vals = [r.get(key, 0) * 100 for r in rows]
            ax.bar(x + (i - 2.5) * width, vals, width, label=label, color=colors[i])
        ax.set_ylabel("Diem (%)")
        ax.set_title("So sanh 4 mo hinh ML - UCI Student Performance (Math)")
        ax.set_xticks(x)
        ax.set_xticklabels(names, rotation=10)
        ax.set_ylim(0, 108)
        ax.legend(ncol=3, loc="lower right")
        fig.tight_layout()
        fig.savefig(reports_dir / "model_comparison.png", dpi=140)
        plt.close(fig)

        # 2. Confusion matrices (2x2 grid)
        fig, axes = plt.subplots(2, 2, figsize=(9.5, 7.5))
        for ax, r in zip(axes.flat, rows):
            mat = np.array(r["matrix"])
            sns.heatmap(
                mat,
                annot=True,
                fmt="d",
                cmap="Blues",
                cbar=False,
                xticklabels=["Dat (0)", "Nguy co (1)"],
                yticklabels=["Dat (0)", "Nguy co (1)"],
                ax=ax,
            )
            tag = " [CHON]" if r["name"] == report["best"] else ""
            ax.set_title(f"{r['name']}{tag}\nF1 CV: {r['cv']*100:.2f}% | F1 Test: {r['f1']*100:.2f}%")
            ax.set_xlabel("Du doan")
            ax.set_ylabel("Thuc te")
        fig.suptitle("Ma tran nham lan tren tap kiem thu (79 mau)", fontsize=13)
        fig.tight_layout()
        fig.savefig(reports_dir / "confusion_matrices.png", dpi=140)
        plt.close(fig)

        # 3. ROC curves
        fig, ax = plt.subplots(figsize=(7.5, 6))
        for r in rows:
            fpr, tpr = roc_data[r["name"]]
            ax.plot(fpr, tpr, lw=2, label=f"{r['name']} (AUC = {r['roc_auc']:.3f})")
        ax.plot([0, 1], [0, 1], "k--", lw=1, label="Ngau nhien (AUC = 0.500)")
        ax.set_xlabel("False Positive Rate")
        ax.set_ylabel("True Positive Rate")
        ax.set_title("Duong cong ROC - Tap kiem thu")
        ax.legend(loc="lower right")
        fig.tight_layout()
        fig.savefig(reports_dir / "roc_curves.png", dpi=140)
        plt.close(fig)

        # 4. IQR Boxplots
        fig, axes = plt.subplots(1, len(CORE_FEATURES) + 1, figsize=(15, 4))
        for ax, col in zip(axes, CORE_FEATURES + ["G3"]):
            sns.boxplot(y=df[col], ax=ax, color="#6366f1")
            ax.set_title(col)
            ax.set_ylabel("")
        fig.suptitle("Phan phoi & Ngoai lai (Boxplot IQR) - UCI student-mat.csv", fontsize=12)
        fig.tight_layout()
        fig.savefig(reports_dir / "boxplots_iqr.png", dpi=140)
        plt.close(fig)

        # 5. Correlation Heatmap
        fig, ax = plt.subplots(figsize=(7.5, 6))
        corr = df[CORE_FEATURES + ["G3"]].corr()
        sns.heatmap(corr, annot=True, fmt=".2f", cmap="RdBu_r", center=0, vmin=-1, vmax=1, ax=ax)
        ax.set_title("Correlation Heatmap (G1, G2, studytime, failures, absences, G3)")
        fig.tight_layout()
        fig.savefig(reports_dir / "correlation_heatmap.png", dpi=140)
        plt.close(fig)

        # 6. Score Distribution
        fig, axes = plt.subplots(1, 3, figsize=(13, 4))
        for ax, col, color in zip(axes, ["G1", "G2", "G3"], ["#4f46e5", "#0d9488", "#f59e0b"]):
            sns.histplot(df[col], bins=20, kde=True, ax=ax, color=color)
            ax.axvline(10, color="red", linestyle="--", lw=1.2, label="Nguong dat (10/20)")
            ax.set_title(f"Phan phoi {col}")
            ax.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(reports_dir / "score_distribution.png", dpi=140)
        plt.close(fig)

        # 7. Feature Importance (XGBoost) & 8. Decision Tree Visualization
        if fitted_models:
            xgb_pipe = fitted_models.get("XGBoost")
            if xgb_pipe is not None and hasattr(xgb_pipe.named_steps.get("clf"), "feature_importances_"):
                imps = xgb_pipe.named_steps["clf"].feature_importances_
                order = np.argsort(imps)
                fig, ax = plt.subplots(figsize=(7.5, 4.5))
                ax.barh([CORE_FEATURES[i] for i in order], imps[order], color="#4f46e5")
                ax.set_xlabel("Feature Importance (Gain/Weight)")
                ax.set_title("Do quan trong dac trung - XGBoost")
                fig.tight_layout()
                fig.savefig(reports_dir / "feature_importance.png", dpi=140)
                plt.close(fig)

            dt_pipe = fitted_models.get("Decision Tree")
            if dt_pipe is not None and hasattr(dt_pipe.named_steps.get("clf"), "tree_"):
                fig, ax = plt.subplots(figsize=(16, 8))
                plot_tree(
                    dt_pipe.named_steps["clf"],
                    feature_names=CORE_FEATURES,
                    class_names=["Dat (0)", "Nguy co (1)"],
                    filled=True,
                    rounded=True,
                    fontsize=9,
                    ax=ax,
                )
                ax.set_title("Truc quan hoa Decision Tree (max_depth=4)")
                fig.tight_layout()
                fig.savefig(reports_dir / "decision_tree.png", dpi=130)
                plt.close(fig)
    except Exception as exc:
        print(f"[WARN] Không thể vẽ biểu đồ: {exc}")


def _write_markdown_report(report: dict, reports_dir: Path) -> None:
    lines = [
        "# Báo cáo Đánh giá Thực nghiệm Mô hình ML — StudyPath AI",
        "",
        f"- **Phiên bản:** `{report['version']}`",
        f"- **Thời gian huấn luyện (UTC):** {report['trained_at']}",
        f"- **Dataset:** `{report['dataset']['filename']}` ({report['dataset']['row_count']} bản ghi, {report['dataset']['column_count']} cột gốc)",
        f"- **Nguồn:** UCI Student Performance (P. Cortez, 2008, CC BY 4.0, DOI 10.24432/C5TG7T)",
        f"- **SHA-256:** `{report['source_sha256']}`",
        f"- **Số bản ghi trùng sinh viên giữa Math & Portuguese:** {report['dataset']['overlapping_with_por']}",
        f"- **Đặc trưng đầu vào:** `{', '.join(report['features'])}`",
        f"- **Nhãn mục tiêu:** `G3 < 10` (nguy cơ chưa đạt = 1; đạt = 0)",
        f"- **Chia dữ liệu:** Stratified 80/20 (Train = {report['train']}, Test = {report['test']}, random_state = 42)",
        f"- **Tiêu chí chọn mô hình (cố định trước):** **F1 trung bình trên 5-fold Stratified CV** trên tập train.",
        f"- **Mô hình được chọn:** **{report['best']}**",
        "",
        "| Mô hình | F1 CV (5-fold) | Accuracy | Precision | Recall | F1 Test | ROC-AUC | Train (ms) | Infer (ms) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in report["rows"]:
        mark = " ★" if r["name"] == report["best"] else ""
        lines.append(
            f"| {r['name']}{mark} | {r['cv']*100:.2f}% | {r['accuracy']*100:.2f}% | "
            f"{r['precision']*100:.2f}% | {r['recall']*100:.2f}% | {r['f1']*100:.2f}% | "
            f"{r['roc_auc']*100:.2f}% | {r['train_time_ms']:.2f} | {r['inference_time_ms']:.3f} |"
        )
    lines.extend([
        "",
        "## Biến thể đặc trưng mở rộng (tham khảo nghiên cứu)",
        "",
        "So sánh mô hình sử dụng thêm thuộc tính học tập & hỗ trợ (`schoolsup`, `paid`, `higher`, `internet`, `activities`, `age`, `goout`, `freetime`, `health`, `Medu`, `Fedu`):",
        "",
        "| Mô hình | F1 CV | Accuracy | F1 Test | ROC-AUC |",
        "|---|---:|---:|---:|---:|",
    ])
    for r in report.get("extended_comparison", []):
        lines.append(
            f"| {r['name']} | {r['cv']*100:.2f}% | {r['accuracy']*100:.2f}% | "
            f"{r['f1']*100:.2f}% | {r['roc_auc']*100:.2f}% |"
        )
    lines.extend([
        "",
        "## Lưu ý khoa học & Hạn chế",
        "",
        "- Không sử dụng `G3` làm đặc trưng đầu vào (tránh rò rỉ dữ liệu).",
        "- Toàn bộ bộ tiền xử lý (`SimpleImputer`, `StandardScaler`, `KMeans`) đều được `fit` bên trong từng fold CV và chỉ trên tập train.",
        "- Mô hình được huấn luyện trên dữ liệu học sinh THPT Bồ Đào Nha (395 bản ghi). Không khẳng định đã kiểm chứng cho sinh viên đại học Việt Nam hoặc mọi ngành học.",
        "- Khi người dùng nhập `failures > 3` hoặc giá trị ngoài miền huấn luyện, hệ thống cảnh báo **Out-of-Distribution** thay vì giả định độ tin cậy cao.",
    ])
    (reports_dir / "evaluation_report.md").write_text("\n".join(lines), encoding="utf-8")


@threadpool_limits.wrap(limits=1)
def train_all(dataset_filename: str = "student-mat.csv", log_mlflow: bool = False) -> dict:
    dataset_path = DATASETS_DIR / dataset_filename
    df = load_uci_dataset(dataset_filename)
    validation = validate_dataframe(df)
    X, y = prepare_core_data(df)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=42
    )

    folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    candidates = build_candidates(random_state=42)

    cv_scores: dict[str, float] = {}
    cv_stds: dict[str, float] = {}
    for name, pipe in candidates.items():
        scores = cross_val_score(pipe, X_train, y_train, cv=folds, scoring="f1")
        cv_scores[name] = float(scores.mean())
        cv_stds[name] = float(scores.std())

    best_name = max(cv_scores, key=cv_scores.get)
    version = time.strftime("%Y%m%d-%H%M%S") + "-" + os.urandom(2).hex()
    version_dir = REGISTRY_DIR / version
    version_dir.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    rows = []
    roc_data = {}
    fitted_models = {}
    for name, pipe in candidates.items():
        t0 = time.perf_counter()
        pipe.fit(X_train, y_train)
        train_ms = (time.perf_counter() - t0) * 1000.0
        fitted_models[name] = pipe

        t1 = time.perf_counter()
        preds = pipe.predict(X_test)
        probs = pipe.predict_proba(X_test)[:, 1]
        infer_ms = (time.perf_counter() - t1) * 1000.0

        fpr, tpr, _ = roc_curve(y_test, probs)
        roc_data[name] = (fpr, tpr)

        row = {
            "name": name,
            "cv": round(cv_scores[name], 6),
            "cv_std": round(cv_stds[name], 6),
            "accuracy": round(float(accuracy_score(y_test, preds)), 6),
            "precision": round(float(precision_score(y_test, preds, zero_division=0)), 6),
            "recall": round(float(recall_score(y_test, preds, zero_division=0)), 6),
            "f1": round(float(f1_score(y_test, preds, zero_division=0)), 6),
            "roc_auc": round(float(roc_auc_score(y_test, probs)), 6),
            "train_time_ms": round(train_ms, 3),
            "inference_time_ms": round(infer_ms, 3),
            "matrix": confusion_matrix(y_test, preds).tolist(),
        }
        rows.append(row)
        joblib.dump(pipe, version_dir / f"{name}.pkl")

    # Extended feature set experiment (if full 33-col dataset is loaded)
    extended_comparison = []
    ext_num = [c for c in EXTENDED_NUM_FEATURES if c in df.columns]
    ext_cat = [c for c in EXTENDED_CAT_FEATURES if c in df.columns]
    if len(ext_cat) > 0:
        X_ext = df[ext_num + ext_cat].copy()
        Xe_tr, Xe_te, ye_tr, ye_te = train_test_split(
            X_ext, y, test_size=0.2, stratify=y, random_state=42
        )
        ext_models = {
            "Logistic Regression (Full)": Pipeline([
                ("prep", make_extended_preprocessor(ext_num, ext_cat)),
                ("clf", LogisticRegression(max_iter=1000, random_state=42)),
            ]),
            "Decision Tree (Full)": Pipeline([
                ("prep", make_extended_preprocessor(ext_num, ext_cat)),
                ("clf", DecisionTreeClassifier(max_depth=4, min_samples_leaf=9, random_state=42)),
            ]),
            "XGBoost (Full)": Pipeline([
                ("prep", make_extended_preprocessor(ext_num, ext_cat)),
                ("clf", XGBClassifier(
                    n_estimators=45, max_depth=3, learning_rate=0.08, eval_metric="logloss", n_jobs=1, random_state=42
                )),
            ]),
        }
        for ename, epipe in ext_models.items():
            ecv = float(cross_val_score(epipe, Xe_tr, ye_tr, cv=folds, scoring="f1").mean())
            epipe.fit(Xe_tr, ye_tr)
            ep = epipe.predict(Xe_te)
            epr = epipe.predict_proba(Xe_te)[:, 1]
            extended_comparison.append({
                "name": ename,
                "cv": round(ecv, 6),
                "accuracy": round(float(accuracy_score(ye_te, ep)), 6),
                "f1": round(float(f1_score(ye_te, ep, zero_division=0)), 6),
                "roc_auc": round(float(roc_auc_score(ye_te, epr)), 6),
            })

    sha = hashlib.sha256(dataset_path.read_bytes()).hexdigest() if dataset_path.exists() else ""
    feature_bounds = {
        c: {
            "min": float(X_train[c].min()),
            "max": float(X_train[c].max()),
            "mean": round(float(X_train[c].mean()), 4),
            "std": round(float(X_train[c].std()), 4),
        }
        for c in CORE_FEATURES
    }

    report = {
        "version": version,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "best": best_name,
        "selection_criterion": "F1 trung bình 5-fold Stratified Cross-Validation trên tập train",
        "features": CORE_FEATURES,
        "feature_bounds": feature_bounds,
        "train": int(len(X_train)),
        "test": int(len(X_test)),
        "positive_rate_train": round(float(y_train.mean()), 4),
        "positive_rate_test": round(float(y_test.mean()), 4),
        "source_sha256": sha,
        "dataset": {
            "filename": dataset_filename,
            "name": "UCI Student Performance (Math)",
            "source_url": "https://doi.org/10.24432/C5TG7T",
            "license": "CC BY 4.0",
            "row_count": validation["row_count"],
            "column_count": validation["column_count"],
            "total_missing": validation["total_missing"],
            "duplicate_rows_full": validation["duplicate_rows_full"],
            "overlapping_with_por": count_overlapping_students(),
            "feature_stats": validation["feature_stats"],
        },
        "rows": rows,
        "extended_comparison": extended_comparison,
    }

    (version_dir / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    (REGISTRY_DIR / "current").write_text(version, encoding="utf-8")

    # Save reports
    (REPORTS_DIR / "metrics.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    with open(REPORTS_DIR / "comparison.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["model", "cv_f1", "cv_std", "accuracy", "precision", "recall", "f1", "roc_auc", "train_time_ms", "inference_time_ms", "selected"])
        for r in rows:
            w.writerow([
                r["name"], r["cv"], r["cv_std"], r["accuracy"], r["precision"],
                r["recall"], r["f1"], r["roc_auc"], r["train_time_ms"], r["inference_time_ms"],
                r["name"] == best_name,
            ])

    _generate_charts(df, report, roc_data, REPORTS_DIR, fitted_models=fitted_models)
    _write_markdown_report(report, REPORTS_DIR)

    if log_mlflow:
        try:
            import mlflow
            uri = os.getenv("MLFLOW_TRACKING_URI")
            if uri:
                mlflow.set_tracking_uri(uri)
            mlflow.set_experiment("StudyPath-Student-Performance")
            for r in rows:
                with mlflow.start_run(run_name=f"{r['name']}-{version}"):
                    mlflow.log_params({
                        "version": version,
                        "dataset": dataset_filename,
                        "train_size": report["train"],
                        "test_size": report["test"],
                        "features": ",".join(CORE_FEATURES),
                        "source_sha256": sha[:16],
                    })
                    mlflow.set_tag("selected", str(r["name"] == best_name))
                    mlflow.log_metrics({
                        "cv_f1": r["cv"],
                        "accuracy": r["accuracy"],
                        "precision": r["precision"],
                        "recall": r["recall"],
                        "f1": r["f1"],
                        "roc_auc": r["roc_auc"],
                        "train_time_ms": r["train_time_ms"],
                        "inference_time_ms": r["inference_time_ms"],
                    })
        except Exception as exc:
            print(f"[WARN] MLflow logging skipped: {exc}")

    return report


if __name__ == "__main__":
    rep = train_all(log_mlflow=os.getenv("LOG_MLFLOW", "0") == "1")
    print(json.dumps({
        "version": rep["version"],
        "best": rep["best"],
        "rows": [{k: v for k, v in r.items() if k != "matrix"} for r in rep["rows"]],
    }, indent=2, ensure_ascii=False))
