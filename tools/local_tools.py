from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from config import BASE_DIR, config


def _workspace_path(path: str) -> Path:
    candidate = Path(path).expanduser()
    if not candidate.is_absolute():
        candidate = BASE_DIR / candidate
    resolved = candidate.resolve()
    try:
        resolved.relative_to(BASE_DIR.resolve())
    except ValueError as error:
        raise ValueError(f"Path must stay inside project directory: {BASE_DIR}") from error
    return resolved


def read_file(path: str) -> str:
    target = _workspace_path(path)
    if not target.exists() or not target.is_file():
        return f"File not found: {target}"
    return target.read_text(encoding="utf-8", errors="replace")


def write_file(path: str, content: str) -> str:
    target = _workspace_path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return f"Saved to: {target}"


def run_python(code: str) -> str:
    output = io.StringIO()
    namespace: dict[str, object] = {}
    try:
        with contextlib.redirect_stdout(output):
            exec(code, {"__builtins__": __builtins__}, namespace)
    except Exception as error:
        return f"Python execution failed: {type(error).__name__}: {error}"
    return output.getvalue().strip() or "Python execution completed."


def web_scrape(url: str = "", query: str = "") -> str:
    if query and config.serper_api_key:
        body = json.dumps({"q": query}).encode("utf-8")
        request = Request(
            "https://google.serper.dev/search",
            data=body,
            headers={"X-API-KEY": config.serper_api_key, "Content-Type": "application/json"},
            method="POST",
        )
    elif url:
        request = Request(url, headers={"User-Agent": "personal-manager-agent/1.0"})
    else:
        return "Provide either url or query. Web search requires SERPER_API_KEY."

    try:
        with urlopen(request, timeout=30) as response:
            data = response.read().decode("utf-8", errors="replace")
            return data[:8000]
    except HTTPError as error:
        return json.dumps({"error": error.code, "detail": error.read().decode("utf-8", errors="replace")})
    except URLError as error:
        return json.dumps({"error": "network_error", "detail": str(error)})


def url_query(params: dict[str, object]) -> str:
    return urlencode({key: value for key, value in params.items() if value is not None})
