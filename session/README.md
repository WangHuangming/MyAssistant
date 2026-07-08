# Session Storage

Session files support resume, audit, and maintenance-agent sidechains.

Use:

```text
session/transcripts/<session-id>.jsonl
session/subagents/<session-id>/agent-<agent-id>.jsonl
session/metadata/<session-id>.json
```

Rules:

- Write append-only JSONL.
- Keep raw transcripts private by default.
- Do not mix subagent sidechains into the main transcript.
- Reconstruct working memory from transcript plus metadata, not from UI text alone.
