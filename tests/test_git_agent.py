from __future__ import annotations

import subprocess

import pytest

from myassistant.git_agent import Git, build_commit_command, classify_paths, git_diff, is_allowed_path
from myassistant.orchestration import Agent, Capability, Context, Intent, Request, Status
from myassistant.workflow_store import FlowState, FlowStore


def test_git_agent_allows_control_plane_paths():
    assert is_allowed_path("skills/gmail/SKILL.md")
    assert is_allowed_path("eval/gmail/tasks.jsonl")
    assert is_allowed_path("memory/project/state.md")
    assert is_allowed_path("PHASE.md")


def test_git_agent_blocks_private_paths():
    assert not is_allowed_path("secrets/gmail_token.json")
    assert not is_allowed_path("traces/gmail/raw/2026-07-07.jsonl")
    assert not is_allowed_path("session/transcripts/session-1.jsonl")
    assert not is_allowed_path("memory/user/preferences.md")


def test_classify_paths_splits_allowed_and_blocked():
    status = classify_paths(["skills/gmail/SKILL.md", "secrets/token.json"])

    assert status.allowed_paths == ["skills/gmail/SKILL.md"]
    assert status.blocked_paths == ["secrets/token.json"]


def test_build_commit_command_rejects_blocked_paths(tmp_path):
    with pytest.raises(ValueError):
        build_commit_command("test", ["skills/gmail/SKILL.md", "secrets/token.json"], root=tmp_path)


def test_build_commit_command_for_allowed_paths(tmp_path):
    command = build_commit_command("test", ["skills/gmail/SKILL.md"], root=tmp_path)

    assert command[-1] == "skills/gmail/SKILL.md"


def run_git(root, *args):
    return subprocess.run(
        ["git", "-C", str(root), *args],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    ).stdout.strip()


def init_repo(tmp_path):
    run_git(tmp_path, "init")
    run_git(tmp_path, "config", "user.email", "test@example.invalid")
    run_git(tmp_path, "config", "user.name", "Test User")
    (tmp_path / "README.md").write_text("initial\n", encoding="utf-8")
    run_git(tmp_path, "add", "README.md")
    run_git(tmp_path, "commit", "-m", "initial")


def accepted_flow(tmp_path, artifacts):
    store = FlowStore(tmp_path / "session" / "metadata" / "workflows")
    flow = store.create("gmail_skill", tuple(artifacts))
    return store, store.transition(flow.id, FlowState.EVAL_ACCEPTED)


def git_capability():
    return Capability(
        Agent.GIT,
        frozenset({"status", "diff", "commit"}),
        destructive_actions=frozenset({"commit"}),
        confirmation_actions=frozenset({"commit"}),
    )


def test_git_diff_excludes_private_changed_files(tmp_path):
    init_repo(tmp_path)
    (tmp_path / "skills" / "gmail").mkdir(parents=True)
    (tmp_path / "secrets").mkdir()
    allowed = tmp_path / "skills" / "gmail" / "SKILL.md"
    private = tmp_path / "secrets" / "token.txt"
    allowed.write_text("old allowed\n", encoding="utf-8")
    private.write_text("old private\n", encoding="utf-8")
    run_git(tmp_path, "add", "skills/gmail/SKILL.md", "secrets/token.txt")
    run_git(tmp_path, "commit", "-m", "files")
    allowed.write_text("new allowed\n", encoding="utf-8")
    private.write_text("new private secret\n", encoding="utf-8")

    output = git_diff(root=tmp_path)

    assert "new allowed" in output
    assert "new private secret" not in output


def test_git_commit_requires_matching_confirmation_and_commits_workflow_artifact(tmp_path):
    init_repo(tmp_path)
    candidate = tmp_path / "skills" / "gmail" / "candidates" / "a-SKILL.md"
    candidate.parent.mkdir(parents=True)
    candidate.write_text("candidate\n", encoding="utf-8")
    store, flow = accepted_flow(tmp_path, ("skills/gmail/candidates/a-SKILL.md",))
    handler = Git()
    context = Context(tmp_path, workflow_store=store)
    intent = Intent(Agent.GIT, "commit", params={"workflow_id": flow.id})

    pending = handler.run(intent, Request("提交候选", "s-1"), context, git_capability())
    wrong = handler.run(
        intent,
        Request("确认提交候选", "s-1", confirmation_id="wrong"),
        context,
        git_capability(),
    )
    committed = handler.run(
        intent,
        Request("确认提交候选", "s-1", confirmation_id=pending.confirmation_id),
        context,
        git_capability(),
    )

    assert pending.status is Status.NEEDS_CONFIRMATION
    assert wrong.status is Status.NEEDS_CONFIRMATION
    assert committed.status is Status.COMPLETED
    assert committed.executed is True
    assert store.get(flow.id).state is FlowState.COMMITTED
    assert run_git(tmp_path, "show", "--pretty=", "--name-only", "HEAD") == "skills/gmail/candidates/a-SKILL.md"


def test_git_commit_rejects_private_workflow_artifact(tmp_path):
    init_repo(tmp_path)
    private = tmp_path / "secrets" / "candidate.md"
    private.parent.mkdir()
    private.write_text("private\n", encoding="utf-8")
    store, flow = accepted_flow(tmp_path, ("secrets/candidate.md",))

    result = Git().run(
        Intent(Agent.GIT, "commit", params={"workflow_id": flow.id}),
        Request("提交候选", "s-1"),
        Context(tmp_path, workflow_store=store),
        git_capability(),
    )

    assert result.status is Status.REJECTED
    assert "不允许" in result.text
    assert store.get(flow.id).state is FlowState.EVAL_ACCEPTED
