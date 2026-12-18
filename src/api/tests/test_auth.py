"""IT-04 (permission matrix, 401 without a session) and SEC-03 (lockout,
password hashing, cookie flags, session expiry). FR-14, FR-15, NFR-08, NFR-12."""

import re

import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from app.permissions import PERMISSIONS, PUBLIC, ROLES

from .conftest import CLIENT_KW, PASSWORD, make_wav

ZERO = "00000000-0000-0000-0000-000000000000"


def _walk(routes):
    # FastAPI >= 0.16x keeps included routers as nested objects.
    for r in routes:
        if isinstance(r, APIRoute):
            yield r
        elif hasattr(r, "original_router"):
            yield from _walk(r.original_router.routes)


def _api_routes() -> list[APIRoute]:
    from app.main import app

    return list(_walk(app.routes))


def _call(c: TestClient, method: str, path: str):
    """Call an endpoint with a placeholder ID and a minimal valid body."""
    path = re.sub(r"\{[^}]+\}", ZERO, path)
    if method == "POST" and path == "/api/meetings":
        return c.post(
            path,
            data={"title": "t", "consent": "true"},
            files={"file": ("a.wav", make_wav(1), "audio/wav")},
        )
    if method == "POST" and path == "/api/users":
        body = {"login": "new.user", "display_name": "N", "password": PASSWORD, "role": "viewer"}
        return c.post(path, json=body)
    if method == "PATCH":
        return c.patch(path, json={"display_name": "x"})
    if method == "GET" and path.endswith("/events"):
        with c.stream("GET", path) as r:
            return r
    return c.request(method, path)


def test_every_endpoint_is_in_the_matrix_or_public() -> None:
    names = {r.endpoint.__name__ for r in _api_routes()}
    assert names - PUBLIC == set(PERMISSIONS), "add the endpoint to app/permissions.py"


def test_protected_endpoints_need_a_session(client) -> None:
    for route in _api_routes():
        if route.endpoint.__name__ in PUBLIC:
            continue
        for method in route.methods:
            r = _call(client, method, route.path)
            assert r.status_code == 401, (method, route.path, r.status_code)


@pytest.mark.parametrize("role", ROLES)
def test_permission_matrix(as_role, role: str) -> None:
    """Every role × endpoint pair: 403 when not allowed, anything else when allowed."""
    c = as_role(role)
    for route in _api_routes():
        name = route.endpoint.__name__
        if name in PUBLIC or name == "logout":
            continue  # logout is checked separately: it would end the session
        for method in route.methods:
            r = _call(c, method, route.path)
            allowed = role in PERMISSIONS[name]
            assert (r.status_code != 403) == allowed, (role, method, route.path, r.status_code)
            assert r.status_code != 401


def test_login_sets_a_protected_cookie_and_me_works(client, make_user) -> None:
    u = make_user("viewer")
    r = client.post("/api/auth/login", json={"login": u["login"].upper(), "password": PASSWORD})
    assert r.status_code == 200
    assert r.json()["role"] == "viewer" and r.json()["workspace_name"] == "Workspace A"
    cookie = r.headers["set-cookie"].lower()
    for flag in ("httponly", "secure", "samesite=strict", "path=/"):
        assert flag in cookie
    assert client.get("/api/auth/me").json()["login"] == u["login"]


def test_password_is_stored_with_argon2id_and_session_token_is_hashed(client, db, make_user):
    u = make_user("member")
    client.post("/api/auth/login", json={"login": u["login"], "password": PASSWORD})
    (h,) = db.execute("SELECT password_hash FROM users WHERE id = %s", (u["id"],)).fetchone()
    assert h.startswith("$argon2id$v=19$m=65536,t=3,p=4$")
    token = client.cookies["session"]
    (stored,) = db.execute("SELECT token_hash FROM sessions").fetchone()
    assert len(stored) == 32 and token.encode() not in bytes(stored)


def test_wrong_password_and_unknown_login_look_the_same(client, make_user) -> None:
    u = make_user("member")
    a = client.post("/api/auth/login", json={"login": u["login"], "password": "wrong-password"})
    b = client.post("/api/auth/login", json={"login": "nobody", "password": "wrong-password"})
    assert a.status_code == b.status_code == 401
    assert a.json() == b.json() == {"detail": "invalid_credentials"}
    assert "set-cookie" not in a.headers


def test_lockout_after_five_failures(client, db, make_user) -> None:
    u = make_user("member")
    bad = {"login": u["login"], "password": "wrong-password"}
    codes = [client.post("/api/auth/login", json=bad).status_code for _ in range(5)]
    assert codes == [401, 401, 401, 401, 423]
    # Even the right password is refused while the account is locked.
    r = client.post("/api/auth/login", json={"login": u["login"], "password": PASSWORD})
    assert r.status_code == 423 and r.headers["retry-after"] == "900"
    actions = [a for (a,) in db.execute("SELECT action FROM audit_log ORDER BY id")]
    assert actions.count("login_failed") == 5 and "account_locked" in actions
    # After the lock expires, the right password works and the counter starts again.
    db.execute("UPDATE users SET locked_until = now() - interval '1 second'")
    r = client.post("/api/auth/login", json={"login": u["login"], "password": PASSWORD})
    assert r.status_code == 200
    assert db.execute("SELECT count(*) FROM login_failures").fetchone() == (0,)


def test_failures_outside_the_window_do_not_count(client, db, make_user) -> None:
    u = make_user("member")
    bad = {"login": u["login"], "password": "wrong-password"}
    for _ in range(4):
        client.post("/api/auth/login", json=bad)
    db.execute("UPDATE login_failures SET failed_at = now() - interval '16 minutes'")
    assert client.post("/api/auth/login", json=bad).status_code == 401


def test_logout_invalidates_the_session_on_the_server(as_role, db) -> None:
    c = as_role("viewer")
    token = c.cookies["session"]
    assert c.post("/api/auth/logout").status_code == 204
    # Replaying the old cookie does not work: the session is gone server-side.
    replay = TestClient(c.app, **CLIENT_KW)
    replay.cookies.set("session", token)
    assert replay.get("/api/auth/me").status_code == 401
    assert db.execute("SELECT count(*) FROM sessions").fetchone() == (0,)


@pytest.mark.parametrize(
    ("column", "age", "expired"),
    [
        ("last_seen_at", "7 hours 59 minutes", False),
        ("last_seen_at", "8 hours 1 minute", True),
        ("created_at", "7 days 1 minute", True),
    ],
)
def test_session_timeouts(as_role, db, column: str, age: str, expired: bool) -> None:
    c = as_role("viewer")
    db.execute(f"UPDATE sessions SET {column} = now() - interval '{age}'")
    r = c.get("/api/auth/me")
    if expired:
        assert r.status_code == 401 and r.json()["detail"] == "session_expired"
        assert db.execute("SELECT count(*) FROM sessions").fetchone() == (0,)
    else:
        assert r.status_code == 200


def test_state_changing_requests_need_the_csrf_header(as_role) -> None:
    c = as_role("member")
    del c.headers["X-CSRF-Protection"]
    r = c.post(
        "/api/meetings",
        data={"title": "t", "consent": "true"},
        files={"file": ("a.wav", make_wav(1), "audio/wav")},
    )
    assert r.status_code == 403 and r.json()["detail"] == "csrf_header_missing"
    assert c.get("/api/meetings").status_code == 200  # reads do not need it


def test_bootstrap_admin_runs_once(client, db, monkeypatch) -> None:
    from app.auth import bootstrap_admin

    assert bootstrap_admin("root", PASSWORD, "AITU") is True
    assert bootstrap_admin("root2", PASSWORD, "AITU") is False
    rows = db.execute(
        "SELECT u.login, u.role, w.name FROM users u JOIN workspaces w ON w.id = u.workspace_id"
    ).fetchall()
    assert rows == [("root", "administrator", "AITU")]
    with pytest.raises(ValueError):
        bootstrap_admin("x", "short", "AITU")
