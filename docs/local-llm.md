# Local LLM

## Current Choice

This machine has Ollama installed and currently lists:

- `qwen3.5:9b`
- `gemma4:e4b`

The project is configured to use:

```text
LOCAL_LLM_BASE_URL=http://localhost:11434/v1
LOCAL_LLM_MODEL=qwen3.5:9b
```

The local endpoint check passed.

## Why This Class Of Model

The machine has 32GB RAM and an RTX 5060 Ti with 16GB VRAM, so a 9B model is a reasonable default for always-on assistant work. It is large enough for Chinese command understanding and Gmail tool intent parsing, while still fitting the device better than 30B+ models.

Qwen3-8B is Apache-2.0, has 8.2B parameters, supports agent/tool use, and has a native 32,768 token context according to its official Hugging Face model card. Qwen3-14B is a stronger optional fallback when latency is less important.

## Runtime Contract

The assistant expects an OpenAI-compatible local endpoint:

```text
GET  /v1/models
POST /v1/chat/completions
```

The current code uses the LLM only for intent parsing. Actual Gmail actions are still executed by deterministic Python tools with confirmation safeguards.

