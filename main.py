from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from telegram.ext import Application, CommandHandler, MessageHandler, filters

from config import config, require_config_value
from input_node import input_node
from mainagent_node import MainAgent_Node
from memory.memory_manager import memory_update_node
from telegram_agent import handle_message, set_agent_workflow, start_command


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


graph = StateGraph(main_State)
graph.add_node("input_node", input_node)
graph.add_node("MainAgent_Node", MainAgent_Node)
graph.add_node("memory_update_node", memory_update_node)

graph.add_edge(START, "input_node")
graph.add_edge("input_node", "MainAgent_Node")
graph.add_edge("MainAgent_Node", "memory_update_node")
graph.add_edge("memory_update_node", END)

workflow = graph.compile()


def main() -> None:
    token = require_config_value(config.telegram_bot_token, "TELEGRAM_BOT_TOKEN")
    set_agent_workflow(workflow)
    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    print("Agent is listening on Telegram...")
    app.run_polling()


if __name__ == "__main__":
    main()
