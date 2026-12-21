"""Catalog API: universities, faculties, majors, terms autocomplete."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.deps import get_current_user
from app.database.seed import normalize_text
from app.database.session import get_db
from app.models.entities import AcademicTerm, Faculty, Major, Subject, University
from app.schemas import CatalogItemRequest

router = APIRouter(prefix="/api/catalog", tags=["Danh mục học thuật"])


@router.get("/universities")
def list_universities(q: str = Query("", max_length=120), db: Session = Depends(get_db)):
    rows = db.scalars(select(University).order_by(University.is_custom.asc(), University.name.asc())).all()
    if q.strip():
        nq = normalize_text(q)
        rows = [u for u in rows if nq in u.normalized_name or nq in (u.code or "").lower()]
    return [
        {"id": u.id, "name": u.name, "code": u.code, "institution_type": u.institution_type, "is_custom": u.is_custom}
        for u in rows[:50]
    ]


@router.post("/universities")
def create_university(payload: CatalogItemRequest, user=Depends(get_current_user), db: Session = Depends(get_db)):
    norm = normalize_text(payload.name)
    existing = db.scalar(select(University).where(University.normalized_name == norm))
    if existing:
        return {"id": existing.id, "name": existing.name, "is_custom": existing.is_custom, "existed": True}
    uni = University(
        name=payload.name.strip(),
        normalized_name=norm,
        code=payload.code,
        institution_type=payload.institution_type or "Đại học",
        is_custom=True,
    )
    db.add(uni)
    db.flush()
    return {"id": uni.id, "name": uni.name, "is_custom": True, "existed": False}


@router.get("/majors")
def list_majors(q: str = Query("", max_length=120), db: Session = Depends(get_db)):
    rows = db.scalars(select(Major).order_by(Major.group_name.asc(), Major.name.asc())).all()
    if q.strip():
        nq = normalize_text(q)
        rows = [m for m in rows if nq in m.normalized_name or nq in normalize_text(m.group_name)]
    return [
        {"id": m.id, "name": m.name, "group_name": m.group_name, "specialization": m.specialization}
        for m in rows[:80]
    ]


@router.post("/majors")
def create_major(payload: CatalogItemRequest, user=Depends(get_current_user), db: Session = Depends(get_db)):
    norm = normalize_text(payload.name)
    existing = db.scalar(select(Major).where(Major.normalized_name == norm))
    if existing:
        return {"id": existing.id, "name": existing.name, "group_name": existing.group_name, "existed": True}
    maj = Major(name=payload.name.strip(), normalized_name=norm, group_name=payload.group_name or "Tự nhập")
    db.add(maj)
    db.flush()
    return {"id": maj.id, "name": maj.name, "group_name": maj.group_name, "existed": False}


@router.get("/faculties")
def list_faculties(q: str = Query("", max_length=120), db: Session = Depends(get_db)):
    rows = db.scalars(select(Faculty).order_by(Faculty.name.asc())).all()
    if q.strip():
        nq = normalize_text(q)
        rows = [f for f in rows if nq in f.normalized_name]
    return [{"id": f.id, "name": f.name, "university_id": f.university_id} for f in rows[:50]]


@router.get("/terms")
def list_terms(db: Session = Depends(get_db)):
    rows = db.scalars(select(AcademicTerm).order_by(AcademicTerm.id.desc())).all()
    return [{"id": t.id, "code": t.code, "name": t.name, "is_current": t.is_current} for t in rows]


@router.get("/major-groups")
def list_major_groups(db: Session = Depends(get_db)):
    groups = db.scalars(select(Subject.major_group).where(Subject.is_shared.is_(True)).distinct()).all()
    return sorted([g for g in groups if g])
