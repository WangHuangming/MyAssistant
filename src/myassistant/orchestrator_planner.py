from __future__ import annotations

import re
from typing import Any

from .orchestration import Agent, Intent


ALLOWED_ACTIONS: dict[Agent, frozenset[str]] = {
    Agent.GMAIL: frozenset({"handle_message"}),
    Agent.MEMORY: frozenset({"consolidate"}),
    Agent.EVAL: frozenset({"run_gmail"}),
    Agent.SKILLOPT: frozenset({"propose_gmail"}),
    Agent.GIT: frozenset({"status", "diff", "commit", "tag"}),
}

ALLOWED_PARAMS = frozenset({"gmail_intent", "workflow_id", "tag"})
EXECUTE_PHRASES = ("确认执行", "确认提交", "confirm", "execute")


def plan_intent(message: str, llm_intent: dict[str, Any] | None = None) -> Intent:
    if llm_intent:
        planned = _from_llm(message, llm_intent)
        if planned is not None:
            return planned
        return _clarify("模型返回了未授权的 Agent 或动作。")
    return _fallback(message)


def _from_llm(message: str, payload: dict[str, Any]) -> Intent | None:
    try:
        agent = Agent(str(payload.get("agent") or "").strip().lower())
    except ValueError:
        return None
    action = str(payload.get("action") or "").strip()
    if agent not in ALLOWED_ACTIONS or action not in ALLOWED_ACTIONS[agent]:
        return None
    raw_params = payload.get("params")
    params = (
        {key: value for key, value in raw_params.items() if key in ALLOWED_PARAMS}
        if isinstance(raw_params, dict)
        else {}
    )
    execute = bool(payload.get("execute")) and _is_explicit_confirmation(message)
    return Intent(
        agent=agent,
        action=action,
        params=params,
        execute=execute,
        reason=str(payload.get("reason") or "").strip(),
        source="llm",
    )


def _fallback(message: str) -> Intent:
    normalized = message.strip().lower()
    if _mentions_git(normalized):
        if "diff" in normalized or "差异" in normalized or "改动" in normalized:
            return Intent(Agent.GIT, "diff")
        if "commit" in normalized or "提交" in normalized:
            return Intent(
                Agent.GIT,
                "commit",
                params={"workflow_id": _extract_workflow_id(message)} if _extract_workflow_id(message) else {},
                execute=_is_explicit_confirmation(message),
            )
        if "tag" in normalized or "版本标签" in normalized:
            return Intent(Agent.GIT, "tag", execute=_is_explicit_confirmation(message))
        return Intent(Agent.GIT, "status")
    if "skillopt" in normalized or ("skill" in normalized and any(word in normalized for word in ("优化", "更新"))):
        return Intent(Agent.SKILLOPT, "propose_gmail")
    if "eval" in normalized or "评估" in normalized or "测评" in normalized:
        return Intent(Agent.EVAL, "run_gmail")
    if "记忆" in normalized or "memory" in normalized:
        return Intent(Agent.MEMORY, "consolidate")
    if _mentions_gmail(normalized):
        return Intent(Agent.GMAIL, "handle_message", execute=_is_explicit_confirmation(message))
    return _clarify("无法确定要调用哪个 Agent。")


def _mentions_git(message: str) -> bool:
    return "git" in message or "workflow" in message or "版本状态" in message or "版本管理" in message


def _mentions_gmail(message: str) -> bool:
    terms = (
        "gmail",
        "邮件",
        "邮箱",
        "parchment",
        "验证码",
        "发邮件",
        "搜索",
        "查找",
        "归档",
        "标记已读",
    )
    return any(term in message for term in terms)


def _is_explicit_confirmation(message: str) -> bool:
    lowered = message.lower()
    return any(phrase in lowered for phrase in EXECUTE_PHRASES)


def _extract_workflow_id(message: str) -> str | None:
    match = re.search(r"\b[a-fA-F0-9]{32}\b", message)
    return match.group(0).lower() if match else None


def _clarify(reason: str) -> Intent:
    return Intent(Agent.SYSTEM, "clarify", reason=reason)
