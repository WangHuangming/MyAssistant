from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

from .gmail import GmailClient
from .gmail_actions import (
    archive_query,
    classify_common_mail,
    clear_verification_emails,
    mark_query_read,
    search_messages_with_bodies,
)
from .gmail_planner import GmailIntent


@dataclass(frozen=True)
class AgentResponse:
    text: str
    executed: bool = False


def execute_gmail_intent(gmail: GmailClient, intent: GmailIntent) -> AgentResponse:
    if intent.action == "clear_verification":
        result = clear_verification_emails(gmail, dry_run=not intent.execute)
        return AgentResponse(_format_action(result.message, intent.execute), executed=intent.execute)

    if intent.action == "classify":
        results = classify_common_mail(gmail, dry_run=not intent.execute)
        lines = [_format_action(result.message, intent.execute) for result in results]
        return AgentResponse("\n".join(lines), executed=intent.execute)

    if intent.action == "mark_read":
        result = mark_query_read(gmail, query=intent.query or "is:unread", dry_run=not intent.execute)
        return AgentResponse(_format_action(result.message, intent.execute), executed=intent.execute)

    if intent.action == "archive":
        result = archive_query(gmail, query=intent.query or "is:read older_than:30d", dry_run=not intent.execute)
        return AgentResponse(_format_action(result.message, intent.execute), executed=intent.execute)

    if intent.action == "digest_today":
        return AgentResponse(_digest_today(gmail))

    if intent.action == "search":
        if not intent.query:
            return AgentResponse("请提供要搜索的 Gmail 关键词或查询条件。")
        return AgentResponse(_search_and_report(gmail, intent.query))

    if intent.action == "draft_email":
        return _handle_email_intent(gmail, intent, execute=False)

    if intent.action == "send_email":
        return _handle_email_intent(gmail, intent, execute=intent.execute)

    if intent.action == "reject":
        suffix = f"原因：{intent.reason}" if intent.reason else "这个请求风险过高或范围不明确。"
        return AgentResponse(f"我不能执行这个 Gmail 请求。{suffix}")

    return AgentResponse(
        "我现在支持 Gmail：搜索邮件、整理今天邮件、清理验证码邮件、分类打标签、标记已读、归档、创建草稿。"
        "会修改邮箱的动作默认只预演；需要真的执行时请说“确认执行”。"
    )


def _handle_email_intent(gmail: GmailClient, intent: GmailIntent, execute: bool) -> AgentResponse:
    if not intent.to:
        return AgentResponse("我可以先创建草稿，但需要明确的收件人邮箱地址。")
    if not intent.subject or not intent.body:
        return AgentResponse("创建或发送邮件前需要主题和正文。")
    if execute:
        message_id = gmail.send_message(to=intent.to, subject=intent.subject, body=intent.body)
        return AgentResponse(f"已发送邮件：{message_id}", executed=True)
    draft_id = gmail.create_draft(to=intent.to, subject=intent.subject, body=intent.body)
    return AgentResponse(
        "已创建 Gmail 草稿："
        f"{draft_id}\nTo: {intent.to}\nSubject: {intent.subject}\n"
        "发送前仍需要你明确确认。"
    )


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
