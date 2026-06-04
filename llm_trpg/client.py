from __future__ import annotations

import json
from typing import Any
from urllib import error, request


class OpenAICompatibleClient:
    """Small OpenAI-compatible HTTP client using the standard library."""

    def __init__(self, base_url: str, api_key: str | None = None, timeout: float = 60.0):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout

    def discover_model(self) -> str:
        payload = self._json_request("GET", "/models")
        models = payload.get("data", [])
        if not models:
            raise RuntimeError(f"No models found at {self.base_url}/models")

        first = models[0]
        model_id = first.get("id") if isinstance(first, dict) else None
        if not model_id:
            raise RuntimeError(f"First model entry at {self.base_url}/models has no id")
        return str(model_id)

    def chat(
        self,
        *,
        model: str,
        messages: list[dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> str:
        body: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
        }
        if max_tokens is not None:
            body["max_tokens"] = max_tokens

        payload = self._json_request("POST", "/chat/completions", body)
        choices = payload.get("choices", [])
        if not choices:
            raise RuntimeError("Chat completion returned no choices")

        first = choices[0]
        if isinstance(first, dict):
            message = first.get("message")
            if isinstance(message, dict) and message.get("content") is not None:
                return str(message["content"])
            if first.get("text") is not None:
                return str(first["text"])
        raise RuntimeError("Chat completion response did not contain assistant content")

    def _json_request(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        data = None
        headers = {"Accept": "application/json"}
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        req = request.Request(
            f"{self.base_url}{path}",
            data=data,
            headers=headers,
            method=method,
        )

        try:
            with request.urlopen(req, timeout=self.timeout) as response:
                raw = response.read().decode("utf-8")
        except error.URLError as exc:
            raise RuntimeError(f"OpenAI-compatible endpoint request failed: {exc}") from exc

        try:
            payload = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise RuntimeError("OpenAI-compatible endpoint returned invalid JSON") from exc
        if not isinstance(payload, dict):
            raise RuntimeError("OpenAI-compatible endpoint returned a non-object JSON payload")
        return payload
