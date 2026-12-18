"""End-to-end smoke test of the running stack (docker compose up).

Goes through the edge proxy exactly like the browser does:
  upload a WAV -> PostgreSQL job -> worker (fake ASR + fake diarization) -> SSE "done"
  -> transcript with Speaker N labels -> /api/diagnostics.
Standard library only, so it runs on any CI runner.

    python tests/e2e/smoke.py [--base-url http://127.0.0.1:8080]
"""

import argparse
import io
import json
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


def upload(base: str, consent: bool, data: bytes) -> tuple[int, dict]:
    body, ctype = multipart({"title": "E2E smoke", "consent": str(consent).lower()}, "a.wav", data)
    req = urllib.request.Request(
        f"{base}/api/meetings", data=body, headers={"Content-Type": ctype}, method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, json.load(e)


def wait_ready(base: str, timeout_s: float = 90) -> None:
    deadline = time.monotonic() + timeout_s
    while True:
        try:
            with urllib.request.urlopen(f"{base}/api/meetings", timeout=5) as r:
                if r.status == 200:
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
    wait_ready(base)

    with urllib.request.urlopen(f"{base}/", timeout=10) as r:
        check(b'<div id="root">' in r.read(), "web UI is served by the edge proxy")

    status, body = upload(base, consent=False, data=make_wav(1))
    check(
        status == 422 and body.get("detail") == "consent_required", "upload without consent → 422"
    )

    status, body = upload(base, consent=True, data=b"not audio at all")
    check(status == 415, "non-audio content → 415")

    status, body = upload(base, consent=True, data=make_wav(12))
    check(status == 201 and body["status"] == "queued", "upload with consent → 201 queued")
    mid = body["id"]

    statuses = []
    with urllib.request.urlopen(f"{base}/api/meetings/{mid}/events", timeout=60) as r:
        for raw in r:
            line = raw.decode().strip()
            if line.startswith("data:"):
                statuses.append(json.loads(line[5:])["status"])
                if statuses[-1] in ("done", "failed"):
                    break
    check(statuses[-1] == "done", f"SSE stream reached done ({' → '.join(statuses)})")

    with urllib.request.urlopen(f"{base}/api/meetings/{mid}", timeout=10) as r:
        detail = json.load(r)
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

    with urllib.request.urlopen(f"{base}/api/diagnostics", timeout=10) as r:
        diag = json.load(r)
    live = [w for w in diag["workers"] if not w["stale"]]
    check(
        bool(live) and live[0]["engines"]["diarization"]["status"] == "ok",
        "diagnostics: a live worker reports its engines",
    )
    check("password" not in json.dumps(diag).lower(), "diagnostics contain no secrets")
    print("E2E smoke test passed")


if __name__ == "__main__":
    main()
