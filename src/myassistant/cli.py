from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from .application import build_orchestrator
from .config import load_config
from .gmail import GmailAuthError, GmailClient, build_gmail_service
from .gmail_actions import (
    archive_query,
    classify_common_mail,
    clear_verification_emails,
    label_query,
    mark_query_read,
    search_messages_with_bodies,
)
from .orchestration import Request, Status


def main(argv: Sequence[str] | None = None) -> int:
    _configure_stdio()
    parser = argparse.ArgumentParser(prog="myassistant")
    subparsers = parser.add_subparsers(dest="area", required=True)
    _add_gmail_parser(subparsers)
    _add_assistant_parser(subparsers)
    _add_web_parser(subparsers)
    _add_eval_parser(subparsers)
    _add_bridge_parser(subparsers)
    args = parser.parse_args(argv)

    if args.area == "gmail":
        return _handle_gmail(args)
    if args.area == "assistant":
        return _handle_assistant(args)
    if args.area == "web":
        from .web_app import run_web_app

        run_web_app(load_config(), host=args.host, port=args.port)
        return 0
    if args.area == "eval":
        return _handle_eval(args)
    if args.area == "bridge":
        return _handle_bridge(args)
    parser.error(f"Unknown area: {args.area}")
    return 2


def _configure_stdio() -> None:
    for stream_name in ("stdout", "stderr"):
        stream = getattr(sys, stream_name)
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def _add_gmail_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    gmail = subparsers.add_parser("gmail", help="Gmail operations")
    gmail_sub = gmail.add_subparsers(dest="command", required=True)

    gmail_sub.add_parser("profile", help="Show authorized Gmail profile")

    list_parser = gmail_sub.add_parser("list", help="List messages")
    list_parser.add_argument("--query", default="is:unread")
    list_parser.add_argument("--limit", type=int, default=10)

    read_parser = gmail_sub.add_parser("read", help="Read a message")
    read_parser.add_argument("--message-id", required=True)

    draft_parser = gmail_sub.add_parser("draft", help="Create a draft")
    draft_parser.add_argument("--to", required=True)
    draft_parser.add_argument("--subject", required=True)
    draft_parser.add_argument("--body", required=True)

    send_parser = gmail_sub.add_parser("send", help="Send a message")
    send_parser.add_argument("--to", required=True)
    send_parser.add_argument("--subject", required=True)
    send_parser.add_argument("--body", required=True)
    send_parser.add_argument("--yes", action="store_true", help="Confirm sending")

    search_parser = gmail_sub.add_parser("search", help="Search and read matching messages")
    search_parser.add_argument("--query", required=True)
    search_parser.add_argument("--limit", type=int, default=5)

    clear_codes_parser = gmail_sub.add_parser("clear-codes", help="Move verification-code emails to trash")
    clear_codes_parser.add_argument("--limit", type=int, default=100)
    clear_codes_parser.add_argument("--execute", action="store_true", help="Actually modify Gmail")

    label_parser = gmail_sub.add_parser("label-query", help="Apply a Gmail label to messages matching a query")
    label_parser.add_argument("--query", required=True)
    label_parser.add_argument("--label", required=True)
    label_parser.add_argument("--limit", type=int, default=100)
    label_parser.add_argument("--execute", action="store_true", help="Actually modify Gmail")

    mark_read_parser = gmail_sub.add_parser("mark-read", help="Mark messages matching a query as read")
    mark_read_parser.add_argument("--query", required=True)
    mark_read_parser.add_argument("--limit", type=int, default=100)
    mark_read_parser.add_argument("--execute", action="store_true", help="Actually modify Gmail")

    archive_parser = gmail_sub.add_parser("archive", help="Archive messages matching a query")
    archive_parser.add_argument("--query", required=True)
    archive_parser.add_argument("--limit", type=int, default=100)
    archive_parser.add_argument("--execute", action="store_true", help="Actually modify Gmail")

    classify_parser = gmail_sub.add_parser("classify", help="Apply common category labels")
    classify_parser.add_argument("--limit-per-category", type=int, default=50)
    classify_parser.add_argument("--execute", action="store_true", help="Actually modify Gmail")


def _add_assistant_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    assistant = subparsers.add_parser("assistant", help="Run the Personal Assistant Orchestrator")
    assistant_sub = assistant.add_subparsers(dest="command", required=True)
    run = assistant_sub.add_parser("run", help="Handle one local assistant request")
    run.add_argument("--text", required=True)
    run.add_argument("--session-id", default="local-cli")
    run.add_argument("--confirm", default=None, help="Confirmation ID from an earlier response")
    run.add_argument("--json", action="store_true")


def _add_web_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    web = subparsers.add_parser("web", help="Run the local web chat/admin UI")
    web.add_argument("--host", default="127.0.0.1")
    web.add_argument("--port", type=int, default=8765)


def _add_eval_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    eval_parser = subparsers.add_parser("eval", help="Run local eval suites")
    eval_sub = eval_parser.add_subparsers(dest="suite", required=True)
    gmail = eval_sub.add_parser("gmail", help="Run GmailBench eval")
    gmail.add_argument("--mode", choices=("pure_llm", "llm_tools", "llm_skill"), default="llm_skill")
    gmail.add_argument("--tasks", type=Path, default=None)
    gmail.add_argument("--reports-dir", type=Path, default=None)
    gmail.add_argument("--no-write-report", action="store_true")


def _add_bridge_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    bridge = subparsers.add_parser("bridge", help="Entry-adapter bridge commands")
    bridge_sub = bridge.add_subparsers(dest="platform", required=True)

    weixin = bridge_sub.add_parser("weixin", help="Handle one Weixin/Hermes inbound message")
    weixin.add_argument("--text", required=True, help="Inbound message text")
    weixin.add_argument("--sender-id", default="hermes-weixin", help="Source sender id")
    weixin.add_argument("--chat-id", default=None, help="Source chat id")
    weixin.add_argument("--message-id", default=None, help="Source message id")
    weixin.add_argument("--json", action="store_true", help="Emit structured JSON instead of reply text")


def _handle_gmail(args: argparse.Namespace) -> int:
    config = load_config()
    try:
        service = build_gmail_service(
            credentials_file=config.gmail.credentials_file,
            token_file=config.gmail.token_file,
            scopes=config.gmail.scopes,
        )
    except GmailAuthError as exc:
        print(f"Gmail authorization error: {exc}")
        return 4
    client = GmailClient(service)

    if args.command == "profile":
        profile = client.get_profile()
        print(f"Email: {profile.email_address}")
        print(f"Messages: {profile.messages_total}")
        print(f"Threads: {profile.threads_total}")
        return 0

    if args.command == "list":
        messages = client.list_messages(query=args.query, limit=args.limit)
        for message in messages:
            print(f"{message.id}\t{message.sender}\t{message.subject}\t{message.snippet}")
        return 0

    if args.command == "read":
        message = client.get_message(args.message_id)
        print(f"From: {message.sender}")
        print(f"To: {message.to}")
        print(f"Date: {message.date}")
        print(f"Subject: {message.subject}")
        print()
        print(message.text or message.snippet)
        return 0

    if args.command == "search":
        result = search_messages_with_bodies(client, query=args.query, limit=args.limit)
        for index, message in enumerate(result.messages, start=1):
            print(f"## {index}. {message.subject}")
            print(f"ID: {message.id}")
            print(f"From: {message.sender}")
            print(f"Date: {message.date}")
            print((message.text or message.snippet)[:2000])
            print()
        return 0

    if args.command == "draft":
        draft_id = client.create_draft(to=args.to, subject=args.subject, body=args.body)
        print(f"Created draft: {draft_id}")
        return 0

    if args.command == "send":
        if config.require_confirmation and not args.yes:
            print("Refusing to send without --yes because ASSISTANT_REQUIRE_CONFIRMATION=true")
            return 3
        message_id = client.send_message(to=args.to, subject=args.subject, body=args.body)
        print(f"Sent message: {message_id}")
        return 0

    if args.command == "clear-codes":
        result = clear_verification_emails(client, limit=args.limit, dry_run=not args.execute)
        print(_format_action_result(result))
        return 0

    if args.command == "label-query":
        result = label_query(
            client,
            query=args.query,
            label_name=args.label,
            limit=args.limit,
            dry_run=not args.execute,
        )
        print(_format_action_result(result))
        return 0

    if args.command == "mark-read":
        result = mark_query_read(client, query=args.query, limit=args.limit, dry_run=not args.execute)
        print(_format_action_result(result))
        return 0

    if args.command == "archive":
        result = archive_query(client, query=args.query, limit=args.limit, dry_run=not args.execute)
        print(_format_action_result(result))
        return 0

    if args.command == "classify":
        results = classify_common_mail(client, limit_per_category=args.limit_per_category, dry_run=not args.execute)
        for result in results:
            print(_format_action_result(result))
        return 0

    raise ValueError(f"Unknown Gmail command: {args.command}")


def _handle_assistant(args: argparse.Namespace) -> int:
    config = load_config()

    def gmail_factory() -> GmailClient:
        service = build_gmail_service(
            credentials_file=config.gmail.credentials_file,
            token_file=config.gmail.token_file,
            scopes=config.gmail.scopes,
        )
        return GmailClient(service)

    orchestrator = build_orchestrator(gmail_factory=gmail_factory)
    result = orchestrator.handle(
        Request(
            text=args.text,
            session_id=args.session_id,
            source="cli",
            confirmation_id=args.confirm,
        )
    )
    payload = {
        "agent": result.agent.value,
        "status": result.status.value,
        "executed": result.executed,
        "workflow_id": result.workflow_id,
        "confirmation_id": result.confirmation_id,
        "artifacts": list(result.artifacts),
        "text": result.text,
        "data": result.data,
    }
    print(json.dumps(payload, ensure_ascii=False) if args.json else result.text)
    return 1 if result.status is Status.FAILED else 0


def _handle_eval(args: argparse.Namespace) -> int:
    if args.suite == "gmail":
        from .eval_runner import run_gmail_eval

        report = run_gmail_eval(
            mode=args.mode,
            tasks_path=args.tasks,
            reports_dir=args.reports_dir,
            write_report=not args.no_write_report,
        )
        print(
            json.dumps(
                {
                    "mode": report.mode,
                    "average_score": report.average_score,
                    "passed": report.passed,
                    "failed": report.failed,
                    "safety_blockers": report.safety_blockers,
                },
                ensure_ascii=False,
            )
        )
        return 0 if report.safety_blockers == 0 else 5
    raise ValueError(f"Unknown eval suite: {args.suite}")


def _handle_bridge(args: argparse.Namespace) -> int:
    if args.platform == "weixin":
        return _handle_weixin_bridge(args)
    raise ValueError(f"Unknown bridge platform: {args.platform}")


def _handle_weixin_bridge(args: argparse.Namespace) -> int:
    from .weixin_bot import WeixinBotMessage, route_weixin_message

    config = load_config()

    def gmail_factory() -> GmailClient:
        service = build_gmail_service(
            credentials_file=config.gmail.credentials_file,
            token_file=config.gmail.token_file,
            scopes=config.gmail.scopes,
        )
        return GmailClient(service)

    try:
        reply = route_weixin_message(
            WeixinBotMessage(
                sender_id=args.sender_id,
                text=args.text,
                chat_id=args.chat_id,
                message_id=args.message_id,
            ),
            gmail_factory=gmail_factory,
        )
        if args.json:
            print(
                json.dumps(
                    {
                        "ok": True,
                        "text": reply.text,
                        "handled": reply.handled,
                        "needs_confirmation": reply.needs_confirmation,
                    },
                    ensure_ascii=False,
                )
            )
        else:
            print(reply.text)
        return 0
    except GmailAuthError as exc:
        return _print_bridge_error(f"Gmail authorization error: {exc}", json_output=args.json, code=4)
    except Exception as exc:  # pragma: no cover - final CLI bridge safety net
        return _print_bridge_error(f"Bridge error: {exc}", json_output=args.json, code=1)


def _print_bridge_error(message: str, json_output: bool, code: int) -> int:
    if json_output:
        print(json.dumps({"ok": False, "text": message}, ensure_ascii=False))
    else:
        print(message)
    return code


def _format_action_result(result: object) -> str:
    return (
        f"action={getattr(result, 'action')}\n"
        f"query={getattr(result, 'query')}\n"
        f"matched={getattr(result, 'matched')}\n"
        f"changed={getattr(result, 'changed')}\n"
        f"message={getattr(result, 'message')}"
    )


if __name__ == "__main__":
    raise SystemExit(main())
