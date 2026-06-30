from types import SimpleNamespace


def test_config_defaults_to_openrouter_model():
    import config

    assert config.config.openrouter_model
    assert "owl" in config.config.openrouter_model.lower()


def test_input_node_passes_goal_and_chat_id():
    from input_node import input_node

    assert input_node({"user_goal": "  do work  ", "chat_id": "7"}) == {"user_goal": "do work", "chat_id": 7}


def test_skill_and_tool_search_pick_relevant_items():
    from skills.skills_manager import search_skills
    from tools import search_tools

    assert any(item["name"] == "external_api_tools" for item in search_skills("send email with resend"))
    assert any(tool.name == "ResendEmail" for tool in search_tools("send an email"))
    assert any(tool.name == "FileWriter" for tool in search_tools("save this in a txt file"))


def test_main_agent_stops_after_final(monkeypatch):
    import mainagent_node

    calls = iter([
        '{"action":"final","answer":"done"}',
        '{"passed": true, "reason": "complete", "needs_more_work": ""}',
    ])

    class FakeModel:
        def invoke(self, messages):
            return SimpleNamespace(content=next(calls))

    monkeypatch.setattr(mainagent_node, "get_openrouter_chat_model", lambda: FakeModel())
    result = mainagent_node.MainAgent_Node({"user_goal": "say done", "chat_id": 1})
    assert result["final_feedback"] == "done"
    assert result["iterations"] == 1


def test_main_agent_retries_until_max_when_verification_fails(monkeypatch):
    import mainagent_node

    responses = []
    for index in range(4):
        responses.append(f'{{"action":"final","answer":"try {index}"}}')
        responses.append('{"passed": false, "reason": "incomplete", "needs_more_work": "more detail"}')
    calls = iter(responses)

    class FakeModel:
        def invoke(self, messages):
            return SimpleNamespace(content=next(calls))

    monkeypatch.setattr(mainagent_node, "get_openrouter_chat_model", lambda: FakeModel())
    result = mainagent_node.MainAgent_Node({"user_goal": "produce complete answer", "chat_id": 1})
    assert result["iterations"] == 4
    assert result["pending_work"] == ["more detail"]
