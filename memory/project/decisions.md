---
id: project-decisions
category: project
scope: project
updated_at: 2026-07-07
freshness: active
tags: [architecture, gmail, weixin, skill, memory]
sensitivity: low
source: user-confirmed
---

# Project Decisions

- Local-only requirement applies to LLM reasoning; Gmail API and Weixin bot services may be external.
- Personal Assistant is the only user-facing orchestrator.
- Gmail and Weixin are modeled as domain skills.
- Gmail destructive actions require dry-run before execution.
- Weixin direction is iLink/Hermes bot, not OCR/window monitoring.
- Memory uses `memory/MEMORY.md` as a short index and detailed files for full content.
- Eval uses a local Gmail benchmark instead of unrelated public benchmark names.
- SkillOpt produces candidate skill patches and must pass Eval Gate before deployment.
- Git Agent commits only whitelisted, sanitized paths.
