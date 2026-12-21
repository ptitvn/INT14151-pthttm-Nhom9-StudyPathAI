"""Question Bank CRUD, Excel/CSV import, and Quiz engine (no answer leakage before submit)."""

import random
from datetime import datetime, timezone
from fastapi import APIRouter, Body, Depends, HTTPException, Query
from sqlalchemy import select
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
from app.schemas import QuestionCreateRequest, QuizStartRequest, QuizSubmitRequest
from app.services.excel import read_csv_rows, read_excel_rows
from app.services.vector_search import find_similar_question_ids, sync_pgvector_table, text_to_embedding

router = APIRouter(prefix="/api", tags=["Ngân hàng câu hỏi & Kiểm tra"])


def _serialize_question(q: Question, include_answers: bool = False) -> dict:
    data = {
        "id": q.id,
        "subject_id": q.subject_id,
        "chapter": q.chapter,
        "topic_name": q.topic_name,
        "content": q.content,
        "difficulty": q.difficulty,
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
    q: str = Query(""),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(Question)
    if subject_id:
        stmt = stmt.where(Question.subject_id == subject_id)
    if difficulty in ("EASY", "MEDIUM", "HARD"):
        stmt = stmt.where(Question.difficulty == difficulty)
    rows = db.scalars(stmt.order_by(Question.id.desc())).all()
    if q.strip():
        ql = q.strip().lower()
        rows = [x for x in rows if ql in x.content.lower() or ql in x.topic_name.lower()]
    # Only staff/admin see answers in the question bank management screen
    show_ans = user.role in ("LECTURER", "ADVISOR", "ADMIN")
    return [_serialize_question(x, include_answers=show_ans) for x in rows[:100]]


@router.post("/questions")
def create_question(payload: QuestionCreateRequest, user: User = Depends(require_staff), db: Session = Depends(get_db)):
    if not any(o.is_correct for o in payload.options):
        raise HTTPException(400, "Cần chọn ít nhất 1 đáp án đúng.")
    emb = text_to_embedding(f"{payload.topic_name} {payload.content}", payload.difficulty)
    q = Question(
        subject_id=payload.subject_id,
        topic_id=payload.topic_id,
        chapter=payload.chapter.strip(),
        topic_name=payload.topic_name.strip(),
        content=payload.content.strip(),
        explanation=payload.explanation.strip(),
        difficulty=payload.difficulty,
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
    db.refresh(q)
    return _serialize_question(q, include_answers=True)


@router.delete("/questions/{qid}")
def delete_question(qid: int, user: User = Depends(require_staff), db: Session = Depends(get_db)):
    q = db.get(Question, qid)
    if not q:
        raise HTTPException(404, "Không tìm thấy câu hỏi.")
    if user.role != "ADMIN" and q.created_by != user.id:
        raise HTTPException(403, "Không có quyền xóa câu hỏi này.")
    db.delete(q)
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
            created_by=user.id,
            embedding=text_to_embedding(f"{tname} {content}", diff),
        )
        db.add(q)
        db.flush()
        for idx, ot in enumerate(opts_raw):
            db.add(QuestionOption(question_id=q.id, content=ot, is_correct=(idx == ans_idx), order_index=idx))
        created += 1
    return {"ok": True, "created": created}


@router.get("/questions/similar")
def similar_questions(
    q: str = Query(..., min_length=2, max_length=200),
    difficulty: str = Query("MEDIUM"),
    limit: int = Query(5, ge=1, le=20),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.scalars(select(Question)).all()
    cands = [(x.id, x.embedding or text_to_embedding(x.content, x.difficulty)) for x in rows]
    hits = find_similar_question_ids(db, q, difficulty, cands, limit=limit)
    qmap = {x.id: x for x in rows}
    return [
        {**_serialize_question(qmap[qid], include_answers=False), "similarity": sim}
        for qid, sim in hits if qid in qmap
    ]


@router.post("/quizzes/start")
def start_quiz(payload: QuizStartRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = select(Question)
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
        raise HTTPException(404, "Chưa có câu hỏi phù hợp trong ngân hàng. Vui lòng chọn bộ lọc khác.")

    selected = random.sample(pool, min(payload.question_count, len(pool)))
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

    # NEVER include is_correct or explanation before submission!
    return {
        "attempt_id": attempt.id,
        "title": attempt.title,
        "time_limit_minutes": attempt.time_limit_minutes,
        "total_count": attempt.total_count,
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
        db.add(QuizAnswer(attempt_id=attempt.id, question_id=q.id, selected_option_id=sel_id, is_correct=is_ok))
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
