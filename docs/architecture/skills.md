# Skills

Skills are durable operating manuals for business domains.

They are not arbitrary prompts. A skill combines concise instructions, tool policy, examples, safety rules, and eval expectations.

## Structure

```text
skills/
  gmail/
    SKILL.md
  weixin/
    SKILL.md
  voice/
    SKILL.md
  files/
    SKILL.md
```

Actual skill frontmatter should stay compatible with Codex-style skills:

```yaml
---
name: gmail
description: Gmail management skill for searching, summarizing, organizing, drafting, sending, and safely cleaning Gmail through deterministic tools.
---
```

Assistant-specific metadata belongs in the body:

```text
Allowed tools
Risk class
Activation examples
Dry-run and confirmation policy
Eval expectations
```

## Loading Rules

- Load only skills relevant to the current request.
- Prefer explicit user intent over broad keyword activation.
- Use frontmatter for discovery.
- Use the body for procedure and policy.
- Do not execute embedded shell commands inside skills in the first implementation.
- Route dynamic work through normal tools and permissions.

## Gmail Skill Direction

The Gmail Skill should handle:

- `搜索 parchment 相关邮件`
- `整理今天的邮件`
- `清除所有验证码邮件`
- `确认执行 清除所有验证码邮件`
- `分类整理邮件`
- `给某人发邮件`

Safety requirements:

- Modifying Gmail defaults to dry-run.
- Actual modification requires explicit confirmation.
- Sending email requires explicit confirmation.
- Cleanup uses move-to-trash, not hard delete.
- Permanent deletion is not exposed as a tool.

## Weixin Skill Direction

Current Weixin direction is iLink/Hermes bot:

- The bot receives user commands.
- The bot forwards requests to the Personal Assistant.
- The assistant replies with results, summaries, or confirmations.

Explicit non-goals:

- No desktop OCR listener.
- No personal Weixin account takeover.
- No automatic sending through ordinary Weixin chat windows.
- No assumption that ordinary group chats are supported.

## Skill Update Flow

```text
current SKILL.md
  + eval failures
  + sanitized trace summaries
  + consolidated memory
  -> SkillOpt Agent
  -> candidate patch
  -> Eval Gate
  -> Git Agent commit
```

SkillOpt optimizes text, examples, and decision rules. It does not change executable tools.
