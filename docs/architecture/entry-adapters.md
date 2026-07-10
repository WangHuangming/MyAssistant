# Entry Adapters

Entry adapters are communication surfaces. They receive user input, normalize it, pass it to the Personal Assistant, and return the result.

They are intentionally separate from business agents.

## Supported Entry Points

```text
Web UI
  -> local browser chat/admin surface

CLI
  -> local command surface for direct testing and automation

Voice
  -> future speech input/output surface

Weixin bot through Hermes/iLink
  -> messaging entry for remote natural-language commands
```

## Boundary Rule

Hermes is not the Personal Assistant.

The intended path is:

```text
Weixin user message
  -> Hermes/iLink bot
  -> MyAssistant entry adapter
  -> Personal Assistant orchestrator
  -> Domain Agent or Skill
  -> deterministic tool runtime
  -> result back through Hermes/iLink
```

The path must not become:

```text
Weixin user message
  -> Hermes directly operates Gmail or memory
```

Hermes may host a small routing skill or command bridge, but that bridge should only call MyAssistant. It should not duplicate Gmail policy, memory policy, SkillOpt logic, or Eval Gate logic.

## Adapter Responsibilities

- Authenticate or trust only the configured channel.
- Normalize text, voice transcripts, and attachments into a request envelope.
- Attach source metadata: platform, sender, chat id, message id, timestamp.
- Forward the request to the Personal Assistant.
- Return the assistant's final response to the same conversation.
- Preserve platform-specific limits such as message length and retry behavior.

## Adapter Non-responsibilities

- No business routing beyond choosing the MyAssistant bridge.
- No direct Gmail API calls.
- No direct memory edits.
- No direct SkillOpt edits.
- No direct Git operations.
- No independent safety policy for destructive actions.

Safety policy belongs in MyAssistant because the same command should behave consistently whether it arrives from Web UI, CLI, voice, or Weixin.

## Weixin/Hermes Bridge

The Weixin bot is the user's conversational entry point. It is useful because it lets the user issue assistant commands from Weixin without giving the assistant control of the personal Weixin desktop client.

Current target bridge:

```text
Hermes terminal/tool capability
  -> run MyAssistant CLI or local HTTP endpoint
  -> MyAssistant handles intent and tools
```

Preferred command shape:

```powershell
$env:PYTHONPATH='F:\Projects\MyAssistant\src'
F:\Projects\MyAssistant\.venv\Scripts\python.exe -m myassistant.cli ...
```

For chat-style requests, the bridge should call a single MyAssistant message endpoint or command instead of asking Hermes to reimplement each Gmail operation.

## Failure Isolation

If Hermes fails, MyAssistant should still work through Web UI and CLI.

If MyAssistant rejects or requires confirmation, Hermes must relay that response unchanged instead of bypassing the decision.

If Gmail, memory, or SkillOpt logic changes, Hermes should not need architectural changes unless the bridge contract changes.
