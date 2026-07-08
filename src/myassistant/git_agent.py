from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

from .skill_loader import project_root


ALLOWED_PREFIXES = (
    "skills/",
    "eval/",
    "docs/",
    "memory/project/",
    "memory/reference/",
)
ALLOWED_FILES = {
    "README.md",
    "ARCHITECTURE.md",
    "PHASE.md",
    ".gitignore",
    "memory/MEMORY.md",
    "memory/constraints.md",
    "memory/lessons.md",
}
PRIVATE_PREFIXES = (
    "secrets/",
    "data/",
    "traces/gmail/raw/",
    "traces/weixin/raw/",
    "session/",
    "memory/user/",
    "memory/feedback/",
)


@dataclass(frozen=True)
class GitAgentStatus:
    changed_paths: list[str]
    allowed_paths: list[str]
    blocked_paths: list[str]


def classify_paths(paths: list[str]) -> GitAgentStatus:
    normalized = [_normalize(path) for path in paths]
    allowed: list[str] = []
    blocked: list[str] = []
    for path in normalized:
        if is_allowed_path(path):
            allowed.append(path)
        else:
            blocked.append(path)
    return GitAgentStatus(changed_paths=normalized, allowed_paths=allowed, blocked_paths=blocked)


def is_allowed_path(path: str) -> bool:
    normalized = _normalize(path)
    if any(normalized.startswith(prefix) for prefix in PRIVATE_PREFIXES):
        return False
    return normalized in ALLOWED_FILES or any(normalized.startswith(prefix) for prefix in ALLOWED_PREFIXES)


def git_status(root: Path | None = None) -> GitAgentStatus:
    base = root or project_root()
    result = subprocess.run(
        ["git", "-c", f"safe.directory={base.as_posix()}", "-C", str(base), "status", "--short"],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    paths = []
    for line in result.stdout.splitlines():
        if not line.strip():
            continue
        paths.append(line[3:].strip())
    return classify_paths(paths)


def git_diff(paths: list[str] | None = None, root: Path | None = None) -> str:
    base = root or project_root()
    selected = [path for path in (paths or []) if is_allowed_path(path)]
    command = ["git", "-c", f"safe.directory={base.as_posix()}", "-C", str(base), "diff"]
    command.extend(selected)
    result = subprocess.run(command, check=False, capture_output=True, text=True, encoding="utf-8")
    return result.stdout


def build_commit_command(message: str, paths: list[str], root: Path | None = None) -> list[str]:
    base = root or project_root()
    status = classify_paths(paths)
    if status.blocked_paths:
        raise ValueError("Blocked private or unsupported paths: " + ", ".join(status.blocked_paths))
    return ["git", "-C", str(base), "commit", "-m", message, "--", *status.allowed_paths]


def _normalize(path: str) -> str:
    return path.replace("\\", "/").lstrip("./")
