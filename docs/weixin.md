# Weixin Integration Plan

## Current Direction: Hermes/iLink Entry Adapter

Weixin integration is scoped to a bot-style entry through Hermes/iLink.

Hermes/iLink is an entry adapter, not the Personal Assistant and not a Gmail Agent.

Expected behavior:

- The assistant appears as a separate bot/contact in Weixin.
- You send commands, files, images, or voice messages to the bot.
- The bot forwards requests to the local MyAssistant Personal Assistant.
- The assistant can reply with Gmail summaries, task results, draft content, or reminders.

This does not mean the assistant controls your personal Weixin account.

## Target Message Path

```text
You in Weixin
  -> Hermes/iLink bot
  -> MyAssistant entry adapter
  -> Personal Assistant orchestrator
  -> Gmail Agent / other domain agent
  -> deterministic tool runtime
  -> response back to Weixin
```

Hermes should not directly own Gmail policy, memory updates, SkillOpt, Eval Gate, or Git operations.

## Explicit Non-goals For Now

- No OCR-based desktop Weixin listener.
- No screenshot-based message reading.
- No personal Weixin chat takeover.
- No automatic sending through ordinary Weixin chat windows.
- No group-chat support assumption.

## Next Verification

When Gmail control and the local assistant UI are stable, verify the bridge:

1. Confirm Hermes/iLink gateway receives Weixin messages.
2. Confirm Hermes uses the local model with sufficient runtime context.
3. Install the Hermes skill from `integrations/hermes/skills/myassistant/SKILL.md`.
4. Configure Hermes to call the MyAssistant bridge, not direct Gmail tools.
5. Send a direct message to the bot from Weixin.
6. Confirm a read-only Gmail request works, such as `搜索 parchment 相关邮件`.
7. Confirm a risky Gmail request returns a dry-run and requires explicit confirmation.

## Local Bridge Command

Hermes should call:

```powershell
$env:PYTHONPATH='F:\Projects\MyAssistant\src'
F:\Projects\MyAssistant\.venv\Scripts\python.exe -m myassistant.cli bridge weixin --text "搜索 parchment 相关邮件"
```

For JSON output:

```powershell
$env:PYTHONPATH='F:\Projects\MyAssistant\src'
F:\Projects\MyAssistant\.venv\Scripts\python.exe -m myassistant.cli bridge weixin --text "搜索 parchment 相关邮件" --json
```
