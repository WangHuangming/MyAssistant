from __future__ import annotations

from myassistant.gmail import GmailClient
from myassistant.gmail_agent import Gmail
from myassistant.orchestration import Agent, Capability, Context, Intent, Request, Status
from tests.test_gmail import FakeService


def test_gmail_handler_returns_shared_read_only_result(tmp_path):
    service = FakeService()
    handler = Gmail(lambda: GmailClient(service))

    result = handler.run(
        Intent(Agent.GMAIL, "handle_message"),
        Request("搜索 parchment", "s-1"),
        Context(tmp_path),
        Capability(Agent.GMAIL, frozenset({"handle_message"})),
    )

    assert result.status is Status.COMPLETED
    assert result.executed is False
    assert "Hello from Gmail" in result.text


def test_gmail_handler_preserves_dry_run_for_modification(tmp_path):
    service = FakeService()
    handler = Gmail(lambda: GmailClient(service))

    result = handler.run(
        Intent(Agent.GMAIL, "handle_message"),
        Request("清除所有验证码邮件", "s-1"),
        Context(tmp_path),
        Capability(Agent.GMAIL, frozenset({"handle_message"})),
    )

    assert result.executed is False
    assert service.users().messages().trashed_ids == []
