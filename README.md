# MyAssistant

Local personal assistant project. Gmail read/write is verified, Gmail management tools are being added, and Weixin is scoped to a future iLink bot entry.

## Current Milestone

1. Gmail client, CLI, and tool layer.
2. Local web chat/admin UI.
3. Local LLM intent parsing through an OpenAI-compatible endpoint.
4. Future Weixin iLink bot integration.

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

## Web UI

```powershell
$env:PYTHONPATH='src'
.\.venv\Scripts\python.exe -m myassistant.cli web --port 8765
```

Open:

```text
http://127.0.0.1:8765
```

The UI supports chat-style Gmail commands and status checks. It uses a local OpenAI-compatible model endpoint configured by:

```text
LOCAL_LLM_BASE_URL=http://localhost:11434/v1
LOCAL_LLM_MODEL=qwen3.5:9b
```

This machine already has Ollama and `qwen3.5:9b` installed.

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

Implemented local maintenance modules:

```text
myassistant.trace_store
myassistant.session_store
myassistant.memory_agent
myassistant.skillopt_agent
myassistant.git_agent
myassistant.weixin_bot
```

They are conservative local building blocks. SkillOpt writes candidate skills only; Git Agent validates paths and builds safe commit commands but does not push.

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
