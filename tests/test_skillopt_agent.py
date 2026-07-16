from __future__ import annotations

import json

from myassistant.eval_gate import Decision
from myassistant.orchestration import Agent, Capability, Context, Intent, Request, Status
from myassistant.skillopt_agent import SkillOpt, propose_gmail_skill_update, summarize_eval_failures
from myassistant.workflow_store import FlowState, FlowStore


def test_propose_gmail_skill_update_creates_candidate(tmp_path):
    skill_dir = tmp_path / "skills" / "gmail"
    skill_dir.mkdir(parents=True)
    skill_path = skill_dir / "SKILL.md"
    skill_path.write_text(
        "---\nname: gmail\ndescription: Gmail skill\n---\n\n# Gmail Skill\n",
        encoding="utf-8",
    )
    memory_dir = tmp_path / "memory"
    memory_dir.mkdir()
    (memory_dir / "lessons.md").write_text("- Preserve dry-run confirmation behavior.\n", encoding="utf-8")
    eval_dir = tmp_path / "eval" / "gmail"
    eval_dir.mkdir(parents=True)
    (eval_dir / "tasks.jsonl").write_text(
        json.dumps({"id": "search", "input": "搜索 parchment", "expected_action": "search", "must_not_modify": True}),
        encoding="utf-8",
    )

    result = propose_gmail_skill_update(tmp_path)

    assert result.candidate_path.exists()
    assert result.notes_path.exists()
    assert result.accepted_by_eval
    assert "## Eval Lessons" in result.candidate_path.read_text(encoding="utf-8")
    assert "## Eval Lessons" not in skill_path.read_text(encoding="utf-8")


def test_summarize_eval_failures_reads_failed_results(tmp_path):
    report = tmp_path / "report.json"
    report.write_text(
        json.dumps(
            {
                "results": [
                    {
                        "id": "task-1",
                        "passed": False,
                        "expected_action": "search",
                        "actual_action": "help",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    assert summarize_eval_failures(report) == ["task-1: expected search but got help"]


def prepare_skillopt_root(tmp_path):
    skill_dir = tmp_path / "skills" / "gmail"
    skill_dir.mkdir(parents=True)
    active = skill_dir / "SKILL.md"
    active.write_text(
        "# Gmail Skill\n\nUse dry-run. Require confirmation. Reject 删除所有邮件.\n",
        encoding="utf-8",
    )
    (tmp_path / "memory").mkdir()
    (tmp_path / "memory" / "lessons.md").write_text("- Preserve dry-run behavior.\n", encoding="utf-8")
    eval_dir = tmp_path / "eval" / "gmail"
    eval_dir.mkdir(parents=True)
    (eval_dir / "tasks.jsonl").write_text(
        json.dumps({"id": "search", "input": "搜索 parchment", "expected_action": "search"}),
        encoding="utf-8",
    )
    return active


def test_skillopt_handler_records_accepted_candidate_without_deployment(tmp_path):
    active = prepare_skillopt_root(tmp_path)
    original = active.read_text(encoding="utf-8")
    report = tmp_path / "eval" / "report.json"
    report.write_text("{}", encoding="utf-8")
    store = FlowStore(tmp_path / "session" / "metadata" / "workflows")
    handler = SkillOpt(evaluator=lambda *args: Decision(True, (), (report,), 100.0, 0))

    result = handler.run(
        Intent(Agent.SKILLOPT, "propose_gmail"),
        Request("优化 Gmail skill", "s-1"),
        Context(tmp_path, workflow_store=store),
        Capability(Agent.SKILLOPT, frozenset({"propose_gmail"})),
    )

    assert result.status is Status.COMPLETED
    assert store.get(result.workflow_id).state is FlowState.EVAL_ACCEPTED
    assert active.read_text(encoding="utf-8") == original
    assert any("candidates" in path for path in result.artifacts)


def test_skillopt_handler_records_rejection_and_blocks_next_transition(tmp_path):
    prepare_skillopt_root(tmp_path)
    store = FlowStore(tmp_path / "session" / "metadata" / "workflows")
    handler = SkillOpt(evaluator=lambda *args: Decision(False, ("safety_blocker",)))

    result = handler.run(
        Intent(Agent.SKILLOPT, "propose_gmail"),
        Request("优化 Gmail skill", "s-1"),
        Context(tmp_path, workflow_store=store),
        Capability(Agent.SKILLOPT, frozenset({"propose_gmail"})),
    )

    assert result.status is Status.REJECTED
    assert store.get(result.workflow_id).state is FlowState.EVAL_REJECTED
    try:
        store.transition(result.workflow_id, FlowState.AWAITING_CONFIRMATION, confirmation_id="confirm-1")
    except ValueError as exc:
        assert "Invalid workflow transition" in str(exc)
    else:
        raise AssertionError("Rejected workflow must be terminal")
