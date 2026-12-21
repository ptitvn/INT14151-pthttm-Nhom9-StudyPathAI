"""Exercise retrieval by topic, grade and estimated risk, no paid embeddings."""

import json
import os
from sqlalchemy import text

BANK = {
    "Hàm số": [
        (
            "Giá trị của y = 2x + 1 tại x = 3?",
            ["5", "7", "9"],
            1,
            "Thế x = 3 vào 2x + 1.",
        ),
        (
            "Đỉnh của y = (x − 2)² + 3 là điểm nào?",
            ["(2, 3)", "(−2, 3)", "(3, 2)"],
            0,
            "Giá trị nhỏ nhất là 3 khi x = 2.",
        ),
    ],
    "Đạo hàm": [
        (
            "Đạo hàm của 3x² + 5 bằng bao nhiêu?",
            ["3x", "6x", "6x + 5"],
            1,
            "Đạo hàm của hằng số bằng 0.",
        ),
        (
            "Nếu f(x) = (2x + 1)³ thì f′(1) là bao nhiêu?",
            ["27", "18", "54"],
            2,
            "Theo quy tắc hàm hợp, f′(x) = 6(2x + 1)².",
        ),
    ],
    "Xác suất": [
        (
            "Gieo một xúc xắc đều. Xác suất ra số chẵn?",
            ["1/2", "1/3", "2/3"],
            0,
            "Có 3 mặt chẵn trong 6 mặt.",
        ),
        (
            "Tung đồng xu cân đối 3 lần độc lập. Xác suất có đúng 2 mặt ngửa?",
            ["1/4", "3/8", "1/2"],
            1,
            "Có 3 cách chọn 2 lần ngửa trong 8 kết quả đồng khả năng.",
        ),
    ],
    "Hình học": [
        (
            "Tam giác vuông có hai cạnh góc vuông 3 và 4. Cạnh huyền dài bao nhiêu?",
            ["7", "6", "5"],
            2,
            "Theo Pythagore, căn bậc hai của 9 + 16 bằng 5.",
        ),
        (
            "Khoảng cách từ (1, 2) đến đường thẳng 3x + 4y − 1 = 0?",
            ["2", "5", "10"],
            0,
            "Lấy |3 + 8 − 1| chia cho căn bậc hai của 9 + 16.",
        ),
    ],
}
VECTOR = os.getenv("PGVECTOR") == "1"


def vector(topic, grade, risk):
    return [2 * int(t == topic) for t in BANK] + [grade / 10, risk / 100]


def items():
    for topic, pair in BANK.items():
        for i, q in enumerate(pair):
            yield q, vector(topic, 8 if i else 4, 10 if i else 80)


def prepare(c):
    if not VECTOR:
        return
    c.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    c.execute(
        text(
            "CREATE TABLE IF NOT EXISTS practice (question text primary key, embedding vector(6))"
        )
    )
    c.execute(text("DELETE FROM practice"))
    for q, v in items():
        c.execute(
            text("INSERT INTO practice VALUES (:q,CAST(:v AS vector))"),
            {"q": json.dumps(q), "v": json.dumps(v)},
        )


def recommend(c, p, risk):
    v = vector(p.topic, p.g2, risk)
    if VECTOR:
        return json.loads(
            c.scalar(
                text(
                    "SELECT question FROM practice ORDER BY embedding <-> CAST(:v AS vector),question LIMIT 1"
                ),
                {"v": json.dumps(v)},
            )
        )
    return min(items(), key=lambda pair: sum((a - b) ** 2 for a, b in zip(v, pair[1])))[
        0
    ]
