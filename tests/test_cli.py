from __future__ import annotations

import json
from pathlib import Path

from myassistant import cli
from myassistant.config import AppConfig, GmailConfig
from myassistant.gmail import GmailAuthError
from myassistant.orchestration import Agent, Result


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


def test_cli_weixin_bridge_help(capsys):
    code = cli.main(["bridge", "weixin", "--text", "帮助"])

    assert code == 0
    assert "不会使用 OCR" in capsys.readouterr().out


def test_cli_weixin_bridge_json_non_command(capsys):
    code = cli.main(["bridge", "weixin", "--text", "今天吃什么", "--json"])

    assert code == 0
    output = capsys.readouterr().out
    assert '"ok": true' in output
    assert '"handled": false' in output


def test_cli_weixin_bridge_routes_gmail(monkeypatch, capsys):
    from myassistant.gmail import GmailClient
    from tests.test_gmail import FakeService

    monkeypatch.setattr(cli, "load_config", lambda: fake_config(require_confirmation=True))
    monkeypatch.setattr(cli, "build_gmail_service", lambda **kwargs: FakeService())
    monkeypatch.setattr(cli, "GmailClient", GmailClient)

    code = cli.main(["bridge", "weixin", "--text", "搜索 parchment"])

    assert code == 0
    assert "parchment" in capsys.readouterr().out


def test_cli_weixin_bridge_reports_gmail_auth_error(monkeypatch, capsys):
    monkeypatch.setattr(cli, "load_config", lambda: fake_config(require_confirmation=True))
    monkeypatch.setattr(
        cli,
        "build_gmail_service",
        lambda **kwargs: (_ for _ in ()).throw(GmailAuthError("missing client secret")),
    )

    code = cli.main(["bridge", "weixin", "--text", "搜索 parchment", "--json"])

    assert code == 4
    output = capsys.readouterr().out
    assert '"ok": false' in output
    assert "missing client secret" in output


class FakeOrchestrator:
    def __init__(self, result):
        self.result = result
        self.requests = []

    def handle(self, request):
        self.requests.append(request)
        return self.result


def test_cli_assistant_run_serializes_shared_result(monkeypatch, capsys):
    fake = FakeOrchestrator(Result.completed(Agent.GIT, "clean", data={"changed_paths": []}))
    monkeypatch.setattr(cli, "build_orchestrator", lambda **kwargs: fake)

    code = cli.main(
        ["assistant", "run", "--text", "查看项目 git 状态", "--session-id", "s-1", "--json"]
    )

    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["agent"] == "git"
    assert payload["status"] == "completed"
    assert fake.requests[0].session_id == "s-1"


def test_cli_assistant_run_passes_confirmation_without_building_gmail(monkeypatch, capsys):
    fake = FakeOrchestrator(Result.completed(Agent.GIT, "committed", executed=True))
    monkeypatch.setattr(cli, "build_orchestrator", lambda **kwargs: fake)
    monkeypatch.setattr(
        cli,
        "build_gmail_service",
        lambda **kwargs: (_ for _ in ()).throw(AssertionError("Gmail must stay lazy")),
    )

    code = cli.main(
        [
            "assistant",
            "run",
            "--text",
            "确认提交 workflow abc",
            "--confirm",
            "confirm-1",
        ]
    )

    assert code == 0
    assert fake.requests[0].confirmation_id == "confirm-1"
    assert "committed" in capsys.readouterr().out
