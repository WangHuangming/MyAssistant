# Overview

## Core Principle

Separate intelligence from authority.

- Skills and memory help the LLM understand what to do.
- Deterministic tools perform real actions.
- Code enforces safety constraints.
- Eval Gate decides whether updated skills are safe to deploy.
- Git Agent records accepted changes.

The assistant must not rely on natural-language instructions alone for dangerous actions.

## Runtime Layer

The Personal Assistant is the main business agent and the only business orchestrator.

User-facing surfaces are split into entry adapters:

- Web UI.
- CLI.
- Voice.
- Weixin bot through Hermes/iLink.

Entry adapters do not own domain behavior. They pass normalized requests to the Personal Assistant and return its response.

Responsibilities:

- Route user requests to the right domain skill.
- Load relevant skill documents.
- Call the local LLM for intent parsing and planning.
- Execute deterministic tools.
- Enforce confirmations for risky actions.
- Present results through the active entry adapter.
- Record traces for memory consolidation and SkillOpt.

Orchestrator rule:

- The Personal Assistant directly handles user-facing business execution.
- Hermes/iLink is an external entry adapter for Weixin, not the business orchestrator.
- Domain agents, Memory Agent, SkillOpt Agent, Eval Gate, and Git Agent are invoked by the Personal Assistant or scheduled maintenance jobs.
- Maintenance agents must not directly perform user business actions such as sending email or modifying Gmail.

Target Weixin path:

```text
Weixin bot message
  -> Hermes/iLink
  -> MyAssistant entry adapter
  -> Personal Assistant
  -> Gmail Agent / Weixin Agent / maintenance workflow
  -> deterministic tools
  -> response back through Hermes/iLink
```

## Current Domain Scope

Gmail:

- Search, read, summarize, draft, send, label, archive, mark read, and move matched messages to Trash.
- Modifying Gmail defaults to dry-run.
- Sending email requires explicit confirmation.
- Permanent deletion is not exposed.

Weixin:

- Current direction is iLink/Hermes bot as an entry adapter.
- OCR/window control is not part of the current scope.
- The assistant appears as a separate bot/contact.
- The bot does not replace the Personal Assistant orchestrator.

## Local-first Boundary

Local-only requirement applies to LLM reasoning. Domain APIs may remain external when required:

- Gmail uses Gmail API.
- Weixin may use iLink/Hermes.
- Local model runs through an OpenAI-compatible endpoint such as Ollama.
