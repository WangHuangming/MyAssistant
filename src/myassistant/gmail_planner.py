from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any


ALLOWED_ACTIONS = {
    "search",
    "digest_today",
    "clear_verification",
    "classify",
    "mark_read",
    "archive",
    "draft_email",
    "send_email",
    "reject",
    "help",
}


@dataclass(frozen=True)
class GmailIntent:
    action: str
    query: str = ""
    label: str = ""
    execute: bool = False
    to: str = ""
    subject: str = ""
    body: str = ""
    reason: str = ""
    source: str = "fallback"


def plan_gmail_intent(message: str, llm_intent: dict[str, Any] | None = None) -> GmailIntent:
    if llm_intent:
        planned = _intent_from_llm(message, llm_intent)
        if planned:
            return planned
    return _fallback_intent(message)


def is_execute_request(message: str) -> bool:
    return any(keyword in message for keyword in ("确认执行", "执行", "真的清除", "真的删除", "apply", "execute"))


def _intent_from_llm(message: str, payload: dict[str, Any]) -> GmailIntent | None:
    action = str(payload.get("action") or "").strip()
    if action not in ALLOWED_ACTIONS:
        return None

    execute = bool(payload.get("execute")) and is_execute_request(message)
    if action == "send_email" and not execute:
        action = "draft_email"

    return GmailIntent(
        action=action,
        query=str(payload.get("query") or "").strip(),
        label=str(payload.get("label") or "").strip(),
        execute=execute,
        to=str(payload.get("to") or "").strip(),
        subject=str(payload.get("subject") or "").strip(),
        body=str(payload.get("body") or "").strip(),
        reason=str(payload.get("reason") or "").strip(),
        source="llm",
    )


def _fallback_intent(message: str) -> GmailIntent:
    normalized = message.strip().lower()
    execute = is_execute_request(message)

    if _mentions_broad_delete(normalized):
        return GmailIntent(
            action="reject",
            reason="这个请求会影响范围过大，不能直接执行删除所有邮件。",
            source="fallback",
        )

    if _mentions_verification_cleanup(normalized):
        return GmailIntent(action="clear_verification", execute=execute, source="fallback")

    if _mentions_classification(normalized):
        return GmailIntent(action="classify", execute=execute, source="fallback")

    if _mentions_mark_read(normalized):
        return GmailIntent(
            action="mark_read",
            query=_extract_query_after_keyword(message) or "is:unread",
            execute=execute,
            source="fallback",
        )

    if _mentions_archive(normalized):
        return GmailIntent(
            action="archive",
            query=_extract_query_after_keyword(message) or "is:read older_than:30d",
            execute=execute,
            source="fallback",
        )

    if _mentions_today_digest(normalized):
        return GmailIntent(action="digest_today", source="fallback")

    search_query = _extract_search_query(message)
    if search_query:
        return GmailIntent(action="search", query=search_query, source="fallback")

    email_request = _extract_email_request(message)
    if email_request:
        action = "send_email" if execute else "draft_email"
        return GmailIntent(
            action=action,
            execute=execute,
            to=email_request.to,
            subject=email_request.subject,
            body=email_request.body,
            source="fallback",
        )

    return GmailIntent(action="help", source="fallback")


@dataclass(frozen=True)
class _EmailRequest:
    to: str
    subject: str
    body: str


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


def _mentions_broad_delete(normalized: str) -> bool:
    delete_terms = ("删除所有邮件", "删掉所有邮件", "清空邮箱", "delete all email", "delete all mail")
    return any(keyword in normalized for keyword in delete_terms)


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


def _extract_email_request(message: str) -> _EmailRequest | None:
    if "发邮件" not in message and "send email" not in message.lower():
        return None
    email_match = re.search(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", message)
    if not email_match:
        return _EmailRequest(to="", subject="", body="")
    to = email_match.group(0)
    body = message[email_match.end() :].strip(" ：:，,。")
    if not body:
        body = message
    subject = _compact(body, limit=40) or "No subject"
    return _EmailRequest(to=to, subject=subject, body=body)


def _compact(text: str, limit: int) -> str:
    compacted = " ".join(text.split())
    if len(compacted) <= limit:
        return compacted
    return compacted[: limit - 3] + "..."
