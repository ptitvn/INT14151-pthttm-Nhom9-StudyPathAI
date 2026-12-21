"""Multi-major subjects, dynamic topics, enrollments, grades, and GPA API."""

from fastapi import APIRouter, Body, Depends, HTTPException, Query, Response
from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.entities import (
    Enrollment,
    Grade,
    GradeComponent,
    StudentProfile,
    Subject,
    SubjectTopic,
    User,
)
from app.schemas import (
    EnrollmentCreateRequest,
    EnrollmentUpdateRequest,
    GradeComponentInput,
    GradeEntryRequest,
    SubjectCreateRequest,
    TopicInput,
)
from app.services.excel import build_csv_bytes, read_csv_rows, read_excel_rows
from app.services.grading import calculate_gpa_summary, calculate_subject_grade, required_final_score, to_scale_10

router = APIRouter(prefix="/api", tags=["Môn học & Điểm số"])


def _serialize_subject(sub: Subject) -> dict:
    return {
        "id": sub.id,
        "code": sub.code,
        "name": sub.name,
        "major_group": sub.major_group,
        "major_name": sub.major_name,
        "credits": sub.credits,
        "term_name": sub.term_name,
        "lecturer_name": sub.lecturer_name,
        "description": sub.description,
        "learning_outcomes": sub.learning_outcomes,
        "grade_scale": sub.grade_scale,
        "pass_score": sub.pass_score,
        "status": sub.status,
        "is_shared": sub.is_shared,
        "owner_id": sub.owner_id,
        "resources": sub.resources,
        "topics": [
            {
                "id": t.id,
                "chapter": t.chapter,
                "name": t.name,
                "description": t.description,
                "difficulty": t.difficulty,
                "estimated_hours": t.estimated_hours,
                "order_index": t.order_index,
                "mastery_level": t.mastery_level,
                "resources": t.resources,
            }
            for t in sub.topics
        ],
        "components": [
            {
                "id": c.id,
                "name": c.name,
                "component_type": c.component_type,
                "weight": c.weight,
                "max_score": c.max_score,
                "is_final": c.is_final,
            }
            for c in sub.components
        ],
    }


def _can_edit_subject(sub: Subject, user: User) -> bool:
    return user.role == "ADMIN" or (not sub.is_shared and sub.owner_id == user.id)


@router.get("/subjects")
def list_subjects(
    q: str = Query("", max_length=120),
    major_group: str = Query("", max_length=120),
    scope: str = Query("all"),  # all | shared | mine
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(Subject).where(Subject.status != "DELETED")
    if scope == "shared":
        stmt = stmt.where(Subject.is_shared.is_(True))
    elif scope == "mine":
        stmt = stmt.where(Subject.owner_id == user.id)
    else:
        stmt = stmt.where(or_(Subject.is_shared.is_(True), Subject.owner_id == user.id))
    if major_group.strip():
        stmt = stmt.where(Subject.major_group == major_group.strip())
    rows = db.scalars(stmt.order_by(Subject.is_shared.asc(), Subject.major_group.asc(), Subject.code.asc())).all()
    if q.strip():
        ql = q.strip().lower()
        rows = [s for s in rows if ql in s.name.lower() or ql in s.code.lower() or ql in s.major_group.lower()]
    return [_serialize_subject(s) for s in rows]


@router.post("/subjects")
def create_subject(payload: SubjectCreateRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    is_shared = bool(payload.is_shared and user.role == "ADMIN")
    sub = Subject(
        code=payload.code.strip().upper(),
        name=payload.name.strip(),
        major_group=payload.major_group.strip() or "Tự nhập",
        major_name=payload.major_name.strip(),
        credits=payload.credits,
        term_name=payload.term_name.strip(),
        lecturer_name=payload.lecturer_name.strip(),
        description=payload.description.strip(),
        learning_outcomes=payload.learning_outcomes.strip(),
        grade_scale=payload.grade_scale,
        pass_score=payload.pass_score,
        is_shared=is_shared,
        owner_id=None if is_shared else user.id,
        resources=payload.resources,
    )
    db.add(sub)
    db.flush()

    comps = payload.components
    if not comps:
        comps = [
            GradeComponentInput(name="Chuyên cần", component_type="ATTENDANCE", weight=10, max_score=10),
            GradeComponentInput(name="Bài tập", component_type="ASSIGNMENT", weight=20, max_score=10),
            GradeComponentInput(name="Giữa kỳ", component_type="MIDTERM", weight=20, max_score=10),
            GradeComponentInput(name="Cuối kỳ", component_type="FINAL", weight=50, max_score=10, is_final=True),
        ]
    for comp in comps:
        db.add(GradeComponent(subject_id=sub.id, **comp.model_dump()))

    for idx, t in enumerate(payload.topics):
        db.add(SubjectTopic(subject_id=sub.id, **{**t.model_dump(), "order_index": t.order_index or idx}))

    db.flush()
    db.refresh(sub)
    return _serialize_subject(sub)


@router.put("/subjects/{subject_id}")
def update_subject(subject_id: int, payload: SubjectCreateRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sub = db.get(Subject, subject_id)
    if not sub:
        raise HTTPException(404, "Không tìm thấy môn học.")
    if not _can_edit_subject(sub, user):
        raise HTTPException(403, "Bạn chỉ có thể chỉnh sửa môn học cá nhân của mình.")
    sub.code = payload.code.strip().upper()
    sub.name = payload.name.strip()
    sub.major_group = payload.major_group.strip()
    sub.major_name = payload.major_name.strip()
    sub.credits = payload.credits
    sub.term_name = payload.term_name.strip()
    sub.lecturer_name = payload.lecturer_name.strip()
    sub.description = payload.description.strip()
    sub.learning_outcomes = payload.learning_outcomes.strip()
    sub.grade_scale = payload.grade_scale
    sub.pass_score = payload.pass_score
    sub.resources = payload.resources
    db.flush()
    return _serialize_subject(sub)


@router.post("/subjects/{subject_id}/archive")
def archive_subject(subject_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sub = db.get(Subject, subject_id)
    if not sub:
        raise HTTPException(404, "Không tìm thấy môn học.")
    if not _can_edit_subject(sub, user):
        raise HTTPException(403, "Không có quyền lưu trữ môn học này.")
    sub.status = "ARCHIVED" if sub.status == "ACTIVE" else "ACTIVE"
    return {"ok": True, "status": sub.status}


@router.post("/subjects/{subject_id}/topics")
def add_topic(subject_id: int, payload: TopicInput, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sub = db.get(Subject, subject_id)
    if not sub:
        raise HTTPException(404, "Không tìm thấy môn học.")
    if not _can_edit_subject(sub, user) and not sub.is_shared:
        raise HTTPException(403, "Không có quyền thêm chủ đề.")
    topic = SubjectTopic(subject_id=sub.id, **payload.model_dump())
    db.add(topic)
    db.flush()
    return {"ok": True, "id": topic.id, "name": topic.name, "chapter": topic.chapter}


@router.put("/subjects/{subject_id}/components")
def replace_components(
    subject_id: int,
    components: list[GradeComponentInput],
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sub = db.get(Subject, subject_id)
    if not sub:
        raise HTTPException(404, "Không tìm thấy môn học.")
    if not _can_edit_subject(sub, user):
        raise HTTPException(403, "Không có quyền sửa đầu điểm của môn học này.")
    total = round(sum(c.weight for c in components), 2)
    if abs(total - 100.0) > 0.01:
        raise HTTPException(400, f"Tổng trọng số phải bằng 100% (hiện tại: {total}%).")
    for old in list(sub.components):
        db.delete(old)
    db.flush()
    for c in components:
        db.add(GradeComponent(subject_id=sub.id, **c.model_dump()))
    db.flush()
    db.refresh(sub)
    return _serialize_subject(sub)


@router.post("/subjects/import")
def import_subjects(
    raw: bytes = Body(media_type="application/octet-stream"),
    fmt: str = Query("xlsx"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = read_csv_rows(raw) if fmt.lower() == "csv" else read_excel_rows(raw)
    created = 0
    for r in rows:
        name = str(r.get("name") or r.get("Tên môn học") or r.get("Ten mon hoc") or "").strip()
        code = str(r.get("code") or r.get("Mã môn") or r.get("Ma mon") or f"SUB{created+1}").strip().upper()
        if not name:
            continue
        group = str(r.get("major_group") or r.get("Ngành học") or "Tự nhập").strip()
        try:
            credits = float(r.get("credits") or r.get("Số tín chỉ") or 3.0)
        except ValueError:
            credits = 3.0
        sub = Subject(
            code=code[:40],
            name=name[:180],
            major_group=group[:120],
            credits=max(0.0, credits),
            term_name=str(r.get("term_name") or r.get("Học kỳ") or "HK1 2026-2027").strip(),
            is_shared=False,
            owner_id=user.id,
        )
        db.add(sub)
        db.flush()
        for cname, ctype, weight, is_fin in [
            ("Chuyên cần", "ATTENDANCE", 10, False),
            ("Bài tập", "ASSIGNMENT", 20, False),
            ("Giữa kỳ", "MIDTERM", 20, False),
            ("Cuối kỳ", "FINAL", 50, True),
        ]:
            db.add(GradeComponent(subject_id=sub.id, name=cname, component_type=ctype, weight=weight, max_score=10, is_final=is_fin))
        created += 1
    return {"ok": True, "created": created}


# --- Enrollments & Grades ---
def _enrollment_payload(enr: Enrollment, db: Session, user_rules: list[dict] | None = None) -> dict:
    sub = db.get(Subject, enr.subject_id)
    comps = [
        {"id": c.id, "name": c.name, "component_type": c.component_type, "weight": c.weight, "max_score": c.max_score, "is_final": c.is_final}
        for c in (sub.components if sub else [])
    ]
    g_rows = db.scalars(select(Grade).where(Grade.enrollment_id == enr.id)).all()
    g_map = {g.component_id: {"score": g.score, "is_expected": g.is_expected, "note": g.note} for g in g_rows}
    calc = calculate_subject_grade(
        comps, g_map, pass_score=sub.pass_score if sub else 4.0,
        grade_scale=sub.grade_scale if sub else "SCALE_10",
        conversion_rules=user_rules,
    )
    return {
        "id": enr.id,
        "subject_id": enr.subject_id,
        "subject_code": sub.code if sub else "",
        "subject_name": sub.name if sub else "",
        "major_group": sub.major_group if sub else "",
        "credits": sub.credits if sub else 3.0,
        "grade_scale": sub.grade_scale if sub else "SCALE_10",
        "pass_score": sub.pass_score if sub else 4.0,
        "term_name": enr.term_name,
        "status": enr.status,
        "attempt_number": enr.attempt_number,
        "is_retake": enr.is_retake,
        "past_failures": enr.past_failures,
        "attendance_rate": enr.attendance_rate,
        "absences": enr.absences,
        "study_hours_per_week": enr.study_hours_per_week,
        "target_score": enr.target_score,
        "exam_date": enr.exam_date.isoformat() if enr.exam_date else None,
        "progress_percent": enr.progress_percent,
        "components": comps,
        "grades": g_map,
        "summary": calc,
    }


@router.get("/enrollments")
def list_enrollments(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sp = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    rules = sp.grade_conversion_rule.get("table") if sp and isinstance(sp.grade_conversion_rule, dict) else None
    rows = db.scalars(
        select(Enrollment).where(Enrollment.user_id == user.id).order_by(Enrollment.term_name.desc(), Enrollment.id.desc())
    ).all()
    items = [_enrollment_payload(e, db, rules) for e in rows]
    gpa_items = [
        {
            "subject_id": x["subject_id"],
            "credits": x["credits"],
            "final_score_actual_10": x["summary"]["final_score_actual_10"],
            "gpa_4": x["summary"]["gpa_4"],
        }
        for x in items
    ]
    gpa = calculate_gpa_summary(gpa_items)

    # Term-by-term GPA
    terms: dict[str, list[dict]] = {}
    for x in items:
        terms.setdefault(x["term_name"], []).append({
            "subject_id": x["subject_id"],
            "credits": x["credits"],
            "final_score_actual_10": x["summary"]["final_score_actual_10"],
            "gpa_4": x["summary"]["gpa_4"],
        })
    term_gpa = [{"term": t, **calculate_gpa_summary(v)} for t, v in sorted(terms.items())]
    return {"items": items, "gpa": gpa, "term_gpa": term_gpa}


@router.post("/enrollments")
def create_enrollment(payload: EnrollmentCreateRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sub = db.get(Subject, payload.subject_id)
    if not sub:
        raise HTTPException(404, "Không tìm thấy môn học.")
    existing = db.scalar(select(Enrollment).where(
        Enrollment.user_id == user.id,
        Enrollment.subject_id == payload.subject_id,
        Enrollment.attempt_number == payload.attempt_number,
    ))
    if existing:
        raise HTTPException(409, "Bạn đã đăng ký môn học này ở lần học này rồi.")
    enr = Enrollment(user_id=user.id, **payload.model_dump())
    db.add(enr)
    db.flush()
    return _enrollment_payload(enr, db)


@router.put("/enrollments/{enrollment_id}")
def update_enrollment(
    enrollment_id: int,
    payload: EnrollmentUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    enr = db.scalar(select(Enrollment).where(Enrollment.id == enrollment_id, Enrollment.user_id == user.id))
    if not enr:
        raise HTTPException(404, "Không tìm thấy môn học đã đăng ký.")
    for field, val in payload.model_dump(exclude_none=True).items():
        setattr(enr, field, val)
    db.flush()
    return _enrollment_payload(enr, db)


@router.delete("/enrollments/{enrollment_id}")
def delete_enrollment(enrollment_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    enr = db.scalar(select(Enrollment).where(Enrollment.id == enrollment_id, Enrollment.user_id == user.id))
    if not enr:
        raise HTTPException(404, "Không tìm thấy môn học đã đăng ký.")
    db.delete(enr)
    return {"ok": True}


@router.put("/enrollments/{enrollment_id}/grades")
def upsert_grades(
    enrollment_id: int,
    entries: list[GradeEntryRequest],
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    enr = db.scalar(select(Enrollment).where(Enrollment.id == enrollment_id, Enrollment.user_id == user.id))
    if not enr:
        raise HTTPException(404, "Không có quyền chỉnh sửa điểm môn này.")
    sub = db.get(Subject, enr.subject_id)
    comp_map = {c.id: c for c in (sub.components if sub else [])}
    for entry in entries:
        comp = comp_map.get(entry.component_id)
        if not comp:
            raise HTTPException(400, f"Thành phần điểm #{entry.component_id} không thuộc môn học này.")
        if entry.score is not None and entry.score > comp.max_score:
            raise HTTPException(
                400,
                f"Điểm '{comp.name}' ({entry.score}) vượt thang điểm tối đa ({comp.max_score}).",
            )
        existing = db.scalar(select(Grade).where(
            Grade.enrollment_id == enr.id, Grade.component_id == entry.component_id
        ))
        if existing:
            existing.score = entry.score
            existing.is_expected = entry.is_expected
            existing.note = entry.note
        else:
            db.add(Grade(
                enrollment_id=enr.id,
                component_id=entry.component_id,
                score=entry.score,
                is_expected=entry.is_expected,
                note=entry.note,
            ))
    db.flush()
    return _enrollment_payload(enr, db)


@router.get("/gpa/simulate")
def simulate_target_grade(
    current_weighted_sum: float = Query(..., ge=0, le=10),
    remaining_weight: float = Query(..., ge=0, le=100),
    target_score: float = Query(..., ge=0, le=10),
):
    return required_final_score(current_weighted_sum, remaining_weight, target_score)


@router.get("/enrollments/export")
def export_grades_csv(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    data = list_enrollments(user, db)
    rows = [
        [
            x["subject_code"], x["subject_name"], x["term_name"], x["credits"],
            x["past_failures"], x["summary"]["current_average_10"],
            x["summary"]["final_score_actual_10"], x["summary"]["letter_grade"],
            x["summary"]["gpa_4"], x["status"],
        ]
        for x in data["items"]
    ]
    csv_bytes = build_csv_bytes(
        ["Mã môn", "Tên môn", "Học kỳ", "Tín chỉ", "Số lần chưa đạt", "TB hiện tại (10)", "Tổng kết (10)", "Điểm chữ", "Hệ 4", "Trạng thái"],
        rows,
    )
    return Response(
        csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=bang_diem_studypath.csv"},
    )
