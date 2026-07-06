# Gmail Integration

## Scope

The Gmail milestone covers:

- list messages by Gmail query
- read a message body and headers
- search matching messages and return content
- create a draft
- send a message with explicit confirmation
- move messages matching a query to trash
- mark messages matching a query as read
- archive messages matching a query
- create labels and apply labels
- common category labeling for verification, receipts, school, and logistics mail

## OAuth Requirements

Use a Google Cloud OAuth client of type **Desktop app**. For personal local use, the app can stay in testing mode and include your Google account as a test user.

Required local files:

- `secrets/gmail_client_secret.json`
- `secrets/gmail_token.json`, generated after first consent

For the first real test, use only `https://www.googleapis.com/auth/gmail.readonly`.
Upgrade to compose/send scopes after reading works.

## Safety Rules

All mail sending must be explicit. The CLI requires `--yes` when `ASSISTANT_REQUIRE_CONFIRMATION=true`.

For Agent use, the model should produce a proposed action first, then the tool layer asks for confirmation before sending.

## Verified Locally

Verified on 2026-07-06:

- Gmail OAuth desktop flow
- profile lookup
- message listing
- message reading
- HTML-to-text conversion for assistant/voice use
- draft creation
- send to self: `19f39192d19778f9`
- send to external test recipient: `19f39198b22ffb7f`
- dry-run verification-code cleanup
- apply `MyAssistant/Test` label to a self-send test message

The active local token currently has:

- `https://www.googleapis.com/auth/gmail.readonly`
- `https://www.googleapis.com/auth/gmail.modify`
- `https://www.googleapis.com/auth/gmail.compose`
- `https://www.googleapis.com/auth/gmail.send`

## Management Commands

All modifying commands default to dry-run:

```powershell
python -m myassistant.cli gmail clear-codes --limit 100
python -m myassistant.cli gmail label-query --query "parchment" --label "MyAssistant/学校"
python -m myassistant.cli gmail mark-read --query "from:example.com"
python -m myassistant.cli gmail archive --query "older_than:30d"
python -m myassistant.cli gmail classify
```

Add `--execute` to actually modify Gmail.

The natural-language Agent layer currently maps examples like:

- `清除所有验证码邮件`
- `确认执行 清除所有验证码邮件`
- `整理今天的邮件`
- `搜索 parchment`
- `分类整理邮件`
