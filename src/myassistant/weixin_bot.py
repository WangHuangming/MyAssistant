from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from .agent import handle_user_message
from .gmail import GmailClient
from .skill_loader import load_domain_skill


class GmailClientFactory(Protocol):
    def __call__(self) -> GmailClient:
        ...


@dataclass(frozen=True)
class WeixinBotMessage:
    sender_id: str
    text: str
    chat_id: str | None = None
    message_id: str | None = None


@dataclass(frozen=True)
class WeixinBotReply:
    text: str
    handled: bool
    needs_confirmation: bool = False


def route_weixin_message(message: WeixinBotMessage, gmail_factory: GmailClientFactory | None = None) -> WeixinBotReply:
    text = message.text.strip()
    if not text:
        return WeixinBotReply("请输入要执行的助手命令。", handled=False)

    if _is_help(text):
        return WeixinBotReply(_help_text(), handled=True)

    if _looks_like_gmail_command(text):
        if gmail_factory is None:
            return WeixinBotReply("Gmail 功能需要先配置 Gmail 客户端。", handled=False)
        skill = load_domain_skill("weixin")
        prefix = "Weixin bot route active.\n" if skill else ""
        response = handle_user_message(text, gmail_factory())
        return WeixinBotReply(prefix + response.text, handled=True, needs_confirmation=not response.executed and "确认执行" in response.text)

    return WeixinBotReply("这条消息不像助手命令。我目前支持 Gmail 指令和 help。", handled=False)


def _is_help(text: str) -> bool:
    return text.lower() in {"help", "帮助", "/help"}


def _looks_like_gmail_command(text: str) -> bool:
    lowered = text.lower()
    return any(
        keyword in lowered
        for keyword in (
            "gmail",
            "邮件",
            "邮箱",
            "搜索",
            "查找",
            "验证码",
            "parchment",
            "发邮件",
            "分类",
            "归档",
        )
    )


def _help_text() -> str:
    return (
        "Weixin bot 当前作为 Personal Assistant 的消息入口。"
        "支持示例：搜索 parchment、整理今天的邮件、清除所有验证码邮件。"
        "不会接管桌面微信，也不会使用 OCR 窗口监听。"
    )
