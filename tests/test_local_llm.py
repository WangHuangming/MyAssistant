from __future__ import annotations

import json

from myassistant import local_llm


def test_parse_gmail_intent_includes_skill_text(monkeypatch):
    captured = {}

    def fake_chat_completion(base_url, model, messages, timeout=20):
        captured["messages"] = messages
        return json.dumps({"action": "search", "query": "parchment", "execute": False})

    monkeypatch.setattr(local_llm, "chat_completion", fake_chat_completion)

    intent = local_llm.parse_gmail_intent(
        "http://localhost:11434/v1",
        "qwen3.5:9b",
        "搜索 parchment",
        skill_text="Gmail Skill says search must not modify Gmail.",
    )

    assert intent == {"action": "search", "query": "parchment", "execute": False}
    assert "Gmail Skill says search" in captured["messages"][0]["content"]
