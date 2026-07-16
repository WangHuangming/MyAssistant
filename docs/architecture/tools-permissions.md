# Tool Runtime and Permissions

Tools are deterministic code. They are the only layer allowed to perform real external actions.

Current tool modules:

```text
src/myassistant/gmail.py
src/myassistant/gmail_actions.py
src/myassistant/local_llm.py
src/myassistant/web_app.py
src/myassistant/weixin_bot.py
src/myassistant/git_agent.py
```

`Registry` records each Handler's allowed actions, destructive actions, concurrency-safe actions, and confirmation requirements. `Handler.run()` validates the selected Agent and action before domain code runs.

## Tool Contract

Tools should expose:

- Narrow operations.
- Structured inputs.
- Structured results.
- Testable behavior without live services when possible.
- Read-only / destructive / concurrency-safe declarations.
- Confirmation requirements.

New tools default to:

- Not read-only.
- Not concurrency-safe.
- Not auto-approved.

## Execution Pipeline

```text
LLM emits tool intent JSON
  -> schema validation
  -> semantic validation
  -> pre-tool hooks
  -> permission decision: allow / ask / deny
  -> concurrency scheduler
  -> tool.call()
  -> normalized tool_result
  -> trace append
  -> next LLM turn receives tool_result
```

## Permission Model

```text
allow
ask
deny
```

Current Gmail mapping:

- `gmail.search`, `gmail.read`, `gmail.profile`: allow after OAuth.
- `gmail.draft`: allow but visible in trace.
- `gmail.send`: ask unless explicit confirmation exists.
- `gmail.label_query`, `gmail.archive`, `gmail.mark_read`, `gmail.clear_verification`: dry-run by default; ask/execute only after explicit confirmation.
- Permanent delete is not exposed.

## Concurrency Policy

- Read-only tools may run concurrently if marked safe.
- State-changing tools run sequentially.
- Context mutations from concurrent tools are collected and applied only after the batch completes.

## Control-plane Protections

Skills, memory, evals, and settings are control-plane assets.

- Maintenance agents may modify control-plane assets only inside their dedicated update flow.
- Git Agent commits only whitelisted paths.
- Background agents receive the smallest tool set required for the task.
- Tools that write files must validate paths.
- SkillOpt candidates must pass Eval Gate before Git confirmation can be created.
- Git commit requires an Eval-accepted Workflow and a matching confirmation ID.
- Workflow artifact paths are immutable and are checked before staging and commit.

## Entry Adapter Permissions

Entry adapters do not receive direct permission to mutate external state.

For Weixin through Hermes/iLink:

- Hermes may call the MyAssistant bridge.
- Hermes should not call Gmail API directly.
- Hermes should not edit `skills/`, `memory/`, `eval/`, or Git state directly.
- MyAssistant remains responsible for confirmation checks before Gmail send, archive, label, mark-read, or cleanup execution.
