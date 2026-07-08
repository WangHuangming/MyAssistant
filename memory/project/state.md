---
id: project-state
category: project
scope: project
updated_at: 2026-07-07
freshness: active
tags: [gmail, llm, weixin, status]
sensitivity: low
source: project-created
---

# Project State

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
- Memory Agent.
- SkillOpt Agent.
- Git Agent.
- Hermes/iLink Weixin bot setup.
