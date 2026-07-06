from __future__ import annotations

import base64
import json
import re
from dataclasses import dataclass
from email.message import EmailMessage
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class GmailMessageSummary:
    id: str
    thread_id: str | None
    subject: str
    sender: str
    snippet: str


@dataclass(frozen=True)
class GmailMessage:
    id: str
    thread_id: str | None
    subject: str
    sender: str
    to: str
    date: str
    text: str
    snippet: str


@dataclass(frozen=True)
class GmailProfile:
    email_address: str
    messages_total: int
    threads_total: int
    history_id: str | None


@dataclass(frozen=True)
class GmailLabel:
    id: str
    name: str


class GmailAuthError(RuntimeError):
    pass


def build_gmail_service(credentials_file: Path, token_file: Path, scopes: tuple[str, ...]) -> Any:
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
    except ImportError as exc:
        raise GmailAuthError("Gmail dependencies are not installed. Run: pip install -r requirements.txt") from exc

    credentials = None
    if token_file.exists():
        if not _token_has_scopes(token_file, scopes):
            credentials = None
        else:
            credentials = Credentials.from_authorized_user_file(str(token_file), scopes)
            if hasattr(credentials, "has_scopes") and not credentials.has_scopes(scopes):
                credentials = None

    if not credentials or not credentials.valid:
        if credentials and credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
        else:
            if not credentials_file.exists():
                raise GmailAuthError(f"Missing Gmail OAuth client file: {credentials_file}")
            flow = InstalledAppFlow.from_client_secrets_file(str(credentials_file), scopes)
            credentials = flow.run_local_server(port=0)

        token_file.parent.mkdir(parents=True, exist_ok=True)
        token_file.write_text(credentials.to_json(), encoding="utf-8")

    return build("gmail", "v1", credentials=credentials)


def _token_has_scopes(token_file: Path, requested_scopes: tuple[str, ...]) -> bool:
    try:
        raw = json.loads(token_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    granted_scopes = set(raw.get("scopes") or [])
    return set(requested_scopes).issubset(granted_scopes)


class GmailClient:
    def __init__(self, service: Any) -> None:
        self._service = service

    def get_profile(self) -> GmailProfile:
        response = self._service.users().getProfile(userId="me").execute()
        return GmailProfile(
            email_address=response["emailAddress"],
            messages_total=response.get("messagesTotal", 0),
            threads_total=response.get("threadsTotal", 0),
            history_id=response.get("historyId"),
        )

    def list_messages(self, query: str = "is:unread", limit: int = 10) -> list[GmailMessageSummary]:
        return [self._summary(message_id) for message_id in self.list_message_ids(query=query, limit=limit)]

    def list_message_ids(self, query: str, limit: int = 100) -> list[str]:
        ids: list[str] = []
        page_token: str | None = None
        while len(ids) < limit:
            request = self._service.users().messages().list(
                userId="me",
                q=query,
                maxResults=min(100, limit - len(ids)),
                pageToken=page_token,
            )
            response = request.execute()
            ids.extend(message["id"] for message in response.get("messages", []))
            page_token = response.get("nextPageToken")
            if not page_token:
                break
        return ids

    def get_message(self, message_id: str) -> GmailMessage:
        raw = (
            self._service.users()
            .messages()
            .get(userId="me", id=message_id, format="full")
            .execute()
        )
        headers = _headers(raw)
        return GmailMessage(
            id=raw["id"],
            thread_id=raw.get("threadId"),
            subject=headers.get("subject", ""),
            sender=headers.get("from", ""),
            to=headers.get("to", ""),
            date=headers.get("date", ""),
            text=_extract_text(raw.get("payload", {})),
            snippet=raw.get("snippet", ""),
        )

    def create_draft(self, to: str, subject: str, body: str, sender: str | None = None) -> str:
        message = _build_email(to=to, subject=subject, body=body, sender=sender)
        response = (
            self._service.users()
            .drafts()
            .create(userId="me", body={"message": {"raw": _encode_message(message)}})
            .execute()
        )
        return response["id"]

    def send_message(self, to: str, subject: str, body: str, sender: str | None = None) -> str:
        message = _build_email(to=to, subject=subject, body=body, sender=sender)
        response = (
            self._service.users()
            .messages()
            .send(userId="me", body={"raw": _encode_message(message)})
            .execute()
        )
        return response["id"]

    def trash_messages(self, message_ids: list[str]) -> int:
        count = 0
        for message_id in message_ids:
            (
                self._service.users()
                .messages()
                .trash(userId="me", id=message_id)
                .execute()
            )
            count += 1
        return count

    def batch_modify(
        self,
        message_ids: list[str],
        add_label_ids: list[str] | None = None,
        remove_label_ids: list[str] | None = None,
    ) -> int:
        if not message_ids:
            return 0
        (
            self._service.users()
            .messages()
            .batchModify(
                userId="me",
                body={
                    "ids": message_ids,
                    "addLabelIds": add_label_ids or [],
                    "removeLabelIds": remove_label_ids or [],
                },
            )
            .execute()
        )
        return len(message_ids)

    def mark_read(self, message_ids: list[str]) -> int:
        return self.batch_modify(message_ids, remove_label_ids=["UNREAD"])

    def archive_messages(self, message_ids: list[str]) -> int:
        return self.batch_modify(message_ids, remove_label_ids=["INBOX"])

    def list_labels(self) -> list[GmailLabel]:
        response = self._service.users().labels().list(userId="me").execute()
        return [
            GmailLabel(id=item["id"], name=item["name"])
            for item in response.get("labels", [])
        ]

    def ensure_label(self, name: str) -> GmailLabel:
        for label in self.list_labels():
            if label.name.lower() == name.lower():
                return label
        response = (
            self._service.users()
            .labels()
            .create(
                userId="me",
                body={
                    "name": name,
                    "labelListVisibility": "labelShow",
                    "messageListVisibility": "show",
                },
            )
            .execute()
        )
        return GmailLabel(id=response["id"], name=response["name"])

    def apply_label(self, message_ids: list[str], label_name: str) -> int:
        label = self.ensure_label(label_name)
        return self.batch_modify(message_ids, add_label_ids=[label.id])

    def _summary(self, message_id: str) -> GmailMessageSummary:
        raw = (
            self._service.users()
            .messages()
            .get(userId="me", id=message_id, format="metadata", metadataHeaders=["Subject", "From"])
            .execute()
        )
        headers = _headers(raw)
        return GmailMessageSummary(
            id=raw["id"],
            thread_id=raw.get("threadId"),
            subject=headers.get("subject", ""),
            sender=headers.get("from", ""),
            snippet=raw.get("snippet", ""),
        )


def _build_email(to: str, subject: str, body: str, sender: str | None = None) -> EmailMessage:
    message = EmailMessage()
    if sender:
        message["From"] = sender
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)
    return message


def _encode_message(message: EmailMessage) -> str:
    return base64.urlsafe_b64encode(message.as_bytes()).decode("ascii")


def _headers(raw_message: dict[str, Any]) -> dict[str, str]:
    headers = raw_message.get("payload", {}).get("headers", [])
    return {item.get("name", "").lower(): item.get("value", "") for item in headers}


def _extract_text(payload: dict[str, Any]) -> str:
    mime_type = payload.get("mimeType", "")
    body = payload.get("body", {})
    data = body.get("data")
    if data and mime_type == "text/plain":
        return _decode_body(data)
    if data and mime_type == "text/html":
        return _html_to_text(_decode_body(data))

    parts = payload.get("parts", [])
    plain_parts: list[str] = []
    html_parts: list[str] = []
    for part in parts:
        part_text = _extract_text(part)
        if not part_text:
            continue
        if part.get("mimeType") == "text/html":
            html_parts.append(part_text)
        else:
            plain_parts.append(part_text)

    if plain_parts:
        return "\n".join(plain_parts).strip()
    if html_parts:
        return "\n".join(_html_to_text(part) for part in html_parts).strip()
    if data:
        return _decode_body(data)
    return ""


def _decode_body(data: str) -> str:
    raw = base64.urlsafe_b64decode(data.encode("ascii"))
    return raw.decode("utf-8", errors="replace")


def _html_to_text(html: str) -> str:
    parser = _HTMLTextExtractor()
    parser.feed(html)
    parser.close()
    text = unescape(parser.text).replace("\xa0", " ")
    text = re.sub(r"[ \t\r\f\v]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return "\n".join(line.strip() for line in text.splitlines() if line.strip())


class _HTMLTextExtractor(HTMLParser):
    _block_tags = {
        "address",
        "article",
        "aside",
        "blockquote",
        "br",
        "div",
        "footer",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "header",
        "li",
        "p",
        "section",
        "table",
        "td",
        "th",
        "tr",
    }

    def __init__(self) -> None:
        super().__init__()
        self._chunks: list[str] = []
        self._skip_depth = 0

    @property
    def text(self) -> str:
        return "".join(self._chunks)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style", "head"}:
            self._skip_depth += 1
            return
        if tag in self._block_tags:
            self._newline()

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "head"} and self._skip_depth:
            self._skip_depth -= 1
            return
        if tag in self._block_tags:
            self._newline()

    def handle_data(self, data: str) -> None:
        if self._skip_depth:
            return
        if data.strip():
            self._chunks.append(data)

    def _newline(self) -> None:
        if self._chunks and not self._chunks[-1].endswith("\n"):
            self._chunks.append("\n")
