from __future__ import annotations

import pytest

from myassistant.orchestration import Agent
from myassistant.orchestrator_planner import plan_intent


@pytest.mark.parametrize(
    ("message", "agent", "action"),
    [
        ("搜索 parchment", Agent.GMAIL, "handle_message"),
        ("整理项目记忆", Agent.MEMORY, "consolidate"),
        ("运行 Gmail Eval", Agent.EVAL, "run_gmail"),
        ("优化 Gmail skill", Agent.SKILLOPT, "propose_gmail"),
        ("查看项目 git 状态", Agent.GIT, "status"),
        ("查看 git diff", Agent.GIT, "diff"),
    ],
)
def test_fallback_routes_allowlisted_commands(message, agent, action):
    intent = plan_intent(message)
    assert (intent.agent, intent.action) == (agent, action)


@pytest.mark.parametrize(
    "payload",
    [
        {"agent": "shell", "action": "run"},
        {"agent": "git", "action": "push", "execute": True},
        {"agent": "git", "action": "delete_repository", "execute": True},
    ],
)
def test_llm_cannot_invent_agents_or_actions(payload):
    intent = plan_intent("执行这个操作", payload)
    assert intent.agent is Agent.SYSTEM
    assert intent.action == "clarify"
    assert intent.execute is False


def test_llm_execute_flag_requires_explicit_confirmation_phrase():
    payload = {"agent": "git", "action": "commit", "execute": True}
    assert plan_intent("提交这个改动", payload).execute is False
    assert plan_intent("确认执行 提交这个改动", payload).execute is True


def test_unknown_input_requests_clarification_instead_of_defaulting_to_gmail():
    intent = plan_intent("今天吃什么")
    assert intent.agent is Agent.SYSTEM
    assert intent.action == "clarify"

