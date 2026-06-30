from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from tools.api_tools import calcom_api, notion_api, resend_email
from tools.local_tools import read_file, run_python, web_scrape, write_file


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    keywords: tuple[str, ...]
    args: dict[str, str]
    run: Callable[..., str]


TOOL_REGISTRY: dict[str, ToolSpec] = {
    "FileReader": ToolSpec(
        "FileReader",
        "Read an existing project file.",
        ("read file", "open file", "summarize file", "file content"),
        {"path": "Project-relative file path."},
        read_file,
    ),
    "FileWriter": ToolSpec(
        "FileWriter",
        "Write text content to a project file.",
        ("write file", "save file", "create file", "txt", "document"),
        {"path": "Project-relative output path.", "content": "Text to write."},
        write_file,
    ),
    "Coding": ToolSpec(
        "Coding",
        "Run small Python snippets for calculations, data processing, or checks.",
        ("calculate", "python", "run code", "execute script", "verify"),
        {"code": "Python code to execute."},
        run_python,
    ),
    "WebScrapper": ToolSpec(
        "WebScrapper",
        "Fetch a URL or run a web search when SERPER_API_KEY is configured.",
        ("web", "search", "latest", "scrape", "url", "online"),
        {"url": "URL to fetch.", "query": "Search query."},
        web_scrape,
    ),
    "CalComAPI": ToolSpec(
        "CalComAPI",
        "Call Cal.com API v2 for calendar and scheduling operations.",
        ("calendar", "cal.com", "calcom", "schedule", "meeting", "booking"),
        {"method": "HTTP method.", "path": "API path.", "query_json": "JSON query.", "body_json": "JSON body."},
        calcom_api,
    ),
    "ResendEmail": ToolSpec(
        "ResendEmail",
        "Send emails with the Resend API.",
        ("email", "mail", "resend", "send email"),
        {"from_email": "Sender address.", "to": "Recipient.", "subject": "Subject.", "html": "HTML body.", "text": "Plain text body."},
        resend_email,
    ),
    "NotionAPI": ToolSpec(
        "NotionAPI",
        "Call the Notion API for pages, databases, and task boards.",
        ("notion", "database", "page", "task board"),
        {"method": "HTTP method.", "path": "API path.", "query_json": "JSON query.", "body_json": "JSON body."},
        notion_api,
    ),
}


def _score(text: str, spec: ToolSpec) -> int:
    haystack = f"{spec.name} {spec.description} {' '.join(spec.keywords)}".lower()
    words = {word for word in text.lower().replace("_", " ").split() if len(word) > 2}
    score = sum(1 for word in words if word in haystack)
    score += sum(3 for keyword in spec.keywords if keyword in text.lower())
    return score


def search_tools(user_goal: str, limit: int = 4) -> list[ToolSpec]:
    scored = [(tool, _score(user_goal, tool)) for tool in TOOL_REGISTRY.values()]
    selected = [tool for tool, score in sorted(scored, key=lambda item: item[1], reverse=True) if score > 0]
    return selected[:limit]


def get_tool(name: str) -> ToolSpec | None:
    return TOOL_REGISTRY.get(name)


def tool_prompt(specs: list[ToolSpec]) -> str:
    if not specs:
        return "No relevant tools found. Answer directly unless more information is needed."
    lines = []
    for spec in specs:
        lines.append(f"- {spec.name}: {spec.description} Args: {spec.args}")
    return "\n".join(lines)


__all__ = ["ToolSpec", "TOOL_REGISTRY", "get_tool", "search_tools", "tool_prompt"]
