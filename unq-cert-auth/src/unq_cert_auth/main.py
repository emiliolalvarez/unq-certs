from __future__ import annotations

from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import jwt
from fastapi import Cookie, FastAPI, HTTPException, Request, Response, status
from passlib.context import CryptContext
from pydantic import BaseModel, EmailStr, Field

from .config import AuthSettings
from .db import get_conn, init_db
from .email_credentials_crypto import encrypt_password
from .repository import EmailSettingsRepository, UserRepository

COOKIE_NAME = "unq_session"
TOKEN_TTL_HOURS = 12
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=256)


class CreateUserRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=8, max_length=256)
    is_admin: bool = False


class UpdatePasswordRequest(BaseModel):
    password: str = Field(min_length=8, max_length=256)


class UserView(BaseModel):
    id: int
    username: str
    is_admin: bool
    created_at: datetime


class EmailSettingsView(BaseModel):
    smtp_user: str | None
    smtp_password_set: bool


class UpdateEmailSettingsRequest(BaseModel):
    smtp_user: EmailStr
    smtp_password: str = ""


@dataclass
class AuthUser:
    id: int
    username: str
    is_admin: bool


def build_repo(request: Request) -> UserRepository:
    return UserRepository(conn_factory=request.app.state.conn_factory)


def build_email_settings_repo(request: Request) -> EmailSettingsRepository:
    return EmailSettingsRepository(conn_factory=request.app.state.conn_factory)


def issue_token(secret: str, user: AuthUser) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(user.id),
        "username": user.username,
        "is_admin": user.is_admin,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=TOKEN_TTL_HOURS)).timestamp()),
    }
    return jwt.encode(payload, secret, algorithm="HS256")


def decode_token(secret: str, token: str) -> AuthUser:
    try:
        payload = jwt.decode(token, secret, algorithms=["HS256"])
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid session") from exc

    user_id = payload.get("sub")
    username = payload.get("username")
    is_admin = bool(payload.get("is_admin", False))

    if user_id is None or username is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid session")

    return AuthUser(id=int(user_id), username=str(username), is_admin=is_admin)


def require_auth(request: Request, unq_session: str | None) -> AuthUser:
    if not unq_session:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    return decode_token(request.app.state.settings.auth_secret, unq_session)


def require_admin(request: Request, unq_session: str | None) -> AuthUser:
    user = require_auth(request, unq_session)
    if not user.is_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin role required")
    return user


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = AuthSettings()
    init_db(
        host=settings.mysql_host,
        port=settings.mysql_port,
        db=settings.mysql_db,
        user=settings.mysql_user,
        password=settings.mysql_password,
    )
    app.state.settings = settings
    app.state.conn_factory = get_conn
    yield


app = FastAPI(title="unq-cert-auth", version="1.0.0", lifespan=lifespan)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/v1/auth/login")
async def login(body: LoginRequest, request: Request, response: Response) -> dict:
    repo = build_repo(request)
    db_user = repo.find_by_username(body.username)
    if db_user is None or not pwd_context.verify(body.password, db_user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    auth_user = AuthUser(id=db_user.id, username=db_user.username, is_admin=db_user.is_admin)
    token = issue_token(request.app.state.settings.auth_secret, auth_user)
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=TOKEN_TTL_HOURS * 3600,
        path="/",
    )
    return {"ok": True, "user": {"id": auth_user.id, "username": auth_user.username, "is_admin": auth_user.is_admin}}


@app.post("/v1/auth/logout")
async def logout(response: Response) -> dict:
    response.delete_cookie(key=COOKIE_NAME, path="/")
    return {"ok": True}


@app.get("/v1/auth/me", response_model=UserView)
async def me(request: Request, unq_session: str | None = Cookie(default=None)) -> UserView:
    current = require_auth(request, unq_session)
    repo = build_repo(request)
    user = repo.find_by_id(current.id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return UserView(id=user.id, username=user.username, is_admin=user.is_admin, created_at=user.created_at)


@app.get("/v1/auth/users", response_model=list[UserView])
async def list_users(request: Request, unq_session: str | None = Cookie(default=None)) -> list[UserView]:
    require_admin(request, unq_session)
    repo = build_repo(request)
    users = repo.list_all()
    return [UserView(id=u.id, username=u.username, is_admin=u.is_admin, created_at=u.created_at) for u in users]


@app.post("/v1/auth/users", response_model=UserView, status_code=status.HTTP_201_CREATED)
async def create_user(
    body: CreateUserRequest,
    request: Request,
    unq_session: str | None = Cookie(default=None),
) -> UserView:
    repo = build_repo(request)
    existing_users = repo.list_all()
    if existing_users:
        require_admin(request, unq_session)

    existing = repo.find_by_username(body.username)
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username already exists")

    is_admin = True if not existing_users else body.is_admin
    user = repo.create(
        username=body.username,
        password_hash=pwd_context.hash(body.password),
        is_admin=is_admin,
    )
    return UserView(id=user.id, username=user.username, is_admin=user.is_admin, created_at=user.created_at)


@app.delete("/v1/auth/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: int,
    request: Request,
    unq_session: str | None = Cookie(default=None),
) -> Response:
    current = require_admin(request, unq_session)
    if current.id == user_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot delete current user")

    repo = build_repo(request)
    deleted = repo.delete(user_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.patch("/v1/auth/users/{user_id}/password", status_code=status.HTTP_204_NO_CONTENT)
async def update_user_password(
    user_id: int,
    body: UpdatePasswordRequest,
    request: Request,
    unq_session: str | None = Cookie(default=None),
) -> Response:
    current = require_auth(request, unq_session)
    if not current.is_admin and current.id != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot change another user's password")

    repo = build_repo(request)

    target = repo.find_by_id(user_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    # Avoid accidental no-op reset to same value for current user.
    if current.id == user_id and pwd_context.verify(body.password, target.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="New password must be different")

    updated = repo.update_password(user_id=user_id, password_hash=pwd_context.hash(body.password))
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.get("/v1/auth/settings/email", response_model=EmailSettingsView)
async def get_email_settings(
    request: Request,
    unq_session: str | None = Cookie(default=None),
) -> EmailSettingsView:
    require_admin(request, unq_session)
    repo = build_email_settings_repo(request)
    settings = repo.get()
    return EmailSettingsView(
        smtp_user=settings.smtp_user,
        smtp_password_set=settings.smtp_password_encrypted is not None,
    )


@app.put("/v1/auth/settings/email", response_model=EmailSettingsView)
async def update_email_settings(
    body: UpdateEmailSettingsRequest,
    request: Request,
    unq_session: str | None = Cookie(default=None),
) -> EmailSettingsView:
    require_admin(request, unq_session)
    repo = build_email_settings_repo(request)
    current = repo.get()
    if not body.smtp_password and current.smtp_password_encrypted is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="smtp_password is required when no password has been configured yet",
        )
    encrypted_password = (
        encrypt_password(body.smtp_password, request.app.state.settings.auth_secret)
        if body.smtp_password
        else None
    )
    settings = repo.upsert(smtp_user=str(body.smtp_user), smtp_password_encrypted=encrypted_password)
    return EmailSettingsView(
        smtp_user=settings.smtp_user,
        smtp_password_set=settings.smtp_password_encrypted is not None,
    )
