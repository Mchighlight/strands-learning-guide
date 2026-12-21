"""Module 1: every example runs offline with ScriptedModel (no network, no account)."""
import asyncio

from fastapi.testclient import TestClient

from guide_kit import ScriptedModel, text_turn, tool_turn


def test_01_agent_loop_feeds_tool_results_back(lesson, capsys):
    ex = lesson("01")
    model = ScriptedModel([
        tool_turn("get_price", {"product": "keyboard"}),
        tool_turn("get_price", {"product": "mouse"}),
        text_turn("Together they cost $68."),
    ])
    agent = ex.build_agent(model)
    result = agent("How much do a keyboard and a mouse cost together?")
    assert str(result).strip() == "Together they cost $68."
    # user, toolUse, toolResult, toolUse, toolResult, final text
    assert len(agent.messages) == 6
    assert agent.messages[2]["content"][0]["toolResult"]["content"][0]["text"] == "keyboard costs $49.0"
    # the model was called 3 times; each call saw 2 more messages than the one before
    counts = []
    for call in model.calls:
        counts.append(call["messages_in"])
    assert counts == [1, 3, 5]
    ex.show_messages(agent)
    assert "toolResult: mouse costs $19.0" in capsys.readouterr().out


def test_01_unknown_product_is_a_normal_tool_result(lesson):
    ex = lesson("01")
    assert ex.get_price(product="laptop") == "No product named laptop"


def test_02_provider_switch_builds_each_model(lesson, monkeypatch):
    ex = lesson("02")
    assert type(ex.build_model("ollama")).__name__ == "OllamaModel"
    assert type(ex.build_model("bedrock", "some-model-id")).__name__ == "BedrockModel"
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key-not-real")
    assert type(ex.build_model("anthropic", "claude-model-id")).__name__ == "AnthropicModel"
    monkeypatch.setenv("MODEL_PROVIDER", "ollama")
    monkeypatch.setenv("MODEL_ID", "qwen3")
    assert ex.model_from_env().get_config()["model_id"] == "qwen3"


def test_02_same_agent_code_any_model(lesson, capsys):
    ex = lesson("02")
    ex.main(ScriptedModel([text_turn("An agent is a model plus a harness that runs tools in a loop.")]))
    assert "harness" in capsys.readouterr().out


def test_03_mcp_tools_are_discovered_and_filtered(lesson):
    ex = lesson("03")
    model = ScriptedModel([
        tool_turn("add_note", {"text": "buy milk"}),
        tool_turn("list_notes", {}),
        text_turn("Saved. Your notes: 1. buy milk"),
    ])
    agent = ex.build_agent(model)
    try:
        assert sorted(agent.tool_names) == ["add_note", "list_notes"]  # delete_all_notes filtered out
        agent("Save a note that says 'buy milk', then list my notes.")
        results = []
        for message in agent.messages:
            for block in message["content"]:
                if "toolResult" in block:
                    results.append(block["toolResult"]["content"][0]["text"])
        assert results == ["Saved note #1", "1. buy milk"]
        assert sorted(model.calls[0]["tools"]) == ["add_note", "list_notes"]
    finally:
        agent.cleanup()


def test_04_buffered_handler_gets_whole_text(lesson):
    ex = lesson("04")
    handler = ex.BufferedHandler()
    model = ScriptedModel([tool_turn("get_price", {"product": "keyboard"}), text_turn("A keyboard costs $49.")])
    agent = ex.build_agent(model, callback_handler=handler)
    agent("What does a keyboard cost?")
    assert handler.tool_calls == ["get_price"]
    assert handler.lines == ["A keyboard costs $49."]


def test_04_stream_async_yields_text_chunks(lesson):
    ex = lesson("04")
    agent = ex.build_agent(ScriptedModel([text_turn("one two three")]))

    async def collect():
        chunks = []
        last = None
        async for event in agent.stream_async("hi"):
            if "data" in event:
                chunks.append(event["data"])
            last = event
        return chunks, last

    out = asyncio.run(collect())
    assert out[0] == ["one ", "two ", "three"]
    assert "result" in out[1]  # the last event carries the AgentResult


def test_04_fastapi_streams_plain_text(lesson):
    ex = lesson("04")
    app = ex.create_app(lambda: ScriptedModel([text_turn("Streaming works fine")]))
    client = TestClient(app)
    response = client.post("/stream", json={"prompt": "hi"})
    assert response.status_code == 200
    assert response.text == "Streaming works fine"
