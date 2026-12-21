"""Authentication, profile, onboarding, password reset, and session management API."""

import secrets
import time
from pathlib import Path
from fastapi import APIRouter, Depends, File, HTTPException, Request, Response, UploadFile
from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session
from app.core.config import UPLOADS_DIR, settings
from app.core.deps import get_current_user
from app.core.rate_limit import rate_limiter
from app.core.security import generate_token, hash_password, hash_token, verify_password
from app.database.seed import normalize_text
from app.database.session import get_db
from app.models.entities import (
    LecturerProfile,
    Major,
    PasswordResetToken,
    StudentProfile,
    University,
    User,
    UserSession,
)
from app.schemas import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    ResetPasswordRequest,
)
from app.services.audit import log_audit, notify
from app.services.mailer import send_email

router = APIRouter(prefix="/api/auth", tags=["Xác thực & Hồ sơ"])


def serialize_user(user: User, db: Session) -> dict:
    sp = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    lp = db.scalar(select(LecturerProfile).where(LecturerProfile.user_id == user.id))
    profile = None
    if sp:
        profile = {
            "university_name": sp.university_name,
            "faculty_name": sp.faculty_name,
            "major_name": sp.major_name,
            "specialization": sp.specialization,
            "student_code": sp.student_code,
            "admission_year": sp.admission_year,
            "current_year": sp.current_year,
            "current_term": sp.current_term,
            "education_system": sp.education_system,
            "grade_scale": sp.grade_scale,
            "current_gpa": sp.current_gpa,
            "target_gpa": sp.target_gpa,
            "learning_goal": sp.learning_goal,
            "weekly_study_hours": sp.weekly_study_hours,
            "available_days": sp.available_days,
            "preferred_time_slot": sp.preferred_time_slot,
            "grade_conversion_rule": sp.grade_conversion_rule,
        }
    elif lp:
        profile = {
            "university_name": lp.university_name,
            "faculty_name": lp.faculty_name,
            "department": lp.department,
            "title": lp.title,
            "bio": lp.bio,
        }
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "status": user.status,
        "avatar_url": user.avatar_url,
        "email_verified": user.email_verified,
        "onboarding_completed": user.onboarding_completed,
        "profile": profile,
    }


def _create_session(db: Session, user: User, request: Request, response: Response) -> None:
    raw = generate_token(32)
    db.execute(delete(UserSession).where(UserSession.expires_at <= time.time()))
    db.add(UserSession(
        token_hash=hash_token(raw),
        user_id=user.id,
        user_agent=(request.headers.get("user-agent") or "")[:250],
        ip_address=(request.client.host if request.client else "")[:60],
        expires_at=time.time() + settings.SESSION_TTL_SECONDS,
    ))
    response.set_cookie(
        "sid",
        raw,
        httponly=True,
        samesite="lax",
        secure=settings.HTTPS,
        max_age=settings.SESSION_TTL_SECONDS,
        path="/",
    )


@router.post("/register")
def register(payload: RegisterRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    ip = request.client.host if request.client else "local"
    rate_limiter.check(f"reg:{ip}", settings.RATE_LIMIT_LOGIN_PER_MIN)

    uname = payload.username.strip().lower()
    email = payload.email.strip().lower()
    if db.scalar(select(User.id).where(or_(User.username == uname, User.email == email))):
        raise HTTPException(409, "Tên đăng nhập hoặc email đã được sử dụng.")

    # Students activate immediately; Lecturers & Advisors require Admin approval
    role = payload.requested_role
    status = "ACTIVE" if role == "STUDENT" else "PENDING"
    user = User(
        username=uname,
        email=email,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role=role,
        status=status,
        onboarding_completed=False,
    )
    db.add(user)
    db.flush()

    if role == "STUDENT":
        db.add(StudentProfile(user_id=user.id))
        notify(
            db, user.id,
            "Chào mừng đến với StudyPath AI",
            "Hãy hoàn tất hồ sơ học tập (trường, ngành, mục tiêu) để hệ thống gợi ý lộ trình phù hợp.",
            "WELCOME", "/onboarding",
        )
        _create_session(db, user, request, response)
    else:
        db.add(LecturerProfile(
            user_id=user.id,
            title="Giảng viên" if role == "LECTURER" else "Cố vấn học tập",
        ))

    log_audit(db, "USER_REGISTER", user.id, uname, "user", str(user.id), {"role": role, "status": status})
    return {
        "ok": True,
        "pending_approval": status == "PENDING",
        "message": (
            "Đăng ký thành công! Tài khoản giảng viên/cố vấn cần quản trị viên phê duyệt trước khi đăng nhập."
            if status == "PENDING"
            else "Đăng ký thành công!"
        ),
        "user": serialize_user(user, db),
    }


@router.post("/login")
def login(payload: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    ip = request.client.host if request.client else "local"
    rate_limiter.check(f"login:{ip}", settings.RATE_LIMIT_LOGIN_PER_MIN)

    ident = payload.identifier.strip().lower()
    user = db.scalar(select(User).where(or_(User.username == ident, User.email == ident)))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(401, "Sai tài khoản/email hoặc mật khẩu.")
    if user.status == "LOCKED":
        raise HTTPException(403, "Tài khoản của bạn đã bị khóa.")
    if user.status == "PENDING":
        raise HTTPException(403, "Tài khoản đang chờ quản trị viên phê duyệt.")

    _create_session(db, user, request, response)
    log_audit(db, "USER_LOGIN", user.id, user.username, "user", str(user.id))
    return {"ok": True, "user": serialize_user(user, db)}


@router.post("/logout")
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    raw = request.cookies.get("sid", "")
    if raw:
        db.execute(delete(UserSession).where(UserSession.token_hash == hash_token(raw)))
    response.delete_cookie("sid", path="/")
    return {"ok": True}


@router.get("/me")
def me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return {"user": serialize_user(user, db)}


@router.put("/profile")
def update_profile(payload: ProfileUpdateRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if payload.full_name:
        user.full_name = payload.full_name.strip()

    if user.role == "STUDENT":
        sp = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
        if not sp:
            sp = StudentProfile(user_id=user.id)
            db.add(sp)
            db.flush()

        # Auto-register custom university & major with normalization so any student can join
        if payload.university_name is not None:
            uni_clean = payload.university_name.strip()
            sp.university_name = uni_clean
            if uni_clean:
                norm = normalize_text(uni_clean)
                uni = db.scalar(select(University).where(University.normalized_name == norm))
                if not uni:
                    uni = University(name=uni_clean, normalized_name=norm, is_custom=True)
                    db.add(uni)
                    db.flush()
                sp.university_id = uni.id

        if payload.major_name is not None:
            maj_clean = payload.major_name.strip()
            sp.major_name = maj_clean
            if maj_clean:
                norm = normalize_text(maj_clean)
                maj = db.scalar(select(Major).where(Major.normalized_name == norm))
                if not maj:
                    maj = Major(name=maj_clean, normalized_name=norm, group_name="Tự nhập")
                    db.add(maj)
                    db.flush()
                sp.major_id = maj.id

        for field in [
            "faculty_name", "specialization", "student_code", "admission_year",
            "current_year", "current_term", "education_system", "grade_scale",
            "current_gpa", "target_gpa", "learning_goal", "weekly_study_hours",
            "available_days", "preferred_time_slot", "grade_conversion_rule",
        ]:
            val = getattr(payload, field)
            if val is not None:
                setattr(sp, field, val)
    else:
        lp = db.scalar(select(LecturerProfile).where(LecturerProfile.user_id == user.id))
        if not lp:
            lp = LecturerProfile(user_id=user.id)
            db.add(lp)
        if payload.university_name is not None:
            lp.university_name = payload.university_name.strip()
        if payload.faculty_name is not None:
            lp.faculty_name = payload.faculty_name.strip()

    if payload.onboarding_completed is not None:
        user.onboarding_completed = payload.onboarding_completed

    log_audit(db, "PROFILE_UPDATE", user.id, user.username, "user", str(user.id))
    return {"ok": True, "user": serialize_user(user, db)}


@router.post("/change-password")
def change_password(payload: ChangePasswordRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(400, "Mật khẩu hiện tại không đúng.")
    user.password_hash = hash_password(payload.new_password)
    log_audit(db, "PASSWORD_CHANGE", user.id, user.username, "user", str(user.id))
    return {"ok": True, "message": "Đã cập nhật mật khẩu thành công."}


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, request: Request, db: Session = Depends(get_db)):
    ip = request.client.host if request.client else "local"
    rate_limiter.check(f"forgot:{ip}", 10)
    email = payload.email.strip().lower()
    user = db.scalar(select(User).where(User.email == email))
    demo_token = None
    if user:
        raw = secrets.token_urlsafe(24)
        db.add(PasswordResetToken(
            token_hash=hash_token(raw),
            user_id=user.id,
            expires_at=time.time() + 1800,
        ))
        sent = send_email(
            user.email,
            "StudyPath AI - Đặt lại mật khẩu",
            f"Mã đặt lại mật khẩu của bạn (hết hạn sau 30 phút): {raw}",
        )
        if settings.DEMO and not sent:
            demo_token = raw
    return {
        "ok": True,
        "message": "Nếu email tồn tại trong hệ thống, hướng dẫn đặt lại mật khẩu đã được gửi.",
        "demo_reset_token": demo_token,  # Chỉ hiển thị trong chế độ DEMO local không có SMTP
    }


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    tok_h = hash_token(payload.token.strip())
    rec = db.scalar(select(PasswordResetToken).where(
        PasswordResetToken.token_hash == tok_h,
        PasswordResetToken.used.is_(False),
        PasswordResetToken.expires_at > time.time(),
    ))
    if not rec:
        raise HTTPException(400, "Mã đặt lại mật khẩu không hợp lệ hoặc đã hết hạn.")
    user = db.get(User, rec.user_id)
    if not user:
        raise HTTPException(404, "Không tìm thấy tài khoản.")
    user.password_hash = hash_password(payload.new_password)
    rec.used = True
    db.execute(delete(UserSession).where(UserSession.user_id == user.id))
    log_audit(db, "PASSWORD_RESET", user.id, user.username, "user", str(user.id))
    return {"ok": True, "message": "Đặt lại mật khẩu thành công. Vui lòng đăng nhập lại."}


@router.get("/sessions")
def list_sessions(request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    cur_h = hash_token(request.cookies.get("sid", ""))
    rows = db.scalars(
        select(UserSession)
        .where(UserSession.user_id == user.id, UserSession.expires_at > time.time())
        .order_by(UserSession.created_at.desc())
    ).all()
    return [
        {
            "id": s.id,
            "user_agent": s.user_agent or "Trình duyệt web",
            "ip_address": s.ip_address,
            "created_at": s.created_at.isoformat(),
            "expires_at": s.expires_at,
            "is_current": s.token_hash == cur_h,
        }
        for s in rows
    ]


@router.delete("/sessions/{session_id}")
def revoke_session(session_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    s = db.scalar(select(UserSession).where(UserSession.id == session_id, UserSession.user_id == user.id))
    if not s:
        raise HTTPException(404, "Không tìm thấy phiên đăng nhập.")
    db.delete(s)
    return {"ok": True}


@router.post("/avatar")
async def upload_avatar(file: UploadFile = File(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    allowed = {"image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp"}
    if file.content_type not in allowed:
        raise HTTPException(400, "Chỉ chấp nhận ảnh PNG, JPEG hoặc WebP.")
    data = await file.read()
    if len(data) > 2 * 1024 * 1024:
        raise HTTPException(400, "Ảnh đại diện tối đa 2MB.")
    avatar_dir = UPLOADS_DIR / "avatars"
    avatar_dir.mkdir(parents=True, exist_ok=True)
    fname = f"user_{user.id}_{secrets.token_hex(4)}{allowed[file.content_type]}"
    (avatar_dir / fname).write_bytes(data)
    user.avatar_url = f"/uploads/avatars/{fname}"
    return {"ok": True, "avatar_url": user.avatar_url}
