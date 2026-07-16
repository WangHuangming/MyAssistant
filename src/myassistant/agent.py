from __future__ import annotations

from typing import Any

from .gmail import GmailClient
from .gmail_agent import Gmail
from .gmail_tool_runtime import AgentResponse
from .orchestration import Agent, Capability, Context, Registry, Request
from .orchestrator import Orchestrator
from .skill_loader import project_root


def handle_user_message(message: str, gmail: GmailClient, llm_intent: dict[str, Any] | None = None) -> AgentResponse:
    registry = Registry()
    registry.register(
        Gmail(lambda: gmail),
        Capability(agent=Agent.GMAIL, actions=frozenset({"handle_message"})),
    )
    orchestrator_intent = None
    if llm_intent is not None:
        orchestrator_intent = {
            "agent": Agent.GMAIL.value,
            "action": "handle_message",
            "params": {"gmail_intent": llm_intent},
        }
    result = Orchestrator(registry, Context(root=project_root())).handle(
        Request(
            text=message,
            session_id="legacy-gmail",
            source="compatibility",
            llm_intent=orchestrator_intent,
        )
    )
    return AgentResponse(text=result.text, executed=result.executed)
