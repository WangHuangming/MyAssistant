from __future__ import annotations

import json
from pathlib import Path

from myassistant.orchestration import Agent, Capability, Context, Handler, Intent, Registry, Request, Result, Status
from myassistant.orchestrator import Orchestrator
from myassistant.session_store import SessionStore
from myassistant.trace_store import TraceStore


class FakeHandler(Handler):
    agent = Agent.GMAIL

    def __init__(self, result: Result | None = None, error: Exception | None = None) -> None:
        self.result = result or Result.completed(self.agent, "found")
        self.error = error
        self.calls: list[tuple[Intent, Request]] = []

    def _run(self, intent: Intent, request: Request, context: Context) -> Result:
        self.calls.append((intent, request))
        if self.error:
            raise self.error
        return self.result


def make_orchestrator(tmp_path: Path, handler: Handler | None = None) -> Orchestrator:
    registry = Registry()
    if handler:
        registry.register(handler, Capability(agent=Agent.GMAIL, actions=frozenset({"handle_message"})))
    context = Context(
        root=tmp_path,
        trace_store=TraceStore(tmp_path / "traces"),
        session_store=SessionStore(tmp_path / "session"),
    )
    return Orchestrator(registry, context)


def test_orchestrator_dispatches_once_to_selected_agent(tmp_path):
    handler = FakeHandler()
    orchestrator = make_orchestrator(tmp_path, handler)
    request = Request("搜索 parchment", "s-1")

    result = orchestrator.handle(request)

    assert result.text == "found"
    assert len(handler.calls) == 1
    assert handler.calls[0][1].run_id == request.run_id


def test_orchestrator_returns_failed_result_for_missing_handler(tmp_path):
    result = make_orchestrator(tmp_path).handle(Request("搜索 parchment", "s-1"))
    assert result.status is Status.FAILED
    assert "未启用" in result.text


def test_orchestrator_normalizes_handler_exception_without_leaking_secret(tmp_path):
    handler = FakeHandler(error=RuntimeError("oauth token secret-value"))
    result = make_orchestrator(tmp_path, handler).handle(Request("搜索 parchment", "s-1"))

    assert result.status is Status.FAILED
    assert "secret-value" not in result.text
    assert result.data["error_type"] == "RuntimeError"


def test_unknown_request_does_not_call_registered_agent(tmp_path):
    handler = FakeHandler()
    result = make_orchestrator(tmp_path, handler).handle(Request("今天吃什么", "s-1"))

    assert result.status is Status.REJECTED
    assert handler.calls == []


def test_orchestrator_records_run_correlated_transcript_and_trace(tmp_path):
    handler = FakeHandler()
    request = Request("搜索 parchment", "s-1", source="web")
    make_orchestrator(tmp_path, handler).handle(request)

    transcript = SessionStore(tmp_path / "session").read_transcript("s-1")
    assert [row["role"] for row in transcript] == ["user", "assistant"]
    assert {row["run_id"] for row in transcript} == {request.run_id}

    trace_path = next((tmp_path / "traces" / "gmail" / "raw").glob("*.jsonl"))
    events = [json.loads(line) for line in trace_path.read_text(encoding="utf-8").splitlines()]
    assert [event["event_type"] for event in events] == ["started", "completed"]
    assert {event["run_id"] for event in events} == {request.run_id}
    assert {event["session_id"] for event in events} == {"s-1"}
