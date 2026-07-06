from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

from typing import Any

from .gmail import GmailClient
from .gmail_actions import (
    archive_query,
    classify_common_mail,
    clear_verification_emails,
    label_query,
    mark_query_read,
    search_messages_with_bodies,
)


@dataclass(frozen=True)
class AgentResponse:
    text: str
    executed: bool = False


def handle_user_message(message: str, gmail: GmailClient, llm_intent: dict[str, Any] | None = None) -> AgentResponse:
    normalized = message.strip().lower()
    execute = _is_execute_request(message)

    if llm_intent:
        response = _handle_llm_intent(message, gmail, llm_intent, execute)
        if response:
            return response

    if _mentions_verification_cleanup(normalized):
        result = clear_verification_emails(gmail, dry_run=not execute)
        return AgentResponse(_format_action(result.message, execute), executed=execute)

    if _mentions_classification(normalized):
        results = classify_common_mail(gmail, dry_run=not execute)
        lines = [_format_action(result.message, execute) for result in results]
        return AgentResponse("\n".join(lines), executed=execute)

    if _mentions_mark_read(normalized):
        query = _extract_query_after_keyword(message) or "is:unread"
        result = mark_query_read(gmail, query=query, dry_run=not execute)
        return AgentResponse(_format_action(result.message, execute), executed=execute)

    if _mentions_archive(normalized):
        query = _extract_query_after_keyword(message) or "is:read older_than:30d"
        result = archive_query(gmail, query=query, dry_run=not execute)
        return AgentResponse(_format_action(result.message, execute), executed=execute)

    if _mentions_today_digest(normalized):
        return AgentResponse(_digest_today(gmail))

    search_query = _extract_search_query(message)
    if search_query:
        return AgentResponse(_search_and_report(gmail, search_query))

    return AgentResponse(
        "我现在支持 Gmail：搜索邮件、整理今天邮件、清理验证码邮件、分类打标签、标记已读、归档。"
        "会修改邮箱的动作默认只预演；需要真的执行时请说“确认执行”。"
    )


def _handle_llm_intent(
    message: str,
    gmail: GmailClient,
    intent: dict[str, Any],
    execute_confirmed: bool,
) -> AgentResponse | None:
    action = str(intent.get("action", ""))
    execute = bool(intent.get("execute")) and execute_confirmed
    query = str(intent.get("query") or "").strip()

    if action == "clear_verification":
        result = clear_verification_emails(gmail, dry_run=not execute)
        return AgentResponse(_format_action(result.message, execute), executed=execute)
    if action == "classify":
        results = classify_common_mail(gmail, dry_run=not execute)
        return AgentResponse("\n".join(_format_action(result.message, execute) for result in results), executed=execute)
    if action == "digest_today":
        return AgentResponse(_digest_today(gmail))
    if action == "search" and query:
        return AgentResponse(_search_and_report(gmail, query))
    if action == "mark_read":
        result = mark_query_read(gmail, query=query or "is:unread", dry_run=not execute)
        return AgentResponse(_format_action(result.message, execute), executed=execute)
    if action == "archive":
        result = archive_query(gmail, query=query or "is:read older_than:30d", dry_run=not execute)
        return AgentResponse(_format_action(result.message, execute), executed=execute)
    if action == "help":
        return None
    return None


def _is_execute_request(message: str) -> bool:
    return any(keyword in message for keyword in ("确认执行", "执行", "真的清除", "真的删除", "apply", "execute"))


def _mentions_verification_cleanup(normalized: str) -> bool:
    return any(keyword in normalized for keyword in ("验证码", "verification code", "otp")) and any(
        keyword in normalized for keyword in ("清除", "删除", "清理", "移除", "trash", "delete")
    )


def _mentions_classification(normalized: str) -> bool:
    return any(keyword in normalized for keyword in ("分类", "整理邮件", "分类整理", "打标签", "label"))


def _mentions_mark_read(normalized: str) -> bool:
    return any(keyword in normalized for keyword in ("标记已读", "mark read"))


def _mentions_archive(normalized: str) -> bool:
    return any(keyword in normalized for keyword in ("归档", "archive"))


def _mentions_today_digest(normalized: str) -> bool:
    return any(keyword in normalized for keyword in ("今天的邮件", "今日邮件", "整理今天", "today"))


def _extract_search_query(message: str) -> str | None:
    lowered = message.lower()
    markers = ("搜索", "查找", "查询", "search")
    for marker in markers:
        index = lowered.find(marker)
        if index >= 0:
            query = message[index + len(marker) :].strip(" ：:，,。")
            return query or None
    if "parchment" in lowered:
        return "parchment"
    return None


def _extract_query_after_keyword(message: str) -> str | None:
    for marker in ("query:", "查询:", "搜索:", "条件:"):
        if marker in message:
            return message.split(marker, 1)[1].strip()
    return None


def _digest_today(gmail: GmailClient) -> str:
    today = date.today()
    tomorrow = today + timedelta(days=1)
    query = f"newer:{today.year}/{today.month}/{today.day} older:{tomorrow.year}/{tomorrow.month}/{tomorrow.day}"
    result = search_messages_with_bodies(gmail, query=query, limit=20)
    if not result.messages:
        return "今天没有查到邮件。"
    lines = [f"今天查到 {len(result.messages)} 封邮件："]
    for index, message in enumerate(result.messages, start=1):
        summary = _compact(message.text or message.snippet, limit=180)
        lines.append(f"{index}. {message.subject} | {message.sender}\n   {summary}")
    return "\n".join(lines)


def _search_and_report(gmail: GmailClient, query: str) -> str:
    result = search_messages_with_bodies(gmail, query=query, limit=10)
    if not result.messages:
        return f"没有找到匹配 `{query}` 的邮件。"
    lines = [f"找到 {len(result.messages)} 封匹配 `{query}` 的邮件："]
    for index, message in enumerate(result.messages, start=1):
        body = _compact(message.text or message.snippet, limit=400)
        lines.append(
            f"{index}. {message.subject}\n"
            f"   ID: {message.id}\n"
            f"   From: {message.sender}\n"
            f"   Date: {message.date}\n"
            f"   内容: {body}"
        )
    return "\n".join(lines)


def _compact(text: str, limit: int) -> str:
    compacted = " ".join(text.split())
    if len(compacted) <= limit:
        return compacted
    return compacted[: limit - 3] + "..."


def _format_action(message: str, execute: bool) -> str:
    if execute:
        return message
    return f"{message}\n这是预演，没有修改邮箱。要真正执行，请说“确认执行”。"
