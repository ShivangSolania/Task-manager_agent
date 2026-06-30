from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Mapping, TypedDict

from config import config
from session import session_memory_path


TARGET_MEMORY_BYTES = config.memory_target_bytes
FIELD_LIMIT = 220


class main_State(TypedDict, total=False):
    chat_id: int
    user_goal: str
    selected_skills: list[str]
    selected_tools: list[str]
    tool_trace: list[str]
    iterations: int
    execution_result: str
    verification_result: str
    final_feedback: str
    files_changed: list[str]
    errors: list[str]
    pending_work: list[str]
    memory_event: str


def _memory_path(state: Mapping[str, Any]) -> Path:
    return session_memory_path(int(state.get("chat_id", 0)))


def _read_memory(memory_path: Path) -> str:
    if not memory_path.exists():
        memory_path.parent.mkdir(parents=True, exist_ok=True)
        memory_path.write_text("", encoding="utf-8")
    return memory_path.read_text(encoding="utf-8")


def _clean(value: Any, limit: int = FIELD_LIMIT) -> str:
    if value is None:
        return ""
    if isinstance(value, list):
        text = ", ".join(str(item).strip() for item in value if str(item).strip())
    else:
        text = str(value).strip()
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 3].rstrip() + "..."


def _line(label: str, value: Any) -> str | None:
    cleaned = _clean(value)
    return f"- {label}: {cleaned}" if cleaned else None


def build_memory_event(state: Mapping[str, Any]) -> str:
    lines = [
        f"## {datetime.now().strftime('%Y-%m-%d %H:%M')} Session Event",
        _line("Goal", state.get("user_goal")),
        _line("Skills", state.get("selected_skills")),
        _line("Tools", state.get("selected_tools")),
        _line("Iterations", state.get("iterations")),
        _line("Completed", state.get("execution_result")),
        _line("Verification", state.get("verification_result")),
        _line("Files changed", state.get("files_changed")),
        _line("Errors", state.get("errors")),
        _line("Pending", state.get("pending_work")),
    ]
    return "\n".join(line for line in lines if line) + "\n"


def should_update_memory(state: Mapping[str, Any]) -> bool:
    if state.get("files_changed") or state.get("errors") or state.get("pending_work"):
        return True
    if state.get("selected_tools") or state.get("selected_skills"):
        return True
    goal = str(state.get("user_goal", "")).lower()
    durable_phrases = ("remember", "note that", "save this", "my preference", "i prefer", "for future")
    return any(phrase in goal for phrase in durable_phrases)


def _hard_cap_memory(memory_text: str, target_bytes: int = TARGET_MEMORY_BYTES) -> str:
    encoded = memory_text.encode("utf-8")
    if len(encoded) <= target_bytes:
        return memory_text.strip() + "\n"
    keep = encoded[-target_bytes:]
    text = ""
    while keep:
        try:
            text = keep.decode("utf-8")
            break
        except UnicodeDecodeError:
            keep = keep[1:]
    marker = "## "
    pos = text.find(marker)
    return (text[pos:].strip() + "\n") if pos != -1 else ""


def update_memory(state: Mapping[str, Any]) -> str:
    if not should_update_memory(state):
        return "NO_CHANGE: no durable memory event."
    memory_path = _memory_path(state)
    memory_text = _read_memory(memory_path)
    event = build_memory_event(state)
    updated = f"{memory_text.strip()}\n\n{event}".strip() + "\n"
    updated = _hard_cap_memory(updated)
    if event.splitlines()[0] not in updated:
        return f"NO_CHANGE: event exceeds memory target ({TARGET_MEMORY_BYTES} bytes)."
    if updated != memory_text:
        memory_path.write_text(updated, encoding="utf-8")
    return event


def memory_update_node(state: main_State) -> main_State:
    try:
        return {"memory_event": update_memory(state)}
    except Exception as error:
        return {"errors": [*state.get("errors", []), f"Memory update failed: {error}"]}
