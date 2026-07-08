from __future__ import annotations

from myassistant.gmail import GmailClient
from myassistant.weixin_bot import WeixinBotMessage, route_weixin_message
from tests.test_gmail import FakeService


def test_weixin_help_reply_mentions_no_ocr():
    reply = route_weixin_message(WeixinBotMessage(sender_id="u1", text="帮助"))

    assert reply.handled
    assert "不会使用 OCR" in reply.text


def test_weixin_ignores_non_command_message():
    reply = route_weixin_message(WeixinBotMessage(sender_id="u1", text="今天吃什么"))

    assert not reply.handled


def test_weixin_routes_gmail_command():
    reply = route_weixin_message(
        WeixinBotMessage(sender_id="u1", text="搜索 parchment"),
        gmail_factory=lambda: GmailClient(FakeService()),
    )

    assert reply.handled
    assert "parchment" in reply.text
