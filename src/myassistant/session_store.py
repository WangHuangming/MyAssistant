from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .skill_loader import project_root


@dataclass(frozen=True)
class SessionStore:
    root: Path

    @classmethod
    def default(cls) -> "SessionStore":
        return cls(project_root() / "session")

    def append_transcript(self, session_id: str, message: dict[str, Any]) -> Path:
        path = self.root / "transcripts" / f"{session_id}.jsonl"
        _append_jsonl(path, _with_timestamp(message))
        return path

    def append_subagent(self, session_id: str, agent_id: str, message: dict[str, Any]) -> Path:
        path = self.root / "subagents" / session_id / f"agent-{agent_id}.jsonl"
        _append_jsonl(path, _with_timestamp(message))
        return path

    def write_metadata(self, session_id: str, metadata: dict[str, Any]) -> Path:
        path = self.root / "metadata" / f"{session_id}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(_with_timestamp(metadata), ensure_ascii=False, indent=2), encoding="utf-8")
        return path

    def read_transcript(self, session_id: str) -> list[dict[str, Any]]:
        path = self.root / "transcripts" / f"{session_id}.jsonl"
        if not path.exists():
            return []
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _with_timestamp(payload: dict[str, Any]) -> dict[str, Any]:
    return {"timestamp": datetime.now(timezone.utc).isoformat(), **payload}


def _append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False) + "\n")
