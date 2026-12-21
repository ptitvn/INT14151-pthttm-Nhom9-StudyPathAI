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
    User,
)
from app.schemas import AdvisorFeedbackRequest, ClassCreateRequest, JoinClassRequest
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
