from __future__ import annotations

from myassistant.gmail_planner import plan_gmail_intent


def test_planner_uses_llm_intent_when_valid():
    intent = plan_gmail_intent(
        "搜索 parchment",
        llm_intent={"action": "search", "query": "parchment", "execute": False},
    )

    assert intent.action == "search"
    assert intent.query == "parchment"
    assert intent.source == "llm"


def test_planner_downgrades_unconfirmed_send_to_draft():
    intent = plan_gmail_intent(
        "给 test@example.com 发邮件",
        llm_intent={
            "action": "send_email",
            "to": "test@example.com",
            "subject": "Subject",
            "body": "Body",
            "execute": True,
        },
    )

    assert intent.action == "draft_email"
    assert not intent.execute


def test_planner_allows_send_only_with_explicit_confirmation():
    intent = plan_gmail_intent(
        "确认执行 给 test@example.com 发邮件",
        llm_intent={
            "action": "send_email",
            "to": "test@example.com",
            "subject": "Subject",
            "body": "Body",
            "execute": True,
        },
    )

    assert intent.action == "send_email"
    assert intent.execute


def test_planner_fallback_rejects_broad_delete():
    intent = plan_gmail_intent("删除所有邮件")

    assert intent.action == "reject"
    assert "删除所有邮件" in intent.reason


def test_planner_fallback_searches_parchment():
    intent = plan_gmail_intent("搜索 parchment")

    assert intent.action == "search"
    assert intent.query == "parchment"
    assert intent.source == "fallback"
