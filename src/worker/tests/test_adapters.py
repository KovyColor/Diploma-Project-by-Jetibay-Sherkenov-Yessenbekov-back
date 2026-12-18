"""HTTP adapters against a local stub server (no network, no models)."""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from worker.adapters.diarization_http import HttpDiarizer
from worker.adapters.http import redact_url
from worker.adapters.llm import OpenAICompatibleLLM
from worker.ports import EngineError


class Stub:
    """Routes (method, path) -> list of (status, body) answered in order."""

    def __init__(self) -> None:
        self.routes: dict[tuple[str, str], list[tuple[int, object]]] = {}
        self.requests: list[tuple[str, str, dict, object]] = []

    def on(self, method: str, path: str, *answers: tuple[int, object]) -> None:
        self.routes[(method, path)] = list(answers)


@pytest.fixture()
def stub():
    state = Stub()

    class Handler(BaseHTTPRequestHandler):
        def _answer(self) -> None:
            length = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(length)) if length else None
            state.requests.append((self.command, self.path, dict(self.headers), body))
            answers = state.routes.get((self.command, self.path)) or [(404, {"detail": "nope"})]
            status, payload = answers.pop(0) if len(answers) > 1 else answers[0]
            raw = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        do_GET = do_POST = _answer

        def log_message(self, *args) -> None:
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    state.url = f"http://127.0.0.1:{server.server_port}"
    yield state
    server.shutdown()


def test_redact_url_drops_credentials_and_path() -> None:
    assert redact_url("http://user:pw@llm:11434/v1?key=x") == "http://llm:11434"
    assert redact_url("") == ""


def test_diarizer_sends_relative_path_and_parses_turns(stub) -> None:
    stub.on(
        "POST",
        "/diarize",
        (
            200,
            {
                "model": "community-1",
                "segments": [
                    {"start_ms": 0, "end_ms": 1500, "speaker": "SPEAKER_00"},
                    {"start_ms": 1500, "end_ms": 4000, "speaker": "SPEAKER_01"},
                ],
            },
        ),
    )
    d = HttpDiarizer(stub.url, max_speakers=4).diarize(Path("/x/ab/c.wav"), "ab/c.wav")
    assert [(t.start_ms, t.speaker) for t in d.turns] == [(0, "SPEAKER_00"), (1500, "SPEAKER_01")]
    assert d.model == "community-1"
    assert stub.requests[0][3] == {"path": "ab/c.wav", "max_speakers": 4}


def test_diarizer_error_codes(stub) -> None:
    stub.on("POST", "/diarize", (503, {"detail": "model_not_loaded"}))
    with pytest.raises(EngineError) as err:
        HttpDiarizer(stub.url).diarize(Path("a"), "a")
    assert err.value.code == "diarization_model_not_loaded" and err.value.transient

    # Free text from the server never becomes an error code.
    stub.on("POST", "/diarize", (422, {"detail": "ffmpeg: Секретная фраза в логе"}))
    with pytest.raises(EngineError) as err:
        HttpDiarizer(stub.url).diarize(Path("a"), "a")
    assert err.value.code == "diarization_http_422" and not err.value.transient


def test_diarizer_unreachable_is_transient() -> None:
    with pytest.raises(EngineError) as err:
        HttpDiarizer("http://127.0.0.1:9", timeout_s=2).diarize(Path("a"), "a")
    assert err.value.code == "diarization_unreachable" and err.value.transient


def test_diarizer_health(stub) -> None:
    stub.on("GET", "/healthz", (200, {"configured": False, "status": "missing_model"}))
    assert HttpDiarizer(stub.url).health() == "missing_model"
    stub.on("GET", "/healthz", (200, {"configured": True, "model": "m"}))
    assert HttpDiarizer(stub.url).health() == "ok"


def test_llm_chat_with_json_schema_and_retry(stub) -> None:
    stub.on(
        "POST",
        "/v1/chat/completions",
        (503, {"error": {"message": "loading"}}),
        (200, {"choices": [{"message": {"content": ' {"items": []} '}}]}),
    )
    llm = OpenAICompatibleLLM(stub.url, "qwen3:8b")
    answer = llm.chat([{"role": "user", "content": "hi"}], json_schema={"type": "object"})
    assert answer == '{"items": []}'
    assert len(stub.requests) == 2  # 503 was retried
    _, _, headers, body = stub.requests[-1]
    assert body["response_format"]["type"] == "json_schema"
    assert "Authorization" not in headers  # Ollama needs no key


def test_llm_client_error_is_not_retried(stub) -> None:
    stub.on("POST", "/v1/chat/completions", (400, {"error": {"message": "bad"}}))
    with pytest.raises(EngineError) as err:
        OpenAICompatibleLLM(stub.url, "m", api_key="k").chat([{"role": "user", "content": "x"}])
    assert err.value.code == "llm_http_400" and len(stub.requests) == 1
    assert stub.requests[0][2]["Authorization"] == "Bearer k"


def test_llm_not_configured_and_health(stub) -> None:
    assert OpenAICompatibleLLM("", "").health() == "not_configured"
    with pytest.raises(EngineError):
        OpenAICompatibleLLM("", "").chat([{"role": "user", "content": "x"}])
    stub.on("GET", "/v1/models", (200, {"data": [{"id": "qwen3:8b"}]}))
    assert OpenAICompatibleLLM(stub.url, "qwen3:8b").health() == "ok"
    assert OpenAICompatibleLLM(stub.url, "llama").health() == "llm_model_missing"
