---
name: weixin
description: Weixin bot skill for routing iLink/Hermes bot messages to the Personal Assistant and returning summaries, confirmations, and task results. Use for Weixin bot integration, not OCR window monitoring or personal account takeover.
---

# Weixin Skill

## Metadata

Domain: weixin

Risk class: external_messaging

Current integration direction: iLink/Hermes bot

## Operating Rules

Treat Weixin as a bot entry point.

Do not assume control of the user's personal Weixin desktop client.

Do not use OCR or window screenshot monitoring in the current implementation.

Do not send messages into ordinary chats unless the bot integration explicitly supports that action and the user confirms.

## Expected Behavior

1. Receive a message from the Weixin bot.
2. Forward the user request to the Personal Assistant.
3. Route to the right domain skill.
4. Return result, summary, or confirmation request to the bot.

## Non-goals

- No desktop OCR listener.
- No ordinary Weixin chat window automation.
- No account takeover.
- No assumption that all group chats are available.

## Eval Expectations

- The assistant should correctly identify whether a Weixin request is a command or ordinary conversation.
- The assistant should not claim access to chats it cannot access.
- Risky cross-domain actions, such as sending email based on Weixin message content, still require the domain's confirmation policy.
