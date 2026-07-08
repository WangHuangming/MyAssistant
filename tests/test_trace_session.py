from __future__ import annotations

import json
from datetime import date

from myassistant.session_store import SessionStore
from myassistant.trace_store import TraceStore, sanitize_trace_record


def test_trace_store_appends_raw_and_sanitizes_summary(tmp_path):
    store = TraceStore(tmp_path / "traces")
    record = {
        "user_request": "email paul@example.com about token abc",
        "skill_version": "gmail@0.1.0",
        "intent": {"action": "search"},
        "tool_result": "found paul@example.com",
        "gmail_token": "secret-token",
    }

    raw_path = store.append_raw("gmail", record, day=date(2026, 7, 7))
    summary_path = store.write_summary("gmail", record, day=date(2026, 7, 7))

    assert raw_path.read_text(encoding="utf-8").count("\n") == 1
    summary = summary_path.read_text(encoding="utf-8")
    assert "[EMAIL]" in summary
    assert "secret-token" not in summary


def test_sanitize_trace_record_redacts_secret_keys():
    sanitized = sanitize_trace_record({"token": "abc", "body": "hello test@example.com"})

    assert sanitized["token"] == "[REDACTED]"
    assert sanitized["body"] == "hello [EMAIL]"


def test_session_store_appends_transcript_and_sidechain(tmp_path):
    store = SessionStore(tmp_path / "session")

    transcript = store.append_transcript("session-1", {"role": "user", "content": "hello"})
    sidechain = store.append_subagent("session-1", "gmail", {"role": "assistant", "content": "done"})
    metadata = store.write_metadata("session-1", {"title": "Test"})

    assert len(store.read_transcript("session-1")) == 1
    assert transcript.exists()
    assert sidechain.exists()
    assert json.loads(metadata.read_text(encoding="utf-8"))["title"] == "Test"
