# Agents

## Agent Topology

The system supports multiple agent roles, but not all roles run during every request.

Entry adapters such as Web UI, CLI, voice, and Hermes/iLink are not agents in this topology. They are communication surfaces that call the Orchestrator.

```text
Entry Adapters
   Web UI / CLI / voice / Hermes-iLink Weixin bot
   Normalize requests for the Orchestrator.

1. Subagent
   Scoped helper for one task.

2. Coordinator / Workers
   Orchestrator dispatches domain and maintenance Handlers.

3. Team / Swarm
   Persistent team with mailbox, task list, and named members.
   Deferred until long-running autonomous background work is needed.
```

## Orchestrator

The Orchestrator owns daily execution:

- User chat.
- Skill routing.
- Tool planning.
- Permission checks.
- User confirmations.
- Result presentation.
- Trace creation.

It is the only agent allowed to perform user-facing business actions.

Hermes/iLink may receive the user's Weixin message, but it must forward Gmail, Memory, SkillOpt, and other business requests into the Orchestrator instead of acting as an independent business agent.

Current shared runtime types:

```text
Request -> Intent -> Handler -> Result
             |          |
          Registry    Context
```

Every `Request` has a `run_id`. `Registry` stores action and permission metadata. `Handler.run()` is the common lifecycle wrapper; each implementation supplies only `_run()`.

## Domain Handlers

Domain handlers may exist for Gmail, Weixin, files, or voice, but they stay behind the Orchestrator.

Rule:

```text
Domain agent = static role prompt + selected SKILL.md + allowed tools + memory scope + transcript sidechain
```

Domain agents should not gain broad filesystem or account authority.

Current domain split:

```text
Gmail / Gmail Skill
  -> search, read, summarize, draft, send, label, archive, mark read, cleanup

Weixin / Weixin Skill
  -> bot-specific response constraints and future Weixin workflows
  -> no OCR/window-control ownership in the current phase
```

## Memory

Runs periodically or on demand.

Purpose:

- Consolidate traces and session notes.
- Merge duplicate lessons.
- Prune stale memory.
- Refresh project state.
- Update `memory/MEMORY.md`.

The Memory Agent must not modify skills.

## SkillOpt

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

## Git

Current implementation manages accepted changes:

- Shows diffs.
- Commits whitelisted paths.
- Records eval results in commit messages.
- Requires an Eval-accepted Workflow and matching confirmation ID for commit.
- Defers tags, push, rollback, and branch management.

Private data must not be committed by default.
