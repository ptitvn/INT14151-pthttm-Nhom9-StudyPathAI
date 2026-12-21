"""Vector similarity search (PostgreSQL pgvector + portable Python fallback)."""

import math
from typing import Iterable
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.core.config import settings

# Deterministic bag-of-concept embedding (no paid API, fully explainable in defense)
CONCEPT_AXES = [
    ("toán", "giải tích", "đạo hàm", "tích phân", "hàm số", "ma trận", "đại số"),
    ("xác suất", "thống kê", "phân phối", "biến ngẫu nhiên", "dữ liệu"),
    ("lập trình", "code", "thuật toán", "python", "cấu trúc dữ liệu", "oop", "c++", "java"),
    ("mạng", "http", "tcp", "dns", "bảo mật", "mã hóa", "hệ điều hành"),
    ("csdl", "sql", "bảng", "khóa", "chuẩn hóa", "database"),
    ("kinh tế", "cung cầu", "lạm phát", "gdp", "tài chính", "lãi suất", "ngân hàng", "kế toán"),
    ("marketing", "khách hàng", "thương hiệu", "thị trường", "quản trị", "doanh nghiệp"),
    ("luật", "pháp luật", "hiến pháp", "hợp đồng", "quyền"),
    ("y", "sinh", "giải phẫu", "dược", "bệnh", "tế bào"),
    ("tiếng anh", "english", "ngữ pháp", "từ vựng", "ielts", "giao tiếp"),
    ("kỹ thuật", "mạch", "điện", "tín hiệu", "cơ học", "kiến trúc"),
    ("dễ", "cơ bản", "nhập môn", "khái niệm"),
]


def text_to_embedding(content: str, difficulty: str = "MEDIUM") -> list[float]:
    lower = (content or "").lower()
    vec = []
    for keywords in CONCEPT_AXES:
        score = sum(1.0 for kw in keywords if kw in lower)
        vec.append(score)
    diff_val = {"EASY": 0.25, "MEDIUM": 0.6, "HARD": 1.0}.get(difficulty, 0.5)
    vec.append(diff_val)
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [round(v / norm, 4) for v in vec]


def cosine_similarity(a: Iterable[float], b: Iterable[float]) -> float:
    al, bl = list(a), list(b)
    if not al or not bl or len(al) != len(bl):
        return 0.0
    dot = sum(x * y for x, y in zip(al, bl))
    na = math.sqrt(sum(x * x for x in al))
    nb = math.sqrt(sum(y * y for y in bl))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def sync_pgvector_table(db: Session, items: list[tuple[int, list[float]]]) -> None:
    if not settings.PGVECTOR or db.get_bind().dialect.name != "postgresql":
        return
    dim = len(CONCEPT_AXES) + 1
    db.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    db.execute(text(f"""
        CREATE TABLE IF NOT EXISTS question_vectors (
            question_id integer PRIMARY KEY,
            embedding vector({dim})
        )
    """))
    for qid, emb in items:
        emb_str = "[" + ",".join(str(x) for x in emb) + "]"
        db.execute(
            text("""
                INSERT INTO question_vectors (question_id, embedding)
                VALUES (:qid, CAST(:emb AS vector))
                ON CONFLICT (question_id) DO UPDATE SET embedding = EXCLUDED.embedding
            """),
            {"qid": qid, "emb": emb_str},
        )


def find_similar_question_ids(
    db: Session, query_text: str, target_difficulty: str, candidates: list[tuple[int, list[float]]], limit: int = 5
) -> list[tuple[int, float]]:
    q_vec = text_to_embedding(query_text, target_difficulty)
    if settings.PGVECTOR and db.get_bind().dialect.name == "postgresql":
        emb_str = "[" + ",".join(str(x) for x in q_vec) + "]"
        rows = db.execute(
            text("""
                SELECT question_id, 1 - (embedding <=> CAST(:emb AS vector)) AS sim
                FROM question_vectors
                WHERE question_id = ANY(:allowed)
                ORDER BY embedding <=> CAST(:emb AS vector)
                LIMIT :lim
            """),
            {"emb": emb_str, "lim": limit, "allowed": [int(k) for k, _ in candidates]},
        ).fetchall()
        return [(int(r[0]), round(float(r[1]), 4)) for r in rows]
    scored = [(qid, round(cosine_similarity(q_vec, emb), 4)) for qid, emb in candidates]
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored[:limit]
