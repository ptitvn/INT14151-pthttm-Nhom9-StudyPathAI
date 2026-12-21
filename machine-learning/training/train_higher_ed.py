"""Higher-Education Benchmark Pipeline (UCI Predict Students' Dropout and Academic Success).

Dataset:
  - Name: Predict Students' Dropout and Academic Success (UCI ML Repository #697)
  - Citation: Realinho, V., Vieira Martins, M., Machado, J., & Baptista, L. (2021).
  - License: CC BY 4.0 (DOI: 10.24432/C5MC89)
  - Scope: 4,424 university undergraduate students across 17 degree programs.
  - Strictly separated from UCI secondary-school `student-mat.csv` (no arbitrary dataset merging).
"""

from __future__ import annotations

import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.cluster import KMeans
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier

ML_ROOT = Path(__file__).resolve().parents[1]
DATASET_PATH = ML_ROOT / "datasets" / "uci_higher_ed_dropout.csv"
REPORTS_DIR = ML_ROOT / "reports"


class KMeansFeatureAppender(BaseEstimator, TransformerMixin):
    """Fit K-Means inside each CV fold and append centroid distances to features."""

    def __init__(self, n_clusters: int = 4, random_state: int = 42):
        self.n_clusters = n_clusters
        self.random_state = random_state

    def fit(self, X, y=None):
        self.km_ = KMeans(n_clusters=self.n_clusters, n_init=10, random_state=self.random_state)
        self.km_.fit(X)
        return self

    def transform(self, X):
        dists = self.km_.transform(X)
        return np.hstack([X, dists])

HIGHER_ED_FEATURES = [
    "Admission grade",
    "Previous qualification (grade)",
    "Age at enrollment",
    "Daytime/evening attendance",
    "Debtor",
    "Tuition fees up to date",
    "Scholarship holder",
    "Curricular units 1st sem (enrolled)",
    "Curricular units 1st sem (evaluations)",
    "Curricular units 1st sem (approved)",
    "Curricular units 1st sem (grade)",
    "Curricular units 1st sem (without evaluations)",
    "Curricular units 2nd sem (enrolled)",
    "Curricular units 2nd sem (evaluations)",
    "Curricular units 2nd sem (approved)",
    "Curricular units 2nd sem (grade)",
    "Curricular units 2nd sem (without evaluations)",
]


def _make_preprocessor(features: list[str]) -> ColumnTransformer:
    return ColumnTransformer(
        transformers=[
            (
                "num",
                Pipeline([
                    ("imputer", SimpleImputer(strategy="median")),
                    ("scaler", StandardScaler()),
                ]),
                features,
            )
        ],
        remainder="drop",
    )


def _build_candidates(features: list[str], random_state: int = 42) -> dict[str, Pipeline]:
    return {
        "Logistic Regression": Pipeline([
            ("prep", _make_preprocessor(features)),
            ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=random_state)),
        ]),
        "Decision Tree": Pipeline([
            ("prep", _make_preprocessor(features)),
            ("clf", DecisionTreeClassifier(max_depth=6, min_samples_leaf=15, class_weight="balanced", random_state=random_state)),
        ]),
        "XGBoost": Pipeline([
            ("prep", _make_preprocessor(features)),
            ("clf", XGBClassifier(
                n_estimators=150,
                max_depth=4,
                learning_rate=0.06,
                subsample=0.85,
                colsample_bytree=0.85,
                eval_metric="logloss",
                random_state=random_state,
            )),
        ]),
        "K-Means + Logistic": Pipeline([
            ("prep", _make_preprocessor(features)),
            ("kmeans", KMeansFeatureAppender(n_clusters=4, random_state=random_state)),
            ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=random_state)),
        ]),
    }


def train_and_evaluate_higher_ed() -> dict:
    if not DATASET_PATH.exists():
        raise FileNotFoundError(f"Không tìm thấy dataset đại học tại {DATASET_PATH}")

    raw_bytes = DATASET_PATH.read_bytes()
    sha256 = hashlib.sha256(raw_bytes).hexdigest()

    df = pd.read_csv(DATASET_PATH, sep=";")
    df.columns = [c.strip() for c in df.columns]

    X = df[HIGHER_ED_FEATURES].copy()
    y = (df["Target"].astype(str).str.strip() == "Dropout").astype(int).values

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=42
    )

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    candidates = _build_candidates(HIGHER_ED_FEATURES, random_state=42)

    results = []
    for name, pipe in candidates.items():
        cv_scores = cross_val_score(pipe, X_train, y_train, cv=cv, scoring="f1")
        t0 = time.perf_counter()
        pipe.fit(X_train, y_train)
        train_ms = (time.perf_counter() - t0) * 1000.0

        t1 = time.perf_counter()
        probs = pipe.predict_proba(X_test)[:, 1]
        preds = (probs >= 0.5).astype(int)
        infer_ms = (time.perf_counter() - t1) * 1000.0

        results.append({
            "name": name,
            "cv_f1_mean": round(float(np.mean(cv_scores)), 4),
            "cv_f1_std": round(float(np.std(cv_scores)), 4),
            "accuracy": round(float(accuracy_score(y_test, preds)), 4),
            "precision": round(float(precision_score(y_test, preds, zero_division=0)), 4),
            "recall": round(float(recall_score(y_test, preds, zero_division=0)), 4),
            "f1": round(float(f1_score(y_test, preds, zero_division=0)), 4),
            "roc_auc": round(float(roc_auc_score(y_test, probs)), 4),
            "confusion_matrix": confusion_matrix(y_test, preds).tolist(),
            "train_ms": round(train_ms, 2),
            "infer_ms": round(infer_ms, 3),
        })

    # Fixed pre-declared selection criterion: 5-fold Stratified CV F1 on Train
    best = max(results, key=lambda r: r["cv_f1_mean"])
    for r in results:
        r["is_selected"] = r["name"] == best["name"]

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    summary = {
        "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
        "dataset": {
            "file": DATASET_PATH.name,
            "source": "UCI ML Repository #697 — Predict Students' Dropout and Academic Success (Realinho et al., 2021)",
            "url": "https://archive.ics.uci.edu/dataset/697/predict+students+dropout+and+academic+success",
            "license": "CC BY 4.0 (DOI: 10.24432/C5MC89)",
            "sha256": sha256,
            "rows": int(len(df)),
            "raw_columns": int(df.shape[1]),
            "selected_features": HIGHER_ED_FEATURES,
            "target_definition": "Dropout = 1 (1,421 sinh viên); Graduate/Enrolled = 0 (3,003 sinh viên)",
            "train_rows": int(len(X_train)),
            "test_rows": int(len(X_test)),
        },
        "selection_criterion": "F1 trung bình trên 5-fold Stratified CV (tập Train)",
        "selected_model": best["name"],
        "models": results,
    }

    (REPORTS_DIR / "higher_ed_metrics.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    pd.DataFrame([
        {
            "Model": r["name"],
            "CV_F1_Mean": r["cv_f1_mean"],
            "CV_F1_Std": r["cv_f1_std"],
            "Accuracy": r["accuracy"],
            "Precision": r["precision"],
            "Recall": r["recall"],
            "F1_Test": r["f1"],
            "ROC_AUC": r["roc_auc"],
            "Train_ms": r["train_ms"],
            "Infer_ms": r["infer_ms"],
            "Selected": r["is_selected"],
        }
        for r in results
    ]).to_csv(REPORTS_DIR / "higher_ed_comparison.csv", index=False, encoding="utf-8-sig")

    # Comparison bar chart
    fig, ax = plt.subplots(figsize=(8.5, 4.5))
    names = [r["name"] for r in results]
    x = np.arange(len(names))
    w = 0.25
    ax.bar(x - w, [r["cv_f1_mean"] * 100 for r in results], w, label="CV F1 (5-fold)", color="#4F46E5")
    ax.bar(x, [r["f1"] * 100 for r in results], w, label="F1 Test", color="#0D9488")
    ax.bar(x + w, [r["roc_auc"] * 100 for r in results], w, label="ROC-AUC Test", color="#F59E0B")
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=10)
    ax.set_ylim(0, 105)
    ax.set_ylabel("Điểm số (%)")
    ax.set_title("So sánh 4 thuật toán trên dữ liệu Đại học UCI #697 (4.424 sinh viên)")
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    fig.tight_layout()
    fig.savefig(REPORTS_DIR / "higher_ed_comparison.png", dpi=140)
    plt.close(fig)

    md_lines = [
        "# Báo cáo Đánh giá Dữ liệu Giáo dục Đại học — StudyPath AI v2.1",
        "",
        f"- **Thời gian đánh giá (UTC):** {summary['evaluated_at_utc']}",
        f"- **Dataset:** `{DATASET_PATH.name}` ({summary['dataset']['rows']:,} sinh viên đại học, {summary['dataset']['raw_columns']} thuộc tính gốc)",
        f"- **Nguồn:** {summary['dataset']['source']}",
        f"- **Giấy phép:** {summary['dataset']['license']}",
        f"- **SHA-256:** `{sha256}`",
        f"- **Nhãn mục tiêu:** {summary['dataset']['target_definition']}",
        f"- **Chia dữ liệu:** Stratified 80/20 (Train = {len(X_train):,}, Test = {len(X_test):,}, `random_state=42`)",
        f"- **Tiêu chí chọn mô hình:** {summary['selection_criterion']}",
        f"- **Mô hình đạt CV F1 cao nhất:** **{best['name']}**",
        "",
        "| Mô hình | CV F1 (5-fold) | Accuracy | Precision | Recall | F1 Test | ROC-AUC | Train (ms) | Infer (ms) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in results:
        star = " ★" if r["is_selected"] else ""
        md_lines.append(
            f"| {r['name']}{star} | {r['cv_f1_mean']*100:.2f}% | {r['accuracy']*100:.2f}% | "
            f"{r['precision']*100:.2f}% | {r['recall']*100:.2f}% | {r['f1']*100:.2f}% | "
            f"{r['roc_auc']*100:.2f}% | {r['train_ms']:.2f} | {r['infer_ms']:.3f} |"
        )
    md_lines.extend([
        "",
        "## Ghi chú phương pháp & Phạm vi áp dụng",
        "",
        "- Pipeline này chạy **tách biệt hoàn toàn** với `student-mat.csv` (không gộp dataset có đặc trưng và định nghĩa target khác nhau).",
        "- Toàn bộ `SimpleImputer`, `StandardScaler`, `KMeans` được `fit` bên trong từng fold CV và chỉ trên tập Train (tránh Data Leakage).",
        "- Kết quả chứng minh 4 thuật toán của Đề tài 13 hoạt động hiệu quả trên dữ liệu sinh viên đại học quy mô lớn (4.424 sinh viên, 17 ngành học).",
        "- Do dữ liệu đến từ một trường đại học tại Bồ Đào Nha, khi áp dụng thực tế cho sinh viên Việt Nam vẫn cần hiệu chỉnh lại trên dữ liệu nội bộ của từng trường.",
    ])
    (REPORTS_DIR / "higher_ed_evaluation_report.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    return summary


if __name__ == "__main__":
    res = train_and_evaluate_higher_ed()
    print(f"Higher-Ed Evaluation DONE. Selected: {res['selected_model']}")
    for m in res["models"]:
        print(
            f"  - {m['name']}: CV_F1={m['cv_f1_mean']*100:.2f}%, Acc={m['accuracy']*100:.2f}%, "
            f"F1={m['f1']*100:.2f}%, AUC={m['roc_auc']*100:.2f}%"
        )
