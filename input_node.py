from typing import TypedDict


class main_State(TypedDict, total=False):
    chat_id: int
    user_goal: str


def input_node(state: main_State) -> main_State:
    return {
        "chat_id": int(state.get("chat_id", 0)),
        "user_goal": str(state.get("user_goal", "")).strip(),
    }
