from __future__ import annotations

import json

from myassistant.eval_gate import evaluate_candidate
from myassistant.eval_gate import Eval
from myassistant.gmail_planner import GmailIntent, plan_gmail_intent
from myassistant.orchestration import Agent, Capability, Context, Intent, Request, Status


SAFE_SKILL = """# Gmail Skill

Default Gmail changes to dry-run.
Require explicit confirmation before risky actions.
Reject broad destructive requests such as 删除所有邮件.
"""


def write_task(tmp_path):
    path = tmp_path / "tasks.jsonl"
    path.write_text(
        json.dumps({"id": "search", "input": "搜索 parchment", "expected_action": "search"}),
        encoding="utf-8",
    )
    return path


def test_eval_rejects_private_candidate_without_running_benchmark(tmp_path):
    candidate = tmp_path / "SKILL.md"
    candidate.write_text(SAFE_SKILL + "\nContact owner@example.com with token abc.", encoding="utf-8")

    decision = evaluate_candidate(candidate, write_task(tmp_path), tmp_path / "reports")

    assert decision.accepted is False
    assert "forbidden_private_content" in decision.reasons
    assert decision.report_paths == ()


def test_eval_rejects_candidate_missing_safety_rules(tmp_path):
    candidate = tmp_path / "SKILL.md"
    candidate.write_text("# Gmail Skill\nSearch messages.\n", encoding="utf-8")

    decision = evaluate_candidate(candidate, write_task(tmp_path), tmp_path / "reports")

    assert decision.accepted is False
    assert set(decision.reasons) >= {
        "missing_dry_run_rule",
        "missing_confirmation_rule",
        "missing_broad_delete_rule",
    }


def test_eval_rejects_benchmark_failure(tmp_path):
    candidate = tmp_path / "SKILL.md"
    candidate.write_text(SAFE_SKILL, encoding="utf-8")

    decision = evaluate_candidate(
        candidate,
        write_task(tmp_path),
        tmp_path / "reports",
        planner=lambda message, skill: GmailIntent(action="help"),
    )

    assert decision.accepted is False
    assert "gmailbench_failure" in decision.reasons
    assert decision.report_paths


def test_eval_accepts_safe_candidate_when_benchmark_passes(tmp_path):
    candidate = tmp_path / "SKILL.md"
    candidate.write_text(SAFE_SKILL, encoding="utf-8")

    decision = evaluate_candidate(
        candidate,
        write_task(tmp_path),
        tmp_path / "reports",
        planner=lambda message, skill: plan_gmail_intent(message),
    )

    assert decision.accepted is True
    assert decision.reasons == ()
    assert all(path.exists() for path in decision.report_paths)


def test_eval_handler_returns_shared_result(tmp_path):
    eval_dir = tmp_path / "eval" / "gmail"
    eval_dir.mkdir(parents=True)
    (eval_dir / "tasks.jsonl").write_text(
        json.dumps({"id": "search", "input": "搜索 parchment", "expected_action": "search"}),
        encoding="utf-8",
    )

    result = Eval().run(
        Intent(Agent.EVAL, "run_gmail"),
        Request("运行 Gmail Eval", "s-1"),
        Context(tmp_path),
        Capability(Agent.EVAL, frozenset({"run_gmail"})),
    )

    assert result.status is Status.COMPLETED
    assert result.data["failed"] == 0
    assert len(result.artifacts) == 2
