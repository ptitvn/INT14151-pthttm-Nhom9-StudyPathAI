"""Flexible GPA & grade conversion engine supporting multiple scales."""

from typing import Optional

DEFAULT_CONVERSION_10_TO_4 = [
    {"min": 8.5, "letter": "A", "gpa4": 4.0},
    {"min": 8.0, "letter": "B+", "gpa4": 3.5},
    {"min": 7.0, "letter": "B", "gpa4": 3.0},
    {"min": 6.5, "letter": "C+", "gpa4": 2.5},
    {"min": 5.5, "letter": "C", "gpa4": 2.0},
    {"min": 5.0, "letter": "D+", "gpa4": 1.5},
    {"min": 4.0, "letter": "D", "gpa4": 1.0},
    {"min": 0.0, "letter": "F", "gpa4": 0.0},
]


def to_scale_10(score: float, grade_scale: str = "SCALE_10", max_score: float = 10.0) -> float:
    if grade_scale == "SCALE_4":
        return round(min(10.0, max(0.0, score * 2.5)), 2)
    if grade_scale == "SCALE_20":
        return round(min(10.0, max(0.0, score / 2.0)), 2)
    if grade_scale == "SCALE_100":
        return round(min(10.0, max(0.0, score / 10.0)), 2)
    if max_score and max_score != 10.0:
        return round(min(10.0, max(0.0, (score / max_score) * 10.0)), 2)
    return round(min(10.0, max(0.0, score)), 2)


def score_to_letter_and_4(score10: float, rules: Optional[list[dict]] = None) -> tuple[str, float]:
    table = rules or DEFAULT_CONVERSION_10_TO_4
    sorted_rules = sorted(table, key=lambda r: r["min"], reverse=True)
    for row in sorted_rules:
        if score10 >= float(row["min"]):
            return str(row["letter"]), float(row["gpa4"])
    return "F", 0.0


def calculate_subject_grade(
    components: list[dict],
    grades_by_comp: dict[int, dict],
    pass_score: float = 4.0,
    grade_scale: str = "SCALE_10",
    conversion_rules: Optional[list[dict]] = None,
) -> dict:
    """Calculate weighted grade WITHOUT silently treating missing scores as 0."""
    total_weight = round(sum(float(c["weight"]) for c in components), 2)
    weight_valid = abs(total_weight - 100.0) <= 0.01

    entered_weight = 0.0
    weighted_sum_actual = 0.0
    weighted_sum_all = 0.0
    entered_weight_all = 0.0
    has_expected = False
    missing_final_weight = 0.0

    for c in components:
        w = float(c["weight"])
        max_s = float(c.get("max_score", 10.0) or 10.0)
        g = grades_by_comp.get(c["id"])
        if not g or g.get("score") is None:
            if c.get("is_final") or c.get("component_type") == "FINAL":
                missing_final_weight += w
            continue
        norm10 = to_scale_10(float(g["score"]), grade_scale, max_s)
        weighted_sum_all += norm10 * (w / 100.0)
        entered_weight_all += w
        if g.get("is_expected"):
            has_expected = True
        else:
            weighted_sum_actual += norm10 * (w / 100.0)
            entered_weight += w

    final_actual = None
    final_projected = None
    if weight_valid and entered_weight >= 99.99:
        final_actual = round(weighted_sum_actual, 2)
    if weight_valid and entered_weight_all >= 99.99 and has_expected:
        final_projected = round(weighted_sum_all, 2)

    current_avg = round((weighted_sum_actual / (entered_weight / 100.0)), 2) if entered_weight > 0 else None
    best_score = final_actual if final_actual is not None else (final_projected if final_projected is not None else current_avg)

    letter, gpa4 = score_to_letter_and_4(best_score, conversion_rules) if best_score is not None else (None, None)
    pass10 = to_scale_10(pass_score, grade_scale)

    # Required final exam score to reach pass_score / target
    needed_to_pass = None
    if missing_final_weight > 0 and weight_valid:
        raw_need = (pass10 - weighted_sum_actual) / (missing_final_weight / 100.0)
        needed_to_pass = round(max(0.0, raw_need), 2)

    return {
        "total_weight": total_weight,
        "weight_valid": weight_valid,
        "entered_weight_actual": round(entered_weight, 2),
        "entered_weight_with_expected": round(entered_weight_all, 2),
        "current_average_10": current_avg,
        "final_score_actual_10": final_actual,
        "final_score_projected_10": final_projected,
        "letter_grade": letter,
        "gpa_4": gpa4,
        "is_passed": (final_actual >= pass10) if final_actual is not None else None,
        "needed_final_score_to_pass_10": needed_to_pass,
        "missing_weight": round(max(0.0, 100.0 - entered_weight_all), 2),
    }


def required_final_score(
    current_weighted_sum_10: float,
    remaining_weight: float,
    target_score_10: float,
) -> dict:
    if remaining_weight <= 0:
        return {"reachable": current_weighted_sum_10 >= target_score_10, "required_score_10": None}
    need = (target_score_10 - current_weighted_sum_10) / (remaining_weight / 100.0)
    return {
        "required_score_10": round(need, 2),
        "reachable": need <= 10.0,
        "already_achieved": need <= 0.0,
    }


def calculate_gpa_summary(enrollment_summaries: list[dict]) -> dict:
    """Credit-weighted GPA (scale 4 & scale 10) for completed/retake courses."""
    # For retakes, keep the highest valid grade per subject_id
    best_by_subject: dict[int, dict] = {}
    for item in enrollment_summaries:
        score = item.get("final_score_actual_10")
        if score is None:
            continue
        sid = item["subject_id"]
        if sid not in best_by_subject or score > best_by_subject[sid]["final_score_actual_10"]:
            best_by_subject[sid] = item

    total_credits = sum(float(x["credits"]) for x in best_by_subject.values())
    if total_credits <= 0:
        return {
            "gpa_4": None,
            "gpa_10": None,
            "counted_credits": 0.0,
            "counted_subjects": 0,
        }
    sum_4 = sum(float(x["credits"]) * float(x["gpa_4"]) for x in best_by_subject.values())
    sum_10 = sum(float(x["credits"]) * float(x["final_score_actual_10"]) for x in best_by_subject.values())
    return {
        "gpa_4": round(sum_4 / total_credits, 2),
        "gpa_10": round(sum_10 / total_credits, 2),
        "counted_credits": round(total_credits, 1),
        "counted_subjects": len(best_by_subject),
    }
