"""Personalized adaptive study planner & rule-based recommendation engine."""

from datetime import date, timedelta
from typing import Optional


def analyze_strengths_weaknesses(
    g1_10: float,
    g2_10: float,
    studytime: int,
    failures: int,
    absences: int,
    attendance_rate: Optional[float],
    assignment_completion: Optional[float],
    risk_score: float,
) -> tuple[list[str], list[str], list[dict], list[dict]]:
    strengths: list[str] = []
    weaknesses: list[str] = []
    factors: list[dict] = []
    recs: list[dict] = []

    delta = round(g2_10 - g1_10, 2)
    if g2_10 >= 8.0:
        strengths.append(f"Điểm gần nhất đạt mức khá giỏi ({g2_10:g}/10).")
    elif g2_10 >= 6.5:
        strengths.append(f"Nền tảng kiến thức ở mức trung bình khá ({g2_10:g}/10).")
    else:
        weaknesses.append(f"Điểm gần nhất còn thấp ({g2_10:g}/10), cần củng cố kiến thức trọng tâm.")

    if delta > 0:
        strengths.append(f"Xu hướng tiến bộ tích cực (+{delta:g} điểm từ đợt 1 sang đợt 2).")
    elif delta < 0:
        weaknesses.append(f"Điểm giảm {abs(delta):g} điểm giữa hai đợt kiểm tra.")

    factors.append({
        "name": "Điểm quá trình gần nhất (G2)",
        "value": f"{g2_10:g}/10",
        "impact": "high" if g2_10 < 5.5 else "positive" if g2_10 >= 7.5 else "neutral",
        "note": "Trong dữ liệu lịch sử, điểm đợt 2 có tương quan mạnh với điểm tổng kết (không khẳng định nhân quả).",
    })
    factors.append({
        "name": "Xu hướng điểm (G1 → G2)",
        "value": f"{g1_10:g} → {g2_10:g}",
        "impact": "positive" if delta > 0 else "warning" if delta < 0 else "neutral",
        "note": "Thay đổi điểm giữa các đợt kiểm tra gần đây.",
    })

    study_labels = {
        1: "Dưới 2 giờ/tuần",
        2: "2–5 giờ/tuần",
        3: "5–10 giờ/tuần",
        4: "Trên 10 giờ/tuần",
    }
    if studytime >= 3:
        strengths.append(f"Duy trì thời gian tự học tốt ({study_labels.get(studytime, '')}).")
    elif studytime == 1:
        weaknesses.append("Thời gian tự học hàng tuần đang thấp (dưới 2 giờ/tuần).")
        recs.append({
            "category": "HABIT",
            "title": "Tăng dần thời lượng tự học",
            "content": "Chia nhỏ thời gian thành 3–4 buổi ngắn (45–60 phút/buổi) để hình thành thói quen đều đặn thay vì học dồn.",
            "priority": "HIGH",
        })
    factors.append({
        "name": "Thời lượng tự học",
        "value": study_labels.get(studytime, "2–5 giờ/tuần"),
        "impact": "positive" if studytime >= 3 else "warning" if studytime == 1 else "neutral",
        "note": "Mức thời gian tự học tự khai báo theo tuần.",
    })

    if failures > 0:
        weaknesses.append(f"Có {failures} lần chưa đạt môn trước đây, cần rà soát lỗ hổng nền tảng.")
        recs.append({
            "category": "SUPPORT",
            "title": "Trao đổi với giảng viên hoặc cố vấn",
            "content": f"Với {failures} lần chưa đạt trước đây, nên hẹn gặp cố vấn học tập sớm để xây dựng lộ trình bù kiến thức tiên quyết.",
            "priority": "URGENT" if failures >= 3 else "HIGH",
        })
    factors.append({
        "name": "Số lần chưa đạt trước đây",
        "value": f"{failures} lần",
        "impact": "high" if failures >= 2 else "warning" if failures == 1 else "positive",
        "note": "Dữ liệu lịch sử được giữ nguyên theo đúng giá trị bạn nhập.",
    })

    if absences >= 5 or (attendance_rate is not None and attendance_rate < 80):
        weaknesses.append(f"Tần suất vắng học đáng lưu ý ({absences} buổi vắng).")
        recs.append({
            "category": "ATTENDANCE",
            "title": "Cải thiện chuyên cần",
            "content": "Ưu tiên tham dự đủ các buổi học và ghi chú lại phần kiến thức bỏ lỡ từ bạn học hoặc tài liệu lớp.",
            "priority": "HIGH",
        })
    elif absences == 0:
        strengths.append("Không có buổi vắng học được ghi nhận.")

    if assignment_completion is not None:
        if assignment_completion < 70:
            weaknesses.append(f"Tỷ lệ hoàn thành bài tập mới đạt {assignment_completion:g}%.")
            recs.append({
                "category": "PRACTICE",
                "title": "Hoàn thành bài tập còn tồn đọng",
                "content": "Tập trung giải quyết các bài tập cơ bản còn thiếu trước khi chuyển sang phần vận dụng nâng cao.",
                "priority": "HIGH",
            })
        elif assignment_completion >= 90:
            strengths.append(f"Hoàn thành bài tập rất tốt ({assignment_completion:g}%).")

    if risk_score >= 50:
        recs.append({
            "category": "ACTION",
            "title": "Ưu tiên ôn tập trọng tâm ngay trong tuần",
            "content": "Lập danh sách 3–5 chủ đề khó nhất, luyện bài tập mức độ cơ bản đến trung bình và làm bài kiểm tra thử để đo lại tiến độ.",
            "priority": "URGENT",
        })
    elif risk_score >= 25:
        recs.append({
            "category": "ACTION",
            "title": "Duy trì nhịp độ và theo dõi sát",
            "content": "Hệ thống khuyến nghị làm thêm 1 bài kiểm tra ngắn mỗi tuần để củng cố kiến thức và kịp thời phát hiện chủ đề yếu.",
            "priority": "MEDIUM",
        })
    else:
        recs.append({
            "category": "ADVANCE",
            "title": "Nâng cao và mở rộng kiến thức",
            "content": "Bạn đang có nền tảng ổn định. Hãy thử sức với bài tập vận dụng cao hoặc hỗ trợ ôn tập nhóm để nhớ sâu hơn.",
            "priority": "LOW",
        })

    if not strengths:
        strengths.append("Đã chủ động đánh giá năng lực học tập để lập kế hoạch sớm.")
    if not weaknesses:
        weaknesses.append("Chưa phát hiện dấu hiệu cảnh báo nổi bật từ dữ liệu hiện tại.")

    return strengths, weaknesses, factors, recs


def generate_personalized_schedule(
    subject_name: str,
    topics: list[str],
    start_date: Optional[date],
    exam_date: Optional[date],
    duration_days: int,
    daily_hours: float,
    days_per_week: int,
    busy_days: list[int],
    risk_score: float,
    target_score: Optional[float] = None,
) -> dict:
    """Build a realistic schedule respecting user availability, never scheduling in the past."""
    today = date.today()
    effective_start = max(start_date or today, today)

    if exam_date and exam_date >= effective_start:
        effective_days = max(1, (exam_date - effective_start).days + 1)
    else:
        effective_days = max(1, duration_days)

    busy_set = set(d for d in (busy_days or []) if 0 <= d <= 6)
    study_dates: list[date] = []
    cursor = effective_start
    end_limit = effective_start + timedelta(days=effective_days - 1)
    week_counts: dict[tuple[int, int], int] = {}
    while cursor <= end_limit:
        wk = cursor.isocalendar()[:2]
        if cursor.weekday() not in busy_set and week_counts.get(wk, 0) < max(1, days_per_week):
            study_dates.append(cursor)
            week_counts[wk] = week_counts.get(wk, 0) + 1
        cursor += timedelta(days=1)

    if not study_dates:
        study_dates = [effective_start]

    clean_topics = [t.strip() for t in (topics or []) if t and t.strip()]
    if not clean_topics:
        clean_topics = [
            f"Tổng quan & kiến thức nền tảng {subject_name}",
            f"Lý thuyết trọng tâm {subject_name}",
            f"Bài tập vận dụng {subject_name}",
            f"Chữa lỗi sai & ôn tập tổng hợp",
        ]

    # Estimate required hours based on risk and topics
    per_topic_hours = 4.0 if risk_score >= 50 else 2.5 if risk_score >= 25 else 1.5
    required_hours = len(clean_topics) * per_topic_hours + 3.0  # + review & mock exam
    available_hours = len(study_dates) * daily_hours

    is_feasible = available_hours >= required_hours
    warning = ""
    if not is_feasible:
        shortage = round(required_hours - available_hours, 1)
        warning = (
            f"Cảnh báo khả thi: Quỹ thời gian hiện có ({available_hours:.1f} giờ trong {len(study_dates)} buổi) "
            f"ít hơn mức ước tính khuyến nghị ({required_hours:.1f} giờ, thiếu {shortage} giờ). "
            "Hãy cân nhắc tăng số giờ học mỗi ngày, giảm ngày bận hoặc điều chỉnh điểm mục tiêu."
        )
    elif exam_date and exam_date < today:
        is_feasible = False
        warning = "Ngày thi đã qua so với ngày hôm nay; lộ trình được lập lại bắt đầu từ hôm nay."

    session_minutes = max(30, min(180, int(round(daily_hours * 60))))
    tasks: list[dict] = []
    n_sessions = len(study_dates)
    review_slots = max(1, min(3, n_sessions // 5)) if n_sessions >= 4 else 0
    topic_slots = max(1, n_sessions - review_slots)

    for idx, d in enumerate(study_dates):
        week_idx = (d - effective_start).days // 7
        if idx >= topic_slots:
            if idx == n_sessions - 1:
                title = f"Kiểm tra thử & tự đánh giá {subject_name}"
                desc = (
                    f"Làm bài tổng hợp bấm giờ. "
                    + (f"Mục tiêu: {target_score:g}. " if target_score is not None else "")
                    + "Ghi lại các câu sai để ôn lần cuối."
                )
                ttype = "EXAM"
                prio = "URGENT"
            else:
                title = f"Ôn tập tổng hợp & chữa lỗi sai {subject_name}"
                desc = "Rà soát sơ đồ tư duy, công thức/khái niệm dễ nhầm và luyện lại các câu chưa vững."
                ttype = "REVIEW"
                prio = "HIGH"
        else:
            t_idx = min(len(clean_topics) - 1, int(idx * len(clean_topics) / topic_slots))
            topic = clean_topics[t_idx]
            is_first_for_topic = idx == 0 or min(len(clean_topics) - 1, int((idx - 1) * len(clean_topics) / topic_slots)) != t_idx
            if is_first_for_topic:
                title = f"Học trọng tâm: {topic}"
                desc = f"Hệ thống hóa lý thuyết cốt lõi, ghi chú ví dụ mẫu về '{topic}'."
                ttype = "STUDY"
            else:
                title = f"Luyện tập & kiểm tra ngắn: {topic}"
                desc = f"Giải bài tập thực hành từ cơ bản đến vận dụng cho chủ đề '{topic}'."
                ttype = "QUIZ" if idx % 3 == 2 else "ASSIGNMENT"
            prio = "URGENT" if risk_score >= 50 and idx < 3 else "HIGH" if risk_score >= 25 else "MEDIUM"

        tasks.append({
            "title": title[:220],
            "description": desc,
            "task_type": ttype,
            "priority": prio,
            "scheduled_date": d,
            "start_time": "19:00",
            "duration_minutes": session_minutes,
            "week_index": week_idx,
        })

    return {
        "start_date": effective_start,
        "exam_date": exam_date,
        "duration_days": effective_days,
        "available_hours": round(available_hours, 1),
        "required_hours": round(required_hours, 1),
        "is_feasible": is_feasible,
        "feasibility_warning": warning,
        "tasks": tasks,
    }
