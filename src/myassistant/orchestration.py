from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any
from uuid import uuid4


class Agent(str, Enum):
    SYSTEM = "system"
    GMAIL = "gmail"
    MEMORY = "memory"
    EVAL = "eval"
    SKILLOPT = "skillopt"
    GIT = "git"


class Status(str, Enum):
    COMPLETED = "completed"
    NEEDS_CONFIRMATION = "needs_confirmation"
    REJECTED = "rejected"
    FAILED = "failed"


@dataclass(frozen=True)
class Request:
    text: str
    session_id: str
    source: str = "local"
    confirmation_id: str | None = None
    llm_intent: dict[str, Any] | None = None
    run_id: str = field(default_factory=lambda: uuid4().hex)


@dataclass(frozen=True)
class Intent:
    agent: Agent
    action: str
    params: dict[str, Any] = field(default_factory=dict)
    execute: bool = False
    reason: str = ""
    source: str = "fallback"


@dataclass(frozen=True)
class Result:
    agent: Agent
    status: Status
    text: str
    executed: bool = False
    confirmation_id: str | None = None
    workflow_id: str | None = None
    artifacts: tuple[str, ...] = ()
    data: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def completed(
        cls,
        agent: Agent,
        text: str,
        *,
        executed: bool = False,
        workflow_id: str | None = None,
        artifacts: tuple[str, ...] = (),
        data: dict[str, Any] | None = None,
    ) -> Result:
        return cls(
            agent=agent,
            status=Status.COMPLETED,
            text=text,
            executed=executed,
            workflow_id=workflow_id,
            artifacts=artifacts,
            data=data or {},
        )

    @classmethod
    def confirmation_required(
        cls,
        agent: Agent,
        text: str,
        confirmation_id: str,
        *,
        workflow_id: str | None = None,
        artifacts: tuple[str, ...] = (),
        data: dict[str, Any] | None = None,
    ) -> Result:
        return cls(
            agent=agent,
            status=Status.NEEDS_CONFIRMATION,
            text=text,
            confirmation_id=confirmation_id,
            workflow_id=workflow_id,
            artifacts=artifacts,
            data=data or {},
        )

    @classmethod
    def rejected(
        cls,
        agent: Agent,
        text: str,
        *,
        workflow_id: str | None = None,
        data: dict[str, Any] | None = None,
    ) -> Result:
        return cls(
            agent=agent,
            status=Status.REJECTED,
            text=text,
            workflow_id=workflow_id,
            data=data or {},
        )

    @classmethod
    def failed(cls, agent: Agent, text: str, *, data: dict[str, Any] | None = None) -> Result:
        return cls(agent=agent, status=Status.FAILED, text=text, data=data or {})


@dataclass(frozen=True)
class Context:
    root: Path
    gmail_factory: Any | None = None
    trace_store: Any | None = None
    session_store: Any | None = None
    workflow_store: Any | None = None


@dataclass(frozen=True)
class Event:
    run_id: str
    session_id: str
    agent: Agent
    event_type: str
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    summary: str = ""
    data: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Capability:
    agent: Agent
    actions: frozenset[str]
    destructive_actions: frozenset[str] = frozenset()
    concurrency_safe_actions: frozenset[str] = frozenset()
    confirmation_actions: frozenset[str] = frozenset()

    def __post_init__(self) -> None:
        for name, values in (
            ("destructive_actions", self.destructive_actions),
            ("concurrency_safe_actions", self.concurrency_safe_actions),
            ("confirmation_actions", self.confirmation_actions),
        ):
            unknown = values - self.actions
            if unknown:
                raise ValueError(f"{name} contains unknown actions: {sorted(unknown)}")

    def allows(self, action: str) -> bool:
        return action in self.actions

    def is_destructive(self, action: str) -> bool:
        return action in self.destructive_actions

    def is_concurrency_safe(self, action: str) -> bool:
        return action in self.concurrency_safe_actions

    def requires_confirmation(self, action: str) -> bool:
        return action in self.confirmation_actions


class Handler:
    agent: Agent

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        if "run" in cls.__dict__:
            raise TypeError(f"{cls.__name__} must implement _run; run is the shared lifecycle method")

    def run(
        self,
        intent: Intent,
        request: Request,
        context: Context,
        capability: Capability,
    ) -> Result:
        if intent.agent is not self.agent or capability.agent is not self.agent:
            raise ValueError("Handler, intent, and capability agents must match")
        if not capability.allows(intent.action):
            raise ValueError(f"Action is not allowed for {self.agent.value}: {intent.action}")
        result = self._run(intent, request, context)
        if not isinstance(result, Result):
            raise TypeError("Handler _run must return Result")
        if result.agent is not self.agent:
            raise ValueError("Handler returned a result for another agent")
        return result

    def _run(self, intent: Intent, request: Request, context: Context) -> Result:
        raise NotImplementedError


class Registry:
    def __init__(self) -> None:
        self._handlers: dict[Agent, Handler] = {}
        self._capabilities: dict[Agent, Capability] = {}

    def register(self, handler: Handler, capability: Capability) -> None:
        if handler.agent is not capability.agent:
            raise ValueError("Handler and capability agents must match")
        if handler.agent in self._handlers:
            raise ValueError(f"Agent is already registered: {handler.agent.value}")
        self._handlers[handler.agent] = handler
        self._capabilities[handler.agent] = capability

    def handler(self, agent: Agent) -> Handler:
        try:
            return self._handlers[agent]
        except KeyError as exc:
            raise LookupError(f"Agent is not registered: {agent.value}") from exc

    def capability(self, agent: Agent) -> Capability:
        try:
            return self._capabilities[agent]
        except KeyError as exc:
            raise LookupError(f"Agent is not registered: {agent.value}") from exc

    def registered(self) -> tuple[Agent, ...]:
        return tuple(self._handlers)
