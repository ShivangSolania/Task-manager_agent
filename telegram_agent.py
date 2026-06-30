import asyncio
import logging
import re as _re
from datetime import datetime as _datetime
from typing import Any, TypedDict

from telegram import Update
from telegram.ext import ContextTypes

from session import activate_session, reset_session


agent_workflow: Any | None = None
TELEGRAM_MESSAGE_LIMIT = 4096

logging.basicConfig(format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO)


class main_State(TypedDict, total=False):
    user_goal: str
    final_feedback: str


def set_agent_workflow(workflow: Any) -> None:
    global agent_workflow
    agent_workflow = workflow


_GREETING_PATTERNS: list[tuple[_re.Pattern[str], str | None]] = [
    (_re.compile(r"^(hi|hello|hey|yo|hola)\b", _re.I), "Hello! I am your task assistant. How can I help you today?"),
    (_re.compile(r"^(good\s*(morning|evening|afternoon|night))", _re.I), "Hello! I am your task assistant. How can I help you today?"),
    (_re.compile(r"^what is your name\??$", _re.I), "I am your task assistant, here to assist you with your queries!"),
    (_re.compile(r"^what can you do\??$", _re.I), "I can answer questions, use configured tools, and work with files, email, calendar, Notion, and web data when needed."),
    (_re.compile(r"^how are you\??$", _re.I), "I'm ready to help. What do you need?"),
    (_re.compile(r"^help$", _re.I), "Tell me the task you want done."),
    (_re.compile(r"^(thanks|thank\s*you|thx)\b", _re.I), "You're welcome."),
    (_re.compile(r"^(bye|goodbye|see\s*you|cya)\b", _re.I), "Goodbye."),
    (_re.compile(r"^what\s*time\s*is\s*it\??$", _re.I), None),
]


def run_my_agent(user_query: str, chat_id: int = 0) -> str:
    stripped = user_query.strip()
    for pattern, response in _GREETING_PATTERNS:
        if pattern.search(stripped):
            if response is None:
                return f"The current time is {_datetime.now().strftime('%H:%M')}."
            return response
    if agent_workflow is None:
        return "Agent workflow is not configured."
    activate_session(chat_id)
    result = agent_workflow.invoke({"user_goal": user_query, "chat_id": chat_id})
    if isinstance(result, dict):
        return str(result.get("final_feedback", result))
    return str(result)


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message is None:
        return
    chat_id = update.message.chat_id
    reset_session(chat_id)
    await update.message.reply_text("New session started. Memory has been cleared.")


async def _reply_text(update: Update, text: str) -> None:
    if update.message is None:
        return
    for start in range(0, len(text), TELEGRAM_MESSAGE_LIMIT):
        await update.message.reply_text(text[start:start + TELEGRAM_MESSAGE_LIMIT])


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message is None:
        return
    user_query = update.message.text or ""
    chat_id = update.message.chat_id
    await context.bot.send_chat_action(chat_id=chat_id, action="typing")
    try:
        agent_response = await asyncio.to_thread(run_my_agent, user_query, chat_id)
        await _reply_text(update, agent_response)
    except Exception as error:
        await update.message.reply_text(f"Error occurred: {error}")
