"""API-12: audit log viewer for Auditors and Administrators (FR-18)."""

import uuid
from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from app.auth import User, authorize
from app.db import connect


class AuditEvent(BaseModel):
    id: int
    at: datetime
    actor_id: uuid.UUID | None
    actor_login: str | None
    action: str
    object_type: str | None
    object_id: str | None
    details: dict


router = APIRouter(prefix="/api/audit", tags=["audit"], dependencies=[Depends(authorize)])


@router.get("", response_model=list[AuditEvent])
def list_audit(
    user: Annotated[User, Depends(authorize)],
    action: str | None = None,
    actor_id: uuid.UUID | None = None,
    since: datetime | None = None,
    until: datetime | None = None,
    limit: Annotated[int, Query(ge=1, le=1000)] = 200,
) -> list[AuditEvent]:
    """Events of the caller's workspace, newest first, filtered by action,
    actor and time. Defaults to the last 30 days (FR-18)."""
    where = ["a.workspace_id = %s"]
    args: list[Any] = [user.workspace_id]
    if action:
        where.append("a.action = %s")
        args.append(action)
    if actor_id:
        where.append("a.actor_id = %s")
        args.append(actor_id)
    if since:
        where.append("a.at >= %s")
        args.append(since)
    else:
        where.append("a.at >= now() - interval '30 days'")
    if until:
        where.append("a.at < %s")
        args.append(until)
    args.append(limit)
    with connect() as conn:
        rows = conn.execute(
            "SELECT a.id, a.at, a.actor_id, u.login AS actor_login, a.action,"
            " a.object_type, a.object_id, a.details"
            " FROM audit_log a LEFT JOIN users u ON u.id = a.actor_id"
            f" WHERE {' AND '.join(where)} ORDER BY a.at DESC, a.id DESC LIMIT %s",
            args,
        ).fetchall()
    return [AuditEvent(**r) for r in rows]
