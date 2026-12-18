"""End-to-end smoke test of the running stack (docker compose up).

Goes through the edge proxy exactly like the browser does:
  sign in as the bootstrap Administrator -> create a Member and a Viewer
  -> Member uploads a WAV -> PostgreSQL job -> worker (fake ASR + fake diarization)
  -> SSE "done" -> transcript with Speaker N labels -> Viewer reads but cannot upload
  -> /api/diagnostics and the audit log as Administrator -> sign-out.
Standard library only, so it runs on any CI runner.

    ADMIN_PASSWORD=... python tests/e2e/smoke.py [--base-url http://127.0.0.1:8080]
"""

import argparse
import io
import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid
import wave


def make_wav(seconds: float = 12.0, rate: int = 16000) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b"\x00\x00" * int(seconds * rate))
    return buf.getvalue()


def multipart(fields: dict[str, str], filename: str, data: bytes) -> tuple[bytes, str]:
    boundary = uuid.uuid4().hex
    out = io.BytesIO()
    for k, v in fields.items():
        out.write(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n'.encode())
        out.write(v.encode() + b"\r\n")
    out.write(
        f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{filename}"\r\n'
        "Content-Type: application/octet-stream\r\n\r\n".encode()
    )
    out.write(data + f"\r\n--{boundary}--\r\n".encode())
    return out.getvalue(), f"multipart/form-data; boundary={boundary}"


CSRF = {"X-CSRF-Protection": "1"}


class Session:
    """A browser stand-in: keeps the session cookie and sends the CSRF header."""

    def __init__(self, base: str) -> None:
        self.base = base
        self.cookie: str | None = None
        self.set_cookie_header = ""

    def request(
        self,
        method: str,
        path: str,
        body: bytes | None = None,
        ctype: str | None = None,
        csrf: bool = True,
    ) -> tuple[int, dict | None]:
        headers = dict(CSRF) if csrf else {}
        if ctype:
            headers["Content-Type"] = ctype
        if self.cookie:
            headers["Cookie"] = self.cookie
        req = urllib.request.Request(self.base + path, data=body, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                if sc := r.headers.get("Set-Cookie"):
                    self.set_cookie_header = sc
                    self.cookie = sc.split(";", 1)[0]
                raw = r.read()
                return r.status, json.loads(raw) if raw else None
        except urllib.error.HTTPError as e:
            raw = e.read()
            return e.code, json.loads(raw) if raw else None

    def json(self, method: str, path: str, payload: dict | None = None):
        body = None if payload is None else json.dumps(payload).encode()
        return self.request(method, path, body, "application/json" if body else None)

    def login(self, login: str, password: str) -> tuple[int, dict | None]:
        return self.json("POST", "/api/auth/login", {"login": login, "password": password})

    def upload(self, consent: bool, data: bytes, csrf: bool = True) -> tuple[int, dict | None]:
        body, ctype = multipart(
            {"title": "E2E smoke", "consent": str(consent).lower()}, "a.wav", data
        )
        return self.request("POST", "/api/meetings", body, ctype, csrf=csrf)

    def open_stream(self, path: str):
        headers = {"Cookie": self.cookie} if self.cookie else {}
        return urllib.request.urlopen(
            urllib.request.Request(self.base + path, headers=headers), timeout=60
        )


def wait_ready(base: str, timeout_s: float = 90) -> None:
    """The API is up when it answers /api/auth/me (401 without a session)."""
    deadline = time.monotonic() + timeout_s
    while True:
        try:
            urllib.request.urlopen(f"{base}/api/auth/me", timeout=5)
            return
        except urllib.error.HTTPError as e:
            if e.code == 401:
                return
        except OSError:
            pass
        if time.monotonic() > deadline:
            sys.exit("stack did not become ready")
        time.sleep(2)


def check(cond: bool, msg: str) -> None:
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        sys.exit(1)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--base-url", default="http://127.0.0.1:8080")
    base = p.parse_args().base_url.rstrip("/")
    admin_login = os.environ.get("ADMIN_LOGIN", "admin")
    admin_password = os.environ.get("ADMIN_PASSWORD") or sys.exit("set ADMIN_PASSWORD")
    wait_ready(base)

    with urllib.request.urlopen(f"{base}/", timeout=10) as r:
        check(b'<div id="root">' in r.read(), "web UI is served by the edge proxy")

    anon = Session(base)
    status, _ = anon.request("GET", "/api/meetings")
    check(status == 401, "no session → 401 (FR-14)")
    status, body = anon.login(admin_login, "wrong-password-123")
    check(status == 401 and body["detail"] == "invalid_credentials", "wrong password → 401")

    admin = Session(base)
    status, me = admin.login(admin_login, admin_password)
    check(status == 200 and me["role"] == "administrator", "bootstrap Administrator signs in")
    flags = admin.set_cookie_header.lower()
    check(
        all(f in flags for f in ("httponly", "secure", "samesite=strict")),
        "session cookie is HttpOnly, Secure, SameSite=Strict (NFR-12)",
    )

    suffix = uuid.uuid4().hex[:6]
    password = f"smoke-{uuid.uuid4().hex}"
    for role in ("member", "viewer"):
        status, _ = admin.json(
            "POST",
            "/api/users",
            {
                "login": f"smoke.{role}.{suffix}",
                "display_name": role,
                "password": password,
                "role": role,
            },
        )
        check(status == 201, f"Administrator creates a {role}")
    member, viewer = Session(base), Session(base)
    check(member.login(f"smoke.member.{suffix}", password)[0] == 200, "Member signs in")
    check(viewer.login(f"smoke.viewer.{suffix}", password)[0] == 200, "Viewer signs in")

    status, body = member.upload(consent=True, data=make_wav(1), csrf=False)
    check(status == 403 and body["detail"] == "csrf_header_missing", "no CSRF header → 403")

    status, body = member.upload(consent=False, data=make_wav(1))
    check(
        status == 422 and body.get("detail") == "consent_required", "upload without consent → 422"
    )

    status, body = member.upload(consent=True, data=b"not audio at all")
    check(status == 415, "non-audio content → 415")

    status, body = member.upload(consent=True, data=make_wav(12))
    check(status == 201 and body["status"] == "queued", "upload with consent → 201 queued")
    mid = body["id"]

    statuses = []
    with member.open_stream(f"/api/meetings/{mid}/events") as r:
        for raw in r:
            line = raw.decode().strip()
            if line.startswith("data:"):
                statuses.append(json.loads(line[5:])["status"])
                if statuses[-1] in ("done", "failed"):
                    break
    check(statuses[-1] == "done", f"SSE stream reached done ({' → '.join(statuses)})")

    status, detail = viewer.request("GET", f"/api/meetings/{mid}")
    check(status == 200, "Viewer of the same workspace reads the meeting")
    segs = detail["segments"]
    check(len(segs) == 3 and segs[-1]["end_ms"] == 12000, "transcript has 3 segments over 12 s")
    check(
        [s["speaker"] for s in segs] == ["Speaker 1", "Speaker 2", "Speaker 2"],
        "diarization (fake) relabelled segments by overlap as Speaker N",
    )
    check(
        {s["speaker_source"] for s in segs} == {"diarization"}
        and (detail["asr_status"], detail["diarization_status"]) == ("done", "done"),
        "stage statuses: asr done, diarization done",
    )
    status, _ = viewer.upload(consent=True, data=make_wav(1))
    check(status == 403, "Viewer cannot upload → 403 (FR-15)")
    status, _ = admin.request("GET", f"/api/meetings/{mid}")
    check(status == 403, "Administrator does not read meeting content → 403")

    status, diag = admin.request("GET", "/api/diagnostics")
    live = [w for w in diag["workers"] if not w["stale"]]
    check(
        bool(live) and live[0]["engines"]["diarization"]["status"] == "ok",
        "diagnostics: a live worker reports its engines",
    )
    check("password" not in json.dumps(diag).lower(), "diagnostics contain no secrets")
    check(member.request("GET", "/api/diagnostics")[0] == 403, "Member cannot see diagnostics")

    status, events = admin.request("GET", "/api/audit?action=meeting_uploaded")
    check(
        status == 200 and any(e["object_id"] == mid for e in events),
        "audit log has the upload event",
    )
    check("E2E smoke" not in json.dumps(events), "audit log holds no meeting content")

    check(member.request("POST", "/api/auth/logout")[0] == 204, "Member signs out")
    check(member.request("GET", "/api/auth/me")[0] == 401, "the old session no longer works")
    print("E2E smoke test passed")


if __name__ == "__main__":
    main()
