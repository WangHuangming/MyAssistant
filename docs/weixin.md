# Weixin Integration Plan

## Current Direction: iLink Bot

Weixin integration is temporarily scoped to a bot-style entry through Hermes/iLink.

Expected behavior:

- The assistant appears as a separate bot/contact in Weixin.
- You send commands, files, images, or voice messages to the bot.
- The bot forwards requests to the local assistant.
- The assistant can reply with Gmail summaries, task results, draft content, or reminders.

This does not mean the assistant controls your personal Weixin account.

## Explicit Non-goals For Now

- No OCR-based desktop Weixin listener.
- No screenshot-based message reading.
- No personal Weixin chat takeover.
- No automatic sending through ordinary Weixin chat windows.
- No group-chat support assumption.

## Next Verification

When Gmail control and the local assistant UI are stable, install Hermes and test:

1. `hermes gateway setup`
2. Choose Weixin.
3. Complete iLink scan login.
4. Send a direct message to the bot from Weixin.
5. Confirm the assistant can reply.

