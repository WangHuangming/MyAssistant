from __future__ import annotations

from pathlib import Path

from myassistant import cli
from myassistant.config import AppConfig, GmailConfig
from myassistant.gmail import GmailAuthError


class FakeClient:
    def __init__(self, service):
        self.service = service

    def send_message(self, to: str, subject: str, body: str) -> str:
        return "sent-1"


def fake_config(require_confirmation: bool = True) -> AppConfig:
    return AppConfig(
        gmail=GmailConfig(
            credentials_file=Path("unused.json"),
            token_file=Path("unused-token.json"),
            scopes=("scope",),
        ),
        require_confirmation=require_confirmation,
        local_llm_base_url="http://localhost:11434/v1",
        local_llm_model="qwen3.5:9b",
    )


def test_cli_refuses_send_without_confirmation(monkeypatch, capsys):
    monkeypatch.setattr(cli, "load_config", lambda: fake_config(require_confirmation=True))
    monkeypatch.setattr(cli, "build_gmail_service", lambda **kwargs: object())
    monkeypatch.setattr(cli, "GmailClient", FakeClient)

    code = cli.main(
        [
            "gmail",
            "send",
            "--to",
            "to@example.com",
            "--subject",
            "Subject",
            "--body",
            "Body",
        ]
    )

    assert code == 3
    assert "Refusing to send without --yes" in capsys.readouterr().out


def test_cli_sends_with_explicit_confirmation(monkeypatch, capsys):
    monkeypatch.setattr(cli, "load_config", lambda: fake_config(require_confirmation=True))
    monkeypatch.setattr(cli, "build_gmail_service", lambda **kwargs: object())
    monkeypatch.setattr(cli, "GmailClient", FakeClient)

    code = cli.main(
        [
            "gmail",
            "send",
            "--to",
            "to@example.com",
            "--subject",
            "Subject",
            "--body",
            "Body",
            "--yes",
        ]
    )

    assert code == 0
    assert "Sent message: sent-1" in capsys.readouterr().out


def test_cli_reports_gmail_auth_error(monkeypatch, capsys):
    monkeypatch.setattr(cli, "load_config", lambda: fake_config(require_confirmation=True))
    monkeypatch.setattr(
        cli,
        "build_gmail_service",
        lambda **kwargs: (_ for _ in ()).throw(GmailAuthError("missing client secret")),
    )

    code = cli.main(["gmail", "list", "--limit", "1"])

    assert code == 4
    assert "Gmail authorization error: missing client secret" in capsys.readouterr().out


def test_cli_runs_gmail_eval_without_writing_report(capsys):
    code = cli.main(["eval", "gmail", "--mode", "llm_skill", "--no-write-report"])

    assert code == 0
    output = capsys.readouterr().out
    assert '"mode": "llm_skill"' in output
