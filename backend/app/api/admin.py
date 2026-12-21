"""Admin Dashboard API: users, roles, catalog, ML Model Registry & background retraining, audit logs, monitoring."""

import sys
import threading
from datetime import datetime, timezone
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session
from app.core.config import ML_DIR
from app.core.deps import require_admin
from app.database.session import SessionLocal, get_db
from app.models.entities import (
    AdvisorAssignment,
    Assessment,
    AuditLog,
    Classroom,
    DatasetRecord,
    Feedback,
    Major,
    ModelMetric,
    ModelVersion,
    Question,
    Subject,
    SystemSetting,
    TrainingRun,
    University,
    User,
    UserSession,
)
from app.schemas import AdminUserUpdateRequest, AdvisorAssignRequest
from app.services.audit import log_audit

if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))
from inference.predictor import activate_version, list_versions, load_active_model
from training.train_all import train_all

router = APIRouter(prefix="/api/admin", tags=["Quản trị hệ thống & AI"])

_TRAIN_LOCK = threading.Lock()


def _bg_retrain(run_id: int, actor_id: int, actor_name: str) -> None:
    if not _TRAIN_LOCK.acquire(blocking=False):
        with SessionLocal() as db:
            run = db.get(TrainingRun, run_id)
            if run:
                run.status = "FAILED"
                run.error_message = "Một tác vụ huấn luyện khác đang chạy."
                run.finished_at = datetime.now(timezone.utc)
                db.commit()
        return
    try:
        with SessionLocal() as db:
            run = db.get(TrainingRun, run_id)
            if run:
                run.status = "RUNNING"
                run.started_at = datetime.now(timezone.utc)
                db.commit()

        rep = train_all(log_mlflow=False)
        best_row = next((r for r in rep["rows"] if r["name"] == rep["best"]), None)
        # Quality gate before switching active model
        if not best_row or best_row["cv"] < 0.65:
            raise ValueError("Mô hình mới chưa đạt ngưỡng chất lượng tối thiểu (F1 CV >= 0.65).")

        with SessionLocal() as db:
            for old in db.scalars(select(ModelVersion)).all():
                old.is_active = False
            mv = ModelVersion(
                version=rep["version"],
                model_name=rep["best"],
                dataset_name=rep["dataset"]["name"],
                train_size=rep["train"],
                test_size=rep["test"],
                is_active=True,
                artifact_path=f"machine-learning/models/registry/{rep['version']}",
                notes=rep["selection_criterion"],
            )
            db.add(mv)
            db.flush()
            for r in rep["rows"]:
                db.add(ModelMetric(
                    model_version_id=mv.id,
                    algorithm_name=r["name"],
                    cv_f1=r["cv"],
                    accuracy=r["accuracy"],
                    precision=r["precision"],
                    recall=r["recall"],
                    f1=r["f1"],
                    roc_auc=r["roc_auc"],
                    train_time_ms=r["train_time_ms"],
                    inference_time_ms=r["inference_time_ms"],
                    confusion_matrix=r["matrix"],
                    is_selected=(r["name"] == rep["best"]),
                ))
            run = db.get(TrainingRun, run_id)
            if run:
                run.status = "COMPLETED"
                run.result_version = rep["version"]
                run.selected_model = rep["best"]
                run.finished_at = datetime.now(timezone.utc)
            log_audit(db, "MODEL_RETRAIN_DONE", actor_id, actor_name, "model", rep["version"], {"best": rep["best"]})
            db.commit()
        load_active_model(force_reload=True)
    except Exception as exc:
        with SessionLocal() as db:
            run = db.get(TrainingRun, run_id)
            if run:
                run.status = "FAILED"
                run.error_message = str(exc)
                run.finished_at = datetime.now(timezone.utc)
            db.commit()
    finally:
        _TRAIN_LOCK.release()


@router.get("/overview")
def admin_overview(user: User = Depends(require_admin), db: Session = Depends(get_db)):
    report, _ = load_active_model()
    return {
        "counts": {
            "users": db.scalar(select(func.count(User.id))) or 0,
            "students": db.scalar(select(func.count(User.id)).where(User.role == "STUDENT")) or 0,
            "lecturers": db.scalar(select(func.count(User.id)).where(User.role == "LECTURER")) or 0,
            "advisors": db.scalar(select(func.count(User.id)).where(User.role == "ADVISOR")) or 0,
            "pending_users": db.scalar(select(func.count(User.id)).where(User.status == "PENDING")) or 0,
            "universities": db.scalar(select(func.count(University.id))) or 0,
            "majors": db.scalar(select(func.count(Major.id))) or 0,
            "subjects": db.scalar(select(func.count(Subject.id))) or 0,
            "classes": db.scalar(select(func.count(Classroom.id))) or 0,
            "questions": db.scalar(select(func.count(Question.id))) or 0,
            "assessments": db.scalar(select(func.count(Assessment.id))) or 0,
            "feedback": db.scalar(select(func.count(Feedback.id))) or 0,
        },
        "active_model": {
            "name": report["best"],
            "version": report["version"],
            "trained_at": report.get("trained_at", ""),
            "train": report["train"],
            "test": report["test"],
        },
        "risk_distribution": {
            "stable": db.scalar(select(func.count(Assessment.id)).where(Assessment.risk_score < 25)) or 0,
            "watch": db.scalar(select(func.count(Assessment.id)).where(Assessment.risk_score >= 25, Assessment.risk_score < 50)) or 0,
            "at_risk": db.scalar(select(func.count(Assessment.id)).where(Assessment.risk_score >= 50)) or 0,
            "ood": db.scalar(select(func.count(Assessment.id)).where(Assessment.out_of_distribution.is_(True))) or 0,
        },
    }


@router.get("/users")
def list_users(user: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.scalars(select(User).order_by(User.created_at.desc())).all()
    return [
        {
            "id": u.id, "username": u.username, "email": u.email, "full_name": u.full_name,
            "role": u.role, "status": u.status, "created_at": u.created_at.isoformat(),
        }
        for u in rows
    ]


@router.put("/users/{target_id}")
def update_user(
    target_id: int,
    payload: AdminUserUpdateRequest,
    user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    target = db.get(User, target_id)
    if not target:
        raise HTTPException(404, "Không tìm thấy người dùng.")
    if target.id == user.id and payload.status == "LOCKED":
        raise HTTPException(400, "Không thể tự khóa tài khoản quản trị đang dùng.")
    if payload.role:
        target.role = payload.role
    if payload.status:
        target.status = payload.status
        if payload.status == "LOCKED":
            db.execute(delete(UserSession).where(UserSession.user_id == target.id))
    log_audit(db, "ADMIN_USER_UPDATE", user.id, user.username, "user", str(target.id), payload.model_dump(exclude_none=True))
    return {"ok": True}


@router.post("/advisor-assignments")
def assign_advisor(payload: AdvisorAssignRequest, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    adv = db.get(User, payload.advisor_id)
    stu = db.get(User, payload.student_id)
    if not adv or not stu or adv.role not in ("ADVISOR", "ADMIN") or stu.role != "STUDENT":
        raise HTTPException(400, "Cố vấn hoặc sinh viên không hợp lệ.")
    existing = db.scalar(select(AdvisorAssignment).where(
        AdvisorAssignment.advisor_id == adv.id, AdvisorAssignment.student_id == stu.id
    ))
    if not existing:
        db.add(AdvisorAssignment(advisor_id=adv.id, student_id=stu.id, note=payload.note))
    log_audit(db, "ADVISOR_ASSIGN", user.id, user.username, "assignment", f"{adv.id}-{stu.id}")
    return {"ok": True}


@router.get("/models")
def admin_models(user: User = Depends(require_admin), db: Session = Depends(get_db)):
    active_report, _ = load_active_model()
    versions = list_versions()
    runs = db.scalars(select(TrainingRun).order_by(TrainingRun.created_at.desc()).limit(15)).all()
    datasets = db.scalars(select(DatasetRecord)).all()
    return {
        "active": active_report,
        "versions": versions,
        "training_runs": [
            {
                "id": r.id, "status": r.status, "dataset_name": r.dataset_name,
                "result_version": r.result_version, "selected_model": r.selected_model,
                "error_message": r.error_message,
                "created_at": r.created_at.isoformat(),
                "finished_at": r.finished_at.isoformat() if r.finished_at else None,
            }
            for r in runs
        ],
        "datasets": [
            {
                "id": d.id, "name": d.name, "source_url": d.source_url, "license": d.license,
                "row_count": d.row_count, "feature_count": d.feature_count, "sha256": d.sha256,
                "description": d.description, "limitations": d.limitations,
            }
            for d in datasets
        ],
    }


@router.post("/models/retrain")
def trigger_retrain(
    bg: BackgroundTasks,
    user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    run = TrainingRun(status="QUEUED", triggered_by=user.id, dataset_name="student-mat.csv")
    db.add(run)
    db.flush()
    log_audit(db, "MODEL_RETRAIN_TRIGGER", user.id, user.username, "training_run", str(run.id))
    db.commit()
    bg.add_task(_bg_retrain, run.id, user.id, user.username)
    return {"ok": True, "run_id": run.id, "status": "QUEUED"}


@router.post("/models/{version}/activate")
def switch_model_version(version: str, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    try:
        rep = activate_version(version)
    except Exception as exc:
        raise HTTPException(400, str(exc))
    for mv in db.scalars(select(ModelVersion)).all():
        mv.is_active = (mv.version == version)
    log_audit(db, "MODEL_ACTIVATE", user.id, user.username, "model", version)
    return {"ok": True, "active_version": rep["version"], "best": rep["best"]}


@router.get("/audit-logs")
def get_audit_logs(user: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.scalars(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(100)).all()
    return [
        {
            "id": l.id, "actor_username": l.actor_username, "action": l.action,
            "resource_type": l.resource_type, "resource_id": l.resource_id,
            "detail": l.detail, "created_at": l.created_at.isoformat(),
        }
        for l in rows
    ]


@router.get("/feedback")
def get_all_feedback(user: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.scalars(select(Feedback).order_by(Feedback.created_at.desc()).limit(50)).all()
    return [
        {
            "id": f.id, "sender_id": f.sender_id, "student_id": f.student_id,
            "category": f.category, "content": f.content, "status": f.status,
            "created_at": f.created_at.isoformat(),
        }
        for f in rows
    ]


@router.get("/settings")
def get_settings(user: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.scalars(select(SystemSetting)).all()
    return [{"key": s.key, "value": s.value, "description": s.description} for s in rows]


@router.put("/settings/{key}")
def update_setting(key: str, value: dict, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    s = db.get(SystemSetting, key)
    if not s:
        s = SystemSetting(key=key, value=value)
        db.add(s)
    else:
        s.value = value
    log_audit(db, "SETTING_UPDATE", user.id, user.username, "setting", key)
    return {"ok": True}
