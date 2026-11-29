from datetime import datetime, timedelta, timezone
import secrets
from uuid import uuid4

from fastapi import APIRouter, Request, Response, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.api.dependencies import CurrentUser, Database
from app.config import settings
from app.crud.common import commit
from app.crud.users import check_email
from app.models import AuthSession, User
from app.schemas.auth import Login, Register, TokenResponse
from app.schemas.user import UserRead
from app.security import create_access_token, dummy_hash, is_active, password_hasher, token_hash, unauthorized, verify_password

router = APIRouter(prefix="/auth", tags=["Авторизация"])
cookie_name = "car_damage_refresh"


def start_session(db, user, response):
    refresh_token = secrets.token_urlsafe(48)
    session = AuthSession(id=str(uuid4()), user_id=user.id, token_hash=token_hash(refresh_token),
                          expires_at=datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_days))
    db.add(session)
    commit(db)
    response.set_cookie(cookie_name, refresh_token, httponly=True, secure=settings.cookie_secure,
                        samesite="strict", path="/api/auth", max_age=settings.refresh_token_days * 86400)
    response.headers["Cache-Control"] = "no-store"
    return TokenResponse(access_token=create_access_token(session), user=UserRead.model_validate(user))


@router.post("/register", response_model=TokenResponse, status_code=201)
def register(data: Register, db: Database, response: Response):
    check_email(db, data.email)
    user = User(name=data.name, email=data.email, password_hash=password_hasher.hash(data.password))
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Пользователь с такой почтой уже существует")
    return start_session(db, user, response)


@router.post("/login", response_model=TokenResponse)
def login(data: Login, db: Database, response: Response):
    user = db.scalar(select(User).where(User.email == data.email))
    valid = verify_password(data.password, user.password_hash if user else dummy_hash)
    if not user or not valid:
        raise HTTPException(401, "Неверная почта или пароль", headers={"WWW-Authenticate": "Bearer"})
    return start_session(db, user, response)


@router.post("/refresh", response_model=TokenResponse)
def refresh(request: Request, response: Response, db: Database):
    token = request.cookies.get(cookie_name, "")
    session = db.scalar(select(AuthSession).where(AuthSession.token_hash == token_hash(token)))
    if not is_active(session):
        raise unauthorized()
    user = db.get(User, session.user_id)
    if user is None:
        raise unauthorized()
    response.headers["Cache-Control"] = "no-store"
    return TokenResponse(access_token=create_access_token(session), user=UserRead.model_validate(user))


@router.get("/me", response_model=UserRead)
def me(user: CurrentUser):
    return user


@router.post("/logout", status_code=204)
def logout(request: Request, db: Database):
    token = request.cookies.get(cookie_name, "")
    session = db.scalar(select(AuthSession).where(AuthSession.token_hash == token_hash(token)))
    if session:
        session.revoked = True
        commit(db)
    response = Response(status_code=204)
    response.delete_cookie(cookie_name, path="/api/auth", secure=settings.cookie_secure, httponly=True, samesite="strict")
    return response
