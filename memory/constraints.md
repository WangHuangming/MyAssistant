---
id: global-constraints
category: constraints
scope: project
updated_at: 2026-07-07
freshness: active
tags: [safety, privacy, gmail, memory, git]
sensitivity: low
source: user-confirmed
---

# Constraints

- Gmail modification defaults to dry-run.
- Sending email requires explicit confirmation.
- Gmail cleanup moves messages to Trash; permanent deletion is not exposed.
- Raw email bodies must not be stored in long-term memory.
- OAuth tokens and client secrets must not be committed.
- Raw traces and session transcripts are private by default.
- Skills, evals, memory, and settings are control-plane assets.
- Maintenance agents must not perform user-facing business actions.
- Weixin OCR/window monitoring is out of current scope.
