from __future__ import annotations

import pytest

from myassistant.workflow_store import FlowState, FlowStore


def test_flow_store_persists_allowed_transition_sequence(tmp_path):
    store = FlowStore(tmp_path / "workflows")
    flow = store.create("gmail_skill", ("skills/gmail/candidates/a-SKILL.md",))

    accepted = store.transition(flow.id, FlowState.EVAL_ACCEPTED, eval_report=("eval/report.json",))
    waiting = store.transition(accepted.id, FlowState.AWAITING_CONFIRMATION, confirmation_id="confirm-1")
    committed = store.transition(waiting.id, FlowState.COMMITTED)

    assert store.get(flow.id).state is FlowState.COMMITTED
    assert committed.confirmation_id == "confirm-1"
    assert [event["state"] for event in committed.events] == [
        "candidate_created",
        "eval_accepted",
        "awaiting_confirmation",
        "committed",
    ]


def test_flow_store_rejects_skipping_eval(tmp_path):
    store = FlowStore(tmp_path / "workflows")
    flow = store.create("gmail_skill", ("skills/gmail/candidates/a-SKILL.md",))

    with pytest.raises(ValueError, match="Invalid workflow transition"):
        store.transition(flow.id, FlowState.COMMITTED)


def test_flow_store_keeps_artifacts_immutable(tmp_path):
    store = FlowStore(tmp_path / "workflows")
    flow = store.create("gmail_skill", ("skills/gmail/candidates/a-SKILL.md",))

    with pytest.raises(ValueError, match="artifacts are immutable"):
        store.transition(
            flow.id,
            FlowState.EVAL_ACCEPTED,
            artifacts=("skills/gmail/SKILL.md",),
        )


def test_flow_store_rejects_confirmation_id_reuse(tmp_path):
    store = FlowStore(tmp_path / "workflows")
    first = store.create("gmail_skill", ("skills/gmail/candidates/a-SKILL.md",))
    second = store.create("gmail_skill", ("skills/gmail/candidates/b-SKILL.md",))
    store.transition(first.id, FlowState.EVAL_ACCEPTED)
    store.transition(second.id, FlowState.EVAL_ACCEPTED)
    store.transition(first.id, FlowState.AWAITING_CONFIRMATION, confirmation_id="confirm-1")

    with pytest.raises(ValueError, match="already belongs"):
        store.transition(second.id, FlowState.AWAITING_CONFIRMATION, confirmation_id="confirm-1")


def test_rejected_flow_is_terminal(tmp_path):
    store = FlowStore(tmp_path / "workflows")
    flow = store.create("gmail_skill", ("skills/gmail/candidates/a-SKILL.md",))
    store.transition(flow.id, FlowState.EVAL_REJECTED, eval_report=("eval/report.json",))

    with pytest.raises(ValueError, match="Invalid workflow transition"):
        store.transition(flow.id, FlowState.AWAITING_CONFIRMATION, confirmation_id="confirm-1")
