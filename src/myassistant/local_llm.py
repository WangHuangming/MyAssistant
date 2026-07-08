from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class LocalLLMStatus:
    configured_model: str
    base_url: str
    available: bool
    detail: str


def check_local_llm(base_url: str, model: str) -> LocalLLMStatus:
    url = base_url.rstrip("/") + "/models"
    try:
        with urllib.request.urlopen(url, timeout=2) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (OSError, urllib.error.URLError, json.JSONDecodeError) as exc:
        return LocalLLMStatus(model, base_url, False, str(exc))

    models = [item.get("id", "") for item in payload.get("data", [])]
    if model in models:
        return LocalLLMStatus(model, base_url, True, "model is available")
    if models:
        return LocalLLMStatus(model, base_url, False, "available models: " + ", ".join(models))
    return LocalLLMStatus(model, base_url, False, "endpoint responded, but no models were listed")


def chat_completion(base_url: str, model: str, messages: list[dict[str, str]], timeout: int = 20) -> str:
    url = base_url.rstrip("/") + "/chat/completions"
    body = json.dumps(
        {
            "model": model,
            "messages": messages,
            "temperature": 0,
            "stream": False,
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        payload = json.loads(response.read().decode("utf-8"))
    return payload["choices"][0]["message"]["content"]


def parse_gmail_intent(base_url: str, model: str, message: str, skill_text: str | None = None) -> dict[str, Any] | None:
    system = (
        "You classify a user's Chinese or English request into one Gmail tool intent. "
        "Return JSON only. Allowed actions: search, digest_today, clear_verification, "
        "classify, mark_read, archive, draft_email, send_email, reject, help. "
        "Fields: action, query, label, execute, to, subject, body, reason. "
        "execute must be true only when the user explicitly confirms execution. "
        "Use draft_email for email composition unless the user explicitly confirms sending. "
        "Use reject for broad destructive requests such as deleting all mail. "
        "Never invent new actions."
    )
    if skill_text:
        system += "\n\nGmail Skill:\n" + skill_text
    try:
        content = chat_completion(
            base_url,
            model,
            [
                {"role": "system", "content": system},
                {"role": "user", "content": message},
            ],
            timeout=20,
        )
    except (OSError, urllib.error.URLError, KeyError, json.JSONDecodeError):
        return None
    return _extract_json_object(content)


def _extract_json_object(content: str) -> dict[str, Any] | None:
    start = content.find("{")
    end = content.rfind("}")
    if start < 0 or end < start:
        return None
    try:
        payload = json.loads(content[start : end + 1])
    except json.JSONDecodeError:
        return None
    if not isinstance(payload, dict):
        return None
    if payload.get("action") not in {
        "search",
        "digest_today",
        "clear_verification",
        "classify",
        "mark_read",
        "archive",
        "draft_email",
        "send_email",
        "reject",
        "help",
    }:
        return None
    return payload
