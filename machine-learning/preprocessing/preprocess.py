"""Data loading, validation, IQR analysis, and leak-free preprocessing pipelines."""

from pathlib import Path
from typing import Tuple
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT_DIR = Path(__file__).resolve().parents[2]
ML_DIR = ROOT_DIR / "machine-learning"
DATASETS_DIR = ML_DIR / "datasets"
REPORTS_DIR = ML_DIR / "reports"
REGISTRY_DIR = ML_DIR / "models" / "registry"

CORE_FEATURES = ["G1", "G2", "studytime", "failures", "absences"]
EXTENDED_NUM_FEATURES = ["G1", "G2", "studytime", "failures", "absences", "age", "goout", "freetime", "health", "Medu", "Fedu"]
EXTENDED_CAT_FEATURES = ["schoolsup", "famsup", "paid", "activities", "higher", "internet"]
TARGET_COL = "G3"
PASS_THRESHOLD_20 = 10  # G3 < 10/20 -> at_risk = 1


def load_uci_dataset(filename: str = "student-mat.csv") -> pd.DataFrame:
    path = DATASETS_DIR / filename
    if not path.exists():
        # Fallback to legacy math.csv if student-mat.csv is missing
        legacy = ROOT_DIR / "data" / "math.csv"
        if legacy.exists():
            return pd.read_csv(legacy)
        raise FileNotFoundError(f"Không tìm thấy dataset: {path}")
    df = pd.read_csv(path, sep=";")
    if len(df.columns) == 1:
        df = pd.read_csv(path, sep=",")
    return df


def validate_dataframe(df: pd.DataFrame, required_cols: list[str] | None = None) -> dict:
    cols = required_cols or (CORE_FEATURES + [TARGET_COL])
    missing_cols = [c for c in cols if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Dataset thiếu các cột bắt buộc: {missing_cols}")

    na_counts = df[cols].isna().sum().to_dict()
    dup_count = int(df.duplicated().sum())
    dup_subset = int(df.duplicated(subset=cols).sum())
    stats = {}
    for c in cols:
        if pd.api.types.is_numeric_dtype(df[c]):
            q1 = float(df[c].quantile(0.25))
            q3 = float(df[c].quantile(0.75))
            iqr = q3 - q1
            lo = q1 - 1.5 * iqr
            hi = q3 + 1.5 * iqr
            outliers = int(((df[c] < lo) | (df[c] > hi)).sum())
            stats[c] = {
                "min": float(df[c].min()),
                "max": float(df[c].max()),
                "mean": round(float(df[c].mean()), 4),
                "std": round(float(df[c].std()), 4),
                "q1": round(q1, 4),
                "median": round(float(df[c].median()), 4),
                "q3": round(q3, 4),
                "iqr": round(iqr, 4),
                "iqr_lower": round(lo, 4),
                "iqr_upper": round(hi, 4),
                "outlier_count": outliers,
            }
    return {
        "row_count": int(len(df)),
        "column_count": int(len(df.columns)),
        "missing_values": {k: int(v) for k, v in na_counts.items()},
        "total_missing": int(sum(na_counts.values())),
        "duplicate_rows_full": dup_count,
        "duplicate_rows_core": dup_subset,
        "feature_stats": stats,
    }


def make_core_preprocessor(scale: bool = True) -> Pipeline:
    steps = [("imputer", SimpleImputer(strategy="median"))]
    if scale:
        steps.append(("scaler", StandardScaler()))
    return Pipeline(steps)


def make_extended_preprocessor(num_cols: list[str], cat_cols: list[str]) -> ColumnTransformer:
    num_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ])
    cat_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ])
    return ColumnTransformer([
        ("num", num_pipe, num_cols),
        ("cat", cat_pipe, cat_cols),
    ])


def prepare_core_data(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.Series]:
    assert TARGET_COL in df.columns, "Thiếu cột nhãn G3"
    X = df[CORE_FEATURES].copy()
    # Strictly prohibit target leakage
    assert TARGET_COL not in X.columns
    y = (df[TARGET_COL] < PASS_THRESHOLD_20).astype(int)
    return X, y


def count_overlapping_students() -> int:
    """Count overlapping student records between Math and Portuguese UCI files."""
    mat_path = DATASETS_DIR / "student-mat.csv"
    por_path = DATASETS_DIR / "student-por.csv"
    if not (mat_path.exists() and por_path.exists()):
        return 0
    mat = pd.read_csv(mat_path, sep=";")
    por = pd.read_csv(por_path, sep=";")
    key_cols = [
        "school", "sex", "age", "address", "famsize", "Pstatus",
        "Medu", "Fedu", "Mjob", "Fjob", "reason", "nursery", "internet",
    ]
    merged = pd.merge(mat[key_cols].drop_duplicates(), por[key_cols].drop_duplicates(), on=key_cols)
    return int(len(merged))
