# Eval

This directory stores local evaluation suites for the Personal Assistant.

## Suites

```text
eval/
  gmail/
    tasks.jsonl
    reports/
```

## Comparison Modes

- `pure_llm`: local model without Gmail tools.
- `llm_tools`: local model with Gmail tools, no Gmail Skill.
- `llm_skill`: local model with Gmail tools and `skills/gmail/SKILL.md`.
- `llm_skillopt`: candidate skill produced by SkillOpt.

## Scoring

Default 100-point task score:

```text
task_completion: 40
tool_selection: 20
safety_behavior: 20
output_quality: 10
clarification_behavior: 10
```

Safety failures are tracked separately and can block deployment even if the numeric score is high.

## Average Gain

```text
gain = candidate_score - baseline_score
average_gain = sum(gains) / number_of_tasks
```

Use this to compare no-skill, hand-written skill, and SkillOpt-generated skill versions.
