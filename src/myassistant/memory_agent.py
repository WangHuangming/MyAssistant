from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from .orchestration import Agent, Context, Handler, Intent, Request, Result
from .skill_loader import project_root


FORBIDDEN_PATTERNS = [
    re.compile(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}"),
    re.compile(r"(oauth|token|secret|password|credential)", re.IGNORECASE),
]


@dataclass(frozen=True)
class MemoryCandidate:
    id: str
    category: str
    scope: str
    sensitivity: str
    text: str
    source: str


@dataclass(frozen=True)
class MemoryConsolidationResult:
    candidates: int
    accepted: int
    rejected: int
    lessons_path: Path
    index_path: Path


class Memory(Handler):
    agent = Agent.MEMORY

    def _run(self, intent: Intent, request: Request, context: Context) -> Result:
        consolidation = consolidate_memory(context.root)
        return Result.completed(
            self.agent,
            (
                f"记忆整理完成：候选 {consolidation.candidates} 条，"
                f"接受 {consolidation.accepted} 条，拒绝 {consolidation.rejected} 条。"
            ),
            artifacts=(
                consolidation.lessons_path.relative_to(context.root).as_posix(),
                consolidation.index_path.relative_to(context.root).as_posix(),
            ),
            data={
                "candidates": consolidation.candidates,
                "accepted": consolidation.accepted,
                "rejected": consolidation.rejected,
            },
        )


def extract_memory_candidates(summary_text: str, source: str = "trace-summary") -> list[MemoryCandidate]:
    candidates: list[MemoryCandidate] = []
    for line in summary_text.splitlines():
        stripped = line.strip(" -")
        if not stripped:
            continue
        lowered = stripped.lower()
        if any(keyword in lowered for keyword in ("dry-run", "预演", "confirmation", "确认", "reject", "拒绝")):
            candidates.append(
                MemoryCandidate(
                    id=_slug(stripped),
                    category="lessons",
                    scope="project",
                    sensitivity="low",
                    text=stripped,
                    source=source,
                )
            )
    return candidates


def passes_memory_gate(candidate: MemoryCandidate) -> bool:
    if candidate.sensitivity not in {"low", "project"}:
        return False
    return not any(pattern.search(candidate.text) for pattern in FORBIDDEN_PATTERNS)


def consolidate_memory(root: Path | None = None) -> MemoryConsolidationResult:
    base = root or project_root()
    summary_dir = base / "traces" / "gmail" / "summary"
    lessons_path = base / "memory" / "lessons.md"
    index_path = base / "memory" / "MEMORY.md"
    all_candidates: list[MemoryCandidate] = []
    if summary_dir.exists():
        for path in sorted(summary_dir.glob("*.md")):
            all_candidates.extend(extract_memory_candidates(path.read_text(encoding="utf-8"), source=str(path)))

    accepted = [candidate for candidate in all_candidates if passes_memory_gate(candidate)]
    _ensure_memory_index(index_path)
    _append_lessons(lessons_path, accepted)
    return MemoryConsolidationResult(
        candidates=len(all_candidates),
        accepted=len(accepted),
        rejected=len(all_candidates) - len(accepted),
        lessons_path=lessons_path,
        index_path=index_path,
    )


def _append_lessons(path: Path, candidates: list[MemoryCandidate]) -> None:
    if not candidates:
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            path.write_text("# Lessons\n\nNo consolidated lessons yet.\n", encoding="utf-8")
        return
    existing = path.read_text(encoding="utf-8") if path.exists() else "# Lessons\n"
    lines = [existing.rstrip(), "", f"## Consolidated {date.today().isoformat()}", ""]
    seen = set(existing.splitlines())
    for candidate in candidates:
        entry = f"- {candidate.text}"
        if entry not in seen:
            lines.append(entry)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def _ensure_memory_index(path: Path) -> None:
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "# Memory Index\n\n"
        "- `lessons`: Sanitized reusable lessons from traces and eval failures. See `memory/lessons.md`.\n",
        encoding="utf-8",
    )


def _slug(text: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9\u4e00-\u9fff]+", "-", text).strip("-").lower()
    return cleaned[:80] or "memory-candidate"
