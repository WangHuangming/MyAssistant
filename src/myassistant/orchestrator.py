from __future__ import annotations

from dataclasses import asdict

from .orchestration import Agent, Context, Event, Registry, Request, Result, Status
from .orchestrator_planner import plan_intent


class Orchestrator:
    def __init__(self, registry: Registry, context: Context, planner=plan_intent) -> None:
        self._registry = registry
        self._context = context
        self._planner = planner

    def handle(self, request: Request) -> Result:
        self._append_transcript(
            request,
            {"role": "user", "content": request.text, "source": request.source, "run_id": request.run_id},
        )
        intent = self._planner(request.text, request.llm_intent)
        if intent.agent is Agent.SYSTEM:
            result = Result.rejected(Agent.SYSTEM, "请说明要处理 Gmail、记忆、评估、SkillOpt 还是 Git。")
            self._finish(request, result)
            return result

        self._record_event(request, intent.agent, "started", intent.action)
        try:
            handler = self._registry.handler(intent.agent)
            capability = self._registry.capability(intent.agent)
            result = handler.run(intent, request, self._context, capability)
        except LookupError:
            result = Result.failed(intent.agent, f"{intent.agent.value} Agent 尚未启用。")
        except Exception as exc:
            result = Result.failed(
                intent.agent,
                "Agent 执行失败，详细错误已记录在本地 trace。",
                data={"error_type": type(exc).__name__},
            )
        self._finish(request, result)
        return result

    def _finish(self, request: Request, result: Result) -> None:
        self._append_transcript(
            request,
            {
                "role": "assistant",
                "content": result.text,
                "agent": result.agent.value,
                "status": result.status.value,
                "run_id": request.run_id,
            },
        )
        if result.agent is not Agent.SYSTEM:
            self._append_sidechain(request, result)
            event_type = "completed" if result.status is not Status.FAILED else "failed"
            self._record_event(request, result.agent, event_type, result.status.value)

    def _append_transcript(self, request: Request, message: dict[str, object]) -> None:
        store = self._context.session_store
        if store is None:
            return
        try:
            store.append_transcript(request.session_id, message)
        except OSError:
            return

    def _append_sidechain(self, request: Request, result: Result) -> None:
        store = self._context.session_store
        if store is None:
            return
        try:
            store.append_subagent(
                request.session_id,
                result.agent.value,
                {
                    "role": "assistant",
                    "content": result.text,
                    "status": result.status.value,
                    "run_id": request.run_id,
                },
            )
        except OSError:
            return

    def _record_event(self, request: Request, agent: Agent, event_type: str, summary: str) -> None:
        store = self._context.trace_store
        if store is None:
            return
        event = Event(
            run_id=request.run_id,
            session_id=request.session_id,
            agent=agent,
            event_type=event_type,
            summary=summary,
        )
        try:
            store.append_raw(agent.value, asdict(event))
        except OSError:
            return
