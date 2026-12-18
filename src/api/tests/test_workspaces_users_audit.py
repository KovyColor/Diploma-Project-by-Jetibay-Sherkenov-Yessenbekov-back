"""IT-05 workspace isolation (FR-16), user management (API-03), consent
record (FR-02), upload rate limit (NFR-08) and the append-only audit log
(IT-09, FR-18, NFR-04)."""

import psycopg
import pytest

from .conftest import PASSWORD, insert_workspace, make_wav


def _upload(c, title: str = "Планёрка"):
    return c.post(
        "/api/meetings",
        data={"title": title, "consent": "true"},
        files={"file": ("m.wav", make_wav(1), "audio/wav")},
    )


def test_other_workspace_meeting_is_404(as_role, db) -> None:
    a = as_role("member")
    other = insert_workspace(db, "Workspace B")
    b = as_role("viewer", ws=other)
    mid = _upload(a).json()["id"]

    assert a.get(f"/api/meetings/{mid}").status_code == 200
    # Same answer as for a meeting that does not exist: no hint that it exists.
    r = b.get(f"/api/meetings/{mid}")
    assert r.status_code == 404 and r.json()["detail"] == "meeting_not_found"
    assert b.get(f"/api/meetings/{mid}/events").status_code == 404
    assert b.get("/api/meetings").json() == []
    assert [m["id"] for m in a.get("/api/meetings").json()] == [mid]


def test_upload_records_consent_owner_and_audit_event(member, db) -> None:
    mid = _upload(member, title="Секретная тема").json()["id"]
    row = db.execute(
        "SELECT m.created_by, c.user_id, c.text_version FROM meetings m"
        " JOIN consents c ON c.meeting_id = m.id WHERE m.id = %s",
        (mid,),
    ).fetchone()
    assert row[0] == row[1] == member.user["id"] and row[2] == "2026-12-v1"
    (details,) = db.execute(
        "SELECT details FROM audit_log WHERE action = 'meeting_uploaded' AND object_id = %s",
        (mid,),
    ).fetchone()
    assert details["media_format"] == "wav"
    # No meeting content in the audit log.
    dump = str(db.execute("SELECT * FROM audit_log").fetchall())
    assert "Секретная тема" not in dump and "m.wav" not in dump and PASSWORD not in dump


def test_upload_rate_limit(member, monkeypatch) -> None:
    monkeypatch.setenv("UPLOADS_PER_HOUR", "2")
    assert _upload(member).status_code == 201
    assert _upload(member).status_code == 201
    r = _upload(member)
    assert r.status_code == 429 and r.json()["detail"] == "too_many_uploads"


def test_admin_manages_users_in_own_workspace(admin, as_role, client, db) -> None:
    body = {
        "login": "a.secretary",
        "display_name": "Secretary",
        "password": PASSWORD,
        "role": "member",
    }
    r = admin.post("/api/users", json=body)
    assert r.status_code == 201, r.text
    uid = r.json()["id"]
    assert admin.post("/api/users", json={**body, "login": "A.Secretary"}).status_code == 409
    short = admin.post("/api/users", json={**body, "login": "x.y", "password": "short"})
    assert short.status_code == 422

    # The new user signs in; a role change ends that session immediately.
    r = client.post("/api/auth/login", json={"login": "a.secretary", "password": PASSWORD})
    assert r.status_code == 200
    assert admin.patch(f"/api/users/{uid}", json={"role": "viewer"}).json()["role"] == "viewer"
    assert client.get("/api/auth/me").status_code == 401

    # Deactivated users cannot sign in.
    admin.patch(f"/api/users/{uid}", json={"is_active": False})
    r = client.post("/api/auth/login", json={"login": "a.secretary", "password": PASSWORD})
    assert r.status_code == 401

    # An Administrator of another workspace does not see or change this user.
    other_admin = as_role("administrator", ws=insert_workspace(db, "Workspace B"))
    assert uid not in [u["id"] for u in other_admin.get("/api/users").json()]
    assert other_admin.patch(f"/api/users/{uid}", json={"role": "member"}).status_code == 404

    # The acting Administrator cannot demote or deactivate themselves.
    me = admin.user["id"]
    r = admin.patch(f"/api/users/{me}", json={"role": "viewer"})
    assert r.status_code == 409


def test_admin_can_unlock_an_account(admin, client, make_user, db) -> None:
    u = make_user("member")
    for _ in range(5):
        client.post("/api/auth/login", json={"login": u["login"], "password": "wrong-password"})
    assert [x["locked"] for x in admin.get("/api/users").json() if x["id"] == str(u["id"])] == [
        True
    ]
    admin.patch(f"/api/users/{u['id']}", json={"unlock": True})
    r = client.post("/api/auth/login", json={"login": u["login"], "password": PASSWORD})
    assert r.status_code == 200


def test_audit_log_is_append_only(member, db) -> None:
    _upload(member)
    for sql in (
        "UPDATE audit_log SET action = 'x'",
        "DELETE FROM audit_log",
        "TRUNCATE audit_log",
    ):
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            db.execute(sql)


def test_audit_viewer_filters_and_isolates(as_role, db) -> None:
    auditor = as_role("auditor")
    m = as_role("member")
    _upload(m)
    outsider = as_role("member", ws=insert_workspace(db, "Workspace B"))
    _upload(outsider)

    events = auditor.get("/api/audit").json()
    actions = {e["action"] for e in events}
    assert {"login", "meeting_uploaded"} <= actions
    # Events of another workspace are not shown.
    assert str(outsider.user["id"]) not in {e["actor_id"] for e in events}

    only = auditor.get("/api/audit", params={"action": "meeting_uploaded"}).json()
    assert [e["actor_login"] for e in only] == [m.user["login"]]
    by_actor = auditor.get("/api/audit", params={"actor_id": str(m.user["id"])}).json()
    assert {e["action"] for e in by_actor} == {"login", "meeting_uploaded"}
    future = auditor.get("/api/audit", params={"since": "2999-01-01T00:00:00Z"}).json()
    assert future == []
