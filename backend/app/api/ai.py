"""AI assessment, student dashboard, personalized study plans, tasks calendar, and study sessions API."""

import sys
from datetime import date, datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.config import ML_DIR, settings
from app.core.deps import get_current_user
from app.core.metrics import PREDICTION_COUNT, PREDICTION_LATENCY
from app.core.rate_limit import rate_limiter
from app.database.session import get_db
from app.models.entities import (
    Assessment,
    Enrollment,
    Notification,
    Prediction,
    QuizAttempt,
    Recommendation,
    SimulationScenario,
    StudentProfile,
    StudyGoal,
    StudyPlan,
    StudySessionLog,
    StudyTask,
    Subject,
    User,
)
from app.schemas import (
    AssessmentRequest,
    SaveScenarioRequest,
    SimulateRequest,
    StudyPlanCreateRequest,
    StudySessionCreateRequest,
    StudyTaskCreateRequest,
    StudyTaskUpdateRequest,
    WeakTopicPlanRequest,
)
from app.services.audit import log_audit, notify
from app.services.grading import calculate_gpa_summary, to_scale_10
from app.services.planner import analyze_strengths_weaknesses, generate_personalized_schedule

if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))
from inference.predictor import predict_risk

router = APIRouter(prefix="/api", tags=["Phân tích AI & Lộ trình"])


def _serialize_assessment(a: Assessment, include_ml_internals: bool = False) -> dict:
    data = {
        "id": a.id,
        "subject_id": a.subject_id,
        "subject_name": a.subject_name,
        "topic_name": a.topic_name,
        "g1": a.g1,
        "g2": a.g2,
        "grade_scale": a.grade_scale,
        "studytime": a.studytime,
        "failures": a.failures,
        "absences": a.absences,
        "attendance_rate": a.attendance_rate,
        "assignment_completion": a.assignment_completion,
        "risk_score": a.risk_score,
        "risk_level": a.risk_level,
        "analysis_type": a.analysis_type,
        "out_of_distribution": a.out_of_distribution,
        "warnings": a.warnings,
        "strengths": a.strengths,
        "weaknesses": a.weaknesses,
        "factors": a.factors,
        "explainability": (a.extra_features or {}).get("explainability"),
        "advisor_note": a.advisor_note,
        "created_at": a.created_at.isoformat(),
    }
    if include_ml_internals:
        data["model_version"] = a.model_version
    return data


def _serialize_task(t: StudyTask) -> dict:
    return {
        "id": t.id,
        "plan_id": t.plan_id,
        "subject_id": t.subject_id,
        "title": t.title,
        "description": t.description,
        "task_type": t.task_type,
        "priority": t.priority,
        "scheduled_date": t.scheduled_date.isoformat(),
        "start_time": t.start_time,
        "duration_minutes": t.duration_minutes,
        "completed": t.completed,
        "completed_at": t.completed_at.isoformat() if t.completed_at else None,
        "postponed_count": t.postponed_count,
        "week_index": t.week_index,
        "advisor_edited": t.advisor_edited,
    }


def _recalc_plan_progress(db: Session, plan_id: int | None) -> None:
    if not plan_id:
        return
    plan = db.get(StudyPlan, plan_id)
    if not plan:
        return
    tasks = db.scalars(select(StudyTask).where(StudyTask.plan_id == plan_id)).all()
    if not tasks:
        plan.progress_percent = 0.0
        return
    done = sum(1 for t in tasks if t.completed)
    plan.progress_percent = round(done / len(tasks) * 100.0, 1)


@router.get("/student/dashboard")
def student_dashboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from app.api.academic import list_enrollments

    enr_data = list_enrollments(user, db)
    enrollments = enr_data["items"]
    sp = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))

    assessments = db.scalars(
        select(Assessment).where(Assessment.user_id == user.id).order_by(Assessment.created_at.desc())
    ).all()
    latest_risk_by_subject: dict[str, Assessment] = {}
    for a in assessments:
        if a.subject_name not in latest_risk_by_subject:
            latest_risk_by_subject[a.subject_name] = a
    at_risk_count = sum(1 for a in latest_risk_by_subject.values() if a.risk_score >= 50 or a.failures >= 3)

    today = date.today()
    tasks = db.scalars(
        select(StudyTask).where(StudyTask.user_id == user.id).order_by(StudyTask.scheduled_date.asc())
    ).all()
    today_tasks = [_serialize_task(t) for t in tasks if t.scheduled_date == today]
    upcoming_tasks = [_serialize_task(t) for t in tasks if today < t.scheduled_date <= today + timedelta(days=7) and not t.completed][:8]
    overdue_tasks = [t for t in tasks if t.scheduled_date < today and not t.completed]

    sessions = db.scalars(
        select(StudySessionLog).where(StudySessionLog.user_id == user.id).order_by(StudySessionLog.started_at.desc())
    ).all()
    total_study_minutes = sum(s.duration_minutes for s in sessions)
    study_days = {s.started_at.date() for s in sessions}
    study_days.update({t.completed_at.date() for t in tasks if t.completed_at})
    streak = 0
    chk = today
    while chk in study_days:
        streak += 1
        chk -= timedelta(days=1)

    recs = db.scalars(
        select(Recommendation).where(Recommendation.user_id == user.id).order_by(Recommendation.created_at.desc()).limit(5)
    ).all()

    total_credits = round(sum(float(x["credits"]) for x in enrollments), 1)
    completed_count = sum(1 for x in enrollments if x["status"] == "COMPLETED")
    avg_progress = round(sum(float(x["progress_percent"]) for x in enrollments) / len(enrollments), 1) if enrollments else 0.0

    # Activity heatmap (last 28 days)
    activity_map: dict[str, int] = {}
    for s in sessions:
        key = s.started_at.date().isoformat()
        activity_map[key] = activity_map.get(key, 0) + s.duration_minutes
    for t in tasks:
        if t.completed_at:
            key = t.completed_at.date().isoformat()
            activity_map[key] = activity_map.get(key, 0) + t.duration_minutes
    heatmap = [
        {"date": (today - timedelta(days=i)).isoformat(), "minutes": activity_map.get((today - timedelta(days=i)).isoformat(), 0)}
        for i in range(27, -1, -1)
    ]

    subject_scores = [
        {
            "name": x["subject_name"][:22],
            "code": x["subject_code"],
            "score": x["summary"]["final_score_actual_10"] or x["summary"]["current_average_10"] or 0,
            "target": x["target_score"] or 8.0,
            "has_score": (x["summary"]["final_score_actual_10"] is not None or x["summary"]["current_average_10"] is not None),
        }
        for x in enrollments
    ]

    unread_notifs = db.scalars(
        select(Notification).where(Notification.user_id == user.id, Notification.is_read.is_(False))
    ).all()

    # Build real data-driven AI Insights (NEVER hardcoded!)
    ai_insights: list[dict] = []
    if at_risk_count > 0:
        risk_names = [a.subject_name for a in latest_risk_by_subject.values() if a.risk_score >= 50 or a.failures >= 3]
        ai_insights.append({
            "tone": "danger",
            "title": f"Bạn có {at_risk_count} môn cần ưu tiên hỗ trợ",
            "detail": f"Môn nổi bật: {', '.join(risk_names[:3])}. Hãy mở Phân tích AI hoặc Mô phỏng cải thiện để lập phương án ôn tập.",
            "link": "/student/analysis",
        })
    if len(assessments) >= 2:
        delta = round(assessments[0].risk_score - assessments[1].risk_score, 1)
        if delta < -2:
            ai_insights.append({
                "tone": "success",
                "title": f"Chỉ số rủi ro ở {assessments[0].subject_name} đã giảm {abs(delta)}%",
                "detail": f"So với lần đánh giá trước ({assessments[1].risk_score}% → {assessments[0].risk_score}%).",
                "link": "/student/analysis",
            })
        elif delta > 2:
            ai_insights.append({
                "tone": "warning",
                "title": f"Chỉ số rủi ro ở {assessments[0].subject_name} tăng {delta}%",
                "detail": "Nên rà lại các chủ đề trọng tâm và tăng số buổi luyện tập ngắn trong tuần.",
                "link": "/student/simulator",
            })
    plans_all = db.scalars(select(StudyPlan).where(StudyPlan.user_id == user.id)).all()
    if plans_all:
        avg_plan = round(sum(p.progress_percent for p in plans_all) / len(plans_all), 1)
        ai_insights.append({
            "tone": "info",
            "title": f"Bạn đã hoàn thành {avg_plan}% lộ trình học tập",
            "detail": f"Đang theo dõi {len(plans_all)} lộ trình với {len(overdue_tasks)} nhiệm vụ quá hạn.",
            "link": "/student/plans",
        })
    recent_quiz = db.scalar(
        select(QuizAttempt)
        .where(QuizAttempt.user_id == user.id, QuizAttempt.status == "SUBMITTED")
        .order_by(QuizAttempt.submitted_at.desc())
        .limit(1)
    )
    if recent_quiz and recent_quiz.weak_topics:
        wt_names = [w["topic"] for w in recent_quiz.weak_topics[:2]]
        ai_insights.append({
            "tone": "warning",
            "title": f"Chủ đề cần ôn thêm từ bài kiểm tra gần nhất",
            "detail": f"Tỷ lệ đúng còn thấp ở: {', '.join(wt_names)}. Bạn có thể làm lại bộ câu hỏi thích ứng.",
            "link": "/student/quizzes",
        })

    return {
        "user": {"id": user.id, "full_name": user.full_name, "onboarding_completed": user.onboarding_completed},
        "summary": {
            "current_gpa_4": enr_data["gpa"]["gpa_4"],
            "current_gpa_10": enr_data["gpa"]["gpa_10"],
            "profile_gpa": sp.current_gpa if sp else None,
            "target_gpa": sp.target_gpa if sp else None,
            "current_term": sp.current_term if sp else "HK1 2026-2027",
            "total_subjects": len(enrollments),
            "total_credits": total_credits,
            "completed_subjects": completed_count,
            "at_risk_subjects": at_risk_count,
            "progress_percent": avg_progress,
            "total_study_minutes": total_study_minutes,
            "streak_days": streak,
            "overdue_tasks": len(overdue_tasks),
            "unread_notifications": len(unread_notifs),
        },
        "ai_insights": ai_insights,
        "term_gpa": enr_data["term_gpa"],
        "subject_scores": subject_scores,
        "today_tasks": today_tasks,
        "upcoming_tasks": upcoming_tasks,
        "recent_subjects": enrollments[:5],
        "alerts": [
            {
                "subject": a.subject_name,
                "risk_score": a.risk_score,
                "risk_level": a.risk_level,
                "failures": a.failures,
                "out_of_distribution": a.out_of_distribution,
            }
            for a in latest_risk_by_subject.values()
            if a.risk_score >= 50 or a.failures >= 3
        ],
        "recommendations": [
            {"id": r.id, "title": r.title, "content": r.content, "priority": r.priority, "category": r.category}
            for r in recs
        ],
        "heatmap": heatmap,
        "latest_assessment": _serialize_assessment(assessments[0], False) if assessments else None,
    }


@router.post("/assessments/analyze")
def analyze_assessment(
    payload: AssessmentRequest,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ip = request.client.host if request.client else "local"
    rate_limiter.check(f"predict:{user.id}:{ip}", settings.RATE_LIMIT_PREDICT_PER_MIN)

    # Validate score against chosen scale
    scale_max = {"SCALE_4": 4.0, "SCALE_10": 10.0, "SCALE_20": 20.0, "SCALE_100": 100.0}[payload.grade_scale]
    if payload.g1 > scale_max or payload.g2 > scale_max:
        raise HTTPException(400, f"Điểm phải nằm trong khoảng 0 đến {scale_max:g} theo thang điểm đã chọn.")

    g1_10 = to_scale_10(payload.g1, payload.grade_scale, scale_max)
    g2_10 = to_scale_10(payload.g2, payload.grade_scale, scale_max)
    g1_20 = payload.g1 if payload.grade_scale == "SCALE_20" else g1_10 * 2.0
    g2_20 = payload.g2 if payload.grade_scale == "SCALE_20" else g2_10 * 2.0

    is_non_math = True
    sub_topics: list[str] = []
    if payload.subject_id:
        sub = db.get(Subject, payload.subject_id)
        if sub:
            is_non_math = sub.code not in ("SC101", "SC102", "SC103") and "toán" not in sub.name.lower() and "giải tích" not in sub.name.lower()
            sub_topics = [t.name for t in sub.topics]
    elif any(k in payload.subject_name.lower() for k in ("toán", "giải tích", "đại số", "xác suất")):
        is_non_math = False

    with PREDICTION_LATENCY.time():
        pred = predict_risk(
            g1_on_20=g1_20,
            g2_on_20=g2_20,
            studytime=payload.studytime,
            failures=payload.failures,  # Giá trị thực tế, KHÔNG giới hạn cứng ở 3!
            absences=payload.absences or 0,
            is_non_math_subject=is_non_math,
        )

    PREDICTION_COUNT.labels(
        model_version=pred["model_version"],
        risk_level=pred["risk_level"],
        ood=str(pred["out_of_distribution"]),
    ).inc()

    strengths, weaknesses, factors, recs = analyze_strengths_weaknesses(
        g1_10, g2_10, payload.studytime, payload.failures,
        payload.absences or 0, payload.attendance_rate, payload.assignment_completion,
        pred["risk_score"],
    )

    a = Assessment(
        user_id=user.id,
        subject_id=payload.subject_id,
        subject_name=payload.subject_name.strip(),
        topic_name=payload.topic_name.strip() or "Tổng hợp",
        g1=payload.g1,
        g2=payload.g2,
        grade_scale=payload.grade_scale,
        studytime=payload.studytime,
        failures=payload.failures,
        absences=payload.absences,
        attendance_rate=payload.attendance_rate,
        assignment_completion=payload.assignment_completion,
        risk_score=pred["risk_score"],
        risk_level=pred["risk_level"],
        analysis_type=pred["analysis_type"],
        out_of_distribution=pred["out_of_distribution"],
        warnings=pred["warnings"],
        strengths=strengths,
        weaknesses=weaknesses,
        factors=factors,
        extra_features={"explainability": pred.get("explainability")},
        model_version=pred["model_version"],
    )
    db.add(a)
    db.flush()

    db.add(Prediction(
        assessment_id=a.id,
        model_name=pred["model_name"],
        model_version=pred["model_version"],
        probability_at_risk=pred["probability"],
        predicted_label=pred["predicted_label"],
        inference_ms=pred["inference_ms"],
        ood_flags=pred["ood_flags"],
    ))

    for rec in recs:
        db.add(Recommendation(
            assessment_id=a.id,
            user_id=user.id,
            category=rec["category"],
            title=rec["title"],
            content=rec["content"],
            priority=rec["priority"],
            source="RULE_BASED",
        ))

    created_plan = None
    if payload.create_plan:
        topics = [payload.topic_name] + [t for t in sub_topics if t != payload.topic_name][:5]
        plan_data = generate_personalized_schedule(
            subject_name=a.subject_name,
            topics=topics,
            start_date=date.today(),
            exam_date=payload.exam_date,
            duration_days=payload.duration_days,
            daily_hours=payload.daily_hours,
            days_per_week=5,
            busy_days=[6],
            risk_score=pred["risk_score"],
            target_score=min(10.0, max(5.5, g2_10 + 1.5)),
        )
        plan = StudyPlan(
            user_id=user.id,
            subject_id=payload.subject_id,
            assessment_id=a.id,
            title=f"Lộ trình ôn tập {a.subject_name}",
            duration_days=plan_data["duration_days"],
            start_date=plan_data["start_date"],
            exam_date=plan_data["exam_date"],
            target_score=min(10.0, max(5.5, g2_10 + 1.5)),
            daily_hours=payload.daily_hours,
            days_per_week=5,
            busy_days=[6],
            priority="URGENT" if pred["risk_score"] >= 50 else "MEDIUM",
            current_level="Nâng cao" if g2_10 >= 8 else "Cơ bản" if g2_10 >= 5 else "Cần củng cố",
            is_feasible=plan_data["is_feasible"],
            feasibility_warning=plan_data["feasibility_warning"],
        )
        db.add(plan)
        db.flush()
        for td in plan_data["tasks"]:
            db.add(StudyTask(plan_id=plan.id, user_id=user.id, subject_id=payload.subject_id, **td))
        created_plan = {
            "id": plan.id,
            "title": plan.title,
            "duration_days": plan.duration_days,
            "is_feasible": plan.is_feasible,
            "feasibility_warning": plan.feasibility_warning,
            "task_count": len(plan_data["tasks"]),
        }

    log_audit(db, "ASSESSMENT_CREATE", user.id, user.username, "assessment", str(a.id), {"failures": payload.failures, "ood": pred["out_of_distribution"]})
    include_ml = user.role == "ADMIN"
    return {
        "assessment": _serialize_assessment(a, include_ml_internals=include_ml),
        "recommendations": recs,
        "disclaimer": pred["disclaimer"],
        "plan": created_plan,
    }


@router.get("/assessments/history")
def assessment_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(Assessment).where(Assessment.user_id == user.id).order_by(Assessment.created_at.desc())
    ).all()
    include_ml = user.role == "ADMIN"
    return [_serialize_assessment(a, include_ml_internals=include_ml) for a in rows]


# --- Study Plans ---
@router.get("/plans")
def list_plans(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    plans = db.scalars(
        select(StudyPlan).where(StudyPlan.user_id == user.id).order_by(StudyPlan.created_at.desc())
    ).all()
    return [
        {
            "id": p.id,
            "subject_id": p.subject_id,
            "assessment_id": p.assessment_id,
            "title": p.title,
            "duration_days": p.duration_days,
            "start_date": p.start_date.isoformat(),
            "exam_date": p.exam_date.isoformat() if p.exam_date else None,
            "target_score": p.target_score,
            "daily_hours": p.daily_hours,
            "days_per_week": p.days_per_week,
            "busy_days": p.busy_days,
            "priority": p.priority,
            "current_level": p.current_level,
            "is_feasible": p.is_feasible,
            "feasibility_warning": p.feasibility_warning,
            "status": p.status,
            "progress_percent": p.progress_percent,
            "tasks": [_serialize_task(t) for t in p.tasks],
        }
        for p in plans
    ]


@router.post("/plans")
def create_plan(payload: StudyPlanCreateRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    subject_name = payload.title
    topics = list(payload.topics)
    if payload.subject_id:
        sub = db.get(Subject, payload.subject_id)
        if sub:
            subject_name = sub.name
            if not topics:
                topics = [t.name for t in sub.topics]

    risk_score = 40.0
    if payload.assessment_id:
        a = db.scalar(select(Assessment).where(Assessment.id == payload.assessment_id, Assessment.user_id == user.id))
        if a:
            risk_score = a.risk_score

    plan_data = generate_personalized_schedule(
        subject_name=subject_name,
        topics=topics,
        start_date=payload.start_date,
        exam_date=payload.exam_date,
        duration_days=payload.duration_days,
        daily_hours=payload.daily_hours,
        days_per_week=payload.days_per_week,
        busy_days=payload.busy_days,
        risk_score=risk_score,
        target_score=payload.target_score,
    )
    plan = StudyPlan(
        user_id=user.id,
        subject_id=payload.subject_id,
        assessment_id=payload.assessment_id,
        title=payload.title.strip(),
        duration_days=plan_data["duration_days"],
        start_date=plan_data["start_date"],
        exam_date=plan_data["exam_date"],
        target_score=payload.target_score,
        daily_hours=payload.daily_hours,
        days_per_week=payload.days_per_week,
        busy_days=payload.busy_days,
        priority=payload.priority,
        current_level=payload.current_level,
        is_feasible=plan_data["is_feasible"],
        feasibility_warning=plan_data["feasibility_warning"],
    )
    db.add(plan)
    db.flush()
    for td in plan_data["tasks"]:
        db.add(StudyTask(plan_id=plan.id, user_id=user.id, subject_id=payload.subject_id, **td))
    db.flush()
    db.refresh(plan)
    return {
        "id": plan.id,
        "title": plan.title,
        "is_feasible": plan.is_feasible,
        "feasibility_warning": plan.feasibility_warning,
        "available_hours": plan_data["available_hours"],
        "required_hours": plan_data["required_hours"],
        "tasks": [_serialize_task(t) for t in plan.tasks],
    }


@router.delete("/plans/{plan_id}")
def delete_plan(plan_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    plan = db.scalar(select(StudyPlan).where(StudyPlan.id == plan_id, StudyPlan.user_id == user.id))
    if not plan:
        raise HTTPException(404, "Không tìm thấy lộ trình.")
    db.delete(plan)
    return {"ok": True}


# --- Study Tasks & Calendar ---
@router.get("/tasks")
def list_tasks(
    start: str = Query(""),
    end: str = Query(""),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(StudyTask).where(StudyTask.user_id == user.id)
    if start:
        stmt = stmt.where(StudyTask.scheduled_date >= date.fromisoformat(start))
    if end:
        stmt = stmt.where(StudyTask.scheduled_date <= date.fromisoformat(end))
    rows = db.scalars(stmt.order_by(StudyTask.scheduled_date.asc(), StudyTask.start_time.asc())).all()
    return [_serialize_task(t) for t in rows]


@router.post("/tasks")
def create_task(payload: StudyTaskCreateRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    t = StudyTask(user_id=user.id, **payload.model_dump())
    db.add(t)
    db.flush()
    _recalc_plan_progress(db, t.plan_id)
    return _serialize_task(t)


@router.put("/tasks/{task_id}")
def update_task(task_id: int, payload: StudyTaskUpdateRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    t = db.scalar(select(StudyTask).where(StudyTask.id == task_id, StudyTask.user_id == user.id))
    if not t:
        raise HTTPException(404, "Không tìm thấy nhiệm vụ.")
    if payload.postpone_days:
        t.scheduled_date = t.scheduled_date + timedelta(days=payload.postpone_days)
        t.postponed_count += 1
    if payload.title is not None:
        t.title = payload.title.strip()
    if payload.description is not None:
        t.description = payload.description.strip()
    if payload.scheduled_date is not None:
        t.scheduled_date = payload.scheduled_date
    if payload.start_time is not None:
        t.start_time = payload.start_time
    if payload.duration_minutes is not None:
        t.duration_minutes = payload.duration_minutes
    if payload.priority is not None:
        t.priority = payload.priority
    if payload.completed is not None:
        t.completed = payload.completed
        t.completed_at = datetime.now(timezone.utc) if payload.completed else None
    db.flush()
    _recalc_plan_progress(db, t.plan_id)
    return _serialize_task(t)


@router.delete("/tasks/{task_id}")
def delete_task(task_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    t = db.scalar(select(StudyTask).where(StudyTask.id == task_id, StudyTask.user_id == user.id))
    if not t:
        raise HTTPException(404, "Không tìm thấy nhiệm vụ.")
    pid = t.plan_id
    db.delete(t)
    db.flush()
    _recalc_plan_progress(db, pid)
    return {"ok": True}


# --- Study Sessions (Pomodoro) ---
@router.post("/study-sessions")
def log_study_session(payload: StudySessionCreateRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    s = StudySessionLog(user_id=user.id, **payload.model_dump())
    db.add(s)
    db.flush()
    return {"ok": True, "id": s.id, "duration_minutes": s.duration_minutes}


@router.get("/study-sessions/stats")
def study_session_stats(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(StudySessionLog).where(StudySessionLog.user_id == user.id)).all()
    today = date.today()
    week_start = today - timedelta(days=6)
    total_min = sum(r.duration_minutes for r in rows)
    week_min = sum(r.duration_minutes for r in rows if r.started_at.date() >= week_start)
    return {
        "total_minutes": total_min,
        "week_minutes": week_min,
        "session_count": len(rows),
    }


# --- Notifications ---
@router.get("/notifications")
def list_notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(Notification).where(Notification.user_id == user.id).order_by(Notification.created_at.desc()).limit(30)
    ).all()
    return [
        {
            "id": n.id,
            "title": n.title,
            "message": n.message,
            "category": n.category,
            "is_read": n.is_read,
            "link": n.link,
            "created_at": n.created_at.isoformat(),
        }
        for n in rows
    ]


@router.post("/notifications/{nid}/read")
def mark_notification_read(nid: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    n = db.scalar(select(Notification).where(Notification.id == nid, Notification.user_id == user.id))
    if n:
        n.is_read = True
    return {"ok": True}


@router.post("/notifications/read-all")
def mark_all_read(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    for n in db.scalars(select(Notification).where(Notification.user_id == user.id, Notification.is_read.is_(False))).all():
        n.is_read = True
    return {"ok": True}


# --- Phase 20: AI What-If Simulator (REAL model inference, NEVER overwrites actual data) ---
def _to_20(pt) -> tuple[float, float]:
    scale_max = {"SCALE_4": 4.0, "SCALE_10": 10.0, "SCALE_20": 20.0, "SCALE_100": 100.0}[pt.grade_scale]
    if pt.g1 > scale_max or pt.g2 > scale_max:
        raise HTTPException(400, f"Điểm phải nằm trong khoảng 0–{scale_max:g} theo thang điểm đã chọn.")
    if pt.grade_scale == "SCALE_20":
        return float(pt.g1), float(pt.g2)
    return to_scale_10(pt.g1, pt.grade_scale, scale_max) * 2.0, to_scale_10(pt.g2, pt.grade_scale, scale_max) * 2.0


@router.post("/ai/simulate")
def simulate_what_if(
    payload: SimulateRequest,
    request: Request,
    user: User = Depends(get_current_user),
):
    ip = request.client.host if request.client else "local"
    rate_limiter.check(f"sim:{user.id}:{ip}", 120)

    is_non_math = not any(k in payload.subject_name.lower() for k in ("toán", "giải tích", "đại số", "xác suất"))
    b_g1, b_g2 = _to_20(payload.baseline)
    s_g1, s_g2 = _to_20(payload.simulated)

    base_pred = predict_risk(
        g1_on_20=b_g1, g2_on_20=b_g2, studytime=payload.baseline.studytime,
        failures=payload.baseline.failures, absences=payload.baseline.absences,
        is_non_math_subject=is_non_math,
    )
    sim_pred = predict_risk(
        g1_on_20=s_g1, g2_on_20=s_g2, studytime=payload.simulated.studytime,
        failures=payload.simulated.failures, absences=payload.simulated.absences,
        is_non_math_subject=is_non_math,
    )
    delta = round(sim_pred["risk_score"] - base_pred["risk_score"], 1)

    same_region_note = ""
    if abs(delta) < 0.05 and payload.baseline.model_dump() != payload.simulated.model_dump():
        same_region_note = (
            "Kết quả dự đoán không thay đổi vì các giá trị giả định vẫn nằm trong cùng vùng phân chia của mô hình "
            "(đặc biệt khi điểm G2 giữ nguyên — trong dữ liệu UCI, G2 là đặc trưng có trọng số mạnh nhất)."
        )

    return {
        "baseline": {
            "risk_score": base_pred["risk_score"],
            "risk_level": base_pred["risk_level"],
            "out_of_distribution": base_pred["out_of_distribution"],
            "warnings": base_pred["warnings"],
            "explainability": base_pred["explainability"],
        },
        "simulated": {
            "risk_score": sim_pred["risk_score"],
            "risk_level": sim_pred["risk_level"],
            "out_of_distribution": sim_pred["out_of_distribution"],
            "warnings": sim_pred["warnings"],
            "explainability": sim_pred["explainability"],
        },
        "delta_risk": delta,
        "same_region_note": same_region_note,
        "model_version": sim_pred["model_version"],
        "disclaimer": (
            "Đây là kết quả mô phỏng dựa trên mô hình đã huấn luyện. "
            "Thay đổi dự đoán không đảm bảo kết quả học tập thực tế."
        ),
    }


@router.get("/ai/scenarios")
def list_scenarios(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(SimulationScenario)
        .where(SimulationScenario.user_id == user.id)
        .order_by(SimulationScenario.created_at.desc())
        .limit(20)
    ).all()
    return [
        {
            "id": s.id,
            "name": s.name,
            "subject_name": s.subject_name,
            "baseline_input": s.baseline_input,
            "simulated_input": s.simulated_input,
            "baseline_risk": s.baseline_risk,
            "simulated_risk": s.simulated_risk,
            "delta_risk": round(s.simulated_risk - s.baseline_risk, 1),
            "created_at": s.created_at.isoformat(),
        }
        for s in rows
    ]


@router.post("/ai/scenarios")
def save_scenario(payload: SaveScenarioRequest, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sim = simulate_what_if(
        SimulateRequest(subject_name=payload.subject_name, baseline=payload.baseline, simulated=payload.simulated),
        request,
        user,
    )
    sc = SimulationScenario(
        user_id=user.id,
        name=payload.name.strip(),
        subject_name=payload.subject_name.strip(),
        baseline_input=payload.baseline.model_dump(),
        simulated_input=payload.simulated.model_dump(),
        baseline_risk=sim["baseline"]["risk_score"],
        simulated_risk=sim["simulated"]["risk_score"],
        model_version=sim["model_version"],
    )
    db.add(sc)
    db.flush()
    return {"ok": True, "id": sc.id}


@router.delete("/ai/scenarios/{sid}")
def delete_scenario(sid: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sc = db.scalar(select(SimulationScenario).where(SimulationScenario.id == sid, SimulationScenario.user_id == user.id))
    if not sc:
        raise HTTPException(404, "Không tìm thấy kịch bản.")
    db.delete(sc)
    return {"ok": True}


# --- Phase 23: Adaptive Loop - Add Weak Topics to Study Plan (with explicit student confirmation) ---
@router.post("/plans/from-weak-topics")
def add_weak_topics_to_plan(
    payload: WeakTopicPlanRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    today = date.today()
    plan = db.scalar(
        select(StudyPlan).where(StudyPlan.user_id == user.id).order_by(StudyPlan.created_at.desc()).limit(1)
    )
    if not plan:
        plan = StudyPlan(
            user_id=user.id,
            subject_id=payload.subject_id,
            title=f"Ôn tập chủ đề yếu - {payload.subject_name}",
            duration_days=14,
            start_date=today,
            daily_hours=1.5,
            days_per_week=5,
            priority="HIGH",
        )
        db.add(plan)
        db.flush()

    created = 0
    for idx, topic in enumerate(payload.topics):
        t_clean = topic.strip()
        if not t_clean:
            continue
        db.add(StudyTask(
            plan_id=plan.id,
            user_id=user.id,
            subject_id=payload.subject_id,
            title=f"Ôn lại chủ đề yếu: {t_clean}",
            description="Nhiệm vụ bổ sung từ kết quả bài kiểm tra gần nhất (theo xác nhận của bạn).",
            task_type="REVIEW",
            priority="HIGH",
            scheduled_date=today + timedelta(days=idx + 1),
            start_time="19:30",
            duration_minutes=45,
        ))
        created += 1
    db.flush()
    _recalc_plan_progress(db, plan.id)
    return {"ok": True, "plan_id": plan.id, "added_tasks": created}
