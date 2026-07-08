from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from .skill_loader import project_root


EMAIL_RE = re.compile(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}")
SECRET_KEY_RE = re.compile(r"(token|secret|password|authorization|credential)", re.IGNORECASE)


@dataclass(frozen=True)
class TraceStore:
    root: Path

    @classmethod
    def default(cls) -> "TraceStore":
        return cls(project_root() / "traces")

    def append_raw(self, domain: str, record: dict[str, Any], day: date | None = None) -> Path:
        target_day = day or date.today()
        path = self.root / domain / "raw" / f"{target_day.isoformat()}.jsonl"
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **record,
        }
        _append_jsonl(path, payload)
        return path

    def write_summary(self, domain: str, record: dict[str, Any], day: date | None = None) -> Path:
        target_day = day or date.today()
        path = self.root / domain / "summary" / f"{target_day.isoformat()}.md"
        sanitized = sanitize_trace_record(record)
        lines = [
            f"## {datetime.now(timezone.utc).isoformat()}",
            "",
            f"- request: {sanitized.get('user_request', '')}",
            f"- skill_version: {sanitized.get('skill_version', '')}",
            f"- intent: `{json.dumps(sanitized.get('intent', {}), ensure_ascii=False)}`",
            f"- tool_result: {sanitized.get('tool_result', '')}",
            f"- error: {sanitized.get('error', '')}",
            "",
        ]
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as handle:
            handle.write("\n".join(lines))
        return path


def sanitize_trace_record(record: dict[str, Any]) -> dict[str, Any]:
    return {key: _sanitize_value(key, value) for key, value in record.items()}


def _sanitize_value(key: str, value: Any) -> Any:
    if SECRET_KEY_RE.search(key):
        return "[REDACTED]"
    if isinstance(value, str):
        compact = EMAIL_RE.sub("[EMAIL]", value)
        if len(compact) > 500:
            return compact[:497] + "..."
        return compact
    if isinstance(value, dict):
        return {child_key: _sanitize_value(child_key, child_value) for child_key, child_value in value.items()}
    if isinstance(value, list):
        return [_sanitize_value(key, item) for item in value[:20]]
    return value


def _append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False) + "\n")
