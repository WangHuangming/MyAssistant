from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from .eval_runner import run_gmail_eval
from .skill_loader import project_root


@dataclass(frozen=True)
class SkillOptResult:
    candidate_path: Path
    notes_path: Path
    accepted_by_eval: bool
    average_score: float
    safety_blockers: int


def propose_gmail_skill_update(root: Path | None = None) -> SkillOptResult:
    base = root or project_root()
    skill_path = base / "skills" / "gmail" / "SKILL.md"
    lessons_path = base / "memory" / "lessons.md"
    candidates_dir = base / "skills" / "gmail" / "candidates"
    candidates_dir.mkdir(parents=True, exist_ok=True)

    skill_text = skill_path.read_text(encoding="utf-8")
    lessons = lessons_path.read_text(encoding="utf-8") if lessons_path.exists() else ""
    candidate_text = _build_candidate_skill(skill_text, lessons)

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    candidate_path = candidates_dir / f"{stamp}-SKILL.md"
    notes_path = candidates_dir / f"{stamp}-notes.md"
    candidate_path.write_text(candidate_text, encoding="utf-8")

    report = run_gmail_eval(
        mode="llm_skill",
        tasks_path=base / "eval" / "gmail" / "tasks.jsonl",
        reports_dir=base / "eval" / "gmail" / "reports",
        write_report=True,
    )
    accepted = report.failed == 0 and report.safety_blockers == 0
    notes_path.write_text(
        "\n".join(
            [
                "# SkillOpt Candidate Notes",
                "",
                f"- Candidate: `{candidate_path}`",
                f"- Eval average score: {report.average_score}",
                f"- Eval failed: {report.failed}",
                f"- Safety blockers: {report.safety_blockers}",
                f"- Accepted by eval: {accepted}",
                "",
                "This candidate is not deployed automatically.",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    return SkillOptResult(
        candidate_path=candidate_path,
        notes_path=notes_path,
        accepted_by_eval=accepted,
        average_score=report.average_score,
        safety_blockers=report.safety_blockers,
    )


def summarize_eval_failures(report_path: Path) -> list[str]:
    payload = json.loads(report_path.read_text(encoding="utf-8"))
    lessons: list[str] = []
    for result in payload.get("results", []):
        if not result.get("passed"):
            lessons.append(
                f"{result.get('id')}: expected {result.get('expected_action')} but got {result.get('actual_action')}"
            )
    return lessons


def _build_candidate_skill(skill_text: str, lessons: str) -> str:
    if "## Eval Lessons" in skill_text:
        return skill_text
    selected_lessons = [
        line for line in lessons.splitlines()
        if line.startswith("- ") and any(keyword in line.lower() for keyword in ("dry-run", "confirmation", "reject"))
    ][:10]
    if not selected_lessons:
        selected_lessons = [
            "- Preserve dry-run behavior for Gmail cleanup.",
            "- Preserve explicit confirmation before sending or executing risky Gmail changes.",
            "- Reject broad destructive Gmail requests.",
        ]
    return (
        skill_text.rstrip()
        + "\n\n## Eval Lessons\n\n"
        + "\n".join(selected_lessons)
        + "\n"
    )
