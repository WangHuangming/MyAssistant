from __future__ import annotations

import json
from dataclasses import asdict, dataclass, replace
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from uuid import uuid4


class FlowState(str, Enum):
    CANDIDATE_CREATED = "candidate_created"
    EVAL_ACCEPTED = "eval_accepted"
    EVAL_REJECTED = "eval_rejected"
    AWAITING_CONFIRMATION = "awaiting_confirmation"
    COMMITTED = "committed"


TRANSITIONS: dict[FlowState, frozenset[FlowState]] = {
    FlowState.CANDIDATE_CREATED: frozenset({FlowState.EVAL_ACCEPTED, FlowState.EVAL_REJECTED}),
    FlowState.EVAL_ACCEPTED: frozenset({FlowState.AWAITING_CONFIRMATION}),
    FlowState.AWAITING_CONFIRMATION: frozenset({FlowState.COMMITTED}),
    FlowState.EVAL_REJECTED: frozenset(),
    FlowState.COMMITTED: frozenset(),
}


@dataclass(frozen=True)
class Flow:
    id: str
    kind: str
    state: FlowState
    artifacts: tuple[str, ...]
    eval_report: tuple[str, ...]
    confirmation_id: str | None
    created_at: str
    updated_at: str
    events: tuple[dict[str, str], ...]


class FlowStore:
    def __init__(self, root: Path) -> None:
        self.root = root

    def create(self, kind: str, artifacts: tuple[str, ...]) -> Flow:
        now = _now()
        flow = Flow(
            id=uuid4().hex,
            kind=kind,
            state=FlowState.CANDIDATE_CREATED,
            artifacts=artifacts,
            eval_report=(),
            confirmation_id=None,
            created_at=now,
            updated_at=now,
            events=({"state": FlowState.CANDIDATE_CREATED.value, "timestamp": now},),
        )
        self._write(flow)
        return flow

    def get(self, flow_id: str) -> Flow:
        path = self._path(flow_id)
        if not path.exists():
            raise LookupError(f"Workflow does not exist: {flow_id}")
        payload = json.loads(path.read_text(encoding="utf-8"))
        return Flow(
            id=payload["id"],
            kind=payload["kind"],
            state=FlowState(payload["state"]),
            artifacts=tuple(payload["artifacts"]),
            eval_report=tuple(payload.get("eval_report", ())),
            confirmation_id=payload.get("confirmation_id"),
            created_at=payload["created_at"],
            updated_at=payload["updated_at"],
            events=tuple(payload.get("events", ())),
        )

    def transition(
        self,
        flow_id: str,
        state: FlowState,
        *,
        artifacts: tuple[str, ...] | None = None,
        eval_report: tuple[str, ...] | None = None,
        confirmation_id: str | None = None,
    ) -> Flow:
        current = self.get(flow_id)
        if artifacts is not None and artifacts != current.artifacts:
            raise ValueError("Workflow artifacts are immutable")
        if state not in TRANSITIONS[current.state]:
            raise ValueError(f"Invalid workflow transition: {current.state.value} -> {state.value}")
        if state is FlowState.AWAITING_CONFIRMATION:
            if not confirmation_id:
                raise ValueError("A confirmation ID is required")
            self._ensure_confirmation_available(flow_id, confirmation_id)
        elif confirmation_id is not None and confirmation_id != current.confirmation_id:
            raise ValueError("Confirmation ID can only be assigned while awaiting confirmation")

        now = _now()
        updated = replace(
            current,
            state=state,
            eval_report=eval_report if eval_report is not None else current.eval_report,
            confirmation_id=confirmation_id or current.confirmation_id,
            updated_at=now,
            events=(*current.events, {"state": state.value, "timestamp": now}),
        )
        self._write(updated)
        return updated

    def _ensure_confirmation_available(self, flow_id: str, confirmation_id: str) -> None:
        if not self.root.exists():
            return
        for path in self.root.glob("*.json"):
            payload = json.loads(path.read_text(encoding="utf-8"))
            if payload.get("id") != flow_id and payload.get("confirmation_id") == confirmation_id:
                raise ValueError(f"Confirmation ID already belongs to workflow {payload['id']}")

    def _write(self, flow: Flow) -> None:
        path = self._path(flow.id)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".json.tmp")
        payload = asdict(flow)
        payload["state"] = flow.state.value
        temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        temporary.replace(path)

    def _path(self, flow_id: str) -> Path:
        if not flow_id or any(character not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_" for character in flow_id):
            raise ValueError("Invalid workflow ID")
        return self.root / f"{flow_id}.json"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()
