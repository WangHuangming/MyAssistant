# Memory

The memory system stores the smallest useful context that helps the assistant behave consistently across sessions.

It should not store everything.

## Layers

```text
1. Instruction Memory
   Durable rules loaded from project files and skill files.

2. Short-term Memory
   Current conversation history.

3. Working Memory
   Current task state, selected tools, pending confirmations.

4. Long-term Memory
   Durable user/project knowledge stored on disk.

5. Session Memory
   Continuously maintained session note used for compression and trace summaries.

6. AutoDream-like Consolidation
   Offline process that prunes, merges, refreshes, and re-indexes memory.
```

## File Structure

```text
memory/
  MEMORY.md
  user/
    preferences.md
    profile.md
  feedback/
    gmail.md
    weixin.md
  project/
    state.md
    decisions.md
  reference/
    links.md
  constraints.md
  lessons.md
```

`memory/MEMORY.md` is the index file. It is always loaded. Detailed memory files are retrieved dynamically only when relevant.

Index constraints:

- Keep `memory/MEMORY.md` as an index, not a long-form storage file.
- Keep each index entry to one line plus metadata.
- Enforce hard limits, such as 200 lines or 25 KB.
- Store full details in individual topic files.

## Memory Frontmatter

```yaml
---
id: gmail-cleanup-safety
category: constraints
scope: project
updated_at: 2026-07-07
freshness: active
tags: [gmail, safety, cleanup]
sensitivity: low
source: user-confirmed
---
```

## Retrieval

```text
1. Always load memory/MEMORY.md.
2. Scan metadata, not full memory bodies.
3. Select relevant memory with deterministic routing or a lightweight local model.
4. Load at most 5 detailed memory entries.
5. Inject selected memory into the runtime context.
```

Constraints:

- Never load all memory by default.
- Track already surfaced memory IDs in working memory.
- High-sensitivity memories require explicit relevance.
- Stale memory must be verified before high-impact use.

## Writing Policy

The Personal Assistant should not directly write long-term memory during normal execution.

```text
Personal Assistant
  -> records trace and session note

Background Memory Writer
  -> reviews trace/session note
  -> extracts memory candidates
  -> writes or proposes memory updates
```

Auto-allowed candidates:

- Sanitized project state.
- Verified tool capability status.
- Non-sensitive architecture decisions.

Requires user confirmation:

- Durable user preference.
- Personal profile information.
- Behavior changes that affect future automation.

Forbidden:

- Secrets.
- OAuth tokens.
- Raw email bodies.
- Private addresses or phone numbers unless explicitly requested.
- Raw traces.
- Temporary one-off task details.

## Memory Eval Gate

Memory candidates must pass:

- Forbidden-content checks.
- Conflict checks against `memory/constraints.md`.
- Staleness checks.
- Token budget checks.
- Git privacy checks.
