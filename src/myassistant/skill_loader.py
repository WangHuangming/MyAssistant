from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class DomainSkill:
    name: str
    path: Path
    content: str


def project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def load_domain_skill(name: str, root: Path | None = None) -> DomainSkill | None:
    base = root or project_root()
    path = base / "skills" / name / "SKILL.md"
    try:
        content = path.read_text(encoding="utf-8")
    except OSError:
        return None
    return DomainSkill(name=name, path=path, content=content)
