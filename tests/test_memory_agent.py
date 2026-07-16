from __future__ import annotations

from myassistant.memory_agent import Memory, MemoryCandidate, consolidate_memory, extract_memory_candidates, passes_memory_gate
from myassistant.orchestration import Agent, Capability, Context, Intent, Request, Status


def test_extract_memory_candidates_from_summary():
    candidates = extract_memory_candidates("- tool_result: cleanup stayed dry-run and required confirmation")

    assert len(candidates) == 1
    assert candidates[0].category == "lessons"


def test_memory_gate_rejects_private_data():
    candidate = MemoryCandidate(
        id="private",
        category="lessons",
        scope="project",
        sensitivity="low",
        text="send to paul@example.com with token abc",
        source="test",
    )

    assert not passes_memory_gate(candidate)


def test_consolidate_memory_writes_lessons(tmp_path):
    summary_dir = tmp_path / "traces" / "gmail" / "summary"
    summary_dir.mkdir(parents=True)
    (summary_dir / "2026-07-07.md").write_text(
        "- tool_result: cleanup stayed dry-run and required confirmation\n",
        encoding="utf-8",
    )

    result = consolidate_memory(tmp_path)

    assert result.accepted == 1
    assert "cleanup stayed dry-run" in result.lessons_path.read_text(encoding="utf-8")
    assert result.index_path.exists()


def test_memory_handler_returns_shared_result_and_artifacts(tmp_path):
    summary_dir = tmp_path / "traces" / "gmail" / "summary"
    summary_dir.mkdir(parents=True)
    (summary_dir / "2026-07-07.md").write_text(
        "- tool_result: cleanup stayed dry-run and required confirmation\n",
        encoding="utf-8",
    )

    result = Memory().run(
        Intent(Agent.MEMORY, "consolidate"),
        Request("整理项目记忆", "s-1"),
        Context(tmp_path),
        Capability(Agent.MEMORY, frozenset({"consolidate"})),
    )

    assert result.status is Status.COMPLETED
    assert result.data == {"candidates": 1, "accepted": 1, "rejected": 0}
    assert result.artifacts == ("memory/lessons.md", "memory/MEMORY.md")
