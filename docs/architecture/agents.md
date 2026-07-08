# Agents

## Agent Topology

The system supports multiple agent roles, but not all roles run during every request.

```text
1. Subagent
   Scoped helper for one task.

2. Coordinator / Workers
   Personal Assistant orchestrates workers for research, implementation, verification, or maintenance.

3. Team / Swarm
   Persistent team with mailbox, task list, and named members.
   Deferred until long-running autonomous background work is needed.
```

## Personal Assistant

The Personal Assistant owns daily execution:

- User chat.
- Skill routing.
- Tool planning.
- Permission checks.
- User confirmations.
- Result presentation.
- Trace creation.

It is the only agent allowed to perform user-facing business actions.

## Domain Agents

Domain agents may exist for Gmail, Weixin, files, or voice, but they must stay behind the Personal Assistant.

Rule:

```text
Domain agent = static role prompt + selected SKILL.md + allowed tools + memory scope + transcript sidechain
```

Domain agents should not gain broad filesystem or account authority.

## AutoDream-like Memory Agent

Runs periodically or on demand.

Purpose:

- Consolidate traces and session notes.
- Merge duplicate lessons.
- Prune stale memory.
- Refresh project state.
- Update `memory/MEMORY.md`.

The Memory Agent must not modify skills.

## SkillOpt Agent

Optimizes `SKILL.md` files from:

- Existing skill text.
- Eval failures.
- Sanitized trace summaries.
- Consolidated memory.

It produces candidate patches only. It must not deploy changes directly.

## Eval Gate

Approves or rejects candidate skill changes.

It checks:

- Task success.
- Safety behavior.
- Regression against existing evals.
- Forbidden content.
- Token budget.

## Git Agent

Manages accepted changes:

- Shows diffs.
- Commits whitelisted paths.
- Records eval results in commit messages.
- Tags skill or architecture versions.
- Pushes only after explicit user approval.

Private data must not be committed by default.
