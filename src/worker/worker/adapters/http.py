"""Small JSON-over-HTTP helper for the adapters (standard library only).

Errors become EngineError with a machine-readable code. Response bodies are
never copied into the code: they may echo transcript text (SR1-10, remark e).
Retry rule from AlemLive's LLM client: 429 and 5xx are transient, 4xx are not.
"""

import json
import time
import urllib.error
import urllib.request
from typing import Any
from urllib.parse import urlsplit

from worker.ports import EngineError

MAX_RESPONSE_BYTES = 2 << 20


def redact_url(url: str) -> str:
    """scheme://host:port only: no user info, path, query or fragment."""
    parts = urlsplit(url)
    if not parts.hostname:
        return ""
    port = f":{parts.port}" if parts.port else ""
    return f"{parts.scheme}://{parts.hostname}{port}"


def request_json(
    method: str,
    url: str,
    payload: Any | None = None,
    *,
    prefix: str,
    timeout_s: float,
    headers: dict[str, str] | None = None,
    attempts: int = 1,
) -> Any:
    body = json.dumps(payload).encode() if payload is not None else None
    hdrs = {"Accept": "application/json", **(headers or {})}
    if body is not None:
        hdrs["Content-Type"] = "application/json"
    for attempt in range(1, attempts + 1):
        try:
            req = urllib.request.Request(url, data=body, headers=hdrs, method=method)
            with urllib.request.urlopen(req, timeout=timeout_s) as r:
                raw = r.read(MAX_RESPONSE_BYTES + 1)
            if len(raw) > MAX_RESPONSE_BYTES:
                raise EngineError(f"{prefix}_response_too_large")
            try:
                return json.loads(raw) if raw else None
            except ValueError as exc:
                raise EngineError(f"{prefix}_bad_response") from exc
        except urllib.error.HTTPError as exc:
            transient = exc.code == 429 or exc.code >= 500
            err = EngineError(f"{prefix}_http_{exc.code}", transient=transient)
            detail = _detail_code(exc)
            if detail:
                err = EngineError(f"{prefix}_{detail}", transient=transient)
        except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
            err = EngineError(f"{prefix}_unreachable", transient=True)
            err.__cause__ = exc
        if not err.transient or attempt == attempts:
            raise err
        time.sleep(0.25 * attempt * attempt)
    raise AssertionError("unreachable")


def _detail_code(exc: urllib.error.HTTPError) -> str | None:
    """Our own services answer {"detail": "<code>"}; accept only short
    snake_case codes so free text from a server never reaches the database."""
    try:
        detail = json.loads(exc.read(4096)).get("detail")
    except (ValueError, AttributeError, OSError):
        return None
    if isinstance(detail, str) and len(detail) <= 40 and detail.replace("_", "").isalnum():
        return detail.lower()
    return None
