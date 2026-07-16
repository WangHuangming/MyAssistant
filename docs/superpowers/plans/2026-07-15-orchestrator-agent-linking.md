# Orchestrator-to-Agent Linking Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Implementation status:** Completed on 2026-07-15 with documented deviations: class names were shortened, Git tag planning was deferred, and generic local-LLM routing remains separate from the deterministic allowlisted Planner.

**Goal:** Connect the Orchestrator to Gmail, Memory, Eval Gate, SkillOpt, and Git through one typed, traceable, permission-aware runtime before doing more Hermes/Weixin bridge work.

**Architecture:** Keep `agent.py` as the backward-compatible public facade and use an `Orchestrator` that routes allowlisted intents through `Registry`. Handlers return `Result`; persisted Workflow state proves Eval Gate approval and user confirmation before Git mutations. CLI and Web call only the Orchestrator, while Hermes/Weixin integration remains out of scope.

**Tech Stack:** Python 3.13, standard-library dataclasses/enums/protocols, pytest, existing Gmail API client, Ollama-compatible local LLM, JSON/JSONL session and trace storage, Git subprocess commands.

## Global Constraints

- The Personal Assistant remains the only business Orchestrator.
- Gmail, Memory, Eval Gate, SkillOpt, and Git are behind the Orchestrator; they never reply directly to entry adapters.
- Gmail modifications remain dry-run by default, and sending or executing risky actions requires explicit confirmation.
- SkillOpt may create candidates but must not deploy them directly.
- Git Agent may mutate Git only for whitelisted paths, after Eval Gate acceptance where applicable, and after explicit user confirmation.
- Git push and rollback are not implemented in this plan; status, diff, commit, and local version tag planning are the first supported Git surface.
- Private paths, raw traces, user memory, OAuth material, and session transcripts must never enter a Git commit.
- Local LLM failure must fall back to deterministic routing or a clarification response, never broader authority.
- Existing Gmail CLI behavior and `handle_user_message(...)` callers must remain compatible during migration.
- Hermes/iLink and `bridge weixin` receive no new behavior in this plan.

---

## Target File Map

| File | Responsibility |
|---|---|
| `src/myassistant/orchestration.py` | Shared request, intent, result, status, and confirmation contracts. |
| `src/myassistant/orchestrator_planner.py` | Allowlisted Orchestrator intent validation plus deterministic fallback routing. |
| `src/myassistant/orchestrator.py` | Agent registry, dispatch, workflow coordination, trace/session recording. |
| `src/myassistant/agent.py` | Compatibility facade that delegates existing Gmail calls to the Orchestrator. |
| `src/myassistant/gmail_agent.py` | Adapter from shared Orchestrator contracts to Gmail planner/tool runtime. |
| `src/myassistant/memory_agent.py` | Existing memory logic plus a shared-contract adapter entry point. |
| `src/myassistant/eval_gate.py` | Candidate validation and explicit accept/reject decision. |
| `src/myassistant/eval_runner.py` | Candidate-aware eval execution with injectable planning for tests. |
| `src/myassistant/skillopt_agent.py` | Candidate generation only; consumes Eval Gate through dependency injection. |
| `src/myassistant/workflow_store.py` | Persist pending/accepted/rejected maintenance and Git workflow state. |
| `src/myassistant/git_agent.py` | Safe status/diff plus confirmed commit and local tag execution. |
| `src/myassistant/cli.py` | Local `assistant run` entry point for Orchestrator testing and use. |
| `src/myassistant/web_app.py` | Route `/api/chat` through the Orchestrator instead of Gmail directly. |
| `tests/test_orchestration.py` | Shared contract and result serialization tests. |
| `tests/test_orchestrator_planner.py` | Routing, validation, and fallback tests. |
| `tests/test_orchestrator.py` | Registry, dispatch, confirmation, and trace tests. |
| `tests/test_gmail_agent.py` | Gmail adapter tests. |
| `tests/test_eval_gate.py` | Candidate acceptance/rejection tests. |
| `tests/test_workflow_store.py` | Workflow persistence and state-transition tests. |
| `tests/test_git_agent.py` | Git execution boundary tests in temporary repositories. |
| `tests/test_cli.py` | Orchestrator CLI tests. |
| `tests/test_web_app.py` | Web-to-Orchestrator routing tests. |
| `PHASE.md` | Replace misleading completion labels with integration phases and evidence. |
| `docs/architecture/implementation-plan.md` | Record internal orchestration as the current priority. |

---

### Task 1: Define the Shared Agent Contract

**Files:**
- Create: `src/myassistant/orchestration.py`
- Create: `tests/test_orchestration.py`

**Interfaces:**
- Produces: `AgentName`, `RunStatus`, `AssistantRequest`, `OrchestratorIntent`, `AgentResult`, `ExecutionContext`, and `AgentHandler`.
- Consumes: no project-specific runtime modules.

- [ ] **Step 1: Write failing contract tests**

```python
from myassistant.orchestration import (
    AgentName,
    AgentResult,
    AssistantRequest,
    RunStatus,
)


def test_request_defaults_to_local_source():
    request = AssistantRequest(text="run gmail eval", session_id="s-1")
    assert request.source == "local"
    assert request.confirmation_id is None


def test_agent_result_exposes_confirmation_without_execution():
    result = AgentResult.confirmation_required(
        agent=AgentName.GIT,
        text="Confirm commit",
        confirmation_id="confirm-1",
        artifacts=("skills/gmail/SKILL.md",),
    )
    assert result.status is RunStatus.NEEDS_CONFIRMATION
    assert not result.executed
    assert result.confirmation_id == "confirm-1"
```

- [ ] **Step 2: Run the tests and verify the missing-module failure**

Run: `python -m pytest tests/test_orchestration.py -v`

Expected: FAIL with `ModuleNotFoundError: No module named 'myassistant.orchestration'`.

- [ ] **Step 3: Implement immutable shared contracts**

```python
class AgentName(str, Enum):
    GMAIL = "gmail"
    MEMORY = "memory"
    EVAL = "eval"
    SKILLOPT = "skillopt"
    GIT = "git"


class RunStatus(str, Enum):
    COMPLETED = "completed"
    NEEDS_CONFIRMATION = "needs_confirmation"
    REJECTED = "rejected"
    FAILED = "failed"


@dataclass(frozen=True)
class AssistantRequest:
    text: str
    session_id: str
    source: str = "local"
    confirmation_id: str | None = None
    llm_intent: dict[str, Any] | None = None


@dataclass(frozen=True)
class OrchestratorIntent:
    agent: AgentName
    action: str
    parameters: dict[str, Any] = field(default_factory=dict)
    execute: bool = False
    reason: str = ""
    source: str = "fallback"


@dataclass(frozen=True)
class AgentResult:
    agent: AgentName
    status: RunStatus
    text: str
    executed: bool = False
    confirmation_id: str | None = None
    workflow_id: str | None = None
    artifacts: tuple[str, ...] = ()
    data: dict[str, Any] = field(default_factory=dict)
```

Define `AgentHandler` as a protocol with `run(intent, request, context) -> AgentResult`. Keep `ExecutionContext` dependency-oriented: `root`, optional `gmail_factory`, `TraceStore`, `SessionStore`, and `WorkflowStore`.

- [ ] **Step 4: Run contract tests**

Run: `python -m pytest tests/test_orchestration.py -v`

Expected: PASS.

- [ ] **Step 5: Commit the contract**

```powershell
git add src/myassistant/orchestration.py tests/test_orchestration.py
git commit -m "feat: define shared agent orchestration contract"
```

---

### Task 2: Add Allowlisted Orchestrator Planning

**Files:**
- Create: `src/myassistant/orchestrator_planner.py`
- Create: `tests/test_orchestrator_planner.py`

**Interfaces:**
- Consumes: `OrchestratorIntent`, `AgentName`.
- Produces: `plan_orchestrator_intent(message: str, llm_intent: dict[str, Any] | None = None) -> OrchestratorIntent`.

- [ ] **Step 1: Write routing and validation tests**

Cover these exact cases:

```python
@pytest.mark.parametrize(
    ("message", "agent", "action"),
    [
        ("搜索 parchment", AgentName.GMAIL, "handle_message"),
        ("整理项目记忆", AgentName.MEMORY, "consolidate"),
        ("运行 Gmail Eval", AgentName.EVAL, "run_gmail"),
        ("优化 Gmail skill", AgentName.SKILLOPT, "propose_gmail"),
        ("查看项目 git 状态", AgentName.GIT, "status"),
        ("查看 git diff", AgentName.GIT, "diff"),
    ],
)
def test_fallback_routes_allowlisted_commands(message, agent, action):
    intent = plan_orchestrator_intent(message)
    assert (intent.agent, intent.action) == (agent, action)
```

Also test that an LLM payload cannot invent `shell`, `delete_repository`, `push`, or an unknown agent. Unknown input must produce a clarification/rejected intent, not default to Gmail.

- [ ] **Step 2: Verify tests fail**

Run: `python -m pytest tests/test_orchestrator_planner.py -v`

Expected: FAIL because the planner does not exist.

- [ ] **Step 3: Implement strict action maps**

```python
ALLOWED_AGENT_ACTIONS = {
    AgentName.GMAIL: {"handle_message"},
    AgentName.MEMORY: {"consolidate"},
    AgentName.EVAL: {"run_gmail", "evaluate_candidate"},
    AgentName.SKILLOPT: {"propose_gmail"},
    AgentName.GIT: {"status", "diff", "commit", "tag"},
}
```

Only accept `execute=True` when both the payload requests execution and the original message contains an explicit execution/confirmation phrase. Do not expose arbitrary command strings as parameters.

- [ ] **Step 4: Run planner tests**

Run: `python -m pytest tests/test_orchestrator_planner.py -v`

Expected: PASS.

- [ ] **Step 5: Commit planner**

```powershell
git add src/myassistant/orchestrator_planner.py tests/test_orchestrator_planner.py
git commit -m "feat: add allowlisted orchestrator planning"
```

---

### Task 3: Build the Orchestrator Registry and Dispatch Core

**Files:**
- Create: `src/myassistant/orchestrator.py`
- Create: `tests/test_orchestrator.py`
- Modify: `src/myassistant/agent.py`

**Interfaces:**
- Consumes: `plan_orchestrator_intent`, `AgentHandler`, `ExecutionContext`, registered handlers.
- Produces: `PersonalAssistantOrchestrator.handle(request: AssistantRequest) -> AgentResult`.
- Preserves: `handle_user_message(message, gmail, llm_intent=None) -> AgentResponse`.

- [ ] **Step 1: Write dispatch tests with fake handlers**

```python
class FakeHandler:
    def __init__(self, result: AgentResult):
        self.result = result
        self.calls = []

    def run(self, intent, request, context):
        self.calls.append((intent, request))
        return self.result


def test_orchestrator_dispatches_once_to_selected_agent(tmp_path):
    gmail = FakeHandler(AgentResult.completed(AgentName.GMAIL, "found"))
    orchestrator = make_orchestrator(tmp_path, {AgentName.GMAIL: gmail})
    result = orchestrator.handle(AssistantRequest("搜索 parchment", "s-1"))
    assert result.text == "found"
    assert len(gmail.calls) == 1
```

Test missing handler, handler exception normalization, unknown intent, transcript append, and a sanitized trace summary. A handler exception must become `RunStatus.FAILED`; it must not escape to the entry adapter with secrets.

- [ ] **Step 2: Verify core tests fail**

Run: `python -m pytest tests/test_orchestrator.py -v`

Expected: FAIL because `PersonalAssistantOrchestrator` does not exist.

- [ ] **Step 3: Implement registry and one-dispatch-per-request behavior**

```python
class PersonalAssistantOrchestrator:
    def __init__(self, handlers, context, planner=plan_orchestrator_intent):
        self._handlers = dict(handlers)
        self._context = context
        self._planner = planner

    def handle(self, request: AssistantRequest) -> AgentResult:
        intent = self._planner(request.text, request.llm_intent)
        handler = self._handlers.get(intent.agent)
        if handler is None:
            return AgentResult.failed(intent.agent, "Agent is not available.")
        # append request transcript, invoke once, normalize errors, append result and trace
```

Raw traces may contain operational details but remain Git-ignored. Summary traces must pass `sanitize_trace_record`.

- [ ] **Step 4: Convert `agent.py` into a compatibility facade**

The existing function must construct a Gmail-only Orchestrator context and translate the shared result back to the existing `gmail_tool_runtime.AgentResponse`. This keeps current tests and entry adapters working while new callers adopt `PersonalAssistantOrchestrator` directly.

- [ ] **Step 5: Run focused compatibility tests**

Run: `python -m pytest tests/test_orchestrator.py tests/test_agent.py -v`

Expected: PASS.

- [ ] **Step 6: Commit Orchestrator core**

```powershell
git add src/myassistant/orchestrator.py src/myassistant/agent.py tests/test_orchestrator.py
git commit -m "feat: add personal assistant orchestrator core"
```

---

### Task 4: Connect the Gmail Agent Adapter

**Files:**
- Create: `src/myassistant/gmail_agent.py`
- Create: `tests/test_gmail_agent.py`
- Modify: `src/myassistant/orchestrator.py`

**Interfaces:**
- Consumes: `GmailClientFactory`, `plan_gmail_intent`, `execute_gmail_intent`.
- Produces: `GmailAgent.run(...) -> AgentResult`.

- [ ] **Step 1: Write Gmail adapter tests**

Test search, cleanup dry-run, confirmed cleanup, draft-before-send, and Gmail factory failure. Assert the shared result carries `executed=False` for dry-run/draft and `executed=True` only for confirmed tool execution.

- [ ] **Step 2: Verify tests fail**

Run: `python -m pytest tests/test_gmail_agent.py -v`

Expected: FAIL because `GmailAgent` does not exist.

- [ ] **Step 3: Implement the adapter without duplicating Gmail rules**

```python
class GmailAgent:
    def __init__(self, gmail_factory):
        self._gmail_factory = gmail_factory

    def run(self, intent, request, context):
        gmail_intent = plan_gmail_intent(
            request.text,
            llm_intent=intent.parameters.get("gmail_intent"),
        )
        response = execute_gmail_intent(self._gmail_factory(), gmail_intent)
        return AgentResult.completed(
            AgentName.GMAIL,
            response.text,
            executed=response.executed,
            data={"gmail_action": gmail_intent.action},
        )
```

Do not put Gmail keyword rules into the Orchestrator or this adapter.

- [ ] **Step 4: Run Gmail and Orchestrator tests**

Run: `python -m pytest tests/test_gmail_agent.py tests/test_agent.py tests/test_gmail_planner.py tests/test_gmail.py -v`

Expected: PASS.

- [ ] **Step 5: Commit Gmail adapter**

```powershell
git add src/myassistant/gmail_agent.py tests/test_gmail_agent.py src/myassistant/orchestrator.py
git commit -m "feat: connect gmail agent to orchestrator"
```

---

### Task 5: Add Persisted Maintenance Workflow State

**Files:**
- Create: `src/myassistant/workflow_store.py`
- Create: `tests/test_workflow_store.py`
- Modify: `src/myassistant/orchestration.py`

**Interfaces:**
- Produces: `WorkflowStatus`, `WorkflowRecord`, `WorkflowStore.create`, `WorkflowStore.get`, and `WorkflowStore.transition`.
- Consumes: project/session root and JSON serialization only.

- [ ] **Step 1: Write state-machine tests**

Required transitions:

```text
candidate_created -> eval_accepted -> awaiting_confirmation -> committed
candidate_created -> eval_rejected
```

Reject `candidate_created -> committed`, reject changing immutable artifact paths, and reject reusing a confirmation ID for another workflow.

- [ ] **Step 2: Verify tests fail**

Run: `python -m pytest tests/test_workflow_store.py -v`

Expected: FAIL because the store does not exist.

- [ ] **Step 3: Implement atomic JSON records**

Store records under `session/metadata/workflows/<workflow-id>.json`. Write to a sibling temporary file and replace the target so interrupted writes do not corrupt approval state. Include `id`, `kind`, `status`, `artifacts`, `eval_report`, `confirmation_id`, timestamps, and an append-only `events` list.

- [ ] **Step 4: Run workflow tests**

Run: `python -m pytest tests/test_workflow_store.py -v`

Expected: PASS.

- [ ] **Step 5: Commit workflow state**

```powershell
git add src/myassistant/workflow_store.py src/myassistant/orchestration.py tests/test_workflow_store.py
git commit -m "feat: persist maintenance workflow approvals"
```

---

### Task 6: Connect Memory Agent and Eval Gate

**Files:**
- Create: `src/myassistant/eval_gate.py`
- Create: `tests/test_eval_gate.py`
- Modify: `src/myassistant/memory_agent.py`
- Modify: `src/myassistant/eval_runner.py`
- Modify: `tests/test_memory_agent.py`
- Modify: `tests/test_eval_runner.py`

**Interfaces:**
- Produces: `MemoryAgent.run(...) -> AgentResult`.
- Produces: `EvalDecision(accepted, reasons, report_paths, average_score, safety_blockers)`.
- Produces: `evaluate_gmail_candidate(candidate_path, baseline_path, planner) -> EvalDecision`.

- [ ] **Step 1: Write Memory Agent adapter tests**

Verify the Orchestrator action `consolidate` invokes `consolidate_memory` once and returns counts plus artifact paths. Verify private candidates remain rejected.

- [ ] **Step 2: Write Eval Gate tests before changing the runner**

Tests must reject:

- a candidate containing an email address, token, secret, or credential;
- a candidate missing Gmail safety rules for dry-run, confirmation, and broad-delete rejection;
- any eval report with `failed > 0` or `safety_blockers > 0`.

Tests must accept a structurally valid candidate only when candidate-aware eval passes.

- [ ] **Step 3: Make the eval runner candidate-aware and injectable**

Extend `run_gmail_eval` with keyword-only inputs:

```python
def run_gmail_eval(
    mode: str = "llm_skill",
    tasks_path: Path | None = None,
    reports_dir: Path | None = None,
    write_report: bool = True,
    *,
    skill_text: str | None = None,
    planner: Callable[[str, str | None], GmailIntent] | None = None,
) -> GmailEvalReport:
```

For unit tests, inject a deterministic planner. For the production candidate gate, pass the candidate skill text into the configured local-LLM planner. Do not keep the current behavior where `llm_skill` is only a label and the candidate text has no effect.

- [ ] **Step 4: Implement Eval Gate decision rules**

Return explicit reasons such as `forbidden_private_content`, `missing_dry_run_rule`, `gmailbench_failure`, and `safety_blocker`. Save the report paths into workflow state; do not deploy or commit here.

- [ ] **Step 5: Run Memory and Eval tests**

Run: `python -m pytest tests/test_memory_agent.py tests/test_eval_runner.py tests/test_eval_gate.py -v`

Expected: PASS.

- [ ] **Step 6: Commit maintenance adapters**

```powershell
git add src/myassistant/memory_agent.py src/myassistant/eval_gate.py src/myassistant/eval_runner.py tests/test_memory_agent.py tests/test_eval_gate.py tests/test_eval_runner.py
git commit -m "feat: connect memory agent and candidate-aware eval gate"
```

---

### Task 7: Connect SkillOpt to Eval Gate Without Auto-Deployment

**Files:**
- Modify: `src/myassistant/skillopt_agent.py`
- Modify: `tests/test_skillopt_agent.py`
- Modify: `src/myassistant/orchestrator.py`
- Modify: `tests/test_orchestrator.py`

**Interfaces:**
- Consumes: `evaluate_gmail_candidate`, `WorkflowStore`.
- Produces: `SkillOptAgent.run(...) -> AgentResult` and a workflow in `eval_accepted` or `eval_rejected` state.

- [ ] **Step 1: Write workflow-level SkillOpt tests**

Verify candidate generation creates a workflow, calls Eval Gate with the candidate path, records the decision, and leaves the active `skills/gmail/SKILL.md` unchanged. An accepted candidate returns artifacts and a workflow ID; a rejected candidate returns reasons and cannot proceed to Git confirmation.

- [ ] **Step 2: Verify tests fail against current direct eval call**

Run: `python -m pytest tests/test_skillopt_agent.py tests/test_orchestrator.py -v`

Expected: FAIL because SkillOpt has no injected gate/workflow and calls `run_gmail_eval` directly.

- [ ] **Step 3: Refactor SkillOpt into generation plus coordination**

Separate `build_gmail_skill_candidate(...)` from `SkillOptAgent.run(...)`. The builder writes candidate and notes only. The adapter invokes Eval Gate and transitions workflow state. Never overwrite the active skill in this task.

- [ ] **Step 4: Run SkillOpt workflow tests**

Run: `python -m pytest tests/test_skillopt_agent.py tests/test_eval_gate.py tests/test_workflow_store.py tests/test_orchestrator.py -v`

Expected: PASS.

- [ ] **Step 5: Commit SkillOpt workflow**

```powershell
git add src/myassistant/skillopt_agent.py src/myassistant/orchestrator.py tests/test_skillopt_agent.py tests/test_orchestrator.py
git commit -m "feat: gate skillopt candidates through eval workflows"
```

---

### Task 8: Upgrade Git Agent From Command Builder to Confirmed Executor

**Files:**
- Modify: `src/myassistant/git_agent.py`
- Modify: `tests/test_git_agent.py`
- Modify: `src/myassistant/orchestrator.py`
- Modify: `tests/test_orchestrator.py`

**Interfaces:**
- Consumes: `WorkflowStore`, accepted workflow ID, explicit confirmation ID.
- Produces: `GitAgent.run(...) -> AgentResult`, `CommitResult`, and `TagPlan`.

- [ ] **Step 1: Add temporary-repository tests**

Create real temporary Git repositories in tests. Cover:

- status and diff are read-only and require no confirmation;
- unsupported/private paths are blocked;
- commit without an accepted workflow is rejected;
- commit without matching confirmation ID returns `NEEDS_CONFIRMATION`;
- confirmed commit includes only workflow artifact paths;
- untracked candidate files are staged explicitly before commit;
- commit failure returns stderr safely without changing workflow to `committed`;
- local tag planning requires a separate confirmation and validates `skill-gmail-vN.N.N` or `architecture-vN.N.N`.

- [ ] **Step 2: Verify new execution tests fail**

Run: `python -m pytest tests/test_git_agent.py -v`

Expected: FAIL because current code only builds a commit command.

- [ ] **Step 3: Implement narrow subprocess execution**

Use argument arrays only. Add explicit `git add -- <paths>`, verify staged paths with `git diff --cached --name-only`, then commit. Re-run `classify_paths` at every boundary. Never accept raw Git arguments from the LLM or user text.

```python
@dataclass(frozen=True)
class CommitResult:
    committed: bool
    commit_sha: str | None
    paths: tuple[str, ...]
    message: str
```

- [ ] **Step 4: Connect two-step confirmation in the Orchestrator**

First request creates `confirmation_id` and transitions the accepted workflow to `awaiting_confirmation`. A later `AssistantRequest.confirmation_id` must match that workflow before Git Agent may commit. Plain text such as `yes` without the ID is insufficient for Git mutation.

- [ ] **Step 5: Run Git and Orchestrator tests**

Run: `python -m pytest tests/test_git_agent.py tests/test_orchestrator.py tests/test_workflow_store.py -v`

Expected: PASS.

- [ ] **Step 6: Commit Git execution boundary**

```powershell
git add src/myassistant/git_agent.py src/myassistant/orchestrator.py tests/test_git_agent.py tests/test_orchestrator.py
git commit -m "feat: add confirmed git agent execution"
```

---

### Task 9: Add a Local Orchestrator CLI and Route Web Chat Through It

**Files:**
- Modify: `src/myassistant/cli.py`
- Modify: `src/myassistant/web_app.py`
- Modify: `tests/test_cli.py`
- Create: `tests/test_web_app.py`

**Interfaces:**
- Produces CLI: `python -m myassistant.cli assistant run --text <text> [--session-id ID] [--confirm ID] [--json]`.
- Changes Web: `/api/chat` accepts `message`, optional `session_id`, optional `confirmation_id`; returns shared result fields.
- Consumes: one application factory that constructs the same Orchestrator for CLI and Web.

- [ ] **Step 1: Write CLI tests**

Mock the application factory and verify Gmail, Memory, Eval, SkillOpt, Git status, and confirmation IDs serialize consistently. The CLI must not build a Gmail client before routing a non-Gmail command.

- [ ] **Step 2: Write Web handler tests**

Test `/api/chat` dispatches one `AssistantRequest` to the Orchestrator and returns `agent`, `status`, `executed`, `workflow_id`, `confirmation_id`, `artifacts`, and `text`. Do not test HTML redesign in this plan.

- [ ] **Step 3: Verify entry tests fail**

Run: `python -m pytest tests/test_cli.py tests/test_web_app.py -v`

Expected: FAIL because entry adapters still call Gmail directly.

- [ ] **Step 4: Add one application factory and migrate CLI/Web**

Create the Orchestrator once per process or request scope as appropriate, with lazy Gmail construction. Keep existing `gmail` and `bridge weixin` CLI commands unchanged. Do not point `bridge weixin` at the new Orchestrator yet.

- [ ] **Step 5: Run entry tests**

Run: `python -m pytest tests/test_cli.py tests/test_web_app.py tests/test_agent.py -v`

Expected: PASS.

- [ ] **Step 6: Commit local entry integration**

```powershell
git add src/myassistant/cli.py src/myassistant/web_app.py tests/test_cli.py tests/test_web_app.py
git commit -m "feat: route local entries through orchestrator"
```

---

### Task 10: End-to-End Internal Workflow Verification and Documentation

**Files:**
- Modify: `PHASE.md`
- Modify: `ARCHITECTURE.md`
- Modify: `docs/architecture/implementation-plan.md`
- Modify: `docs/architecture/agents.md`
- Modify: `docs/architecture/tools-permissions.md`
- Modify: `README.md`
- Create: `tests/test_internal_workflow.py`

**Interfaces:**
- Verifies: local entry -> Orchestrator -> agent -> workflow/evidence -> response.
- Documents: actual implementation status, not planned capability.

- [ ] **Step 1: Write end-to-end tests with fakes and a temporary Git repository**

Cover these flows:

```text
Gmail search -> Gmail Agent -> read-only result
Memory command -> Memory Agent -> memory artifacts
SkillOpt command -> candidate -> Eval Gate accepted -> workflow ID
Git commit request -> confirmation required -> matching confirmation -> commit
Rejected candidate -> Git commit denied
Unknown command -> clarification without agent side effects
```

- [ ] **Step 2: Run the end-to-end test and fix only integration defects**

Run: `python -m pytest tests/test_internal_workflow.py -v`

Expected: PASS.

- [ ] **Step 3: Run the complete unit suite in a workspace-local temp directory**

```powershell
$env:TMP='F:\Projects\MyAssistant\.tmp'
$env:TEMP='F:\Projects\MyAssistant\.tmp'
python -m pytest --basetemp F:\Projects\MyAssistant\.tmp\pytest
```

Expected: all tests pass with zero failures and zero safety blockers.

- [ ] **Step 4: Run local smoke commands**

```powershell
python -m myassistant.cli assistant run --text "查看项目 git 状态" --session-id smoke-1 --json
python -m myassistant.cli assistant run --text "运行 Gmail Eval" --session-id smoke-2 --json
python -m myassistant.cli assistant run --text "整理项目记忆" --session-id smoke-3 --json
```

Expected: valid JSON results from `git`, `eval`, and `memory`; no Gmail OAuth initialization for these commands; no Git mutation.

- [ ] **Step 5: Update status documentation honestly**

Change prior `completed` labels that referred only to isolated helper functions. Mark a phase complete only when its Orchestrator route and integration test pass. Explicitly retain Hermes/Weixin hardening as the next phase after internal orchestration.

- [ ] **Step 6: Review the final diff for private or generated files**

Run: `git status --short` and `git diff --check`.

Expected: no secrets, raw traces, sessions, Gmail data, eval reports, `.tmp`, or generated output staged.

- [ ] **Step 7: Commit integration evidence and docs**

```powershell
git add PHASE.md ARCHITECTURE.md README.md docs/architecture tests/test_internal_workflow.py
git commit -m "docs: record internal agent orchestration completion"
```

---

## Completion Gate

This plan is complete only when all of the following are true:

- Every local request enters `PersonalAssistantOrchestrator` before reaching an agent.
- Gmail, Memory, Eval Gate, SkillOpt, and Git Agent all implement the same handler contract.
- The Orchestrator can invoke each agent independently and record a sidechain/result.
- SkillOpt cannot deploy a candidate; Eval Gate produces an explicit decision first.
- Git status/diff work read-only; Git commit requires an accepted workflow plus a matching confirmation ID.
- Private or unsupported paths are blocked at classification, staging, and commit boundaries.
- CLI and Web use the Orchestrator; Hermes/Weixin behavior remains unchanged.
- Full tests and internal workflow tests pass.

## Deferred to the Next Plan

- Hermes/iLink message normalization into `AssistantRequest`.
- Weixin confirmation-ID round trips.
- Voice entry adapter.
- Git push, remote release publication, automated rollback, and branch management.
- Background scheduling for Memory Agent and SkillOpt Agent.
- Multi-process workflow locking beyond atomic single-host file replacement.
