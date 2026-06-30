# Personal Manager Agent

A Telegram-based personal assistant agent built with LangGraph and LangChain. It uses a state-graph workflow to process user requests through configurable skills and tools, with persistent memory across sessions.

## Architecture

The agent runs as a linear state-graph pipeline:

```
START -> input_node -> MainAgent_Node -> memory_update_node -> END
```

- **input_node** -- Normalises the incoming user goal and chat ID.
- **MainAgent_Node** -- A ReAct loop (up to 4 iterations) that selects and invokes skills and tools based on the user's request. Skills are read-only; tools are defined locally in `tools/__init__.py`.
- **memory_update_node** -- Persists session context for future interactions.

## Features

- Telegram bot interface via `python-telegram-bot`.
- Modular skills system under `skills/` for task execution and external API orchestration.
- Tool registry in `tools/` supporting both local utilities and external API calls.
- Memory persistence across sessions stored in `memory/`.
- Configurable via environment variables and a dataclass-based `AppConfig`.

## Prerequisites

- Python 3.10+
- OpenRouter API key
- Telegram bot token (from [@BotFather](https://t.me/BotFather))

## Setup

1. Clone the repository and navigate to the project root:
   ```bash
   cd Personal_Manager_Agent
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Create a `.env` file in the project root with the following variables:

   ```env
   OPENROUTER_API_KEY=your_openrouter_key
   OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
   OPENROUTER_MODEL=openrouter/owl-alpha:free
   TELEGRAM_BOT_TOKEN=your_telegram_bot_token
   ```

   Optional keys for additional capabilities:

   ```env
   SERPER_API_KEY=for_web_search
   CALCOM_API_KEY=for_calendar_actions
   RESEND_API_KEY=for_email_sending
   NOTION_API_KEY=for_notion_actions
   ```

## Usage

```bash
python main.py
```

The bot will start polling for Telegram messages. Send `/start` to begin, then send any text message to interact with the agent.

## Verification

Compile-check all source files:

```bash
python -m py_compile main.py input_node.py mainagent_node.py telegram_agent.py session.py config.py memory/memory_manager.py skills/skills_manager.py tools/api_tools.py tools/local_tools.py tools/__init__.py
```

Run tests:

```bash
pytest
```

## Project Structure

```
Personal_Manager_Agent/
├── main.py                  # Entry point, graph definition
├── config.py                # App configuration and env loading
├── input_node.py            # Input normalisation node
├── mainagent_node.py        # Core ReAct agent loop
├── telegram_agent.py        # Telegram bot handlers
├── session.py               # Session management
├── requirements.txt         # Python dependencies
├── memory/
│   ├── memory_manager.py    # Memory persistence logic
│   ├── memory.md            # Shared memory context
│   └── sessions/            # Per-user session stores (gitignored)
├── skills/
│   ├── skills_manager.py    # Skills registry and loader
│   ├── task_execution/
│   │   └── skill.md
│   └── external_api_tools/
│       └── skill.md
├── tools/
│   ├── __init__.py          # Tool registry
│   ├── api_tools.py         # External API tool implementations
│   └── local_tools.py       # Local utility tools
└── tests/
    ├── conftest.py
    └── test_simplified_agent.py
```

## Integrations

| Service     | Purpose            | Env Variable         |
|-------------|--------------------|----------------------|
| OpenRouter  | LLM inference      | `OPENROUTER_API_KEY` |
| Telegram    | Bot interface      | `TELEGRAM_BOT_TOKEN` |
| Serper      | Web search         | `SERPER_API_KEY`     |
| Cal.com     | Calendar scheduling| `CALCOM_API_KEY`     |
| Resend      | Email delivery     | `RESEND_API_KEY`     |
| Notion      | Note-taking/CRM    | `NOTION_API_KEY`     |

## License

MIT
