"""FastAPI authentication and RBAC dependencies."""

import time
from typing import Callable
from fastapi import Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.security import hash_token
from app.database.session import get_db
from app.models.entities import User, UserSession


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    raw_token = request.cookies.get("sid", "")
    if not raw_token:
        auth = request.headers.get("Authorization", "")
        if auth.lower().startswith("bearer "):
            raw_token = auth[7:].strip()
    if not raw_token:
        raise HTTPException(status_code=401, detail="Vui lòng đăng nhập để tiếp tục.")

    token_h = hash_token(raw_token)
    now = time.time()
    user = db.scalar(
        select(User)
        .join(UserSession, User.id == UserSession.user_id)
        .where(UserSession.token_hash == token_h, UserSession.expires_at > now)
    )
    if not user:
        raise HTTPException(status_code=401, detail="Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.")
    if user.status == "LOCKED":
        raise HTTPException(status_code=403, detail="Tài khoản của bạn đã bị khóa. Liên hệ quản trị viên.")
    if user.status == "PENDING":
        raise HTTPException(status_code=403, detail="Tài khoản đang chờ quản trị viên phê duyệt.")
    return user


def require_roles(*allowed_roles: str) -> Callable[[User], User]:
    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed_roles:
            raise HTTPException(
                status_code=403,
                detail="Bạn không có quyền truy cập chức năng này.",
            )
        return user

    return checker


require_student = require_roles("STUDENT", "ADMIN")
require_lecturer = require_roles("LECTURER", "ADMIN")
require_advisor = require_roles("ADVISOR", "ADMIN")
require_admin = require_roles("ADMIN")
require_staff = require_roles("LECTURER", "ADVISOR", "ADMIN")
