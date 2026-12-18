"""API-12: append-only audit log (FR-18, NFR-04).

Events carry actor, action, object and time. ``details`` holds only codes and
numbers (role names, field names, sizes), never meeting content, titles,
file names, transcript text or passwords. UPDATE, DELETE and TRUNCATE on the
table are rejected by a database trigger (migration 003).
"""

import uuid
from typing import Any

import psycopg
from psycopg.types.json import Jsonb


def record(
    conn: psycopg.Connection,
    action: str,
    *,
    workspace_id: uuid.UUID | None,
    actor_id: uuid.UUID | None,
    object_type: str | None = None,
    object_id: Any = None,
    details: dict[str, Any] | None = None,
) -> None:
    conn.execute(
        "INSERT INTO audit_log (workspace_id, actor_id, action, object_type, object_id, details)"
        " VALUES (%s, %s, %s, %s, %s, %s)",
        (
            workspace_id,
            actor_id,
            action,
            object_type,
            None if object_id is None else str(object_id),
            Jsonb(details or {}),
        ),
    )
