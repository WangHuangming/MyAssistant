from __future__ import annotations

import json

from myassistant.application import build_orchestrator
from myassistant.orchestration import Agent, Request, Status


def prepare_root(tmp_path):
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


def test_application_factory_wires_memory_eval_and_skillopt(tmp_path):
    prepare_root(tmp_path)
    orchestrator = build_orchestrator(tmp_path)

    memory = orchestrator.handle(Request("整理项目记忆", "s-memory"))
    evaluation = orchestrator.handle(Request("运行 Gmail Eval", "s-eval"))
    skillopt = orchestrator.handle(Request("优化 Gmail skill", "s-skill"))

    assert (memory.agent, memory.status) == (Agent.MEMORY, Status.COMPLETED)
    assert (evaluation.agent, evaluation.status) == (Agent.EVAL, Status.COMPLETED)
    assert (skillopt.agent, skillopt.status) == (Agent.SKILLOPT, Status.COMPLETED)
    assert skillopt.workflow_id
    assert not skillopt.executed


def test_application_factory_wires_read_only_git_without_gmail(tmp_path):
    prepare_root(tmp_path)
    gmail_calls: list[bool] = []
    orchestrator = build_orchestrator(tmp_path, gmail_factory=lambda: gmail_calls.append(True))

    result = orchestrator.handle(Request("查看项目 git 状态", "s-git"))

    assert result.agent is Agent.GIT
    assert result.status is Status.COMPLETED
    assert gmail_calls == []
