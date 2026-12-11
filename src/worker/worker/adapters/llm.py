"""WRK-07 adapter: a local LLM runtime with an OpenAI-compatible API.

Ported from AlemLive's backend/internal/llm/client.go. AlemLive called the
external llm.nitec.kz service; here the base URL points at the local runtime on
the internal ``ai`` network (Ollama exposes ``/v1/chat/completions``), and an
API key is optional because Ollama does not need one. Supports JSON-schema
constrained output for action items (FR-10, docs/05 D-3).

Not wired into the pipeline yet: the analysis stage (FR-10/FR-12) will use it.
The worker already reports its health in /api/diagnostics.
"""

from typing import Any

from worker.adapters.http import redact_url, request_json
from worker.ports import EngineError

DEFAULT_TEMPERATURE = 0.2
DEFAULT_MAX_TOKENS = 1024


class OpenAICompatibleLLM:
    engine = "openai-compatible"

    def __init__(self, base_url: str, model: str, api_key: str = "", timeout_s: float = 300):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key
        self.timeout_s = timeout_s

    @property
    def configured(self) -> bool:
        return bool(self.base_url and self.model)

    @property
    def endpoint(self) -> str:
        return redact_url(self.base_url)

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}

    def chat(
        self,
        messages: list[dict[str, str]],
        *,
        json_schema: dict[str, Any] | None = None,
        temperature: float = DEFAULT_TEMPERATURE,
        max_tokens: int = DEFAULT_MAX_TOKENS,
    ) -> str:
        if not self.configured:
            raise EngineError("llm_not_configured")
        if not messages:
            raise ValueError("messages are required")
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if json_schema is not None:
            payload["response_format"] = {
                "type": "json_schema",
                "json_schema": {"name": "result", "schema": json_schema, "strict": True},
            }
        data = request_json(
            "POST",
            f"{self.base_url}/v1/chat/completions",
            payload,
            prefix="llm",
            timeout_s=self.timeout_s,
            headers=self._headers(),
            attempts=3,
        )
        try:
            answer = data["choices"][0]["message"]["content"].strip()
        except (KeyError, IndexError, TypeError, AttributeError) as exc:
            raise EngineError("llm_bad_response") from exc
        if not answer:
            raise EngineError("llm_empty_response")
        return answer

    def health(self) -> str:
        if not self.configured:
            return "not_configured"
        try:
            data = request_json(
                "GET",
                f"{self.base_url}/v1/models",
                prefix="llm",
                timeout_s=5,
                headers=self._headers(),
            )
        except EngineError as exc:
            return exc.code
        ids = {m.get("id") for m in (data or {}).get("data", []) if isinstance(m, dict)}
        return "ok" if self.model in ids else "llm_model_missing"
