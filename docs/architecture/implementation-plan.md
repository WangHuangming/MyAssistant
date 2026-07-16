# Implementation Plan

## Current Internal Orchestration

Status: completed.

The local CLI and Web UI now call one `Orchestrator`. Gmail, Memory, Eval, SkillOpt, and Git implement the shared Handler lifecycle and are registered with capability metadata. Requests, results, sessions, sidechains, and trace events are correlated by `run_id`.

The maintenance path is enforced as:

```text
SkillOpt candidate
  -> Eval Gate
  -> eval_accepted Workflow
  -> Git confirmation ID
  -> confirmed local commit
```

Not implemented in this phase: Git tag/push/rollback, generic local-LLM routing across all domains, background scheduling, and Hermes confirmation-ID round trips.

## Phase 1: Gmail Skill Runtime

Status: completed.

1. Load `skills/gmail/SKILL.md`.
2. Include the skill in Gmail intent planning.
3. Keep deterministic Gmail tools as the only action layer.
4. Preserve dry-run defaults for modifying actions.
5. Split Gmail planning from Gmail tool execution.
6. Add unit tests for skill-loaded planning and fallback planning.

## Phase 2: GmailBench and Eval Gate

Status: completed.

1. Expand `eval/gmail/tasks.jsonl`.
2. Implement an eval runner.
3. Score Pure LLM, LLM + tools, and LLM + skill modes.
4. Add safety blockers for send/delete/cleanup behavior.
5. Write eval reports under `eval/gmail/reports/`.

## Phase 3: Trace and Session Storage

Status: completed.

1. Add append-only trace JSONL.
2. Add session transcript JSONL.
3. Add sidechain transcript path for maintenance agents.
4. Add sanitization for trace summaries.

## Phase 4: Memory Agent

Status: completed.

1. Write memory candidates from traces and session notes.
2. Apply memory write policy.
3. Update `memory/MEMORY.md`.
4. Add Memory Eval Gate checks.

## Phase 5: SkillOpt Agent

Status: completed.

1. Read current Skill, eval failures, trace summaries, and memory.
2. Produce candidate skill patch.
3. Run Eval Gate.
4. Deploy only accepted skills.

## Phase 6: Git Agent

Status: completed.

1. Check whitelisted paths.
2. Show diffs.
3. Commit accepted skill/memory/eval/doc changes.
4. Tag versions.
5. Push only after explicit user approval.

## Phase 7: Weixin Bot

Status: in progress.

1. Set up iLink/Hermes bot.
2. Configure Hermes as an entry adapter rather than a business orchestrator.
3. Connect bot messages to Personal Assistant.
4. Add Weixin Skill runtime.
5. Add Weixin eval tasks.
6. Verify read-only Gmail requests through Weixin.
7. Verify risky Gmail requests dry-run and require explicit confirmation through Weixin.
