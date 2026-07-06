from __future__ import annotations

import base64
import json

from myassistant.gmail import GmailClient, _token_has_scopes
from myassistant.gmail_actions import clear_verification_emails, label_query


def _body(text: str) -> dict[str, str]:
    return {"data": base64.urlsafe_b64encode(text.encode("utf-8")).decode("ascii")}


class FakeRequest:
    def __init__(self, value):
        self.value = value

    def execute(self):
        return self.value


class FakeMessages:
    def __init__(self):
        self.sent_bodies = []
        self.trashed_ids = []
        self.modified_bodies = []

    def list(self, **kwargs):
        assert kwargs["userId"] == "me"
        return FakeRequest({"messages": [{"id": "msg-1"}]})

    def get(self, **kwargs):
        if kwargs["format"] == "metadata":
            return FakeRequest(
                {
                    "id": kwargs["id"],
                    "threadId": "thread-1",
                    "snippet": "short snippet",
                    "payload": {
                        "headers": [
                            {"name": "Subject", "value": "Status"},
                            {"name": "From", "value": "sender@example.com"},
                        ]
                    },
                }
            )
        return FakeRequest(
            {
                "id": kwargs["id"],
                "threadId": "thread-1",
                "snippet": "short snippet",
                "payload": {
                    "mimeType": "text/plain",
                    "headers": [
                        {"name": "Subject", "value": "Status"},
                        {"name": "From", "value": "sender@example.com"},
                        {"name": "To", "value": "me@example.com"},
                        {"name": "Date", "value": "Mon, 1 Jan 2026 10:00:00 +0000"},
                    ],
                    "body": _body("Hello from Gmail"),
                },
            }
        )

    def send(self, **kwargs):
        self.sent_bodies.append(kwargs["body"])
        return FakeRequest({"id": "sent-1"})

    def trash(self, **kwargs):
        self.trashed_ids.append(kwargs["id"])
        return FakeRequest({"id": kwargs["id"]})

    def batchModify(self, **kwargs):
        self.modified_bodies.append(kwargs["body"])
        return FakeRequest({})


class FakeLabels:
    def __init__(self):
        self.created_bodies = []

    def list(self, **kwargs):
        assert kwargs["userId"] == "me"
        return FakeRequest({"labels": [{"id": "Label_1", "name": "Existing"}]})

    def create(self, **kwargs):
        self.created_bodies.append(kwargs["body"])
        return FakeRequest({"id": "Label_2", "name": kwargs["body"]["name"]})


class FakeDrafts:
    def __init__(self):
        self.created_bodies = []

    def create(self, **kwargs):
        self.created_bodies.append(kwargs["body"])
        return FakeRequest({"id": "draft-1"})


class FakeUsers:
    def __init__(self):
        self._messages = FakeMessages()
        self._drafts = FakeDrafts()
        self._labels = FakeLabels()

    def messages(self):
        return self._messages

    def drafts(self):
        return self._drafts

    def labels(self):
        return self._labels

    def getProfile(self, **kwargs):
        assert kwargs["userId"] == "me"
        return FakeRequest(
            {
                "emailAddress": "me@example.com",
                "messagesTotal": 100,
                "threadsTotal": 50,
                "historyId": "history-1",
            }
        )


class FakeService:
    def __init__(self):
        self._users = FakeUsers()

    def users(self):
        return self._users


def test_list_messages_returns_summaries():
    client = GmailClient(FakeService())

    messages = client.list_messages(query="is:unread", limit=5)

    assert len(messages) == 1
    assert messages[0].id == "msg-1"
    assert messages[0].subject == "Status"
    assert messages[0].sender == "sender@example.com"


def test_get_profile_returns_account_metadata():
    client = GmailClient(FakeService())

    profile = client.get_profile()

    assert profile.email_address == "me@example.com"
    assert profile.messages_total == 100
    assert profile.threads_total == 50


def test_get_message_extracts_text_and_headers():
    client = GmailClient(FakeService())

    message = client.get_message("msg-1")

    assert message.subject == "Status"
    assert message.sender == "sender@example.com"
    assert message.to == "me@example.com"
    assert message.text == "Hello from Gmail"


def test_create_draft_returns_draft_id():
    service = FakeService()
    client = GmailClient(service)

    draft_id = client.create_draft("to@example.com", "Subject", "Body")

    assert draft_id == "draft-1"
    assert service.users().drafts().created_bodies[0]["message"]["raw"]


def test_send_message_returns_message_id():
    service = FakeService()
    client = GmailClient(service)

    message_id = client.send_message("to@example.com", "Subject", "Body")

    assert message_id == "sent-1"
    assert service.users().messages().sent_bodies[0]["raw"]


def test_trash_messages_moves_each_message_to_trash():
    service = FakeService()
    client = GmailClient(service)

    count = client.trash_messages(["msg-1", "msg-2"])

    assert count == 2
    assert service.users().messages().trashed_ids == ["msg-1", "msg-2"]


def test_apply_label_creates_label_and_batch_modifies_messages():
    service = FakeService()
    client = GmailClient(service)

    count = client.apply_label(["msg-1"], "New Label")

    assert count == 1
    assert service.users().labels().created_bodies[0]["name"] == "New Label"
    assert service.users().messages().modified_bodies[0]["addLabelIds"] == ["Label_2"]


def test_clear_verification_emails_dry_run_does_not_trash():
    service = FakeService()
    client = GmailClient(service)

    result = clear_verification_emails(client, limit=5, dry_run=True)

    assert result.matched == 1
    assert result.changed == 0
    assert service.users().messages().trashed_ids == []


def test_label_query_dry_run_does_not_modify_messages():
    service = FakeService()
    client = GmailClient(service)

    result = label_query(client, query="parchment", label_name="School", dry_run=True)

    assert result.matched == 1
    assert result.changed == 0
    assert service.users().messages().modified_bodies == []


def test_get_message_converts_html_to_text():
    class HtmlMessages(FakeMessages):
        def get(self, **kwargs):
            return FakeRequest(
                {
                    "id": kwargs["id"],
                    "threadId": "thread-1",
                    "snippet": "html snippet",
                    "payload": {
                        "mimeType": "multipart/alternative",
                        "headers": [
                            {"name": "Subject", "value": "HTML"},
                            {"name": "From", "value": "sender@example.com"},
                        ],
                        "parts": [
                            {
                                "mimeType": "text/html",
                                "body": _body(
                                    "<html><head><style>.x{}</style></head><body>"
                                    "<h1>Hello</h1><p>Line&nbsp;one<br>Line two</p>"
                                    "</body></html>"
                                ),
                            }
                        ],
                    },
                }
            )

    class HtmlUsers(FakeUsers):
        def __init__(self):
            self._messages = HtmlMessages()
            self._drafts = FakeDrafts()

    class HtmlService(FakeService):
        def __init__(self):
            self._users = HtmlUsers()

    client = GmailClient(HtmlService())

    message = client.get_message("msg-1")

    assert "<html>" not in message.text
    assert "Hello" in message.text
    assert "Line one" in message.text
    assert "Line two" in message.text


def test_token_has_scopes_requires_all_requested_scopes(tmp_path):
    token = tmp_path / "token.json"
    token.write_text(
        json.dumps({"scopes": ["https://www.googleapis.com/auth/gmail.readonly"]}),
        encoding="utf-8",
    )

    assert _token_has_scopes(token, ("https://www.googleapis.com/auth/gmail.readonly",))
    assert not _token_has_scopes(
        token,
        (
            "https://www.googleapis.com/auth/gmail.readonly",
            "https://www.googleapis.com/auth/gmail.compose",
        ),
    )
