from __future__ import annotations

from pathlib import Path

from config import MEMORY_DIR


def session_memory_path(chat_id: int) -> Path:
    path = MEMORY_DIR / "sessions" / str(chat_id) / "memory.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def activate_session(chat_id: int) -> None:
    session_memory_path(chat_id).parent.mkdir(parents=True, exist_ok=True)


def clear_session_memory(chat_id: int) -> None:
    path = session_memory_path(chat_id)
    path.write_text("", encoding="utf-8")


def reset_session(chat_id: int) -> None:
    clear_session_memory(chat_id)
    activate_session(chat_id)
