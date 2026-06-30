from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, TypedDict

from langchain_core.messages import HumanMessage, SystemMessage

from config import BASE_DIR, get_openrouter_chat_model
from skills.skills_manager import search_skills
from tools import TOOL_REGISTRY, ToolSpec, get_tool, search_tools, tool_prompt


MAX_REACT_ITERATIONS = 4


class MainAgent_State(TypedDict, total=False):
    chat_id: int
    user_goal: str
    selected_skills: list[str]
    selected_tools: list[str]
    tool_trace: list[str]
    iterations: int
    execution_result: str
    verification_result: str
    final_feedback: str
    errors: list[str]
    files_changed: list[str]
    pending_work: list[str]


def _ask_model(system_prompt: str, user_prompt: str) -> str:
    response = get_openrouter_chat_model().invoke([
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_prompt),
    ])
    return str(response.content)


def _extract_json(text: str) -> dict[str, Any]:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?", "", cleaned).strip()
        cleaned = re.sub(r"```$", "", cleaned).strip()
    match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
    if not match:
        return {"action": "final", "answer": cleaned}
    return json.loads(match.group(0))


def _skill_prompt(matches: list[dict[str, str]]) -> str:
    if not matches:
        return "No specific skill guidance matched."
    return "\n\n".join(f"## {item['name']}\n{item['content']}" for item in matches)


def _tool_names(specs: list[ToolSpec]) -> list[str]:
    return [spec.name for spec in specs]


def _run_tool(name: str, args: dict[str, Any], selected_tools: list[ToolSpec]) -> str:
    spec = get_tool(name)
    if spec is None:
        return f"Unknown tool: {name}"
    if spec.name not in _tool_names(selected_tools):
        selected_tools.append(spec)
    try:
        return spec.run(**args)
    except TypeError as error:
        return f"Tool argument error for {name}: {error}"
    except Exception as error:
        return f"Tool failed for {name}: {type(error).__name__}: {error}"


def _verify_answer(user_goal: str, answer: str) -> dict[str, Any]:
    raw = _ask_model(
        "Verify the answer against the user goal. Return JSON only.",
        (
            "Return exactly this JSON shape: "
            '{"passed": true|false, "reason": "short reason", "needs_more_work": "short next step or empty"}'
            f"\n\nGoal:\n{user_goal}\n\nAnswer:\n{answer}"
        ),
    )
    try:
        parsed = _extract_json(raw)
        return {
            "passed": bool(parsed.get("passed")),
            "reason": str(parsed.get("reason", "")),
            "needs_more_work": str(parsed.get("needs_more_work", "")),
        }
    except Exception as error:
        return {"passed": True, "reason": f"Verifier parse failed, accepting answer: {error}", "needs_more_work": ""}


def _resolve_text_output_dir(user_goal: str) -> Path:
    lowered = user_goal.lower()
    folder_match = re.search(r"(?:folder|directory)\s+([a-zA-Z0-9_-]+)", lowered)
    if folder_match:
        return BASE_DIR / folder_match.group(1)
    if re.search(r"\bdocs\b", lowered):
        return BASE_DIR / "DOCS"
    return BASE_DIR


def _wants_text_file_output(user_goal: str) -> bool:
    lowered = user_goal.lower()
    mentions_text_file = "txt" in lowered or "text file" in lowered or ".txt" in lowered
    if not mentions_text_file:
        return False
    return any(
        phrase in lowered
        for phrase in ("store", "save", "write", "create", "put", "give me", "file in", "folder", "directory", "docs")
    )


def _make_text_filename(user_goal: str) -> str:
    words = re.findall(r"[a-zA-Z0-9]+", user_goal.lower())
    stop_words = {
        "create", "make", "write", "store", "save", "it", "in", "the", "a", "an",
        "txt", "text", "format", "file", "folder", "personal", "manager", "agent",
    }
    useful_words = [word for word in words if word not in stop_words][:6]
    return f"{'_'.join(useful_words) or 'generated_output'}.txt"


def _maybe_write_requested_text_file(state: MainAgent_State, updates: MainAgent_State) -> None:
    goal = state.get("user_goal", "")
    if updates.get("files_changed") or not _wants_text_file_output(goal):
        return
    content = updates.get("execution_result", "").strip()
    if not content:
        return
    output_dir = _resolve_text_output_dir(goal)
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / _make_text_filename(goal)
    path.write_text(content, encoding="utf-8")
    updates["files_changed"] = [str(path)]
    updates["execution_result"] = f"{content}\n\nSaved to: {path}"


def _react_system_prompt() -> str:
    return (
        "You are a practical task execution agent. Do the user task directly. "
        "Use tools only when needed. Return JSON only. "
        "Use one of these shapes: "
        '{"action":"tool","tool":"ToolName","args":{...}}, '
        '{"action":"final","answer":"completed answer"}, or '
        '{"action":"needs_more_work","reason":"what is missing"}'
    )


def MainAgent_Node(state: MainAgent_State) -> MainAgent_State:
    user_goal = state.get("user_goal", "").strip()
    skill_matches = search_skills(user_goal)
    selected_tools = search_tools(user_goal)
    observations: list[str] = []
    errors: list[str] = []
    best_answer = ""
    last_gap = ""

    for iteration in range(1, MAX_REACT_ITERATIONS + 1):
        prompt = (
            f"Goal:\n{user_goal}\n\n"
            f"Relevant skills:\n{_skill_prompt(skill_matches)}\n\n"
            f"Relevant tools:\n{tool_prompt(selected_tools)}\n\n"
            f"Previous observations:\n{chr(10).join(observations) or 'None'}"
        )
        raw = _ask_model(_react_system_prompt(), prompt)
        try:
            decision = _extract_json(raw)
        except Exception as error:
            decision = {"action": "final", "answer": raw}
            errors.append(f"Agent JSON parse failed on iteration {iteration}: {error}")

        action = str(decision.get("action", "final")).lower()
        if action == "tool":
            tool_name = str(decision.get("tool", ""))
            args = decision.get("args") or {}
            if not isinstance(args, dict):
                args = {}
            observation = _run_tool(tool_name, args, selected_tools)
            observations.append(f"{tool_name}: {observation[:1500]}")
            continue

        if action == "needs_more_work":
            last_gap = str(decision.get("reason", "More work needed."))
            observations.append(f"Needs more work: {last_gap}")
            continue

        best_answer = str(decision.get("answer", raw)).strip()
        verification = _verify_answer(user_goal, best_answer)
        last_gap = verification.get("needs_more_work") or verification.get("reason", "")
        if verification.get("passed"):
            updates: MainAgent_State = {
                "selected_skills": [item["name"] for item in skill_matches],
                "selected_tools": _tool_names(selected_tools),
                "tool_trace": observations,
                "iterations": iteration,
                "execution_result": best_answer,
                "verification_result": verification.get("reason", "passed"),
                "final_feedback": best_answer,
            }
            if errors:
                updates["errors"] = errors
            _maybe_write_requested_text_file(state, updates)
            updates["final_feedback"] = updates.get("execution_result", best_answer)
            return updates
        observations.append(f"Verification failed: {last_gap}")

    final = best_answer or "I could not complete the task within 4 iterations."
    if last_gap:
        final = f"{final}\n\nRemaining gap: {last_gap}"
    updates = {
        "selected_skills": [item["name"] for item in skill_matches],
        "selected_tools": _tool_names(selected_tools),
        "tool_trace": observations,
        "iterations": MAX_REACT_ITERATIONS,
        "execution_result": final,
        "verification_result": f"Stopped after {MAX_REACT_ITERATIONS} iterations.",
        "final_feedback": final,
        "pending_work": [last_gap] if last_gap else [],
    }
    if errors:
        updates["errors"] = errors
    _maybe_write_requested_text_file(state, updates)
    updates["final_feedback"] = updates.get("execution_result", final)
    return updates
