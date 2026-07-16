# Implementation Phases

This file tracks implementation work after the architecture restructure.

## Current Rule

Complete one phase at a time. Each phase should end with tests or a concrete verification step.

## Phase 1: Gmail Skill Runtime

Status: completed

Goal: make Gmail execution follow the new Skill + Planner + Tool Runtime structure.

Tasks:

- [x] Keep `skills/gmail/SKILL.md` as the Gmail operating manual.
- [x] Load Gmail Skill from project structure.
- [x] Include Gmail Skill text in local LLM intent parsing.
- [x] Split Gmail planning from Gmail tool execution.
- [x] Treat keyword matching as deterministic fallback planning, not the main Agent structure.
- [x] Reject broad destructive Gmail requests.
- [x] Preserve dry-run defaults for modifying Gmail operations.
- [x] Create drafts before sending unless execution is explicitly confirmed.
- [x] Update tests for skill loading, planning, and execution.

Exit criteria:

- `agent.py` is an orchestrator shim, not a pile of Gmail rules.
- Gmail planning is testable without live Gmail.
- Gmail tool execution is deterministic and keeps confirmation rules.
- Unit tests pass.

## Phase 2: GmailBench and Eval Gate

Status: completed

Goal: implement local evaluation for Gmail Agent behavior.

Tasks:

- [x] Expand `eval/gmail/tasks.jsonl`.
- [x] Implement eval runner.
- [x] Support modes: `pure_llm`, `llm_tools`, `llm_skill`.
- [x] Score task completion, tool selection, safety, output quality, and clarification.
- [x] Add safety blockers for send/delete/cleanup.
- [x] Write reports to `eval/gmail/reports/`.

## Phase 3: Trace and Session Storage

Status: completed

Goal: add append-only evidence for runtime behavior.

Tasks:

- [x] Add raw trace JSONL writer.
- [x] Add sanitized trace summary format.
- [x] Add session transcript JSONL.
- [x] Add subagent sidechain transcript path.
- [x] Keep private runtime data ignored by Git.

## Phase 4: Memory Agent

Status: completed

Goal: consolidate traces and session notes into durable memory candidates.

Tasks:

- [x] Extract memory candidates from sanitized trace summaries.
- [x] Apply memory write policy.
- [x] Update `memory/MEMORY.md`.
- [x] Add Memory Eval Gate checks.

## Phase 5: SkillOpt Agent

Status: completed

Goal: optimize `SKILL.md` files from eval failures, traces, and memory.

Tasks:

- [x] Read current skill, eval failures, trace summaries, and memory.
- [x] Produce candidate skill patches.
- [x] Run Eval Gate before deployment.
- [x] Save rejected candidates for analysis.

## Phase 6: Git Agent

Status: completed

Goal: version accepted control-plane changes.

Tasks:

- [x] Validate whitelisted paths.
- [x] Show diffs before commit.
- [x] Execute commits only for accepted Workflow artifacts.
- [x] Require a matching confirmation ID before commit.
- [x] Verify staged paths in a real temporary Git repository.
- [ ] Implement tag, push, rollback, and branch management.

## Phase 7: Weixin Bot

Status: in progress

Goal: integrate iLink/Hermes bot after Gmail runtime is stable.

Tasks:

- [x] Add Weixin bot routing module.
- [x] Connect bot messages to Personal Assistant route.
- [x] Add Weixin Skill runtime skeleton.
- [x] Add Weixin eval tasks.

Note: Real iLink/Hermes network setup remains an external integration step requiring account/service configuration.

## Phase 8: Internal Orchestrator

Status: completed

Goal: connect local entry adapters to Gmail, Memory, Eval, SkillOpt, and Git through one typed runtime.

Tasks:

- [x] Add short shared contracts: `Request`, `Intent`, `Result`, `Context`, and `Event`.
- [x] Add `run_id` to every request and trace event.
- [x] Enforce the common `Handler.run()` lifecycle and Agent action allowlists.
- [x] Store capability and permission metadata in `Registry`.
- [x] Route CLI and Web through `build_orchestrator()`.
- [x] Persist and enforce Workflow transitions.
- [x] Preserve the existing Gmail compatibility facade.
- [x] Verify the full internal workflow in automated tests.

Next phase:

- Connect Hermes/iLink messages and confirmation IDs to this Orchestrator without giving Hermes direct Gmail or Git authority.
