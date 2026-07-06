from __future__ import annotations

from dataclasses import dataclass

from .gmail import GmailClient, GmailMessage


VERIFICATION_QUERY = (
    '(验证码 OR "verification code" OR "security code" OR OTP OR "one-time code" '
    'OR "login code" OR "confirmation code")'
)


@dataclass(frozen=True)
class GmailActionResult:
    action: str
    query: str
    matched: int
    changed: int
    message: str


@dataclass(frozen=True)
class GmailSearchResult:
    query: str
    messages: list[GmailMessage]


def clear_verification_emails(client: GmailClient, limit: int = 100, dry_run: bool = True) -> GmailActionResult:
    ids = client.list_message_ids(VERIFICATION_QUERY, limit=limit)
    changed = 0 if dry_run else client.trash_messages(ids)
    mode = "would move to trash" if dry_run else "moved to trash"
    return GmailActionResult(
        action="clear_verification_emails",
        query=VERIFICATION_QUERY,
        matched=len(ids),
        changed=changed,
        message=f"{mode}: {len(ids)} verification-code messages",
    )


def search_messages_with_bodies(client: GmailClient, query: str, limit: int = 10) -> GmailSearchResult:
    ids = client.list_message_ids(query, limit=limit)
    return GmailSearchResult(query=query, messages=[client.get_message(message_id) for message_id in ids])


def label_query(client: GmailClient, query: str, label_name: str, limit: int = 100, dry_run: bool = True) -> GmailActionResult:
    ids = client.list_message_ids(query, limit=limit)
    changed = 0 if dry_run else client.apply_label(ids, label_name)
    mode = "would label" if dry_run else "labeled"
    return GmailActionResult(
        action="label_query",
        query=query,
        matched=len(ids),
        changed=changed,
        message=f"{mode}: {len(ids)} messages as {label_name}",
    )


def mark_query_read(client: GmailClient, query: str, limit: int = 100, dry_run: bool = True) -> GmailActionResult:
    ids = client.list_message_ids(query, limit=limit)
    changed = 0 if dry_run else client.mark_read(ids)
    mode = "would mark read" if dry_run else "marked read"
    return GmailActionResult(
        action="mark_query_read",
        query=query,
        matched=len(ids),
        changed=changed,
        message=f"{mode}: {len(ids)} messages",
    )


def archive_query(client: GmailClient, query: str, limit: int = 100, dry_run: bool = True) -> GmailActionResult:
    ids = client.list_message_ids(query, limit=limit)
    changed = 0 if dry_run else client.archive_messages(ids)
    mode = "would archive" if dry_run else "archived"
    return GmailActionResult(
        action="archive_query",
        query=query,
        matched=len(ids),
        changed=changed,
        message=f"{mode}: {len(ids)} messages",
    )


def classify_common_mail(client: GmailClient, limit_per_category: int = 50, dry_run: bool = True) -> list[GmailActionResult]:
    categories = {
        "MyAssistant/验证码": VERIFICATION_QUERY,
        "MyAssistant/账单收据": '(receipt OR invoice OR bill OR payment OR order OR "order confirmation" OR 收据 OR 发票 OR 账单)',
        "MyAssistant/学校": '(school OR university OR college OR transcript OR parchment OR 学校 OR 大学 OR 成绩单)',
        "MyAssistant/物流": '(tracking OR shipment OR delivery OR logistics OR shipped OR 物流 OR 快递 OR 运单)',
    }
    return [
        label_query(client, query=query, label_name=label, limit=limit_per_category, dry_run=dry_run)
        for label, query in categories.items()
    ]

