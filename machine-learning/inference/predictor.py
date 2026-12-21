"""Model loading, inference, and out-of-distribution detection."""

import json
import sys
import time
from pathlib import Path
from typing import Any
import joblib
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[2]
ML_DIR = ROOT_DIR / "machine-learning"
if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))

from preprocessing.preprocess import CORE_FEATURES, REGISTRY_DIR
from training.train_all import KMeansDistanceTransformer, train_all  # noqa: F401

_CACHE: dict[str, Any] = {"version": None, "report": None, "model": None}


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


def predict_risk(
    g1_on_20: float,
    g2_on_20: float,
    studytime: int,
    failures: int,
    absences: int = 0,
    is_non_math_subject: bool = False,
) -> dict:
    """Predict academic risk with explicit OOD warnings for inputs outside training range."""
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

    # Clamp displayed probability language so we never claim 100% certainty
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
        "analysis_type": "ML_UCI_PLUS_RULES" if is_non_math_subject else "ML_UCI",
        "disclaimer": (
            "Đây là chỉ dấu hỗ trợ học tập dựa trên tương quan dữ liệu lịch sử (UCI Student Performance), "
            "không chứng minh quan hệ nhân quả và không dùng để quyết định điểm số hay kỷ luật."
        ),
    }
