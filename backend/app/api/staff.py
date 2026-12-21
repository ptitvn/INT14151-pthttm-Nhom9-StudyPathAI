"""Lecturer (own classes only) and Advisor (assigned students only) dashboards API."""

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.deps import get_current_user, require_advisor, require_lecturer
from app.core.security import generate_join_code
from app.database.session import get_db
from app.models.entities import (
    AdvisorAssignment,
    Assessment,
    Classroom,
    ClassMember,
    Feedback,
    StudentProfile,
    StudyPlan,
    StudyTask,
    Subject,
    SupportPlan,
    User,
)
from app.schemas import (
    AdvisorFeedbackRequest,
    ClassCreateRequest,
    JoinClassRequest,
    SupportPlanCreateRequest,
    SupportPlanUpdateRequest,
)
from app.services.audit import log_audit, notify
from app.services.excel import build_csv_bytes

router = APIRouter(prefix="/api", tags=["Giảng viên & Cố vấn"])


# --- Student join class ---
@router.post("/classes/join")
def join_class(payload: JoinClassRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    code = payload.join_code.strip().upper()
    cls = db.scalar(select(Classroom).where(Classroom.join_code == code))
    if not cls:
        raise HTTPException(404, "Không tìm thấy lớp học với mã tham gia này.")
    existing = db.scalar(select(ClassMember).where(ClassMember.class_id == cls.id, ClassMember.student_id == user.id))
    if existing:
        return {"ok": True, "status": existing.status, "class_name": cls.name}
    db.add(ClassMember(class_id=cls.id, student_id=user.id, status="PENDING"))
    notify(db, cls.lecturer_id, "Yêu cầu tham gia lớp", f"{user.full_name} xin tham gia lớp {cls.name}.", "CLASS", "/lecturer")
    return {"ok": True, "status": "PENDING", "class_name": cls.name}


@router.get("/student/classes")
def student_my_classes(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.execute(
        select(Classroom, ClassMember.status)
        .join(ClassMember, Classroom.id == ClassMember.class_id)
        .where(ClassMember.student_id == user.id)
    ).all()
    return [
        {
            "id": cls.id, "code": cls.code, "name": cls.name,
            "term_name": cls.term_name, "member_status": st,
        }
        for cls, st in rows
    ]


# --- Lecturer ---
@router.get("/lecturer/classes")
def lecturer_classes(user: User = Depends(require_lecturer), db: Session = Depends(get_db)):
    stmt = select(Classroom)
    if user.role != "ADMIN":
        stmt = stmt.where(Classroom.lecturer_id == user.id)
    classes = db.scalars(stmt.order_by(Classroom.created_at.desc())).all()
    result = []
    for cls in classes:
        members = db.execute(
            select(ClassMember, User)
            .join(User, User.id == ClassMember.student_id)
            .where(ClassMember.class_id == cls.id)
        ).all()
        sub = db.get(Subject, cls.subject_id) if cls.subject_id else None
        result.append({
            "id": cls.id,
            "code": cls.code,
            "join_code": cls.join_code,
            "name": cls.name,
            "subject_id": cls.subject_id,
            "subject_name": sub.name if sub else "",
            "term_name": cls.term_name,
            "university_name": cls.university_name,
            "description": cls.description,
            "member_count": sum(1 for m, _ in members if m.status == "APPROVED"),
            "pending_count": sum(1 for m, _ in members if m.status == "PENDING"),
            "members": [
                {
                    "student_id": u.id,
                    "full_name": u.full_name,
                    "username": u.username,
                    "email": u.email,
                    "status": m.status,
                }
                for m, u in members
            ],
        })
    return result


@router.post("/lecturer/classes")
def create_class(payload: ClassCreateRequest, user: User = Depends(require_lecturer), db: Session = Depends(get_db)):
    code = payload.code.strip().upper()
    if db.scalar(select(Classroom.id).where(Classroom.code == code)):
        raise HTTPException(409, "Mã lớp đã tồn tại.")
    join_code = generate_join_code(6)
    while db.scalar(select(Classroom.id).where(Classroom.join_code == join_code)):
        join_code = generate_join_code(6)
    cls = Classroom(
        code=code,
        join_code=join_code,
        name=payload.name.strip(),
        subject_id=payload.subject_id,
        lecturer_id=user.id,
        term_name=payload.term_name.strip(),
        university_name=payload.university_name.strip(),
        description=payload.description.strip(),
    )
    db.add(cls)
    db.flush()
    log_audit(db, "CLASS_CREATE", user.id, user.username, "class", str(cls.id))
    return {"ok": True, "id": cls.id, "join_code": cls.join_code, "code": cls.code}


@router.get("/lecturer/classes/{class_id}")
def lecturer_class_detail(class_id: int, user: User = Depends(require_lecturer), db: Session = Depends(get_db)):
    cls = db.get(Classroom, class_id)
    if not cls:
        raise HTTPException(404, "Không tìm thấy lớp học.")
    if user.role != "ADMIN" and cls.lecturer_id != user.id:
        raise HTTPException(403, "Bạn không phụ trách lớp học này.")
    members = db.execute(
        select(ClassMember, User)
        .join(User, User.id == ClassMember.student_id)
        .where(ClassMember.class_id == cls.id)
    ).all()
    students = []
    for m, u in members:
        latest_a = db.scalar(
            select(Assessment).where(Assessment.user_id == u.id).order_by(Assessment.created_at.desc()).limit(1)
        )
        students.append({
            "student_id": u.id,
            "full_name": u.full_name,
            "username": u.username,
            "email": u.email,
            "status": m.status,
            "latest_risk_score": latest_a.risk_score if latest_a else None,
            "latest_risk_level": latest_a.risk_level if latest_a else "Chưa đánh giá",
            "latest_g2": latest_a.g2 if latest_a else None,
        })
    return {
        "id": cls.id, "code": cls.code, "join_code": cls.join_code, "name": cls.name,
        "term_name": cls.term_name, "students": students,
    }


@router.put("/lecturer/classes/{class_id}/members/{student_id}")
def update_member_status(
    class_id: int,
    student_id: int,
    status: str,
    user: User = Depends(require_lecturer),
    db: Session = Depends(get_db),
):
    if status not in ("APPROVED", "REJECTED"):
        raise HTTPException(400, "Trạng thái không hợp lệ.")
    cls = db.get(Classroom, class_id)
    if not cls or (user.role != "ADMIN" and cls.lecturer_id != user.id):
        raise HTTPException(403, "Không có quyền thao tác lớp học này.")
    m = db.scalar(select(ClassMember).where(ClassMember.class_id == class_id, ClassMember.student_id == student_id))
    if not m:
        raise HTTPException(404, "Không tìm thấy sinh viên trong lớp.")
    m.status = status
    notify(
        db, student_id,
        f"Cập nhật lớp {cls.name}",
        "Bạn đã được duyệt tham gia lớp học." if status == "APPROVED" else "Yêu cầu tham gia lớp chưa được chấp nhận.",
        "CLASS", "/student/subjects",
    )
    return {"ok": True, "status": status}


@router.get("/lecturer/classes/{class_id}/export")
def export_class_report(class_id: int, user: User = Depends(require_lecturer), db: Session = Depends(get_db)):
    detail = lecturer_class_detail(class_id, user, db)
    rows = [
        [s["username"], s["full_name"], s["email"], s["status"], s["latest_g2"], s["latest_risk_score"], s["latest_risk_level"]]
        for s in detail["students"]
    ]
    csv_bytes = build_csv_bytes(
        ["Tài khoản", "Họ tên", "Email", "Trạng thái", "Điểm gần nhất", "Chỉ số rủi ro (%)", "Mức độ"],
        rows,
    )
    return Response(
        csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename=lop_{detail['code']}.csv"},
    )


# --- Advisor (STRICTLY assigned students only!) ---
@router.get("/advisor/students")
def advisor_students(risk_only: bool = False, user: User = Depends(require_advisor), db: Session = Depends(get_db)):
    if user.role == "ADMIN":
        users = db.scalars(select(User).where(User.role == "STUDENT").order_by(User.full_name.asc())).all()
    else:
        users = db.scalars(
            select(User)
            .join(AdvisorAssignment, User.id == AdvisorAssignment.student_id)
            .where(AdvisorAssignment.advisor_id == user.id)
            .order_by(User.full_name.asc())
        ).all()

    items = []
    for u in users:
        sp = db.scalar(select(StudentProfile).where(StudentProfile.user_id == u.id))
        assessments = db.scalars(
            select(Assessment).where(Assessment.user_id == u.id).order_by(Assessment.created_at.desc()).limit(5)
        ).all()
        latest = assessments[0] if assessments else None
        is_risk = bool(latest and (latest.risk_score >= 50 or latest.failures >= 3))
        if risk_only and not is_risk:
            continue
        plans = db.scalars(select(StudyPlan).where(StudyPlan.user_id == u.id)).all()
        avg_prog = round(sum(p.progress_percent for p in plans) / len(plans), 1) if plans else 0.0
        fb_count = len(db.scalars(select(Feedback.id).where(Feedback.student_id == u.id)).all())
        items.append({
            "student_id": u.id,
            "full_name": u.full_name,
            "username": u.username,
            "email": u.email,
            "university_name": sp.university_name if sp else "",
            "major_name": sp.major_name if sp else "",
            "latest_assessment": {
                "id": latest.id,
                "subject_name": latest.subject_name,
                "risk_score": latest.risk_score,
                "risk_level": latest.risk_level,
                "g1": latest.g1,
                "g2": latest.g2,
                "failures": latest.failures,
                "out_of_distribution": latest.out_of_distribution,
                "advisor_note": latest.advisor_note,
                "created_at": latest.created_at.isoformat(),
            } if latest else None,
            "plan_progress": avg_prog,
            "feedback_count": fb_count,
            "is_at_risk": is_risk,
        })
    return items


@router.get("/advisor/students/{student_id}")
def advisor_student_detail(student_id: int, user: User = Depends(require_advisor), db: Session = Depends(get_db)):
    if user.role != "ADMIN":
        assigned = db.scalar(select(AdvisorAssignment).where(
            AdvisorAssignment.advisor_id == user.id, AdvisorAssignment.student_id == student_id
        ))
        if not assigned:
            raise HTTPException(403, "Sinh viên này không thuộc danh sách bạn phụ trách.")
    u = db.get(User, student_id)
    if not u:
        raise HTTPException(404, "Không tìm thấy sinh viên.")
    assessments = db.scalars(
        select(Assessment).where(Assessment.user_id == u.id).order_by(Assessment.created_at.desc())
    ).all()
    tasks = db.scalars(
        select(StudyTask).where(StudyTask.user_id == u.id).order_by(StudyTask.scheduled_date.asc()).limit(20)
    ).all()
    fbs = db.scalars(
        select(Feedback).where(Feedback.student_id == u.id).order_by(Feedback.created_at.desc())
    ).all()
    return {
        "student": {"id": u.id, "full_name": u.full_name, "username": u.username, "email": u.email},
        "assessments": [
            {
                "id": a.id, "subject_name": a.subject_name, "topic_name": a.topic_name,
                "g1": a.g1, "g2": a.g2, "failures": a.failures,
                "risk_score": a.risk_score, "risk_level": a.risk_level,
                "out_of_distribution": a.out_of_distribution, "advisor_note": a.advisor_note,
                "created_at": a.created_at.isoformat(),
            }
            for a in assessments
        ],
        "tasks": [
            {
                "id": t.id, "title": t.title, "scheduled_date": t.scheduled_date.isoformat(),
                "completed": t.completed, "advisor_edited": t.advisor_edited,
            }
            for t in tasks
        ],
        "feedback": [
            {"id": f.id, "content": f.content, "suggested_action": f.suggested_action, "created_at": f.created_at.isoformat()}
            for f in fbs
        ],
    }


@router.post("/advisor/feedback")
def send_advisor_feedback(payload: AdvisorFeedbackRequest, user: User = Depends(require_advisor), db: Session = Depends(get_db)):
    if user.role != "ADMIN":
        assigned = db.scalar(select(AdvisorAssignment).where(
            AdvisorAssignment.advisor_id == user.id, AdvisorAssignment.student_id == payload.student_id
        ))
        if not assigned:
            raise HTTPException(403, "Bạn không phụ trách sinh viên này.")

    fb = Feedback(
        sender_id=user.id,
        student_id=payload.student_id,
        assessment_id=payload.assessment_id,
        category="ADVISOR",
        content=payload.content.strip(),
        suggested_action=payload.suggested_action.strip(),
    )
    db.add(fb)
    if payload.assessment_id:
        a = db.scalar(select(Assessment).where(Assessment.id == payload.assessment_id, Assessment.user_id == payload.student_id))
        if a:
            a.advisor_note = payload.content.strip()
    if payload.task_id and payload.new_task_title:
        t = db.scalar(select(StudyTask).where(StudyTask.id == payload.task_id, StudyTask.user_id == payload.student_id))
        if t:
            t.title = payload.new_task_title.strip()
            t.completed = False
            t.advisor_edited = True
    notify(db, payload.student_id, f"Nhận xét từ cố vấn {user.full_name}", payload.content.strip()[:180], "ADVISOR", "/student/analysis")
    log_audit(db, "ADVISOR_FEEDBACK", user.id, user.username, "student", str(payload.student_id))
    return {"ok": True}


# --- Phase 21: Lecturer AI Analytics & Early Warning (OWN classes only!) ---
@router.get("/lecturer/analytics")
def lecturer_analytics(user: User = Depends(require_lecturer), db: Session = Depends(get_db)):
    stmt = select(Classroom)
    if user.role != "ADMIN":
        stmt = stmt.where(Classroom.lecturer_id == user.id)
    classes = db.scalars(stmt).all()

    class_stats = []
    student_ids: set[int] = set()
    all_scores: list[float] = []
    risk_counts = {"high": 0, "watch": 0, "stable": 0, "no_data": 0, "ood": 0}
    declining_count = 0

    for cls in classes:
        member_ids = [
            m.student_id
            for m in db.scalars(
                select(ClassMember).where(ClassMember.class_id == cls.id, ClassMember.status == "APPROVED")
            ).all()
        ]
        cls_scores = []
        cls_risk = 0
        for sid in member_ids:
            student_ids.add(sid)
            assessments = db.scalars(
                select(Assessment).where(Assessment.user_id == sid).order_by(Assessment.created_at.desc()).limit(2)
            ).all()
            if not assessments:
                risk_counts["no_data"] += 1
                continue
            latest = assessments[0]
            cls_scores.append(latest.g2)
            all_scores.append(latest.g2)
            if latest.out_of_distribution:
                risk_counts["ood"] += 1
            if latest.risk_score >= 50 or latest.failures >= 3:
                risk_counts["high"] += 1
                cls_risk += 1
            elif latest.risk_score >= 25:
                risk_counts["watch"] += 1
            else:
                risk_counts["stable"] += 1
            if latest.g2 < latest.g1 or (len(assessments) >= 2 and assessments[0].risk_score > assessments[1].risk_score):
                declining_count += 1

        class_stats.append({
            "class_id": cls.id,
            "code": cls.code,
            "name": cls.name,
            "student_count": len(member_ids),
            "avg_score": round(sum(cls_scores) / len(cls_scores), 2) if cls_scores else None,
            "at_risk_count": cls_risk,
        })

    return {
        "total_classes": len(classes),
        "total_students": len(student_ids),
        "avg_score": round(sum(all_scores) / len(all_scores), 2) if all_scores else None,
        "declining_students": declining_count,
        "risk_counts": risk_counts,
        "class_comparison": class_stats,
    }


@router.get("/lecturer/early-warning")
def lecturer_early_warning(
    risk_filter: str = "ALL",  # ALL | HIGH | WATCH | STABLE | NO_DATA | OOD
    user: User = Depends(require_lecturer),
    db: Session = Depends(get_db),
):
    stmt = select(Classroom)
    if user.role != "ADMIN":
        stmt = stmt.where(Classroom.lecturer_id == user.id)
    classes = db.scalars(stmt).all()

    rows = []
    for cls in classes:
        members = db.execute(
            select(ClassMember, User)
            .join(User, User.id == ClassMember.student_id)
            .where(ClassMember.class_id == cls.id, ClassMember.status == "APPROVED")
        ).all()
        for _, stu in members:
            sp = db.scalar(select(StudentProfile).where(StudentProfile.user_id == stu.id))
            assessments = db.scalars(
                select(Assessment).where(Assessment.user_id == stu.id).order_by(Assessment.created_at.desc()).limit(2)
            ).all()
            latest = assessments[0] if assessments else None

            if not latest:
                bucket = "NO_DATA"
            elif latest.risk_score >= 50 or latest.failures >= 3:
                bucket = "HIGH"
            elif latest.risk_score >= 25:
                bucket = "WATCH"
            else:
                bucket = "STABLE"

            if risk_filter == "OOD" and (not latest or not latest.out_of_distribution):
                continue
            if risk_filter in ("HIGH", "WATCH", "STABLE", "NO_DATA") and bucket != risk_filter:
                continue

            trend = "Chưa rõ"
            if latest:
                if latest.g2 < latest.g1:
                    trend = "Giảm điểm"
                elif latest.g2 > latest.g1:
                    trend = "Tiến bộ"
                else:
                    trend = "Ổn định"

            rows.append({
                "student_id": stu.id,
                "student_code": sp.student_code if sp and sp.student_code else stu.username.upper(),
                "full_name": stu.full_name,
                "email": stu.email,
                "class_id": cls.id,
                "class_code": cls.code,
                "class_name": cls.name,
                "subject_name": latest.subject_name if latest else "Chưa đánh giá",
                "current_score": latest.g2 if latest else None,
                "g1": latest.g1 if latest else None,
                "failures": latest.failures if latest else 0,
                "risk_score": latest.risk_score if latest else None,
                "risk_level": latest.risk_level if latest else "Chưa đủ dữ liệu",
                "bucket": bucket,
                "out_of_distribution": bool(latest.out_of_distribution) if latest else False,
                "trend": trend,
                "analyzed_at": latest.created_at.isoformat() if latest else None,
                "factors": latest.factors if latest else [],
                "assessment_id": latest.id if latest else None,
            })

    rows.sort(key=lambda r: (r["risk_score"] is None, -(r["risk_score"] or -1)))
    return rows


@router.post("/lecturer/early-warning/notify")
def lecturer_send_support(
    payload: AdvisorFeedbackRequest,
    escalate_advisor: bool = False,
    user: User = Depends(require_lecturer),
    db: Session = Depends(get_db),
):
    # Verify student belongs to a class managed by this lecturer
    if user.role != "ADMIN":
        allowed = db.scalar(
            select(ClassMember.id)
            .join(Classroom, Classroom.id == ClassMember.class_id)
            .where(Classroom.lecturer_id == user.id, ClassMember.student_id == payload.student_id)
            .limit(1)
        )
        if not allowed:
            raise HTTPException(403, "Sinh viên này không thuộc lớp học bạn phụ trách.")

    db.add(Feedback(
        sender_id=user.id,
        student_id=payload.student_id,
        assessment_id=payload.assessment_id,
        category="LECTURER",
        content=payload.content.strip(),
        suggested_action=payload.suggested_action.strip(),
    ))
    notify(
        db, payload.student_id,
        f"Nhận xét từ giảng viên {user.full_name}",
        payload.content.strip()[:180],
        "LECTURER", "/student/analysis",
    )
    escalated = 0
    if escalate_advisor:
        advisors = db.scalars(
            select(AdvisorAssignment.advisor_id).where(AdvisorAssignment.student_id == payload.student_id)
        ).all()
        for aid in advisors:
            notify(
                db, aid,
                f"Giảng viên {user.full_name} chuyển cảnh báo học tập",
                f"Đề nghị cố vấn hỗ trợ sinh viên #{payload.student_id}: {payload.content.strip()[:140]}",
                "ALERT", "/advisor",
            )
            escalated += 1
    log_audit(db, "LECTURER_SUPPORT_SEND", user.id, user.username, "student", str(payload.student_id), {"escalated": escalated})
    return {"ok": True, "escalated_advisors": escalated}


# --- Phase 22: Advisor Support Plans (DB-persisted, strict assignment scope) ---
def _serialize_support_plan(sp: SupportPlan, stu: User | None) -> dict:
    return {
        "id": sp.id,
        "advisor_id": sp.advisor_id,
        "student_id": sp.student_id,
        "student_name": stu.full_name if stu else f"#{sp.student_id}",
        "title": sp.title,
        "goal": sp.goal,
        "action_steps": sp.action_steps,
        "priority": sp.priority,
        "status": sp.status,
        "baseline_risk": sp.baseline_risk,
        "current_risk": sp.current_risk,
        "next_review_date": sp.next_review_date.isoformat() if sp.next_review_date else None,
        "outcome_note": sp.outcome_note,
        "created_at": sp.created_at.isoformat(),
        "updated_at": sp.updated_at.isoformat(),
    }


@router.get("/advisor/support-plans")
def list_support_plans(user: User = Depends(require_advisor), db: Session = Depends(get_db)):
    stmt = select(SupportPlan)
    if user.role != "ADMIN":
        stmt = stmt.where(SupportPlan.advisor_id == user.id)
    rows = db.scalars(stmt.order_by(SupportPlan.updated_at.desc())).all()
    users_map = {u.id: u for u in db.scalars(select(User)).all()}
    result = []
    for sp in rows:
        latest_a = db.scalar(
            select(Assessment).where(Assessment.user_id == sp.student_id).order_by(Assessment.created_at.desc()).limit(1)
        )
        if latest_a:
            sp.current_risk = latest_a.risk_score
        result.append(_serialize_support_plan(sp, users_map.get(sp.student_id)))
    return result


@router.post("/advisor/support-plans")
def create_support_plan(payload: SupportPlanCreateRequest, user: User = Depends(require_advisor), db: Session = Depends(get_db)):
    if user.role != "ADMIN":
        assigned = db.scalar(select(AdvisorAssignment).where(
            AdvisorAssignment.advisor_id == user.id, AdvisorAssignment.student_id == payload.student_id
        ))
        if not assigned:
            raise HTTPException(403, "Bạn không phụ trách sinh viên này.")
    latest_a = db.scalar(
        select(Assessment).where(Assessment.user_id == payload.student_id).order_by(Assessment.created_at.desc()).limit(1)
    )
    sp = SupportPlan(
        advisor_id=user.id,
        student_id=payload.student_id,
        title=payload.title.strip(),
        goal=payload.goal.strip(),
        action_steps=payload.action_steps.strip(),
        priority=payload.priority,
        status="IN_PROGRESS",
        baseline_risk=latest_a.risk_score if latest_a else None,
        current_risk=latest_a.risk_score if latest_a else None,
        next_review_date=payload.next_review_date,
    )
    db.add(sp)
    db.flush()
    notify(db, payload.student_id, f"Kế hoạch hỗ trợ mới từ cố vấn {user.full_name}", sp.title, "ADVISOR", "/student/dashboard")
    log_audit(db, "SUPPORT_PLAN_CREATE", user.id, user.username, "support_plan", str(sp.id))
    return _serialize_support_plan(sp, db.get(User, payload.student_id))


@router.put("/advisor/support-plans/{plan_id}")
def update_support_plan(
    plan_id: int,
    payload: SupportPlanUpdateRequest,
    user: User = Depends(require_advisor),
    db: Session = Depends(get_db),
):
    sp = db.get(SupportPlan, plan_id)
    if not sp:
        raise HTTPException(404, "Không tìm thấy kế hoạch hỗ trợ.")
    if user.role != "ADMIN" and sp.advisor_id != user.id:
        raise HTTPException(403, "Không có quyền cập nhật kế hoạch này.")
    for field, val in payload.model_dump(exclude_none=True).items():
        setattr(sp, field, val)
    db.flush()
    log_audit(db, "SUPPORT_PLAN_UPDATE", user.id, user.username, "support_plan", str(sp.id), {"status": sp.status})
    return _serialize_support_plan(sp, db.get(User, sp.student_id))
