"""API-03: users and roles inside the Administrator's workspace (FR-15, FR-16).

Changing a user's role, password or active flag ends all of that user's
sessions, so the change is effective immediately (ADR-001).
"""

import uuid
from datetime import datetime
from typing import Annotated

import psycopg
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app import audit
from app.auth import MIN_PASSWORD_LENGTH, CurrentUser, authorize, hash_password
from app.db import connect
from app.permissions import Role

router = APIRouter(prefix="/api/users", tags=["users"], dependencies=[Depends(authorize)])

_COLS = "id, login, display_name, role, is_active, locked_until > now() AS locked, created_at"

Login = Annotated[str, Field(pattern=r"^[A-Za-z0-9._@-]{3,64}$")]
Password = Annotated[str, Field(min_length=MIN_PASSWORD_LENGTH, max_length=1024)]
DisplayName = Annotated[str, Field(min_length=1, max_length=200)]


class UserOut(BaseModel):
    id: uuid.UUID
    login: str
    display_name: str
    role: Role
    is_active: bool
    locked: bool
    created_at: datetime


class UserCreate(BaseModel):
    login: Login
    display_name: DisplayName
    password: Password
    role: Role


class UserUpdate(BaseModel):
    display_name: DisplayName | None = None
    password: Password | None = None
    role: Role | None = None
    is_active: bool | None = None
    # Clears a lockout before it expires (NFR-08).
    unlock: bool | None = None


def _out(row: dict) -> UserOut:
    return UserOut(**{**row, "locked": bool(row["locked"])})


@router.get("", response_model=list[UserOut])
def list_users(user: CurrentUser) -> list[UserOut]:
    with connect() as conn:
        rows = conn.execute(
            f"SELECT {_COLS} FROM users WHERE workspace_id = %s ORDER BY lower(login)",
            (user.workspace_id,),
        ).fetchall()
    return [_out(r) for r in rows]


@router.post("", status_code=201, response_model=UserOut)
def create_user(body: UserCreate, user: CurrentUser) -> UserOut:
    try:
        with connect() as conn, conn.transaction():
            row = conn.execute(
                "INSERT INTO users (workspace_id, login, display_name, password_hash, role)"
                f" VALUES (%s, %s, %s, %s, %s) RETURNING {_COLS}",
                (
                    user.workspace_id,
                    body.login,
                    body.display_name.strip(),
                    hash_password(body.password),
                    body.role,
                ),
            ).fetchone()
            audit.record(
                conn,
                "user_created",
                workspace_id=user.workspace_id,
                actor_id=user.id,
                object_type="user",
                object_id=row["id"],
                details={"role": body.role},
            )
    except psycopg.errors.UniqueViolation as exc:
        raise HTTPException(409, "login_taken") from exc
    return _out(row)


@router.patch("/{user_id}", response_model=UserOut)
def update_user(user_id: uuid.UUID, body: UserUpdate, user: CurrentUser) -> UserOut:
    changes = body.model_dump(exclude_none=True)
    if user_id == user.id and ({"role", "is_active"} & changes.keys()):
        # Keeps at least the acting Administrator in place.
        raise HTTPException(409, "cannot_change_own_role_or_status")
    sets: list[str] = []
    args: list = []
    if "display_name" in changes:
        sets.append("display_name = %s")
        args.append(body.display_name.strip())
    if "password" in changes:
        sets.append("password_hash = %s")
        args.append(hash_password(body.password))
    if "role" in changes:
        sets.append("role = %s")
        args.append(body.role)
    if "is_active" in changes:
        sets.append("is_active = %s")
        args.append(body.is_active)
    if changes.get("unlock"):
        sets.append("locked_until = NULL")
    sets.append("updated_at = now()")
    with connect() as conn, conn.transaction():
        row = conn.execute(
            f"UPDATE users SET {', '.join(sets)} WHERE id = %s AND workspace_id = %s"
            f" RETURNING {_COLS}",
            (*args, user_id, user.workspace_id),
        ).fetchone()
        if row is None:
            raise HTTPException(404, "user_not_found")
        if {"password", "role", "is_active"} & changes.keys():
            conn.execute("DELETE FROM sessions WHERE user_id = %s", (user_id,))
        details: dict = {"fields": sorted(changes)}
        if "role" in changes:
            details["role"] = body.role
        audit.record(
            conn,
            "user_updated",
            workspace_id=user.workspace_id,
            actor_id=user.id,
            object_type="user",
            object_id=user_id,
            details=details,
        )
    return _out(row)
