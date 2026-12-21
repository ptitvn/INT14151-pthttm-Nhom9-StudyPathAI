"""Model loading, inference, out-of-distribution detection, and real local/global AI explainability."""

import json
import sys
import time
from pathlib import Path
from typing import Any
import joblib
import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[2]
ML_DIR = ROOT_DIR / "machine-learning"
if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))

from preprocessing.preprocess import CORE_FEATURES, REGISTRY_DIR
from training.train_all import KMeansDistanceTransformer, train_all  # noqa: F401

_CACHE: dict[str, Any] = {"version": None, "report": None, "model": None}

FEATURE_LABELS_VI = {
    "G1": "Điểm đợt 1 (quy đổi thang 20)",
    "G2": "Điểm đợt 2 / giữa kỳ (quy đổi thang 20)",
    "studytime": "Mức thời gian tự học hàng tuần (1–4)",
    "failures": "Số lần chưa đạt trước đây",
    "absences": "Số buổi nghỉ học",
}


def ensure_trained() -> dict:
    current_file = REGISTRY_DIR / "current"
    if not current_file.exists():
        return train_all()
    version = current_file.read_text(encoding="utf-8").strip()
    if not (REGISTRY_DIR / version / "report.json").exists():
        return train_all()
    return json.loads((REGISTRY_DIR / version / "report.json").read_text(encoding="utf-8"))


def load_active_model(force_reload: bool = False) -> tuple[dict, Any]:
    report = ensure_trained()
    version = report["version"]
    if not force_reload and _CACHE["version"] == version and _CACHE["model"] is not None:
        return _CACHE["report"], _CACHE["model"]
    model_path = REGISTRY_DIR / version / f"{report['best']}.pkl"
    model = joblib.load(model_path)
    _CACHE["version"] = version
    _CACHE["report"] = report
    _CACHE["model"] = model
    return report, model


def list_versions() -> list[dict]:
    items = []
    current = (REGISTRY_DIR / "current").read_text(encoding="utf-8").strip() if (REGISTRY_DIR / "current").exists() else ""
    if not REGISTRY_DIR.exists():
        return items
    for rep_path in sorted(REGISTRY_DIR.glob("*/report.json"), reverse=True):
        rep = json.loads(rep_path.read_text(encoding="utf-8"))
        items.append({
            "version": rep["version"],
            "best": rep["best"],
            "trained_at": rep.get("trained_at", ""),
            "train": rep.get("train", 0),
            "test": rep.get("test", 0),
            "is_active": rep["version"] == current,
            "rows": rep.get("rows", []),
            "dataset": rep.get("dataset", {}),
        })
    return items


def activate_version(version: str) -> dict:
    if "/" in version or "\\" in version or ".." in version:
        raise ValueError("Tên phiên bản không hợp lệ.")
    folder = REGISTRY_DIR / version
    rep_file = folder / "report.json"
    if not rep_file.exists():
        raise FileNotFoundError("Không tìm thấy phiên bản mô hình này.")
    (REGISTRY_DIR / "current").write_text(version, encoding="utf-8")
    report, _ = load_active_model(force_reload=True)
    return report


def _explain_prediction(model: Any, model_name: str, frame: pd.DataFrame, raw_values: dict[str, float]) -> dict:
    """Extract real local & global model explanations without hardcoding."""
    prep = model.named_steps.get("prep") if hasattr(model, "named_steps") else None
    clf = model.named_steps.get("clf") if hasattr(model, "named_steps") else model
    X_prep = prep.transform(frame) if prep is not None else frame.values

    local_contributions: list[dict] = []
    global_importance: list[dict] = []
    decision_rules: list[str] = []
    method = "MODEL_INSPECTION"

    try:
        # 1. XGBoost -> exact TreeSHAP via pred_contribs=True
        if "XGB" in clf.__class__.__name__:
            import xgboost as xgb

            method = "TreeSHAP (XGBoost pred_contribs)"
            dm = xgb.DMatrix(X_prep, feature_names=CORE_FEATURES)
            contribs = clf.get_booster().predict(dm, pred_contribs=True)[0]
            feat_contribs = contribs[:-1]
            for col, val in zip(CORE_FEATURES, feat_contribs):
                c_val = round(float(val), 4)
                local_contributions.append({
                    "feature": col,
                    "label": FEATURE_LABELS_VI.get(col, col),
                    "input_value": raw_values[col],
                    "contribution": c_val,
                    "direction": "increase_risk" if c_val > 0.02 else "decrease_risk" if c_val < -0.02 else "neutral",
                    "summary": (
                        f"{FEATURE_LABELS_VI.get(col, col)} ({raw_values[col]:g}) làm tăng điểm rủi ro (+{c_val:.2f} log-odds)"
                        if c_val > 0.02
                        else f"{FEATURE_LABELS_VI.get(col, col)} ({raw_values[col]:g}) giúp giảm điểm rủi ro ({c_val:.2f} log-odds)"
                        if c_val < -0.02
                        else f"{FEATURE_LABELS_VI.get(col, col)} ({raw_values[col]:g}) ít ảnh hưởng ở mẫu này"
                    ),
                })
            if hasattr(clf, "feature_importances_"):
                for col, imp in zip(CORE_FEATURES, clf.feature_importances_):
                    global_importance.append({
                        "feature": col,
                        "label": FEATURE_LABELS_VI.get(col, col),
                        "importance": round(float(imp) * 100, 1),
                    })

        # 2. Decision Tree -> real decision path
        elif hasattr(clf, "tree_") and hasattr(clf, "decision_path"):
            method = "Decision Path (Decision Tree)"
            tree = clf.tree_
            node_indicator = clf.decision_path(X_prep)
            node_indices = node_indicator.indices[node_indicator.indptr[0]:node_indicator.indptr[1]]
            for node_id in node_indices:
                if tree.children_left[node_id] == tree.children_right[node_id]:
                    continue
                feat_idx = tree.feature[node_id]
                fname = CORE_FEATURES[feat_idx]
                thresh = round(float(tree.threshold[node_id]), 2)
                sample_val = float(X_prep[0, feat_idx])
                op = "≤" if sample_val <= thresh else ">"
                decision_rules.append(
                    f"{FEATURE_LABELS_VI.get(fname, fname)} = {sample_val:g} {op} ngưỡng {thresh:g}"
                )
            for col, imp in zip(CORE_FEATURES, clf.feature_importances_):
                global_importance.append({
                    "feature": col,
                    "label": FEATURE_LABELS_VI.get(col, col),
                    "importance": round(float(imp) * 100, 1),
                })
                local_contributions.append({
                    "feature": col,
                    "label": FEATURE_LABELS_VI.get(col, col),
                    "input_value": raw_values[col],
                    "contribution": round(float(imp), 4),
                    "direction": "neutral",
                    "summary": f"{FEATURE_LABELS_VI.get(col, col)} = {raw_values[col]:g} (độ quan trọng toàn cục {imp*100:.1f}%)",
                })

        # 3. Logistic Regression or K-Means + Logistic -> linear standardized contribution
        elif hasattr(clf, "coef_"):
            features_step = model.named_steps.get("features") if hasattr(model, "named_steps") else None
            X_clf = features_step.transform(X_prep) if features_step is not None else X_prep
            coefs = clf.coef_[0]
            method = (
                "K-Means Cluster Distances + Logistic Coefficients"
                if features_step is not None
                else "Logistic Regression Linear Contribution (coef × z)"
            )
            for i, col in enumerate(CORE_FEATURES):
                c_val = round(float(coefs[i] * X_clf[0, i]), 4)
                local_contributions.append({
                    "feature": col,
                    "label": FEATURE_LABELS_VI.get(col, col),
                    "input_value": raw_values[col],
                    "contribution": c_val,
                    "direction": "increase_risk" if c_val > 0.02 else "decrease_risk" if c_val < -0.02 else "neutral",
                    "summary": f"{FEATURE_LABELS_VI.get(col, col)} đóng góp {c_val:+.2f} vào điểm logit",
                })
            abs_sum = float(np.sum(np.abs(coefs[: len(CORE_FEATURES)]))) or 1.0
            for i, col in enumerate(CORE_FEATURES):
                global_importance.append({
                    "feature": col,
                    "label": FEATURE_LABELS_VI.get(col, col),
                    "importance": round(abs(float(coefs[i])) / abs_sum * 100, 1),
                })
            if features_step is not None and X_clf.shape[1] > len(CORE_FEATURES):
                dists = [round(float(d), 2) for d in X_clf[0, len(CORE_FEATURES):]]
                nearest = int(np.argmin(dists)) + 1
                decision_rules.append(
                    f"Khoảng cách tới 3 cụm K-Means: {dists} → Gần cụm #{nearest} nhất."
                )
    except Exception:
        pass

    local_contributions.sort(key=lambda x: abs(x["contribution"]), reverse=True)
    global_importance.sort(key=lambda x: x["importance"], reverse=True)

    return {
        "method": method,
        "local_contributions": local_contributions,
        "global_importance": global_importance,
        "decision_rules": decision_rules,
        "distinction_note": (
            "Đóng góp cục bộ (Local Explanation) phản ánh từng yếu tố trên đúng hồ sơ hiện tại của bạn; "
            "độ quan trọng toàn cục (Global Importance) đo mức sử dụng đặc trưng trên toàn tập huấn luyện UCI."
        ),
    }


def predict_risk(
    g1_on_20: float,
    g2_on_20: float,
    studytime: int,
    failures: int,
    absences: int = 0,
    is_non_math_subject: bool = False,
) -> dict:
    """Predict academic risk with explicit OOD warnings and real local/global explainability."""
    report, model = load_active_model()
    bounds = report.get("feature_bounds", {})
    warnings: list[str] = []
    ood_flags: list[str] = []

    raw_values = {
        "G1": float(g1_on_20),
        "G2": float(g2_on_20),
        "studytime": int(studytime),
        "failures": int(failures),
        "absences": int(absences),
    }

    for col, val in raw_values.items():
        b = bounds.get(col)
        if not b:
            continue
        if val < b["min"] or val > b["max"]:
            ood_flags.append(f"{col}={val} ngoài [{b['min']:g}, {b['max']:g}]")
            if col == "failures":
                warnings.append(
                    f"Số lần chưa đạt ({val}) nằm ngoài phạm vi tập dữ liệu huấn luyện UCI "
                    f"(0–{int(b['max'])}). Giá trị thực tế ({val}) vẫn được lưu nguyên vẹn, "
                    "nhưng xác suất từ mô hình chỉ mang tính tham khảo và chưa được kiểm chứng ở mức này."
                )
            elif col == "absences":
                warnings.append(
                    f"Số buổi vắng ({val}) vượt phạm vi dữ liệu huấn luyện ({int(b['min'])}–{int(b['max'])}). "
                    "Kết quả dự đoán có độ bất định cao."
                )
            else:
                warnings.append(
                    f"Giá trị {col}={val:g} nằm ngoài phạm vi huấn luyện ({b['min']:g}–{b['max']:g})."
                )

    if is_non_math_subject:
        warnings.append(
            "Mô hình ML thực nghiệm hiện được huấn luyện trên dữ liệu môn Toán THPT (UCI). "
            "Đối với môn học/ngành học khác, kết quả kết hợp phân tích quy tắc học tập để tham khảo."
        )

    frame = pd.DataFrame([[raw_values[c] for c in CORE_FEATURES]], columns=CORE_FEATURES)
    t0 = time.perf_counter()
    prob = float(model.predict_proba(frame)[0, 1])
    pred_label = int(prob >= 0.5)
    inference_ms = (time.perf_counter() - t0) * 1000.0

    explainability = _explain_prediction(model, report["best"], frame, raw_values)

    raw_pct = round(prob * 100, 1)
    if raw_pct >= 99.0:
        warnings.append(
            "Chỉ số rủi ro ở mức rất cao theo mô hình, nhưng đây không phải cam kết chắc chắn trượt môn. "
            "Hãy trao đổi với giảng viên/cố vấn để có kế hoạch cải thiện phù hợp."
        )

    if raw_pct >= 50 or failures >= 3:
        risk_level = "Cần hỗ trợ"
    elif raw_pct >= 25:
        risk_level = "Theo dõi"
    else:
        risk_level = "Ổn định"

    return {
        "probability": round(prob, 4),
        "risk_score": raw_pct,
        "risk_level": risk_level,
        "predicted_label": pred_label,
        "model_name": report["best"],
        "model_version": report["version"],
        "inference_ms": round(inference_ms, 3),
        "out_of_distribution": bool(ood_flags),
        "ood_flags": ood_flags,
        "warnings": warnings,
        "explainability": explainability,
        "analysis_type": "ML_UCI_PLUS_RULES" if is_non_math_subject else "ML_UCI",
        "disclaimer": (
            "Đây là chỉ dấu hỗ trợ học tập dựa trên tương quan dữ liệu lịch sử (UCI Student Performance), "
            "không chứng minh quan hệ nhân quả và không dùng để quyết định điểm số hay kỷ luật."
        ),
    }
