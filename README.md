# MyAssistant

Local personal assistant with one Orchestrator for Gmail and maintenance workflows. Gmail read/write is verified; Memory, Eval, SkillOpt, and confirmed Git commits are connected behind the Orchestrator.

## Current Milestone

1. Typed Orchestrator, Registry, Handler lifecycle, traces, and sessions.
2. Gmail, Memory, Eval, SkillOpt, and Git workflows.
3. Local CLI and web chat through the same application factory.
4. Next: Hermes/iLink as an entry adapter to this runtime.

## Architecture

Start from [ARCHITECTURE.md](ARCHITECTURE.md). Detailed design is split under:

```text
docs/architecture/
```

Implemented planning structure:

```text
skills/gmail/SKILL.md
skills/weixin/SKILL.md
eval/gmail/tasks.jsonl
memory/MEMORY.md
traces/
session/
```

Private-by-default runtime paths are ignored by Git:

```text
traces/*/raw/
session/
memory/user/
memory/feedback/
```

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -e .
```

Copy `.env.example` to `.env` and update the paths if needed.

## Gmail Commands

```powershell
python -m myassistant.cli gmail list --query "is:unread" --limit 5
python -m myassistant.cli gmail read --message-id MESSAGE_ID
python -m myassistant.cli gmail search --query "parchment" --limit 10
python -m myassistant.cli gmail clear-codes --limit 100
python -m myassistant.cli gmail clear-codes --limit 100 --execute
python -m myassistant.cli gmail classify --limit-per-category 50
python -m myassistant.cli gmail draft --to someone@example.com --subject "Hello" --body "Draft body"
python -m myassistant.cli gmail send --to someone@example.com --subject "Hello" --body "Body" --yes
```

Sending mail requires `--yes` unless `ASSISTANT_REQUIRE_CONFIRMATION=false`. Gmail management commands default to dry-run and require `--execute` to modify mail.

## Assistant Commands

```powershell
python -m myassistant.cli assistant run --text "搜索 parchment" --session-id local-1 --json
python -m myassistant.cli assistant run --text "整理项目记忆" --session-id local-2 --json
python -m myassistant.cli assistant run --text "运行 Gmail Eval" --session-id local-3 --json
python -m myassistant.cli assistant run --text "查看项目 git 状态" --session-id local-4 --json
```

SkillOpt returns a `workflow_id`. Git commit is a two-request operation:

```powershell
python -m myassistant.cli assistant run --text "提交 workflow WORKFLOW_ID" --json
python -m myassistant.cli assistant run --text "确认提交 workflow WORKFLOW_ID" --confirm CONFIRMATION_ID --json
```

Only artifacts fixed in an Eval-accepted Workflow can be committed. Git tag, push, rollback, and branch operations are not implemented.

## Weixin/Hermes Bridge

Hermes/iLink should act as an entry adapter and call MyAssistant:

```powershell
$env:PYTHONPATH='src'
.\.venv\Scripts\python.exe -m myassistant.cli bridge weixin --text "搜索 parchment 相关邮件"
```

The bridge routes messages through the Personal Assistant and Gmail skill. Risky Gmail actions still dry-run first and require explicit confirmation.

## Web UI

```powershell
$env:PYTHONPATH='src'
.\.venv\Scripts\python.exe -m myassistant.cli web --port 8765
```

Open:

```text
http://127.0.0.1:8765
```

The UI supports the same allowlisted Orchestrator commands as the local CLI. Its status panel checks the local OpenAI-compatible model endpoint configured by:

```text
LOCAL_LLM_BASE_URL=http://localhost:11434/v1
LOCAL_LLM_MODEL=qwen3.5:9b
```

Generic local-LLM planning across all domains is not connected yet; current Orchestrator routing is deterministic and allowlisted. Gmail's existing LLM parser remains available to compatibility callers.

## Eval

Run local GmailBench without touching real Gmail:

```powershell
$env:PYTHONPATH='src'
python -m myassistant.cli eval gmail --mode llm_skill
python -m myassistant.cli eval gmail --mode pure_llm --no-write-report
```

Reports are written to:

```text
eval/gmail/reports/
```

## Maintenance Agents

Implemented and Orchestrator-connected maintenance modules:

```text
myassistant.trace_store
myassistant.session_store
myassistant.memory_agent
myassistant.skillopt_agent
myassistant.git_agent
myassistant.weixin_bot
```

SkillOpt writes candidate skills only. Eval Gate decides whether a candidate can advance. Git performs a local commit only after Workflow acceptance and a matching confirmation ID; it does not push.

## Gmail OAuth Checkpoint

Create an OAuth Desktop App in Google Cloud Console, download the client secret JSON, and place it at:

```text
secrets/gmail_client_secret.json
```

The first real Gmail command opens a browser for consent and writes:

```text
secrets/gmail_token.json
```

Do not commit files under `secrets/`.
