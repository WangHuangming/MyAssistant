# Personal Assistant Architecture

This file is the architecture index. Detailed design lives under `docs/architecture/`.

## Goal

Build a local-first personal assistant that can coordinate Gmail, Weixin, voice, files, and future personal workflows.

LLM reasoning should run locally. External services are allowed when the domain requires them, such as Gmail API for Gmail and iLink/Hermes for Weixin bot access.

## Architecture Map

```text
Personal Assistant
  -> user-facing orchestration and daily execution

Domain Skills
  -> Gmail, Weixin, voice, files

Tool Runtime
  -> deterministic Gmail/Weixin/local tools with permission checks

Memory System
  -> MEMORY.md index, session notes, long-term project/user memory

AutoDream-like Memory Agent
  -> periodic trace and memory consolidation

SkillOpt Agent
  -> periodic SKILL.md optimization from traces, memory, and eval failures

Eval Gate
  -> accepts or rejects candidate skills before deployment

Git Agent
  -> version management, changelog, rollback, and release tagging
```

## Design Documents

- [Overview](docs/architecture/overview.md)
- [Agents](docs/architecture/agents.md)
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
- Gmail CLI: `python -m myassistant.cli gmail ...`
- Local LLM endpoint: `http://localhost:11434/v1`
- Current local model: `qwen3.5:9b`

## Current Status

Implemented:

- Gmail OAuth.
- Gmail read/list/search.
- Gmail draft and send.
- Gmail modify permission.
- Gmail label/cleanup dry-run and execute primitives.
- Local Web UI.
- Local LLM endpoint check.
- Local LLM intent parsing for Gmail.

Verified:

- Gmail send to self.
- Gmail send to external test recipient.
- Gmail label application with `gmail.modify`.
- Web UI status endpoint.
- Web API handling `搜索 parchment`.
- Unit test suite passing.

Deferred:

- Eval Gate implementation.
- Trace persistence.
- AutoDream-like Memory Agent.
- SkillOpt Agent.
- Git Agent.
- Hermes/iLink Weixin bot setup.
