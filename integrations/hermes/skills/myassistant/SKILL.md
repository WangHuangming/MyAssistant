---
name: myassistant
description: Forward personal-assistant requests from Hermes/iLink Weixin to the local MyAssistant orchestrator. Use for Gmail commands, personal assistant commands, and requests that should be handled by F:\Projects\MyAssistant instead of Hermes directly.
platforms:
  - windows
---

# MyAssistant Bridge

Use this skill when the user asks through Hermes/iLink Weixin for personal assistant work, especially Gmail work.

Hermes is only the entry adapter. Do not directly operate Gmail, memory, SkillOpt, Eval Gate, or Git from Hermes. Forward the request to MyAssistant and relay the result.

## Bridge Command

Run the local bridge from PowerShell:

```powershell
$env:PYTHONPATH='F:\Projects\MyAssistant\src'
F:\Projects\MyAssistant\.venv\Scripts\python.exe -m myassistant.cli bridge weixin --text "<USER_MESSAGE>"
```

For structured output:

```powershell
$env:PYTHONPATH='F:\Projects\MyAssistant\src'
F:\Projects\MyAssistant\.venv\Scripts\python.exe -m myassistant.cli bridge weixin --text "<USER_MESSAGE>" --json
```

Use the exact user message as `<USER_MESSAGE>`.

## Routing Rules

- Gmail requests must go through the bridge command.
- Read-only Gmail requests may return results directly.
- Risky Gmail requests should return MyAssistant's dry-run or confirmation request unchanged.
- If MyAssistant asks for confirmation, relay that response unchanged.
- If the user later confirms, forward the confirmation message through the same bridge.

## Examples

User:

```text
搜索 parchment 相关邮件
```

Run:

```powershell
$env:PYTHONPATH='F:\Projects\MyAssistant\src'
F:\Projects\MyAssistant\.venv\Scripts\python.exe -m myassistant.cli bridge weixin --text "搜索 parchment 相关邮件"
```

User:

```text
清除所有验证码邮件
```

Run:

```powershell
$env:PYTHONPATH='F:\Projects\MyAssistant\src'
F:\Projects\MyAssistant\.venv\Scripts\python.exe -m myassistant.cli bridge weixin --text "清除所有验证码邮件"
```

This should produce a dry-run first. Do not bypass it.

User:

```text
确认执行 清除所有验证码邮件
```

Run:

```powershell
$env:PYTHONPATH='F:\Projects\MyAssistant\src'
F:\Projects\MyAssistant\.venv\Scripts\python.exe -m myassistant.cli bridge weixin --text "确认执行 清除所有验证码邮件"
```

## Failure Behavior

If the command fails, report the command output. Do not invent Gmail results.

If the message is not an assistant command, relay MyAssistant's response instead of starting an unrelated Hermes conversation.
