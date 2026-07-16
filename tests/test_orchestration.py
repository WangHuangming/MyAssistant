from __future__ import annotations

from pathlib import Path

import pytest

from myassistant.orchestration import (
    Agent,
    Capability,
    Context,
    Handler,
    Intent,
    Registry,
    Request,
    Result,
    Status,
)


def test_request_generates_run_id_and_defaults_to_local_source():
    first = Request(text="搜索 parchment", session_id="s-1")
    second = Request(text="搜索 parchment", session_id="s-1")

    assert first.source == "local"
    assert first.confirmation_id is None
    assert first.run_id
    assert first.run_id != second.run_id


def test_result_can_request_confirmation_without_execution():
    result = Result.confirmation_required(
        agent=Agent.GIT,
        text="请确认提交",
        confirmation_id="confirm-1",
        artifacts=("skills/gmail/SKILL.md",),
    )

    assert result.status is Status.NEEDS_CONFIRMATION
    assert result.executed is False
    assert result.confirmation_id == "confirm-1"


class RecordingHandler(Handler):
    agent = Agent.GMAIL

    def __init__(self) -> None:
        self.calls: list[str] = []

    def _run(self, intent: Intent, request: Request, context: Context) -> Result:
        self.calls.append(intent.action)
        return Result.completed(self.agent, "完成")


def test_handler_lifecycle_checks_capability_before_calling_subclass(tmp_path: Path):
    handler = RecordingHandler()
    capability = Capability(agent=Agent.GMAIL, actions=frozenset({"search"}))
    context = Context(root=tmp_path)
    request = Request(text="执行未知动作", session_id="s-1")

    with pytest.raises(ValueError, match="Action is not allowed"):
        handler.run(Intent(agent=Agent.GMAIL, action="delete_all"), request, context, capability)

    assert handler.calls == []


def test_handler_lifecycle_invokes_run_and_validates_result_agent(tmp_path: Path):
    handler = RecordingHandler()
    capability = Capability(agent=Agent.GMAIL, actions=frozenset({"search"}))

    result = handler.run(
        Intent(agent=Agent.GMAIL, action="search"),
        Request(text="搜索 parchment", session_id="s-1"),
        Context(root=tmp_path),
        capability,
    )

    assert result.text == "完成"
    assert handler.calls == ["search"]


def test_handler_subclass_cannot_override_lifecycle_method():
    with pytest.raises(TypeError, match="must implement _run"):

        class InvalidHandler(Handler):
            agent = Agent.GMAIL

            def run(self, intent, request, context, capability):
                return Result.completed(self.agent, "绕过")


def test_registry_stores_handler_and_permission_metadata():
    registry = Registry()
    handler = RecordingHandler()
    capability = Capability(
        agent=Agent.GMAIL,
        actions=frozenset({"search", "cleanup"}),
        destructive_actions=frozenset({"cleanup"}),
        concurrency_safe_actions=frozenset({"search"}),
        confirmation_actions=frozenset({"cleanup"}),
    )

    registry.register(handler, capability)

    assert registry.handler(Agent.GMAIL) is handler
    assert registry.capability(Agent.GMAIL).requires_confirmation("cleanup")
    assert registry.capability(Agent.GMAIL).is_concurrency_safe("search")


def test_registry_rejects_duplicate_agents():
    registry = Registry()
    capability = Capability(agent=Agent.GMAIL, actions=frozenset({"search"}))
    registry.register(RecordingHandler(), capability)

    with pytest.raises(ValueError, match="already registered"):
        registry.register(RecordingHandler(), capability)
