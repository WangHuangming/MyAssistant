from __future__ import annotations

from typing import Any

from .gmail import GmailClient
from .gmail_planner import plan_gmail_intent
from .gmail_tool_runtime import AgentResponse, execute_gmail_intent


def handle_user_message(message: str, gmail: GmailClient, llm_intent: dict[str, Any] | None = None) -> AgentResponse:
    intent = plan_gmail_intent(message, llm_intent=llm_intent)
    return execute_gmail_intent(gmail, intent)
