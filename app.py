import practice
import train
import csv, io, secrets, hashlib, hmac, time, os
from datetime import datetime, timezone
from contextlib import asynccontextmanager
from typing import Literal
from fastapi import FastAPI, Depends, HTTPException, Request, Response, Body
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
import sqlalchemy as sa
from sqlalchemy.exc import IntegrityError
from prometheus_client import Counter, Histogram, generate_latest
import pandas as pd

db = sa.create_engine(
    os.getenv("DATABASE_URL", "sqlite:///study.db"), pool_pre_ping=True
)
meta = sa.MetaData()
C, S, I = sa.Column, sa.String, sa.Integer
users = sa.Table(
    "users",
    meta,
    C("login", S, primary_key=True),
    C("name", S),
    C("role", S),
    C("password", S),
)
sessions = sa.Table(
    "sessions",
    meta,
    C("token", S, primary_key=True),
    C("login", S),
    C("expires", sa.Float),
)
runs = sa.Table(
    "assessments",
    meta,
    C("id", I, primary_key=True),
    C("login", S, index=True),
    C("created", S),
    C("profile", sa.JSON),
    C("risk", I),
    C("plan", sa.JSON),
    C("done", sa.JSON),
    C("note", S),
    C("version", S),
)
report, model = train.load()
demo = os.getenv("DEMO", "1") == "1"


class Credentials(BaseModel):
    login: str = Field(pattern=r"^[a-zA-Z0-9_.]{2,32}$")
    password: str = Field(min_length=8, max_length=100)


class Register(Credentials):
    name: str = Field(min_length=2, max_length=55)


class Profile(BaseModel):
    g1: float = Field(ge=0, le=10, multiple_of=0.5)
    g2: float = Field(ge=0, le=10, multiple_of=0.5)
    studytime: int = Field(ge=1, le=4)
    failures: int = Field(ge=0, le=3)
    topic: Literal["Hàm số", "Đạo hàm", "Xác suất", "Hình học"]


class Feedback(BaseModel):
    note: str = Field(max_length=450)
    task: str = Field(max_length=180, default="")
    week: int = Field(ge=0, le=3, default=0)


def password(s, salt=None):
    salt = salt or secrets.token_hex(16)
    return (
        salt
        + ":"
        + hashlib.pbkdf2_hmac("sha256", s.encode(), salt.encode(), 600000).hex()
    )


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def fail(msg, status=400):
    raise HTTPException(status, msg)


def session():
    with db.begin() as c:
        yield c


def who(request: Request, c=Depends(session)):
    token = digest(request.cookies.get("sid", ""))
    row = (
        c.execute(
            sa.select(users.c.login, users.c.name, users.c.role)
            .join(sessions, users.c.login == sessions.c.login)
            .where(sessions.c.token == token, sessions.c.expires > time.time())
        )
        .mappings()
        .first()
    )
    if not row:
        fail("Hãy đăng nhập lại.", 401)
    return dict(row)


topics = {
    "Hàm số": "xác định tập xác định và đọc đồ thị",
    "Đạo hàm": "áp dụng quy tắc tích và hàm hợp",
    "Xác suất": "liệt kê không gian mẫu và tính xác suất",
    "Hình học": "xác định góc và khoảng cách",
}


def assess(p):
    frame = pd.DataFrame(
        [[2 * p.g1, 2 * p.g2, p.studytime, p.failures]], columns=train.FEATURES
    )
    risk = round(float(model.predict_proba(frame)[0, 1]) * 100)
    focus = topics[p.topic]
    count = 4 + p.studytime * 2
    intro = (
        "Hẹn cố vấn để rà lại lỗi nền tảng. "
        if risk >= 50 or p.failures
        else "Tự đánh giá kiến thức. "
    )
    first = (
        "Đối chiếu hai bài kiểm tra và tìm 2 lỗi làm điểm giảm. " if p.g2 < p.g1 else ""
    )
    plan = [
        intro
        + first
        + f"Lập sơ đồ kiến thức về {p.topic.lower()}, ghi 3 công thức kèm ví dụ.",
        f"Chia thành {p.studytime + 1} buổi. Làm {count} bài về cách {focus}.",
        (
            "Chữa lại 3 lỗi với bạn học rồi làm 1 đề cơ bản."
            if risk >= 50
            else "Làm 1 đề vận dụng trong 45 phút, ghi lại các bước khó."
        ),
        f"Làm bài tổng hợp {p.topic.lower()} trong 45 phút. Mục tiêu {min(10, max(5.5, p.g2 + 1)):g}/10. Ghi lại các câu sai và đánh giá lại.",
    ]
    return risk, plan


def save(c, login, p):
    risk, plan = assess(p)
    return (
        c.execute(
            runs.insert()
            .values(
                login=login,
                created=datetime.now(timezone.utc).isoformat(),
                profile=p.model_dump(),
                risk=risk,
                plan=plan,
                done=[],
                note="",
                version=report["version"],
            )
            .returning(runs)
        )
        .mappings()
        .one()
    )


@asynccontextmanager
async def lifespan(app):
    with db.begin() as c:
        if db.dialect.name == "postgresql":
            c.execute(sa.text("SELECT pg_advisory_xact_lock(132015)"))
        meta.create_all(c)
        practice.prepare(c)
        if demo:
            for login, name, role, scores in [
                ("dong", "Lê Trung Đông", "student", [6, 5.5]),
                ("mai", "Nguyễn Ngọc Mai", "student", [4, 3.5]),
                ("an", "Trần Minh An", "student", [7, 8.5]),
                ("linh", "Lê Hà Linh", "student", [5, 5]),
                ("gv", "Nguyễn Thu Hà", "advisor", []),
                ("admin", "Quản trị viên", "admin", []),
            ]:
                if c.scalar(sa.select(users.c.login).where(users.c.login == login)):
                    continue
                c.execute(
                    users.insert().values(
                        login=login,
                        name=name,
                        role=role,
                        password=password("Study@123"),
                    )
                )
                for g in scores:
                    save(
                        c,
                        login,
                        Profile(
                            g1=scores[0], g2=g, studytime=2, failures=0, topic="Đạo hàm"
                        ),
                    )
    yield


app = FastAPI(title="StudyPath AI", lifespan=lifespan)
requests = Counter("study_requests", "Requests", ["status"])
latency = Histogram("study_duration_seconds", "Request duration")


@app.middleware("http")
async def guard(req: Request, call_next):
    if req.method not in ("GET", "HEAD") and req.headers.get("x-study") != "1":
        return Response("Missing X-Study", status_code=403)
    with latency.time():
        resp = await call_next(req)
    requests.labels(str(resp.status_code)).inc()
    resp.headers["Cache-Control"] = "no-store"
    resp.headers["X-Frame-Options"] = "DENY"
    return resp


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type="text/plain")


@app.get("/health")
def health(c=Depends(session)):
    return dict(ok=c.scalar(sa.select(1)) == 1, demo=demo)


@app.post("/api/register")
def register(p: Register, c=Depends(session)):
    if not p.name.strip() or p.name.strip()[0] in "=+-@":
        fail("Tên chưa hợp lệ.")
    try:
        c.execute(
            users.insert().values(
                login=p.login.lower(),
                name=p.name.strip(),
                role="student",
                password=password(p.password),
            )
        )
    except IntegrityError:
        fail("Tên đăng nhập đã tồn tại.", 409)
    return {"ok": True}


@app.post("/api/login")
def login(p: Credentials, response: Response, c=Depends(session)):
    u = (
        c.execute(sa.select(users).where(users.c.login == p.login.lower()))
        .mappings()
        .first()
    )
    if not u or not hmac.compare_digest(
        u.password, password(p.password, u.password.split(":")[0])
    ):
        fail("Sai tài khoản hoặc mật khẩu.", 401)
    token = secrets.token_urlsafe(32)
    c.execute(sessions.delete().where(sessions.c.expires <= time.time()))
    c.execute(
        sessions.insert().values(
            login=u.login, token=digest(token), expires=time.time() + 28800
        )
    )
    response.set_cookie(
        "sid",
        token,
        httponly=True,
        samesite="strict",
        secure=os.getenv("HTTPS") == "1",
        max_age=28800,
    )
    return dict(ok=True)


@app.post("/api/logout")
def logout(request: Request, response: Response, c=Depends(session)):
    c.execute(
        sessions.delete().where(
            sessions.c.token == digest(request.cookies.get("sid", ""))
        )
    )
    response.delete_cookie("sid")
    return dict(ok=True)


@app.get("/api/home")
def home(u=Depends(who), c=Depends(session)):
    q = (
        sa.select(runs, users.c.name)
        .join(users, users.c.login == runs.c.login)
        .order_by(runs.c.id.desc())
    )
    if u["role"] == "student":
        q = q.where(runs.c.login == u["login"])
    data = {
        "user": u,
        "history": [dict(x) for x in c.execute(q).mappings()],
        "report": report,
    }
    if u["role"] == "admin":
        data["accounts"] = [
            dict(x)
            for x in c.execute(
                sa.select(users.c.login, users.c.name, users.c.role)
            ).mappings()
        ]
        data["versions"] = [f.parent.name for f in train.REG.glob("*/report.json")]
    for item in data["history"]:
        item["exercise"] = practice.recommend(
            c, Profile(**item["profile"]), item["risk"]
        )
    return data


@app.post("/api/analyze")
def analyze(p: Profile, u=Depends(who), c=Depends(session)):
    if u["role"] != "student":
        fail("Chỉ dành cho sinh viên.", 403)
    return dict(save(c, u["login"], p))


@app.put("/api/progress/{rid}/{week}")
def progress(rid: int, week: int, checked: bool, u=Depends(who), c=Depends(session)):
    if week not in range(4):
        fail("Tuần không hợp lệ.")
    row = (
        c.execute(
            sa.select(runs)
            .where(runs.c.id == rid, runs.c.login == u["login"])
            .with_for_update()
        )
        .mappings()
        .first()
    )
    if not row:
        fail("Không có quyền.", 403)
    done = set(row.done)
    if checked:
        done.add(week)
    else:
        done.discard(week)
    c.execute(runs.update().where(runs.c.id == rid).values(done=sorted(done)))
    return sorted(done)


@app.put("/api/feedback/{rid}")
def feedback(rid: int, p: Feedback, u=Depends(who), c=Depends(session)):
    if u["role"] == "student":
        fail("Không có quyền.", 403)
    row = (
        c.execute(sa.select(runs).where(runs.c.id == rid).with_for_update())
        .mappings()
        .first()
    )
    if not row:
        fail("Không tìm thấy.", 404)
    plan = row.plan
    done = row.done
    if p.task.strip():
        plan[p.week] = p.task
        done = [i for i in done if i != p.week]
    c.execute(
        runs.update().where(runs.c.id == rid).values(note=p.note, plan=plan, done=done)
    )
    return dict(ok=True)


@app.get("/api/export")
def export(u=Depends(who), c=Depends(session)):
    f = io.StringIO()
    w = csv.writer(f)
    w.writerow(
        [
            "Tài khoản",
            "Họ tên",
            "Ngày UTC",
            "Điểm 1",
            "Điểm 2",
            "Chủ đề",
            "Rủi ro (%)",
            "Tuần hoàn thành",
        ]
    )
    for a in home(u, c)["history"]:
        p = a["profile"]
        w.writerow(
            [
                a["login"],
                a["name"],
                a["created"],
                p["g1"],
                p["g2"],
                p["topic"],
                a["risk"],
                len(a["done"]),
            ]
        )
    return Response(
        "\ufeff" + f.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=StudyPath.csv"},
    )


@app.post("/api/import")
def spreadsheet(
    raw: bytes = Body(media_type="application/octet-stream"), u=Depends(who)
):
    import openpyxl, zipfile

    if len(raw) > 500000:
        fail("Tệp quá lớn.")
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            if sum(i.file_size for i in z.infolist()) > 3000000:
                raise ValueError()
        wb = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
        rows = list(wb.active.iter_rows(max_row=2, max_col=5, values_only=True))
        return Profile(**dict(zip(rows[0], rows[1])))
    except Exception:
        fail("Dùng tệp mẫu Excel và điền đủ dòng 2.")


@app.put("/api/role/{login}")
def role(
    login: str, role: Literal["student", "advisor"], u=Depends(who), c=Depends(session)
):
    if u["role"] != "admin":
        fail("Không có quyền.", 403)
    changes = c.execute(
        users.update()
        .where(users.c.login == login, users.c.role != "admin")
        .values(role=role)
    )
    if not changes.rowcount:
        fail("Không thể sửa tài khoản này.")
    c.execute(sessions.delete().where(sessions.c.login == login))
    return dict(ok=True)


app.mount("/", StaticFiles(directory="static", html=True), name="web")
