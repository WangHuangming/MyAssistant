from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _load_dotenv() -> None:
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv()


def _bool_env(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "y", "on"}


@dataclass(frozen=True)
class GmailConfig:
    credentials_file: Path
    token_file: Path
    scopes: tuple[str, ...]


@dataclass(frozen=True)
class AppConfig:
    gmail: GmailConfig
    require_confirmation: bool
    local_llm_base_url: str
    local_llm_model: str


def load_config() -> AppConfig:
    _load_dotenv()
    scopes = tuple(
        scope.strip()
        for scope in os.getenv(
            "GMAIL_SCOPES",
            ",".join(
                [
                    "https://www.googleapis.com/auth/gmail.readonly",
                    "https://www.googleapis.com/auth/gmail.modify",
                    "https://www.googleapis.com/auth/gmail.compose",
                    "https://www.googleapis.com/auth/gmail.send",
                ]
            ),
        ).split(",")
        if scope.strip()
    )
    return AppConfig(
        gmail=GmailConfig(
            credentials_file=Path(os.getenv("GMAIL_CREDENTIALS_FILE", "secrets/gmail_client_secret.json")),
            token_file=Path(os.getenv("GMAIL_TOKEN_FILE", "secrets/gmail_token.json")),
            scopes=scopes,
        ),
        require_confirmation=_bool_env("ASSISTANT_REQUIRE_CONFIRMATION", True),
        local_llm_base_url=os.getenv("LOCAL_LLM_BASE_URL", "http://localhost:11434/v1"),
        local_llm_model=os.getenv("LOCAL_LLM_MODEL", "qwen3.5:9b"),
    )
