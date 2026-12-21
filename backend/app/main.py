"""StudyPath AI FastAPI application entrypoint."""

import sys
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from prometheus_client import generate_latest
from sqlalchemy import text

# Ensure backend & ML dirs are importable
BACKEND_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = BACKEND_DIR.parent
ML_DIR = ROOT_DIR / "machine-learning"
for p in (str(BACKEND_DIR), str(ML_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.api import academic, admin, ai, auth, catalog, quizzes, staff
from app.core.config import FRONTEND_DIST, UPLOADS_DIR, settings
from app.core.metrics import (
    ACTIVE_MODEL_INFO,
    REQUEST_COUNT,
    REQUEST_LATENCY,
)
from app.database.base import Base
from app.database.seed import seed_database
from app.database.session import SessionLocal, engine
from app.models import entities  # noqa: F401
from inference.predictor import load_active_model


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Ensure ML model is loaded (auto-train if missing)
    report, _ = load_active_model()
    ACTIVE_MODEL_INFO.labels(version=report["version"], name=report["best"]).set(1)

    with engine.begin() as conn:
        if engine.dialect.name == "postgresql":
            conn.execute(text("SELECT pg_advisory_xact_lock(132015)"))
        Base.metadata.create_all(conn)

    with SessionLocal() as db:
        seed_database(db)
        db.commit()

    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    yield


app = FastAPI(
    title="StudyPath AI API",
    description="Nền tảng Gợi ý Lộ trình Học tập và Phân loại Trình độ Sinh viên — Đề tài 13 · INT14151 · Nhóm 9",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def security_and_metrics_middleware(request: Request, call_next):
    # CSRF protection for state-changing API requests (skip public read/docs/health)
    if (
        request.url.path.startswith("/api/")
        and request.method not in ("GET", "HEAD", "OPTIONS")
        and request.headers.get("x-study") != "1"
    ):
        return JSONResponse({"detail": "Thiếu header bảo mật X-Study."}, status_code=403)

    with REQUEST_LATENCY.time():
        response = await call_next(request)

    REQUEST_COUNT.labels(request.method, request.url.path, str(response.status_code)).inc()
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/health", tags=["Hệ thống"])
def health():
    with SessionLocal() as db:
        ok = db.scalar(text("SELECT 1")) == 1
    return {"ok": ok, "demo": settings.DEMO, "version": "2.0.0"}


@app.get("/metrics", tags=["Hệ thống"])
def metrics():
    return Response(generate_latest(), media_type="text/plain; charset=utf-8")


# Include all modular routers
app.include_router(auth.router)
app.include_router(catalog.router)
app.include_router(academic.router)
app.include_router(ai.router)
app.include_router(quizzes.router)
app.include_router(staff.router)
app.include_router(admin.router)

# Mount uploaded avatars safely
if UPLOADS_DIR.exists() or True:
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    app.mount("/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")

# Serve built ML report charts (admin-safe static charts)
ML_REPORTS_DIR = settings.ML_REPORTS_DIR
if ML_REPORTS_DIR.exists():
    app.mount("/ml-reports", StaticFiles(directory=str(ML_REPORTS_DIR)), name="ml-reports")

# Serve built Vite React frontend for Quick Demo mode
if FRONTEND_DIST.exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str):
        if full_path.startswith(("api/", "docs", "openapi.json", "redoc", "metrics", "health", "uploads/", "ml-reports/")):
            return JSONResponse({"detail": "Không tìm thấy tài nguyên."}, status_code=404)
        candidate = (FRONTEND_DIST / full_path).resolve()
        if full_path and candidate.is_file() and str(candidate).startswith(str(FRONTEND_DIST.resolve())):
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html")
