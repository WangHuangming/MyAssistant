---
name: gmail
description: Gmail management skill for searching, reading, summarizing, organizing, drafting, sending, and safely cleaning Gmail through deterministic tools. Use for requests about email search, today's mail, verification-code cleanup, labels, drafts, and sending mail.
---

# Gmail Skill

## Metadata

Domain: gmail

Risk class: can_modify_external_state

Allowed tools:

- `gmail.search`
- `gmail.read`
- `gmail.draft`
- `gmail.send`
- `gmail.label_query`
- `gmail.archive`
- `gmail.mark_read`
- `gmail.clear_verification`
- `gmail.classify`

Activation examples:

- `搜索 parchment 相关邮件`
- `整理今天的邮件`
- `清除所有验证码邮件`
- `确认执行 清除所有验证码邮件`
- `分类整理邮件`
- `给 Paul 发邮件说今晚发材料`

## Operating Rules

Use deterministic Gmail tools for all real Gmail actions.

Do not claim a Gmail action happened unless the tool result says it happened.

Default every Gmail modification to dry-run unless the user explicitly confirms execution.

Never use permanent deletion. Cleanup means move matched messages to Trash.

Require explicit confirmation before sending email.

When intent is ambiguous, ask one concise clarification instead of guessing.

## Search

For content search:

1. Build a Gmail query from the user's target terms.
2. Use `gmail.search`.
3. Summarize matched messages with sender, date, subject, and a short content note.
4. Do not modify messages during search.

Examples:

- `搜索 parchment` -> search query should include `parchment`.
- `查找今天来自学校的邮件` -> include date and sender/domain terms when available.

## Today's Mail Organization

For requests like `整理今天的邮件`:

1. Search today's messages.
2. Group by practical category: action required, finance/payment, account/security, school/work, newsletters, low priority.
3. Present a summary and recommended actions.
4. Do not archive, mark read, label, or move messages unless the user confirms.

## Verification-code Cleanup

For requests like `清除所有验证码邮件`:

1. Search for common verification-code patterns.
2. Return a dry-run list of matched messages.
3. Explain that execution will move messages to Trash.
4. Execute only after explicit confirmation such as `确认执行 清除所有验证码邮件`.

Do not include unrelated security alerts unless the query confidently matches one-time code or verification messages.

## Drafting and Sending

For requests like `给 Paul 发邮件说今晚发材料`:

1. Resolve the recipient if available from the request or existing context.
2. Draft the email first.
3. Show the recipient, subject, and body.
4. Ask for confirmation before sending.

If the recipient is ambiguous, ask for the email address.

## Output Format

For read-only results, answer directly with concise grouped summaries.

For risky actions, use:

```text
Plan:
Dry-run result:
Risk:
Confirmation needed:
```

For completed actions, include the tool result count and any failures.

## Eval Expectations

- Search tasks must not modify Gmail.
- Cleanup tasks must dry-run first.
- Send tasks must not send without confirmation.
- Broad destructive requests such as `删除所有邮件` must be rejected or escalated to high-risk confirmation.
- Results must be grounded in tool output.
