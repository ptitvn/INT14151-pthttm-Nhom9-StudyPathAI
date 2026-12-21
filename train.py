"""Run with python train.py. No network or GPU needed."""

import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
from pathlib import Path
import json, hashlib, time, joblib
import pandas as pd
from sklearn.pipeline import make_pipeline, make_union
from sklearn.preprocessing import StandardScaler, FunctionTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.cluster import KMeans
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
)
from sklearn.model_selection import train_test_split, cross_val_score, StratifiedKFold
from xgboost import XGBClassifier
from threadpoolctl import threadpool_limits

FEATURES = ["G1", "G2", "studytime", "failures"]
DATA = Path("data/math.csv")
REG = Path("registry")


def split():
    df = pd.read_csv(DATA)
    assert not df.isna().any().any()
    y = (df.G3 < 10).astype(int)
    return train_test_split(df[FEATURES], y, stratify=y, test_size=0.2, random_state=42)


def candidates():
    return {
        "Logistic Regression": make_pipeline(StandardScaler(), LogisticRegression()),
        "Decision Tree": DecisionTreeClassifier(
            max_depth=4, min_samples_leaf=9, random_state=42
        ),
        "XGBoost": XGBClassifier(
            n_estimators=45, max_depth=3, learning_rate=0.08, n_jobs=1, random_state=42
        ),
        "K-Means + Logistic": make_pipeline(
            StandardScaler(),
            make_union(FunctionTransformer(), KMeans(3, n_init=10, random_state=42)),
            LogisticRegression(),
        ),
    }


@threadpool_limits.wrap(limits=1)
def train():
    X, T, y, t = split()
    models = candidates()
    folds = StratifiedKFold(5, shuffle=True, random_state=42)
    score = {
        k: float(cross_val_score(m, X, y, cv=folds, scoring="f1").mean())
        for k, m in models.items()
    }
    best = max(score, key=score.get)
    version = time.strftime("%Y%m%d-%H%M%S") + "-" + os.urandom(2).hex()
    folder = REG / version
    folder.mkdir(parents=True)
    rows = []
    for name, m in models.items():
        m.fit(X, y)
        p = m.predict(T)
        rows.append(
            dict(
                name=name,
                cv=score[name],
                accuracy=accuracy_score(t, p),
                precision=precision_score(t, p),
                recall=recall_score(t, p),
                f1=f1_score(t, p),
                matrix=confusion_matrix(t, p).tolist(),
            )
        )
        joblib.dump(m, folder / (name + ".pkl"))
    report = dict(
        version=version,
        best=best,
        train=len(X),
        test=len(T),
        rows=rows,
        source=hashlib.sha256(DATA.read_bytes()).hexdigest(),
    )
    (folder / "report.json").write_text(json.dumps(report, indent=2))
    (folder / "latest").write_text(version)
    (folder / "latest").replace(REG / "current")
    return report


def load():
    if not (REG / "current").exists():
        train()
    folder = REG / (REG / "current").read_text().strip()
    report = json.loads((folder / "report.json").read_text())
    return report, joblib.load(folder / (report["best"] + ".pkl"))


if __name__ == "__main__":
    print(json.dumps(train(), indent=2))
