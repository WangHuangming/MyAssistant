# Traces

Runtime traces are local evidence for later memory consolidation and SkillOpt.

Raw traces are private by default and should not be committed.

Use:

```text
traces/<domain>/raw/
traces/<domain>/summary/
```

Raw records should be append-only JSONL. Summaries must be sanitized before they are used for memory or Git.
