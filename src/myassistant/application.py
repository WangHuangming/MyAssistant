from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from .eval_gate import Eval
from .gmail import GmailClient
from .gmail_agent import Gmail
from .git_agent import Git
from .memory_agent import Memory
from .orchestration import Agent, Capability, Context, Registry
from .orchestrator import Orchestrator
from .session_store import SessionStore
from .skill_loader import project_root
from .skillopt_agent import SkillOpt
from .trace_store import TraceStore
from .workflow_store import FlowStore


def build_orchestrator(
    root: Path | None = None,
    *,
    gmail_factory: Callable[[], GmailClient] | None = None,
) -> Orchestrator:
    base = root or project_root()
    registry = Registry()
    registry.register(
        Gmail(),
        Capability(agent=Agent.GMAIL, actions=frozenset({"handle_message"})),
    )
    registry.register(
        Memory(),
        Capability(
            agent=Agent.MEMORY,
            actions=frozenset({"consolidate"}),
            destructive_actions=frozenset({"consolidate"}),
        ),
    )
    registry.register(
        Eval(),
        Capability(agent=Agent.EVAL, actions=frozenset({"run_gmail"})),
    )
    registry.register(
        SkillOpt(),
        Capability(
            agent=Agent.SKILLOPT,
            actions=frozenset({"propose_gmail"}),
            destructive_actions=frozenset({"propose_gmail"}),
        ),
    )
    registry.register(
        Git(),
        Capability(
            agent=Agent.GIT,
            actions=frozenset({"status", "diff", "commit", "tag"}),
            destructive_actions=frozenset({"commit", "tag"}),
            confirmation_actions=frozenset({"commit", "tag"}),
        ),
    )
    context = Context(
        root=base,
        gmail_factory=gmail_factory,
        trace_store=TraceStore(base / "traces"),
        session_store=SessionStore(base / "session"),
        workflow_store=FlowStore(base / "session" / "metadata" / "workflows"),
    )
    return Orchestrator(registry, context)
