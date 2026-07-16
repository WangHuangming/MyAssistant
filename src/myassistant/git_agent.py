from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from .orchestration import Agent, Context, Handler, Intent, Request, Result
from .skill_loader import project_root
from .workflow_store import FlowState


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


@dataclass(frozen=True)
class Commit:
    committed: bool
    commit_sha: str | None
    paths: tuple[str, ...]
    message: str


class Git(Handler):
    agent = Agent.GIT

    def _run(self, intent: Intent, request: Request, context: Context) -> Result:
        if intent.action == "status":
            status = git_status(context.root)
            return Result.completed(
                self.agent,
                _format_status(status),
                data={
                    "changed_paths": status.changed_paths,
                    "allowed_paths": status.allowed_paths,
                    "blocked_paths": status.blocked_paths,
                },
            )
        if intent.action == "diff":
            output = git_diff(root=context.root)
            return Result.completed(self.agent, output or "没有可展示的白名单路径改动。")
        if intent.action == "commit":
            return self._commit(intent, request, context)
        return Result.rejected(self.agent, "这个 Git 动作尚未启用。")

    def _commit(self, intent: Intent, request: Request, context: Context) -> Result:
        store = context.workflow_store
        if store is None:
            raise RuntimeError("Workflow store is not configured")
        flow_id = str(intent.params.get("workflow_id") or "")
        if not flow_id:
            return Result.rejected(self.agent, "提交前需要明确的 workflow_id。")
        try:
            flow = store.get(flow_id)
        except (LookupError, ValueError):
            return Result.rejected(self.agent, "找不到对应的 Workflow。")

        classification = classify_paths(list(flow.artifacts))
        if classification.blocked_paths:
            return Result.rejected(
                self.agent,
                "Workflow 包含不允许提交的路径：" + ", ".join(classification.blocked_paths),
                workflow_id=flow.id,
            )
        if flow.state is FlowState.EVAL_ACCEPTED:
            confirmation_id = uuid4().hex
            flow = store.transition(
                flow.id,
                FlowState.AWAITING_CONFIRMATION,
                confirmation_id=confirmation_id,
            )
            return Result.confirmation_required(
                self.agent,
                "候选已通过评估。请携带 confirmation_id 再次确认提交。",
                confirmation_id=confirmation_id,
                workflow_id=flow.id,
                artifacts=flow.artifacts,
            )
        if flow.state is not FlowState.AWAITING_CONFIRMATION:
            return Result.rejected(self.agent, f"当前 Workflow 状态不能提交：{flow.state.value}", workflow_id=flow.id)
        if request.confirmation_id != flow.confirmation_id:
            return Result.confirmation_required(
                self.agent,
                "确认 ID 不匹配，未执行 Git 提交。",
                confirmation_id=flow.confirmation_id or "",
                workflow_id=flow.id,
                artifacts=flow.artifacts,
            )

        message = f"chore: accept {flow.kind} candidate"
        commit = commit_paths(context.root, message, list(flow.artifacts))
        if not commit.committed:
            return Result.failed(
                self.agent,
                "Git 提交失败，Workflow 保持等待确认状态。",
                data={"paths": list(commit.paths)},
            )
        store.transition(flow.id, FlowState.COMMITTED)
        return Result.completed(
            self.agent,
            f"已提交 Workflow {flow.id}：{commit.commit_sha}",
            executed=True,
            workflow_id=flow.id,
            artifacts=flow.artifacts,
            data={"commit_sha": commit.commit_sha},
        )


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
    if paths is None:
        selected = git_status(base).allowed_paths
    else:
        status = classify_paths(paths)
        if status.blocked_paths:
            raise ValueError("Blocked private or unsupported paths: " + ", ".join(status.blocked_paths))
        selected = status.allowed_paths
    if not selected:
        return ""
    command = ["git", "-c", f"safe.directory={base.as_posix()}", "-C", str(base), "diff"]
    command.extend(["--", *selected])
    result = subprocess.run(command, check=False, capture_output=True, text=True, encoding="utf-8")
    return result.stdout


def commit_paths(root: Path, message: str, paths: list[str]) -> Commit:
    status = classify_paths(paths)
    if status.blocked_paths or not status.allowed_paths:
        raise ValueError("Blocked private or unsupported paths: " + ", ".join(status.blocked_paths))
    for path in status.allowed_paths:
        if not (root / path).exists():
            raise ValueError(f"Workflow artifact does not exist: {path}")

    prefix = ["git", "-c", f"safe.directory={root.as_posix()}", "-C", str(root)]
    add = subprocess.run(
        [*prefix, "add", "--", *status.allowed_paths],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if add.returncode:
        return Commit(False, None, tuple(status.allowed_paths), message)

    staged = subprocess.run(
        [*prefix, "diff", "--cached", "--name-only", "--", *status.allowed_paths],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    staged_paths = [_normalize(path) for path in staged.stdout.splitlines() if path.strip()]
    if staged.returncode or set(staged_paths) != set(status.allowed_paths):
        return Commit(False, None, tuple(status.allowed_paths), message)

    committed = subprocess.run(
        [*prefix, "commit", "-m", message, "--", *status.allowed_paths],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if committed.returncode:
        return Commit(False, None, tuple(status.allowed_paths), message)
    sha = subprocess.run(
        [*prefix, "rev-parse", "HEAD"],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
    ).stdout.strip()
    return Commit(True, sha or None, tuple(status.allowed_paths), message)


def build_commit_command(message: str, paths: list[str], root: Path | None = None) -> list[str]:
    base = root or project_root()
    status = classify_paths(paths)
    if status.blocked_paths:
        raise ValueError("Blocked private or unsupported paths: " + ", ".join(status.blocked_paths))
    return ["git", "-C", str(base), "commit", "-m", message, "--", *status.allowed_paths]


def _normalize(path: str) -> str:
    return path.replace("\\", "/").lstrip("./")


def _format_status(status: GitAgentStatus) -> str:
    if not status.changed_paths:
        return "Git 工作区没有改动。"
    lines = [f"Git 检测到 {len(status.changed_paths)} 个改动路径。"]
    if status.allowed_paths:
        lines.append("可管理：" + ", ".join(status.allowed_paths))
    if status.blocked_paths:
        lines.append("受保护：" + ", ".join(status.blocked_paths))
    return "\n".join(lines)
