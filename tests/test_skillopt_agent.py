from __future__ import annotations

import json

from myassistant.skillopt_agent import propose_gmail_skill_update, summarize_eval_failures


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
