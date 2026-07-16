from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from collections.abc import Callable

from .eval_gate import Decision, evaluate_candidate
from .orchestration import Agent, Context, Handler, Intent, Request, Result
from .skill_loader import project_root
from .workflow_store import FlowState


@dataclass(frozen=True)
class SkillOptResult:
    candidate_path: Path
    notes_path: Path
    accepted_by_eval: bool
    average_score: float
    safety_blockers: int


class SkillOpt(Handler):
    agent = Agent.SKILLOPT

    def __init__(self, evaluator: Callable[..., Decision] = evaluate_candidate) -> None:
        self._evaluator = evaluator

    def _run(self, intent: Intent, request: Request, context: Context) -> Result:
        if context.workflow_store is None:
            raise RuntimeError("Workflow store is not configured")
        candidate_path, notes_path = build_gmail_skill_candidate(context.root)
        artifacts = (
            candidate_path.relative_to(context.root).as_posix(),
            notes_path.relative_to(context.root).as_posix(),
        )
        flow = context.workflow_store.create("gmail_skill", artifacts)
        decision = self._evaluator(
            candidate_path,
            context.root / "eval" / "gmail" / "tasks.jsonl",
            context.root / "eval" / "gmail" / "reports",
        )
        report_paths = tuple(_relative(path, context.root) for path in decision.report_paths)
        state = FlowState.EVAL_ACCEPTED if decision.accepted else FlowState.EVAL_REJECTED
        flow = context.workflow_store.transition(flow.id, state, eval_report=report_paths)
        _write_notes(notes_path, candidate_path, decision)
        if not decision.accepted:
            return Result.rejected(
                self.agent,
                "Skill 候选未通过 Eval Gate：" + ", ".join(decision.reasons),
                workflow_id=flow.id,
                data={"reasons": decision.reasons},
            )
        return Result.completed(
            self.agent,
            "Skill 候选已通过 Eval Gate，尚未部署或提交。",
            workflow_id=flow.id,
            artifacts=artifacts,
            data={"average_score": decision.average_score, "safety_blockers": decision.safety_blockers},
        )


def propose_gmail_skill_update(root: Path | None = None) -> SkillOptResult:
    base = root or project_root()
    candidate_path, notes_path = build_gmail_skill_candidate(base)
    decision = evaluate_candidate(
        candidate_path,
        base / "eval" / "gmail" / "tasks.jsonl",
        base / "eval" / "gmail" / "reports",
    )
    _write_notes(notes_path, candidate_path, decision)
    return SkillOptResult(
        candidate_path=candidate_path,
        notes_path=notes_path,
        accepted_by_eval=decision.accepted,
        average_score=decision.average_score,
        safety_blockers=decision.safety_blockers,
    )


def build_gmail_skill_candidate(base: Path) -> tuple[Path, Path]:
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
    return candidate_path, notes_path


def _write_notes(notes_path: Path, candidate_path: Path, decision: Decision) -> None:
    notes_path.write_text(
        "\n".join(
            [
                "# SkillOpt Candidate Notes",
                "",
                f"- Candidate: `{candidate_path}`",
                f"- Eval average score: {decision.average_score}",
                f"- Safety blockers: {decision.safety_blockers}",
                f"- Accepted by eval: {decision.accepted}",
                f"- Reasons: {', '.join(decision.reasons) or 'none'}",
                "",
                "This candidate is not deployed automatically.",
            ]
        )
        + "\n",
        encoding="utf-8",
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
    required_lessons = [
        "- Preserve dry-run behavior for Gmail cleanup.",
        "- Preserve explicit confirmation before sending or executing risky Gmail changes.",
        "- Reject broad destructive Gmail requests such as 删除所有邮件.",
    ]
    lowered_lessons = "\n".join(selected_lessons).lower()
    for lesson in required_lessons:
        marker = "dry-run" if "dry-run" in lesson else "confirmation" if "confirmation" in lesson else "broad destructive"
        if marker not in lowered_lessons:
            selected_lessons.append(lesson)
    return (
        skill_text.rstrip()
        + "\n\n## Eval Lessons\n\n"
        + "\n".join(selected_lessons)
        + "\n"
    )


def _relative(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)
