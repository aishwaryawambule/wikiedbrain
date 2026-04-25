from __future__ import annotations

import json
import socket
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class OllamaError(RuntimeError):
    message: str
    status: int | None = None

    def __str__(self) -> str:  # pragma: no cover
        if self.status is None:
            return self.message
        return f"{self.message} (status={self.status})"


def _post_json(url: str, payload: dict[str, Any], timeout_s: float = 60.0) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        method="POST",
        data=data,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return json.loads(raw)
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode("utf-8", errors="replace")
        except Exception:
            pass
        raise OllamaError(f"Ollama HTTP error: {body or e.reason}", status=e.code)
    except (urllib.error.URLError, socket.timeout) as e:
        raise OllamaError(f"Cannot reach Ollama at {url}: {e}")


def chat(
    *,
    base_url: str,
    model: str,
    messages: list[dict[str, str]],
    temperature: float = 0.2,
    top_p: float = 0.9,
    num_ctx: int = 8192,
    timeout_s: float = 120.0,
) -> str:
    """
    Calls Ollama's chat endpoint. Assumes local Ollama server at base_url.
    """
    url = base_url.rstrip("/") + "/api/chat"
    payload: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "stream": False,
        "options": {"temperature": temperature, "top_p": top_p, "num_ctx": num_ctx},
    }
    out = _post_json(url, payload, timeout_s=timeout_s)
    msg = out.get("message") or {}
    content = msg.get("content")
    if not isinstance(content, str):
        raise OllamaError("Unexpected Ollama response shape (missing message.content)")
    return content


def list_models(*, base_url: str, timeout_s: float = 30.0) -> list[str]:
    """
    Lists locally available Ollama models via /api/tags.
    """
    url = base_url.rstrip("/") + "/api/tags"
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            obj = json.loads(raw)
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode("utf-8", errors="replace")
        except Exception:
            pass
        raise OllamaError(f"Ollama HTTP error: {body or e.reason}", status=e.code)
    except (urllib.error.URLError, socket.timeout) as e:
        raise OllamaError(f"Cannot reach Ollama at {url}: {e}")

    models = obj.get("models")
    if not isinstance(models, list):
        return []

    out: list[str] = []
    for m in models:
        name = m.get("name") if isinstance(m, dict) else None
        if isinstance(name, str) and name.strip():
            out.append(name.strip())
    out.sort()
    return out
