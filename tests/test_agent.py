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


def test_agent_rejects_broad_delete():
    service = FakeService()
    gmail = GmailClient(service)

    response = handle_user_message("删除所有邮件", gmail)

    assert not response.executed
    assert "不能直接执行删除所有邮件" in response.text
    assert service.users().messages().trashed_ids == []


def test_agent_creates_draft_before_send():
    service = FakeService()
    gmail = GmailClient(service)

    response = handle_user_message("给 test@example.com 发邮件说今晚发材料", gmail)

    assert not response.executed
    assert "已创建 Gmail 草稿" in response.text
    assert service.users().drafts().created_bodies[0]["message"]["raw"]
    assert service.users().messages().sent_bodies == []


def test_agent_sends_only_when_confirmed():
    service = FakeService()
    gmail = GmailClient(service)

    response = handle_user_message("确认执行 给 test@example.com 发邮件说今晚发材料", gmail)

    assert response.executed
    assert "已发送邮件" in response.text
    assert service.users().messages().sent_bodies[0]["raw"]


def test_agent_asks_for_recipient_email_when_missing():
    service = FakeService()
    gmail = GmailClient(service)

    response = handle_user_message("给 Paul 发邮件说今晚发材料", gmail)

    assert not response.executed
    assert "收件人邮箱地址" in response.text
    assert service.users().drafts().created_bodies == []
