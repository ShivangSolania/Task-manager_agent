---
name: external-api-tools
description: Guidance for using Cal.com, Resend, and Notion API tools safely and effectively.
version: "1.0"
---

# Purpose
- Use these tools when the task requires scheduling, email automation, or Notion database/task-board work.
- Prefer local tools for local files and code. Use API tools only when the user request needs an external service.

# Available API Tools
- `CalComAPI`: Calendar and scheduling operations through Cal.com API v2.
- `ResendEmail`: Email sending through Resend.
- `NotionAPI`: Notion pages, databases, and task-board operations.

# Required Environment
- `CALCOM_API_KEY` is required for `CalComAPI`.
- `CALCOM_API_VERSION` is optional and defaults to `2026-05-01`.
- `RESEND_API_KEY` is required for `ResendEmail`.
- `RESEND_USER_AGENT` is optional and defaults to `personal-manager-agent/1.0`.
- `NOTION_API_KEY` or `NOTION_API_TOKEN` is required for `NotionAPI`.
- `NOTION_VERSION` is optional and defaults to `2026-03-11`.

# Usage Rules
- Confirm the user's intent before sending emails, creating bookings, changing calendars, or modifying Notion data.
- Read or search existing service data before updating it when the target record is not already known.
- Use exact JSON objects for `query_json` and `body_json`; do not pass informal text into API request fields.
- Include relevant IDs, URLs, timestamps, and API response summaries in the final answer.
- If an API key is missing, report the missing environment variable and do not retry blindly.

# Tool-Specific Guidance
- For Cal.com, use `GET /v2/bookings` to inspect bookings before changing scheduling state.
- For Resend, provide `from_email`, `to`, `subject`, and either `html` or `text`.
- For Notion, use `/v1/search` when the page, database, or data source ID is unknown.
- For Notion database/task-board updates, verify the target database or page ID before creating or patching records.

# Verification
- Treat any returned JSON containing `error` as a failed tool call.
- After a write action, verify success using the response ID/status or by reading the updated resource when practical.
- Final output must state what external action was performed and whether it succeeded.
