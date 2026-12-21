"""Application settings loaded from environment variables."""

import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[3]
BACKEND_DIR = Path(__file__).resolve().parents[2]
ML_DIR = ROOT_DIR / "machine-learning"
FRONTEND_DIST = ROOT_DIR / "frontend" / "dist"
UPLOADS_DIR = ROOT_DIR / "uploads"


def _env_bool(name: str, default: bool = False) -> bool:
    val = os.getenv(name)
    if val is None:
        return default
    return val.strip().lower() in ("1", "true", "yes", "on")


def _load_dotenv() -> None:
    env_path = ROOT_DIR / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv()


class Settings:
    APP_NAME: str = os.getenv("APP_NAME", "StudyPath AI")
    APP_ENV: str = os.getenv("APP_ENV", "development")
    DEMO: bool = _env_bool("DEMO", True)
    SECRET_KEY: str = os.getenv("SECRET_KEY", "dev-local-secret-change-in-production")
    HTTPS: bool = _env_bool("HTTPS", False)

    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", f"sqlite:///{(ROOT_DIR / 'study.db').as_posix()}"
    )
    PGVECTOR: bool = _env_bool("PGVECTOR", False)

    CORS_ORIGINS: list[str] = [
        o.strip()
        for o in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173,http://127.0.0.1:8000",
        ).split(",")
        if o.strip()
    ]

    MAX_UPLOAD_SIZE_BYTES: int = int(
        os.getenv("MAX_UPLOAD_SIZE_BYTES", str(5 * 1024 * 1024))
    )
    SESSION_TTL_SECONDS: int = int(os.getenv("SESSION_TTL_SECONDS", "28800"))
    RATE_LIMIT_LOGIN_PER_MIN: int = int(os.getenv("RATE_LIMIT_LOGIN_PER_MIN", "30"))
    RATE_LIMIT_PREDICT_PER_MIN: int = int(os.getenv("RATE_LIMIT_PREDICT_PER_MIN", "60"))

    SMTP_HOST: str = os.getenv("SMTP_HOST", "")
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "1025"))
    SMTP_USER: str = os.getenv("SMTP_USER", "")
    SMTP_PASSWORD: str = os.getenv("SMTP_PASSWORD", "")
    SMTP_FROM: str = os.getenv("SMTP_FROM", "noreply@studypath.local")

    MLFLOW_TRACKING_URI: str = os.getenv("MLFLOW_TRACKING_URI", "")
    ML_REGISTRY_DIR: Path = Path(
        os.getenv("ML_REGISTRY_DIR", str(ML_DIR / "models" / "registry"))
    )
    ML_DATASET_DIR: Path = Path(os.getenv("ML_DATASET_DIR", str(ML_DIR / "datasets")))
    ML_REPORTS_DIR: Path = Path(os.getenv("ML_REPORTS_DIR", str(ML_DIR / "reports")))


settings = Settings()
