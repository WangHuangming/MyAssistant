from __future__ import annotations

from myassistant.orchestration import Agent, Result
from myassistant.web_app import handle_chat


class FakeOrchestrator:
    def __init__(self):
        self.requests = []

    def handle(self, request):
        self.requests.append(request)
        return Result.confirmation_required(
            Agent.GIT,
            "confirm",
            "confirm-1",
            workflow_id="flow-1",
            artifacts=("skills/gmail/candidates/a-SKILL.md",),
        )


def test_web_chat_uses_shared_request_and_result_shape():
    orchestrator = FakeOrchestrator()

    payload = handle_chat(
        {"message": "提交候选", "session_id": "web-1", "confirmation_id": "previous"},
        orchestrator,
    )

    assert orchestrator.requests[0].source == "web"
    assert orchestrator.requests[0].confirmation_id == "previous"
    assert payload == {
        "ok": True,
        "agent": "git",
        "status": "needs_confirmation",
        "executed": False,
        "workflow_id": "flow-1",
        "confirmation_id": "confirm-1",
        "artifacts": ["skills/gmail/candidates/a-SKILL.md"],
        "text": "confirm",
    }
