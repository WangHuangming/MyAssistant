from __future__ import annotations

from collections.abc import Callable

from .gmail import GmailClient
from .gmail_planner import plan_gmail_intent
from .gmail_tool_runtime import execute_gmail_intent
from .orchestration import Agent, Context, Handler, Intent, Request, Result


class Gmail(Handler):
    agent = Agent.GMAIL

    def __init__(self, factory: Callable[[], GmailClient] | None = None) -> None:
        self._factory = factory

    def _run(self, intent: Intent, request: Request, context: Context) -> Result:
        factory = self._factory or context.gmail_factory
        if factory is None:
            raise RuntimeError("Gmail factory is not configured")
        gmail_intent = plan_gmail_intent(
            request.text,
            llm_intent=intent.params.get("gmail_intent"),
        )
        response = execute_gmail_intent(factory(), gmail_intent)
        return Result.completed(
            Agent.GMAIL,
            response.text,
            executed=response.executed,
            data={"gmail_action": gmail_intent.action},
        )
