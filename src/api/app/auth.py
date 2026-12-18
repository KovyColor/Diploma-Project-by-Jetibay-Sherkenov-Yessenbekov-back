"""API-02: authentication and server-side sessions (ADR-001, option A).

- Passwords: Argon2id with the parameters below (NFR-12).
- Session: 256-bit random token in an ``HttpOnly; Secure; SameSite=Strict``
  cookie; only its SHA-256 is stored in ``sessions``. Idle timeout 8 h,
  absolute timeout 7 days. Sign-out, deactivation, password and role changes
  take effect on the next request, because the role is read from ``users``
  on every request instead of being copied into the session.
- Lockout: 5 failed sign-ins within 15 min lock the account for 15 min (NFR-08).
- One dependency, ``authorize``, checks the session and the permission matrix
  (app/permissions.py) for every protected endpoint (FR-15).
- CSRF: SameSite=Strict plus a custom header on state-changing requests
  (``csrf_guard`` middleware in app/main.py).
"""

import hashlib
import logging
import secrets
import uuid
from dataclasses import dataclass
from datetime import timedelta
from typing import Annotated

from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from app import audit
from app.config import get_settings
from app.db import connect
from app.permissions import PERMISSIONS, Role

log = logging.getLogger("api.auth")

COOKIE_NAME = "session"
CSRF_HEADER = "X-CSRF-Protection"

IDLE_TIMEOUT = timedelta(hours=8)
ABSOLUTE_TIMEOUT = timedelta(days=7)
# last_seen_at is written at most once per this interval, not on every request.
TOUCH_INTERVAL = timedelta(seconds=60)

MAX_FAILURES = 5
FAILURE_WINDOW = timedelta(minutes=15)
LOCK_DURATION = timedelta(minutes=15)

MIN_PASSWORD_LENGTH = 10

# Argon2id, RFC 9106 "second recommended" (low-memory) parameter set:
# 3 passes, 64 MiB, 4 lanes, 16-byte salt, 32-byte tag.
_hasher = PasswordHasher(
    time_cost=3, memory_cost=64 * 1024, parallelism=4, hash_len=32, salt_len=16, type=Type.ID
)
# Verified against when the login does not exist, so that an unknown login and
# a wrong password take the same time.
_DUMMY_HASH = _hasher.hash(secrets.token_urlsafe(16))


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def _verify(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def _token_hash(token: str) -> bytes:
    return hashlib.sha256(token.encode()).digest()


@dataclass(frozen=True)
class User:
    id: uuid.UUID
    workspace_id: uuid.UUID
    login: str
    display_name: str
    role: Role


def authorize(request: Request) -> User:
    """Resolve the session cookie to a user and check the permission matrix.

    401 without a valid session, 403 if the role may not call this endpoint.
    FastAPI caches the result per request, so an endpoint that also asks for
    the user does not hit the database twice.
    """
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        raise HTTPException(401, "not_authenticated")
    th = _token_hash(token)
    with connect() as conn:
        row = conn.execute(
            "SELECT u.id, u.workspace_id, u.login, u.display_name, u.role,"
            " s.last_seen_at < now() - %s AS idle_expired,"
            " s.created_at < now() - %s AS absolute_expired,"
            " s.last_seen_at < now() - %s AS needs_touch"
            " FROM sessions s JOIN users u ON u.id = s.user_id"
            " WHERE s.token_hash = %s AND u.is_active",
            (IDLE_TIMEOUT, ABSOLUTE_TIMEOUT, TOUCH_INTERVAL, th),
        ).fetchone()
        if row is None:
            raise HTTPException(401, "not_authenticated")
        expired = row["idle_expired"] or row["absolute_expired"]
        if expired:
            conn.execute("DELETE FROM sessions WHERE token_hash = %s", (th,))
        elif row["needs_touch"]:
            conn.execute("UPDATE sessions SET last_seen_at = now() WHERE token_hash = %s", (th,))
    # Raised outside the connection block: an exception inside it would roll
    # back the DELETE of the expired session.
    if expired:
        raise HTTPException(401, "session_expired")
    user = User(
        id=row["id"],
        workspace_id=row["workspace_id"],
        login=row["login"],
        display_name=row["display_name"],
        role=row["role"],
    )
    endpoint = request.scope.get("endpoint")
    allowed = PERMISSIONS.get(getattr(endpoint, "__name__", ""), frozenset())
    if user.role not in allowed:
        raise HTTPException(403, "forbidden")
    return user


CurrentUser = Annotated[User, Depends(authorize)]


class Credentials(BaseModel):
    login: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=1024)


class Me(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    workspace_name: str
    login: str
    display_name: str
    role: Role


def _me(user_id: uuid.UUID) -> Me:
    with connect() as conn:
        row = conn.execute(
            "SELECT u.id, u.workspace_id, w.name AS workspace_name, u.login, u.display_name,"
            " u.role FROM users u JOIN workspaces w ON w.id = u.workspace_id WHERE u.id = %s",
            (user_id,),
        ).fetchone()
    return Me(**row)


def _set_cookie(response: Response, token: str) -> None:
    # No Max-Age: a browser-session cookie. The server enforces both timeouts.
    response.set_cookie(
        COOKIE_NAME,
        token,
        httponly=True,
        secure=get_settings().cookie_secure,
        samesite="strict",
        path="/",
    )


public_router = APIRouter(prefix="/api/auth", tags=["auth"])
router = APIRouter(prefix="/api/auth", tags=["auth"], dependencies=[Depends(authorize)])


@public_router.post("/login", response_model=Me)
def login(creds: Credentials, response: Response) -> Me:
    with connect() as conn, conn.transaction():
        user = conn.execute(
            "SELECT id, workspace_id, password_hash, is_active,"
            " locked_until > now() AS locked FROM users WHERE lower(login) = lower(%s)"
            " FOR UPDATE",
            (creds.login,),
        ).fetchone()
        if user is None or not user["is_active"]:
            _verify(_DUMMY_HASH, creds.password)
            audit.record(conn, "login_failed", workspace_id=None, actor_id=None)
            fail = HTTPException(401, "invalid_credentials")
        elif user["locked"]:
            audit.record(
                conn, "login_locked", workspace_id=user["workspace_id"], actor_id=user["id"]
            )
            fail = HTTPException(
                423, "account_locked", headers={"Retry-After": str(LOCK_DURATION.seconds)}
            )
        elif not _verify(user["password_hash"], creds.password):
            fail = HTTPException(401, "invalid_credentials")
            ws, uid = user["workspace_id"], user["id"]
            audit.record(conn, "login_failed", workspace_id=ws, actor_id=uid)
            conn.execute("INSERT INTO login_failures (user_id) VALUES (%s)", (uid,))
            failures = conn.execute(
                "SELECT count(*) AS n FROM login_failures"
                " WHERE user_id = %s AND failed_at > now() - %s",
                (uid, FAILURE_WINDOW),
            ).fetchone()["n"]
            if failures >= MAX_FAILURES:
                conn.execute(
                    "UPDATE users SET locked_until = now() + %s WHERE id = %s",
                    (LOCK_DURATION, uid),
                )
                conn.execute("DELETE FROM login_failures WHERE user_id = %s", (uid,))
                audit.record(conn, "account_locked", workspace_id=ws, actor_id=uid)
                # The attempt that triggers the lock is told so.
                fail = HTTPException(
                    423, "account_locked", headers={"Retry-After": str(LOCK_DURATION.seconds)}
                )
        else:
            fail = None
            uid = user["id"]
            if _hasher.check_needs_rehash(user["password_hash"]):
                conn.execute(
                    "UPDATE users SET password_hash = %s WHERE id = %s",
                    (hash_password(creds.password), uid),
                )
            conn.execute("DELETE FROM login_failures WHERE user_id = %s", (uid,))
            conn.execute("UPDATE users SET locked_until = NULL WHERE id = %s", (uid,))
            token = secrets.token_urlsafe(32)  # 256 bits
            conn.execute(
                "INSERT INTO sessions (token_hash, user_id) VALUES (%s, %s)",
                (_token_hash(token), uid),
            )
            audit.record(conn, "login", workspace_id=user["workspace_id"], actor_id=uid)
    # Raised after the transaction committed, so failures and locks are kept.
    if fail is not None:
        raise fail
    _set_cookie(response, token)
    return _me(uid)


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response, user: CurrentUser) -> None:
    token = request.cookies.get(COOKIE_NAME, "")
    with connect() as conn, conn.transaction():
        conn.execute("DELETE FROM sessions WHERE token_hash = %s", (_token_hash(token),))
        audit.record(conn, "logout", workspace_id=user.workspace_id, actor_id=user.id)
    response.delete_cookie(
        COOKIE_NAME, path="/", secure=get_settings().cookie_secure, httponly=True, samesite="strict"
    )


@router.get("/me", response_model=Me)
def me(user: CurrentUser) -> Me:
    return _me(user.id)


def bootstrap_admin(login_: str, password: str, workspace_name: str) -> bool:
    """Create the first workspace and its Administrator if there are no users.

    Used at start-up from ADMIN_LOGIN / ADMIN_PASSWORD so that a fresh
    installation can be signed into; there is no built-in default password
    (NFR-12). Returns True if an account was created.
    """
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(f"ADMIN_PASSWORD must have at least {MIN_PASSWORD_LENGTH} characters")
    with connect() as conn, conn.transaction():
        conn.execute("LOCK TABLE users IN SHARE ROW EXCLUSIVE MODE")
        if conn.execute("SELECT 1 FROM users LIMIT 1").fetchone():
            return False
        # Meetings uploaded before migration 003 sit in a "Default" workspace;
        # the first Administrator takes it over instead of starting an empty one.
        existing = conn.execute("SELECT id FROM workspaces ORDER BY created_at LIMIT 1").fetchone()
        ws = (
            existing["id"]
            if existing
            else conn.execute(
                "INSERT INTO workspaces (name) VALUES (%s) RETURNING id", (workspace_name,)
            ).fetchone()["id"]
        )
        uid = conn.execute(
            "INSERT INTO users (workspace_id, login, display_name, password_hash, role)"
            " VALUES (%s, %s, %s, %s, 'administrator') RETURNING id",
            (ws, login_, login_, hash_password(password)),
        ).fetchone()["id"]
        audit.record(
            conn,
            "user_created",
            workspace_id=ws,
            actor_id=None,
            object_type="user",
            object_id=uid,
            details={"role": "administrator", "bootstrap": True},
        )
    log.info("created the first administrator account")
    return True
