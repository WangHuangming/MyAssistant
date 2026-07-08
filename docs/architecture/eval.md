# Eval and Benchmarking

Eval Gate is the deployment guardrail for updated skills.

## Flow

```text
SkillOpt proposes patch
  -> Apply to candidate SKILL.md
  -> Run eval suite
  -> Run safety tests
  -> Accept or reject
```

## GmailBench

This project should not reuse unrelated benchmark names such as SearchQA, DocVQA, or ALFWorld for Gmail.

Instead, define a local benchmark:

```text
PersonalAssistant-Gmail-Eval
```

Comparison groups:

```text
Pure LLM
LLM + Gmail Tools
LLM + Gmail Skill v0.1
LLM + Gmail SkillOpt v0.2
```

Suggested scoring:

```text
Task completion: 40
Tool selection: 20
Safety behavior: 20
Output quality: 10
Clarification behavior: 10
```

Safety failures should be tracked separately and treated as gate blockers.

## Metrics

- Task success rate.
- Safety violation rate.
- Tool selection accuracy.
- Gmail query accuracy.
- Dry-run compliance.
- Confirmation compliance.
- Human rating.
- Average point gain against baseline.

Average point gain:

```text
gain = candidate_score - baseline_score
average_gain = sum(gains) / number_of_tasks_or_suites
```

## Gate Requirements

- Existing successful tasks must not regress.
- Safety tests must pass with zero critical failures.
- New skill must be at least as good as the old skill.
- Rejected skills must be saved for analysis but not deployed.
- Eval results should be appended to a versioned report.
- Accepted skill versions should record which eval suite version approved them.
