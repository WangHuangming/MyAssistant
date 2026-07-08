# Traces and Sessions

Traces are runtime evidence. They are not long-term memory.

## Trace Structure

```text
traces/
  gmail/
    raw/
      2026-07-07.jsonl
    summary/
      2026-07-07.md
  weixin/
    raw/
    summary/
```

Trace records should include:

- User request.
- Skill version.
- LLM intent JSON.
- Tool calls.
- Dry-run or execute mode.
- Tool result.
- User feedback if available.
- Error messages.
- Session note delta.

Raw traces may contain sensitive data and should not be committed by default.

Trace summaries may be committed only after sanitization.

## Transcript Storage

```text
session/
  transcripts/
    <session-id>.jsonl
  subagents/
    <session-id>/
      agent-<agent-id>.jsonl
  metadata/
    <session-id>.json
```

Rules:

- Write append-only JSONL.
- Do not rewrite transcript history during normal operation.
- Keep UI progress events out of semantic transcripts unless they affect task recovery.
- Subagent transcripts are sidechains and should not be mixed into the main transcript.
- Resume should reconstruct working memory from transcript plus metadata.

## Session Memory

Session memory is a structured note maintained during active work.

Fields:

```text
Current objective
Completed steps
Open questions
Pending confirmations
Important tool results
User feedback
Potential memory candidates
Potential skill improvement candidates
```

Update policy:

- Initialize only after the session is large enough to justify maintenance.
- Update at natural breakpoints.
- Background updater may edit only the session note file.
- Background updater must not read secrets, raw Gmail tokens, or unrelated project files.
