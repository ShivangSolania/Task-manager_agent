from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent
MEMORY_DIR = BASE_DIR / "memory"
SKILLS_DIR = BASE_DIR / "skills"
TOOLS_DIR = BASE_DIR / "tools"

_chat_model_cache: tuple[str, str, Any] | None = None


@dataclass(frozen=True)
class AppConfig:
    openrouter_api_key: str | None = None
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_model: str = "openrouter/owl-alpha:free"

    serper_api_key: str | None = None
    telegram_bot_token: str | None = None
    memory_target_bytes: int = 2 * 1024

    calcom_api_key: str | None = None
    calcom_api_version: str = "2026-05-01"

    resend_api_key: str | None = None
    resend_user_agent: str = "personal-manager-agent/1.0"

    notion_api_key: str | None = None
    notion_version: str = "2026-03-11"


def _env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    return int(value)


def load_config() -> AppConfig:
    load_dotenv()
    return AppConfig(
        openrouter_api_key=os.getenv("OPENROUTER_API_KEY"),
        openrouter_base_url=os.getenv("OPENROUTER_BASE_URL", AppConfig.openrouter_base_url).strip(),
        openrouter_model=os.getenv("OPENROUTER_MODEL", AppConfig.openrouter_model).strip(),
        serper_api_key=os.getenv("SERPER_API_KEY"),
        telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN"),
        memory_target_bytes=_env_int("MEMORY_TARGET_BYTES", AppConfig.memory_target_bytes),
        calcom_api_key=os.getenv("CALCOM_API_KEY"),
        calcom_api_version=os.getenv("CALCOM_API_VERSION", AppConfig.calcom_api_version),
        resend_api_key=os.getenv("RESEND_API_KEY"),
        resend_user_agent=os.getenv("RESEND_USER_AGENT", AppConfig.resend_user_agent),
        notion_api_key=os.getenv("NOTION_API_KEY") or os.getenv("NOTION_API_TOKEN"),
        notion_version=os.getenv("NOTION_VERSION", AppConfig.notion_version),
    )


def get_openrouter_chat_model() -> Any:
    global _chat_model_cache
    cache_key = (config.openrouter_base_url.rstrip("/"), config.openrouter_model)
    if _chat_model_cache and _chat_model_cache[0:2] == cache_key:
        return _chat_model_cache[2]
    if not config.openrouter_api_key:
        raise RuntimeError("OPENROUTER_API_KEY is required.")

    from langchain_openai import ChatOpenAI

    chat_model = ChatOpenAI(
        model=config.openrouter_model,
        api_key=config.openrouter_api_key,
        base_url=config.openrouter_base_url.rstrip("/"),
    )
    _chat_model_cache = (cache_key[0], cache_key[1], chat_model)
    return chat_model


def get_chat_model() -> Any:
    return get_openrouter_chat_model()


def require_config_value(value: str | None, env_name: str) -> str:
    if not value:
        raise RuntimeError(f"{env_name} is not set.")
    return value


config = load_config()
