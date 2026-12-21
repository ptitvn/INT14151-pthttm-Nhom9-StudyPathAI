"""Question Bank full CRUD (pagination, edit, duplicate, bulk, export, similar detection) & secure Quiz engine."""

import random
from datetime import datetime, timezone
from fastapi import APIRouter, Body, Depends, HTTPException, Query, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.core.deps import get_current_user, require_staff
from app.database.session import get_db
from app.models.entities import (
    Question,
    QuestionOption,
    QuizAnswer,
    QuizAttempt,
    Subject,
    User,
)
from app.schemas import (
    QuestionBulkActionRequest,
    QuestionCreateRequest,
    QuizStartRequest,
    QuizSubmitRequest,
)
from app.services.audit import log_audit
from app.services.excel import build_csv_bytes, read_csv_rows, read_excel_rows
from app.services.vector_search import find_similar_question_ids, sync_pgvector_table, text_to_embedding

router = APIRouter(prefix="/api", tags=["Ngân hàng câu hỏi & Kiểm tra"])


def _validate_question_options(options) -> None:
    cleaned = [o.content.strip() for o in options]
    if len(cleaned) < 2:
        raise HTTPException(400, "Câu hỏi cần có ít nhất 2 đáp án.")
    if any(not c for c in cleaned):
        raise HTTPException(400, "Không được để đáp án rỗng.")
    norm = [c.lower() for c in cleaned]
    if len(set(norm)) != len(norm):
        raise HTTPException(400, "Các đáp án không được trùng nhau.")
    correct_count = sum(1 for o in options if o.is_correct)
    if correct_count != 1:
        raise HTTPException(400, "Câu hỏi trắc nghiệm một lựa chọn phải có đúng 1 đáp án đúng.")


def _can_manage_question(q: Question, user: User) -> bool:
    if user.role == "ADMIN":
        return True
    if user.role in ("LECTURER", "ADVISOR"):
        # Lecturers/advisors can manage questions they created or shared seed questions (created_by is None)
        return q.created_by is None or q.created_by == user.id
    return False


def _serialize_question(q: Question, include_answers: bool = False, subject_map: dict[int, Subject] | None = None) -> dict:
    sub = subject_map.get(q.subject_id) if (subject_map and q.subject_id) else None
    data = {
        "id": q.id,
        "subject_id": q.subject_id,
        "subject_code": sub.code if sub else "",
        "subject_name": sub.name if sub else "Chung",
        "chapter": q.chapter,
        "topic_name": q.topic_name,
        "content": q.content,
        "difficulty": q.difficulty,
        "status": q.status,
        "version": q.version,
        "created_by": q.created_by,
        "created_at": q.created_at.isoformat() if q.created_at else None,
        "updated_at": q.updated_at.isoformat() if q.updated_at else None,
        "options": [
            {
                "id": o.id,
                "content": o.content,
                **({"is_correct": o.is_correct} if include_answers else {}),
            }
            for o in q.options
        ],
    }
    if include_answers:
        data["explanation"] = q.explanation
    return data


@router.get("/questions")
def list_questions(
    subject_id: int | None = Query(None),
    difficulty: str = Query(""),
    status: str = Query(""),
    topic: str = Query(""),
    chapter: str = Query(""),
    q: str = Query(""),
    sort: str = Query("newest"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    paginated: bool = Query(False),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(Question)
    if user.role == "STUDENT":
        stmt = stmt.where(Question.status == "PUBLISHED")
    elif status in ("DRAFT", "PUBLISHED", "ARCHIVED"):
        stmt = stmt.where(Question.status == status)
    if subject_id:
        stmt = stmt.where(Question.subject_id == subject_id)
    if difficulty in ("EASY", "MEDIUM", "HARD"):
        stmt = stmt.where(Question.difficulty == difficulty)
    if topic.strip():
        tl = topic.strip().lower()
        stmt = stmt.where(func.lower(Question.topic_name).contains(tl))
    if chapter.strip():
        cl = chapter.strip().lower()
        stmt = stmt.where(func.lower(Question.chapter).contains(cl))

    order_col = Question.id.asc() if sort == "oldest" else Question.id.desc()
    rows = db.scalars(stmt.order_by(order_col)).all()
    if q.strip():
        ql = q.strip().lower()
        rows = [
            x for x in rows
            if ql in x.content.lower() or ql in x.topic_name.lower() or ql in x.chapter.lower()
        ]

    show_ans = user.role in ("LECTURER", "ADVISOR", "ADMIN")
    subs = {s.id: s for s in db.scalars(select(Subject)).all()}

    if not paginated:
        return [_serialize_question(x, include_answers=show_ans, subject_map=subs) for x in rows[:200]]

    total = len(rows)
    start = (page - 1) * page_size
    page_rows = rows[start : start + page_size]

    all_q = db.scalars(select(Question)).all()
    stats = {
        "total": len(all_q),
        "subjects_count": len({x.subject_id for x in all_q if x.subject_id}),
        "easy": sum(1 for x in all_q if x.difficulty == "EASY"),
        "medium": sum(1 for x in all_q if x.difficulty == "MEDIUM"),
        "hard": sum(1 for x in all_q if x.difficulty == "HARD"),
        "unpublished": sum(1 for x in all_q if x.status != "PUBLISHED"),
    }
    return {
        "items": [_serialize_question(x, include_answers=show_ans, subject_map=subs) for x in page_rows],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
        "stats": stats,
    }


@router.get("/questions/similar")
def similar_questions(
    q: str = Query(..., min_length=2, max_length=500),
    difficulty: str = Query("MEDIUM"),
    exclude_id: int | None = Query(None),
    limit: int = Query(5, ge=1, le=20),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(Question).where(Question.status != "ARCHIVED")
    if user.role == "STUDENT":
        stmt = stmt.where(Question.status == "PUBLISHED")
    if exclude_id:
        stmt = stmt.where(Question.id != exclude_id)
    rows = db.scalars(stmt).all()
    cands = [(x.id, x.embedding or text_to_embedding(f"{x.topic_name} {x.content}", x.difficulty)) for x in rows]
    hits = find_similar_question_ids(db, q, difficulty, cands, limit=limit + 2)
    qmap = {x.id: x for x in rows}
    subs = {s.id: s for s in db.scalars(select(Subject)).all()}
    show_ans = user.role in ("LECTURER", "ADVISOR", "ADMIN")
    results = []
    for qid, sim in hits:
        if qid == exclude_id or qid not in qmap:
            continue
        results.append({
            **_serialize_question(qmap[qid], include_answers=show_ans, subject_map=subs),
            "similarity": sim,
            "is_potential_duplicate": sim >= 0.88,
        })
        if len(results) >= limit:
            break
    return results


@router.get("/questions/export")
def export_questions_csv(user: User = Depends(require_staff), db: Session = Depends(get_db)):
    rows = db.scalars(select(Question).order_by(Question.id.asc())).all()
    subs = {s.id: s for s in db.scalars(select(Subject)).all()}
    csv_rows = []
    for q in rows:
        opts = [o.content for o in q.options]
        while len(opts) < 4:
            opts.append("")
        right_idx = next((i for i, o in enumerate(q.options) if o.is_correct), 0)
        ans_letter = ["A", "B", "C", "D"][min(right_idx, 3)]
        sub = subs.get(q.subject_id)
        csv_rows.append([
            sub.code if sub else "",
            q.chapter,
            q.topic_name,
            q.difficulty,
            q.status,
            q.content,
            opts[0], opts[1], opts[2], opts[3],
            ans_letter,
            q.explanation,
        ])
    data = build_csv_bytes(
        ["Mã môn", "Chương", "Chủ đề", "Mức độ", "Trạng thái", "Câu hỏi", "A", "B", "C", "D", "Đáp án đúng", "Giải thích"],
        csv_rows,
    )
    return Response(
        data,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=ngan_hang_cau_hoi.csv"},
    )


@router.get("/questions/template")
def download_question_template(user: User = Depends(require_staff)):
    data = build_csv_bytes(
        ["Chương", "Chủ đề", "Mức độ", "Câu hỏi", "A", "B", "C", "D", "Đáp án đúng", "Giải thích"],
        [[
            "Chương 1",
            "Đạo hàm",
            "EASY",
            "Đạo hàm của x² bằng bao nhiêu?",
            "2x",
            "x",
            "x²",
            "2",
            "A",
            "Áp dụng công thức (xⁿ)' = n·xⁿ⁻¹.",
        ]],
    )
    return Response(
        data,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=mau_import_cau_hoi.csv"},
    )


@router.get("/questions/{qid}")
def get_question_detail(qid: int, user: User = Depends(require_staff), db: Session = Depends(get_db)):
    q = db.get(Question, qid)
    if not q:
        raise HTTPException(404, "Không tìm thấy câu hỏi.")
    subs = {q.subject_id: db.get(Subject, q.subject_id)} if q.subject_id else {}
    return _serialize_question(q, include_answers=True, subject_map=subs)


@router.post("/questions")
def create_question(payload: QuestionCreateRequest, user: User = Depends(require_staff), db: Session = Depends(get_db)):
    _validate_question_options(payload.options)
    if payload.subject_id and not db.get(Subject, payload.subject_id):
        raise HTTPException(400, "Môn học được chọn không tồn tại.")
    emb = text_to_embedding(f"{payload.topic_name} {payload.content}", payload.difficulty)
    q = Question(
        subject_id=payload.subject_id,
        topic_id=payload.topic_id,
        chapter=payload.chapter.strip(),
        topic_name=payload.topic_name.strip(),
        content=payload.content.strip(),
        explanation=payload.explanation.strip(),
        difficulty=payload.difficulty,
        status=payload.status,
        version=1,
        created_by=user.id,
        embedding=emb,
    )
    db.add(q)
    db.flush()
    for idx, o in enumerate(payload.options):
        db.add(QuestionOption(question_id=q.id, content=o.content.strip(), is_correct=o.is_correct, order_index=idx))
    db.flush()
    try:
        sync_pgvector_table(db, [(q.id, emb)])
    except Exception:
        pass
    log_audit(db, "QUESTION_CREATE", user.id, user.username, "question", str(q.id))
    db.refresh(q)
    subs = {q.subject_id: db.get(Subject, q.subject_id)} if q.subject_id else {}
    return _serialize_question(q, include_answers=True, subject_map=subs)


@router.put("/questions/{qid}")
def update_question(
    qid: int,
    payload: QuestionCreateRequest,
    user: User = Depends(require_staff),
    db: Session = Depends(get_db),
):
    q = db.get(Question, qid)
    if not q:
        raise HTTPException(404, "Không tìm thấy câu hỏi.")
    if not _can_manage_question(q, user):
        raise HTTPException(403, "Bạn không có quyền chỉnh sửa câu hỏi này.")
    _validate_question_options(payload.options)
    if payload.subject_id and not db.get(Subject, payload.subject_id):
        raise HTTPException(400, "Môn học được chọn không tồn tại.")

    content_changed = (q.content != payload.content.strip()) or (q.topic_name != payload.topic_name.strip())
    q.subject_id = payload.subject_id
    q.topic_id = payload.topic_id
    q.chapter = payload.chapter.strip()
    q.topic_name = payload.topic_name.strip()
    q.content = payload.content.strip()
    q.explanation = payload.explanation.strip()
    q.difficulty = payload.difficulty
    q.status = payload.status
    q.version = (q.version or 1) + 1

    if content_changed or not q.embedding:
        q.embedding = text_to_embedding(f"{q.topic_name} {q.content}", q.difficulty)

    for old_opt in list(q.options):
        db.delete(old_opt)
    db.flush()
    for idx, o in enumerate(payload.options):
        db.add(QuestionOption(question_id=q.id, content=o.content.strip(), is_correct=o.is_correct, order_index=idx))
    db.flush()

    try:
        sync_pgvector_table(db, [(q.id, q.embedding)])
    except Exception:
        pass

    log_audit(db, "QUESTION_UPDATE", user.id, user.username, "question", str(q.id), {"version": q.version})
    db.refresh(q)
    subs = {q.subject_id: db.get(Subject, q.subject_id)} if q.subject_id else {}
    return _serialize_question(q, include_answers=True, subject_map=subs)


@router.post("/questions/{qid}/duplicate")
def duplicate_question(qid: int, user: User = Depends(require_staff), db: Session = Depends(get_db)):
    src = db.get(Question, qid)
    if not src:
        raise HTTPException(404, "Không tìm thấy câu hỏi.")
    copy_q = Question(
        subject_id=src.subject_id,
        topic_id=src.topic_id,
        chapter=src.chapter,
        topic_name=src.topic_name,
        content=f"{src.content} (Bản sao)",
        explanation=src.explanation,
        difficulty=src.difficulty,
        status="DRAFT",
        version=1,
        created_by=user.id,
        embedding=src.embedding,
    )
    db.add(copy_q)
    db.flush()
    for o in src.options:
        db.add(QuestionOption(
            question_id=copy_q.id, content=o.content, is_correct=o.is_correct, order_index=o.order_index
        ))
    db.flush()
    db.refresh(copy_q)
    subs = {copy_q.subject_id: db.get(Subject, copy_q.subject_id)} if copy_q.subject_id else {}
    return _serialize_question(copy_q, include_answers=True, subject_map=subs)


@router.post("/questions/bulk-action")
def bulk_action_questions(
    payload: QuestionBulkActionRequest,
    user: User = Depends(require_staff),
    db: Session = Depends(get_db),
):
    affected = 0
    for qid in payload.ids:
        q = db.get(Question, qid)
        if not q or not _can_manage_question(q, user):
            continue
        if payload.action == "DELETE":
            db.delete(q)
        elif payload.action == "ARCHIVE":
            q.status = "ARCHIVED"
        elif payload.action == "PUBLISH":
            q.status = "PUBLISHED"
        elif payload.action == "DRAFT":
            q.status = "DRAFT"
        affected += 1
    log_audit(db, f"QUESTION_BULK_{payload.action}", user.id, user.username, "question", str(affected))
    return {"ok": True, "affected": affected}


@router.delete("/questions/{qid}")
def delete_question(qid: int, user: User = Depends(require_staff), db: Session = Depends(get_db)):
    q = db.get(Question, qid)
    if not q:
        raise HTTPException(404, "Không tìm thấy câu hỏi.")
    if not _can_manage_question(q, user):
        raise HTTPException(403, "Không có quyền xóa câu hỏi này.")
    db.delete(q)
    log_audit(db, "QUESTION_DELETE", user.id, user.username, "question", str(qid))
    return {"ok": True}


@router.post("/questions/import")
def import_questions(
    raw: bytes = Body(media_type="application/octet-stream"),
    fmt: str = Query("xlsx"),
    subject_id: int | None = Query(None),
    user: User = Depends(require_staff),
    db: Session = Depends(get_db),
):
    rows = read_csv_rows(raw) if fmt.lower() == "csv" else read_excel_rows(raw)
    created = 0
    for r in rows:
        content = str(r.get("content") or r.get("Câu hỏi") or "").strip()
        if not content:
            continue
        opts_raw = [
            str(r.get(k) or "").strip()
            for k in ("A", "B", "C", "D")
            if r.get(k) is not None and str(r.get(k)).strip()
        ]
        if len(opts_raw) < 2:
            continue
        ans_key = str(r.get("correct") or r.get("Đáp án đúng") or "A").strip().upper()
        ans_idx = {"A": 0, "B": 1, "C": 2, "D": 3}.get(ans_key, 0)
        diff = str(r.get("difficulty") or r.get("Mức độ") or "MEDIUM").strip().upper()
        if diff not in ("EASY", "MEDIUM", "HARD"):
            diff = "MEDIUM"
        tname = str(r.get("topic") or r.get("Chủ đề") or "Tổng hợp").strip()
        q = Question(
            subject_id=subject_id,
            chapter=str(r.get("chapter") or r.get("Chương") or "Chương 1").strip(),
            topic_name=tname,
            content=content,
            explanation=str(r.get("explanation") or r.get("Giải thích") or "").strip(),
            difficulty=diff,
            status="PUBLISHED",
            created_by=user.id,
            embedding=text_to_embedding(f"{tname} {content}", diff),
        )
        db.add(q)
        db.flush()
        for idx, ot in enumerate(opts_raw):
            db.add(QuestionOption(question_id=q.id, content=ot, is_correct=(idx == ans_idx), order_index=idx))
        created += 1
    return {"ok": True, "created": created}


@router.post("/quizzes/start")
def start_quiz(payload: QuizStartRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = select(Question).where(Question.status == "PUBLISHED")
    if payload.subject_id:
        stmt = stmt.where(Question.subject_id == payload.subject_id)
    if payload.difficulty:
        stmt = stmt.where(Question.difficulty == payload.difficulty)
    pool = db.scalars(stmt).all()
    if payload.topic_name and payload.topic_name.strip():
        tl = payload.topic_name.strip().lower()
        filtered = [x for x in pool if tl in x.topic_name.lower()]
        if filtered:
            pool = filtered
    if not pool:
        raise HTTPException(404, "Chưa có câu hỏi đã xuất bản phù hợp trong ngân hàng. Vui lòng chọn bộ lọc khác.")

    # Adaptive prioritization: prioritize questions the student got wrong or hasn't answered yet
    past_answers = db.execute(
        select(QuizAnswer.question_id, QuizAnswer.is_correct)
        .join(QuizAttempt, QuizAttempt.id == QuizAnswer.attempt_id)
        .where(QuizAttempt.user_id == user.id)
    ).all()
    wrong_ids = {qid for qid, ok in past_answers if not ok}
    seen_ids = {qid for qid, _ in past_answers}

    wrong_pool = [q for q in pool if q.id in wrong_ids]
    unseen_pool = [q for q in pool if q.id not in seen_ids]
    other_pool = [q for q in pool if q.id in seen_ids and q.id not in wrong_ids]
    random.shuffle(wrong_pool)
    random.shuffle(unseen_pool)
    random.shuffle(other_pool)
    ordered = wrong_pool + unseen_pool + other_pool
    selected = ordered[: min(payload.question_count, len(ordered))]

    title = payload.title
    if not title:
        if payload.subject_id:
            sub = db.get(Subject, payload.subject_id)
            title = f"Kiểm tra nhanh: {sub.name}" if sub else "Bài kiểm tra"
        else:
            title = "Bài kiểm tra tổng hợp"

    attempt = QuizAttempt(
        user_id=user.id,
        subject_id=payload.subject_id,
        title=title,
        question_ids=[q.id for q in selected],
        time_limit_minutes=payload.time_limit_minutes,
        total_count=len(selected),
        status="IN_PROGRESS",
    )
    db.add(attempt)
    db.flush()

    return {
        "attempt_id": attempt.id,
        "title": attempt.title,
        "time_limit_minutes": attempt.time_limit_minutes,
        "total_count": attempt.total_count,
        "selection_strategy": "Ưu tiên câu đã làm sai và câu chưa từng làm (quy tắc thích ứng)",
        "questions": [_serialize_question(q, include_answers=False) for q in selected],
    }


@router.post("/quizzes/{attempt_id}/submit")
def submit_quiz(
    attempt_id: int,
    payload: QuizSubmitRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    attempt = db.scalar(select(QuizAttempt).where(QuizAttempt.id == attempt_id, QuizAttempt.user_id == user.id))
    if not attempt:
        raise HTTPException(404, "Không tìm thấy lượt làm bài.")
    if attempt.status == "SUBMITTED":
        raise HTTPException(400, "Bài kiểm tra này đã được nộp.")

    correct = 0
    topic_stats: dict[str, list[int]] = {}
    review = []
    for qid in attempt.question_ids:
        q = db.get(Question, qid)
        if not q:
            continue
        sel_id = payload.answers.get(str(qid))
        right_opt = next((o for o in q.options if o.is_correct), None)
        is_ok = bool(right_opt and sel_id == right_opt.id)
        if is_ok:
            correct += 1
        st = topic_stats.setdefault(q.topic_name, [0, 0])
        st[0] += 1
        if is_ok:
            st[1] += 1

        snapshot = {
            "version": q.version,
            "content": q.content,
            "topic_name": q.topic_name,
            "explanation": q.explanation,
            "options": [{"id": o.id, "content": o.content, "is_correct": o.is_correct} for o in q.options],
            "selected_option_id": sel_id,
            "correct_option_id": right_opt.id if right_opt else None,
        }
        db.add(QuizAnswer(
            attempt_id=attempt.id,
            question_id=q.id,
            selected_option_id=sel_id,
            is_correct=is_ok,
            question_snapshot=snapshot,
        ))
        review.append({
            **_serialize_question(q, include_answers=True),
            "selected_option_id": sel_id,
            "correct_option_id": right_opt.id if right_opt else None,
            "is_correct": is_ok,
        })

    total = max(1, len(attempt.question_ids))
    score_10 = round((correct / total) * 10.0, 2)
    weak_topics = [
        {"topic": t, "correct": ok, "total": tot, "accuracy": round(ok / tot * 100, 1)}
        for t, (tot, ok) in topic_stats.items()
        if ok / tot < 0.7
    ]
    attempt.correct_count = correct
    attempt.score = score_10
    attempt.weak_topics = weak_topics
    attempt.submitted_at = datetime.now(timezone.utc)
    attempt.status = "SUBMITTED"

    return {
        "attempt_id": attempt.id,
        "score": score_10,
        "correct_count": correct,
        "total_count": total,
        "weak_topics": weak_topics,
        "topic_breakdown": [
            {"topic": t, "correct": ok, "total": tot, "accuracy": round(ok / tot * 100, 1)}
            for t, (tot, ok) in topic_stats.items()
        ],
        "review": review,
    }


@router.get("/quizzes/attempts")
def list_quiz_attempts(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(QuizAttempt).where(QuizAttempt.user_id == user.id).order_by(QuizAttempt.started_at.desc()).limit(30)
    ).all()
    return [
        {
            "id": a.id,
            "title": a.title,
            "subject_id": a.subject_id,
            "score": a.score,
            "correct_count": a.correct_count,
            "total_count": a.total_count,
            "weak_topics": a.weak_topics,
            "status": a.status,
            "started_at": a.started_at.isoformat(),
            "submitted_at": a.submitted_at.isoformat() if a.submitted_at else None,
        }
        for a in rows
    ]


@router.get("/quizzes/attempts/{attempt_id}")
def get_quiz_attempt_detail(attempt_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    attempt = db.scalar(select(QuizAttempt).where(QuizAttempt.id == attempt_id, QuizAttempt.user_id == user.id))
    if not attempt:
        raise HTTPException(404, "Không tìm thấy lượt làm bài.")
    ans_rows = db.scalars(select(QuizAnswer).where(QuizAnswer.attempt_id == attempt.id)).all()
    return {
        "id": attempt.id,
        "title": attempt.title,
        "score": attempt.score,
        "correct_count": attempt.correct_count,
        "total_count": attempt.total_count,
        "weak_topics": attempt.weak_topics,
        "answers": [
            {
                "question_id": a.question_id,
                "is_correct": a.is_correct,
                "snapshot": a.question_snapshot,
            }
            for a in ans_rows
        ],
    }
