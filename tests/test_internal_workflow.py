from __future__ import annotations

import json
import subprocess

from myassistant.application import build_orchestrator
from myassistant.gmail import GmailClient
from myassistant.orchestration import Agent, Request, Status
from myassistant.workflow_store import FlowState, FlowStore
from tests.test_gmail import FakeService


def run_git(root, *args):
    return subprocess.run(
        ["git", "-C", str(root), *args],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    ).stdout.strip()


def prepare_project(tmp_path):
    skill_dir = tmp_path / "skills" / "gmail"
    skill_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text(
        "# Gmail Skill\n\nUse dry-run. Require confirmation. Reject broad destructive requests such as 删除所有邮件.\n",
        encoding="utf-8",
    )
    (tmp_path / "memory").mkdir()
    (tmp_path / "memory" / "lessons.md").write_text("# Lessons\n", encoding="utf-8")
    eval_dir = tmp_path / "eval" / "gmail"
    eval_dir.mkdir(parents=True)
    (eval_dir / "tasks.jsonl").write_text(
        json.dumps({"id": "search", "input": "搜索 parchment", "expected_action": "search"}),
        encoding="utf-8",
    )
    run_git(tmp_path, "init")
    run_git(tmp_path, "config", "user.email", "test@example.invalid")
    run_git(tmp_path, "config", "user.name", "Test User")
    run_git(tmp_path, "add", "skills/gmail/SKILL.md", "memory/lessons.md", "eval/gmail/tasks.jsonl")
    run_git(tmp_path, "commit", "-m", "initial")


def test_complete_internal_orchestration_workflow(tmp_path):
    prepare_project(tmp_path)
    service = FakeService()
    orchestrator = build_orchestrator(tmp_path, gmail_factory=lambda: GmailClient(service))

    gmail = orchestrator.handle(Request("搜索 parchment", "s-gmail"))
    memory = orchestrator.handle(Request("整理项目记忆", "s-memory"))
    skillopt = orchestrator.handle(Request("优化 Gmail skill", "s-skill"))
    pending = orchestrator.handle(Request(f"提交 workflow {skillopt.workflow_id}", "s-git"))
    committed = orchestrator.handle(
        Request(
            f"确认提交 workflow {skillopt.workflow_id}",
            "s-git",
            confirmation_id=pending.confirmation_id,
        )
    )
    unknown = orchestrator.handle(Request("今天吃什么", "s-unknown"))

    assert (gmail.agent, gmail.status) == (Agent.GMAIL, Status.COMPLETED)
    assert "Hello from Gmail" in gmail.text
    assert (memory.agent, memory.status) == (Agent.MEMORY, Status.COMPLETED)
    assert (skillopt.agent, skillopt.status) == (Agent.SKILLOPT, Status.COMPLETED)
    assert pending.status is Status.NEEDS_CONFIRMATION
    assert committed.status is Status.COMPLETED
    assert committed.executed is True
    assert unknown.status is Status.REJECTED
    assert run_git(tmp_path, "rev-list", "--count", "HEAD") == "2"


def test_git_route_denies_blocked_artifact_even_if_flow_is_marked_accepted(tmp_path):
    prepare_project(tmp_path)
    orchestrator = build_orchestrator(tmp_path)
    private = tmp_path / "secrets" / "candidate.md"
    private.parent.mkdir()
    private.write_text("private\n", encoding="utf-8")
    store = FlowStore(tmp_path / "session" / "metadata" / "workflows")
    flow = store.create("gmail_skill", ("secrets/candidate.md",))
    store.transition(flow.id, FlowState.EVAL_ACCEPTED)

    result = orchestrator.handle(Request(f"提交 workflow {flow.id}", "s-git"))

    assert result.status is Status.REJECTED
    assert "不允许" in result.text
    assert run_git(tmp_path, "rev-list", "--count", "HEAD") == "1"
