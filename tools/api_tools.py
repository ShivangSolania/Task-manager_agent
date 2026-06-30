from __future__ import annotations

import json
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from config import config


def _json_loads(value: str | dict[str, Any] | None) -> dict[str, Any]:
    if value is None or value == "":
        return {}
    if isinstance(value, dict):
        return value
    parsed = json.loads(value)
    if not isinstance(parsed, dict):
        raise ValueError("Expected a JSON object.")
    return parsed


def _request_json(
    method: str,
    url: str,
    headers: dict[str, str],
    body: dict[str, Any] | None = None,
    query: dict[str, Any] | None = None,
) -> str:
    if query:
        url = f"{url}?{urlencode({k: v for k, v in query.items() if v is not None})}"
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers = {"Content-Type": "application/json", **headers}
    request = Request(url, data=data, headers=headers, method=method.upper())
    try:
        with urlopen(request, timeout=30) as response:
            return response.read().decode("utf-8", errors="replace") or "{}"
    except HTTPError as error:
        return json.dumps({"error": error.code, "detail": error.read().decode("utf-8", errors="replace")})
    except URLError as error:
        return json.dumps({"error": "network_error", "detail": str(error)})


def calcom_api(method: str = "GET", path: str = "/v2/bookings", query_json: str | dict[str, Any] = "", body_json: str | dict[str, Any] = "") -> str:
    if not config.calcom_api_key:
        return "CALCOM_API_KEY is not set."
    path = path if path.startswith("/") else f"/{path}"
    headers = {
        "Authorization": f"Bearer {config.calcom_api_key}",
        "cal-api-version": config.calcom_api_version,
    }
    try:
        return _request_json(method, "https://api.cal.com" + path, headers, _json_loads(body_json) or None, _json_loads(query_json))
    except ValueError as error:
        return json.dumps({"error": "invalid_json", "detail": str(error)})


def resend_email(
    from_email: str,
    to: str,
    subject: str,
    html: str = "",
    text: str = "",
    cc: str = "",
    bcc: str = "",
) -> str:
    if not config.resend_api_key:
        return "RESEND_API_KEY is not set."
    body: dict[str, Any] = {
        "from": from_email,
        "to": [item.strip() for item in to.split(",") if item.strip()],
        "subject": subject,
    }
    if html:
        body["html"] = html
    if text:
        body["text"] = text
    if cc:
        body["cc"] = [item.strip() for item in cc.split(",") if item.strip()]
    if bcc:
        body["bcc"] = [item.strip() for item in bcc.split(",") if item.strip()]
    headers = {"Authorization": f"Bearer {config.resend_api_key}", "User-Agent": config.resend_user_agent}
    return _request_json("POST", "https://api.resend.com/emails", headers, body)


def notion_api(method: str = "POST", path: str = "/v1/search", query_json: str | dict[str, Any] = "", body_json: str | dict[str, Any] = "") -> str:
    if not config.notion_api_key:
        return "NOTION_API_KEY or NOTION_API_TOKEN is not set."
    path = path if path.startswith("/") else f"/{path}"
    headers = {
        "Authorization": f"Bearer {config.notion_api_key}",
        "Notion-Version": config.notion_version,
    }
    try:
        return _request_json(method, "https://api.notion.com" + path, headers, _json_loads(body_json) or None, _json_loads(query_json))
    except ValueError as error:
        return json.dumps({"error": "invalid_json", "detail": str(error)})
