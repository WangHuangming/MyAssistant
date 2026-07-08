from __future__ import annotations

import pytest

from myassistant.git_agent import build_commit_command, classify_paths, is_allowed_path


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
