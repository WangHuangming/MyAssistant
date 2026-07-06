from __future__ import annotations

from myassistant.agent import handle_user_message
from myassistant.gmail import GmailClient
from tests.test_gmail import FakeService


def test_agent_dry_runs_verification_cleanup():
    service = FakeService()
    gmail = GmailClient(service)

    response = handle_user_message("清除所有验证码邮件", gmail)

    assert not response.executed
    assert "预演" in response.text
    assert service.users().messages().trashed_ids == []


def test_agent_executes_verification_cleanup_when_confirmed():
    service = FakeService()
    gmail = GmailClient(service)

    response = handle_user_message("确认执行 清除所有验证码邮件", gmail)

    assert response.executed
    assert service.users().messages().trashed_ids == ["msg-1"]


def test_agent_searches_parchment():
    service = FakeService()
    gmail = GmailClient(service)

    response = handle_user_message("搜索 parchment", gmail)

    assert "parchment" in response.text
    assert "Hello from Gmail" in response.text

