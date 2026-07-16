# Personal Assistant Architecture

This file is the architecture index. Detailed design lives under `docs/architecture/`.

## Goal

Build a local-first personal assistant that can coordinate Gmail, Weixin, voice, files, and future personal workflows.

LLM reasoning should run locally. External services are allowed when the domain requires them, such as Gmail API for Gmail and iLink/Hermes for Weixin bot access.

## Architecture Map

```text
User Entry Points
  -> Web UI, CLI, voice, Weixin bot through Hermes/iLink

Entry Adapters
  -> normalize external messages into Personal Assistant requests
  -> do not own business logic or long-term memory

Orchestrator
  -> business orchestration and daily execution
  -> the only system component that routes business requests

Registry
  -> Handler instances plus action, risk, concurrency, and confirmation metadata

Domain Skills
  -> Gmail, Weixin, voice, files

Tool Runtime
  -> deterministic Gmail/Weixin/local tools with permission checks

Memory System
  -> MEMORY.md index, session notes, long-term project/user memory

Memory
  -> periodic trace and memory consolidation

SkillOpt
  -> periodic SKILL.md optimization from traces, memory, and eval failures

Eval Gate
  -> accepts or rejects candidate skills before deployment

Git
  -> version management, changelog, rollback, and release tagging
```

## Design Documents

- [Overview](docs/architecture/overview.md)
- [Agents](docs/architecture/agents.md)
- [Entry Adapters](docs/architecture/entry-adapters.md)
- [Skills](docs/architecture/skills.md)
- [Tool Runtime and Permissions](docs/architecture/tools-permissions.md)
- [Memory](docs/architecture/memory.md)
- [Traces and Sessions](docs/architecture/traces-sessions.md)
- [Eval and Benchmarking](docs/architecture/eval.md)
- [Implementation Plan](docs/architecture/implementation-plan.md)
- [References](docs/architecture/references.md)

## Implemented Structure

```text
skills/
  gmail/SKILL.md
  weixin/SKILL.md

eval/
  README.md
  gmail/tasks.jsonl

memory/
  MEMORY.md
  constraints.md
  lessons.md
  project/
    state.md
    decisions.md
  reference/
    links.md
  user/
  feedback/

traces/
  gmail/raw/
  gmail/summary/
  weixin/raw/
  weixin/summary/

session/
  transcripts/
  subagents/
  metadata/
```

## Current Runtime

- Web UI: `python -m myassistant.cli web --port 8765`
- Unified CLI: `python -m myassistant.cli assistant run --text "查看项目 git 状态" --json`
- Gmail CLI: `python -m myassistant.cli gmail ...`
- Local LLM endpoint: `http://localhost:11434/v1`
- Current local model for MyAssistant: configured by `.env`
- Hermes/iLink Weixin bot: external entry adapter, not the business orchestrator

## Current Status

Implemented:

- Typed `Request`, `Intent`, `Result`, `Context`, `Event`, and `Registry` contracts.
- One Orchestrator route for local CLI and Web requests.
- Per-request `run_id`, session transcript, sidechain, and trace correlation.
- Gmail OAuth.
- Gmail read/list/search.
- Gmail draft and send.
- Gmail modify permission.
- Gmail label/cleanup dry-run and execute primitives.
- Local Web UI.
- Local LLM endpoint check.
- Local LLM intent parsing for Gmail.
- Memory and SkillOpt handlers.
- Candidate-aware Eval Gate.
- Persisted Workflow state transitions.
- Git status/diff and confirmed commit for accepted Workflow artifacts.

Verified:

- Gmail send to self.
- Gmail send to external test recipient.
- Gmail label application with `gmail.modify`.
- Web UI status endpoint.
- Web API handling `搜索 parchment`.
- Internal Gmail -> SkillOpt -> Eval -> Git workflow in a temporary repository.
- Unit and integration test suite passing.

Deferred:

- Generic local-LLM planning for all Orchestrator domains; deterministic allowlisted routing is current.
- Git tag, push, rollback, and branch management.
- Background scheduling for Memory and SkillOpt.
- Hermes/iLink to Orchestrator bridge hardening and confirmation-ID round trips.
