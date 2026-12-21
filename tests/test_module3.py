"""Module 3: context management and sessions, offline."""
from guide_kit import ScriptedModel, text_turn, tool_turn


def test_07_sliding_window_keeps_newest_messages(lesson):
    ex = lesson("07")
    turns = []
    for i in range(0, 5):
        turns.append(text_turn("answer " + str(i)))
    agent = ex.sliding_window_agent(ScriptedModel(turns), window_size=4)
    sizes = []
    for i in range(0, 5):
        agent("question " + str(i))
        sizes.append(len(agent.messages))
    assert sizes == [2, 4, 4, 4, 4]
    assert agent.messages[0]["content"][0]["text"] == "question 3"


def test_07_offloader_keeps_a_preview(lesson):
    ex = lesson("07")
    model = ScriptedModel([tool_turn("get_sales_report", {"month": "May"}), text_turn("Total: $3.00")])
    agent = ex.offloading_agent(model)
    agent("May sales?")
    assert "retrieve_offloaded_content" in agent.tool_names
    full = ex.get_sales_report(month="May")
    assert len(full) == 93469
    result_text = agent.messages[2]["content"][0]["toolResult"]["content"][0]["text"]
    assert result_text.startswith("[Offloaded: 1 blocks")
    assert len(result_text) < 3000  # ~37x smaller than the full result


def test_07_strategies_truncate_big_results(lesson):
    ex = lesson("07")
    model = ScriptedModel([tool_turn("get_sales_report", {"month": "May"}), text_turn("ok")])
    agent = ex.strategy_agent(model)
    agent("May sales?")
    text = agent.messages[2]["content"][0]["toolResult"]["content"][0]["text"]
    assert text.startswith("[Truncated: 1 block, ~23,368 tokens]")
    assert "row 0: order ORD-0" in text and "row 2999: order ORD-2999" in text  # head + tail kept
    assert len(text) < 5000
    assert "retrieve_context" in agent.tool_names


def test_07_summarizer_and_auto_build(lesson):
    ex = lesson("07")
    agent = ex.summarizing_agent(ScriptedModel([text_turn("x")]), ScriptedModel([text_turn("summary")]))
    assert type(agent.conversation_manager).__name__ == "SummarizingConversationManager"
    assert "retrieve_context" in ex.auto_agent(ScriptedModel([text_turn("x")])).tool_names


def test_08_session_survives_restart(lesson, tmp_path):
    ex = lesson("08")
    first = ex.build_agent("s-1", str(tmp_path), ScriptedModel([text_turn("Got it, C-100.")]))
    first("My customer id is C-100.")
    second = ex.build_agent("s-1", str(tmp_path), ScriptedModel([text_turn("Your id is C-100.")]))
    assert len(second.messages) == 2  # restored from disk before the new call
    assert second.messages[0]["content"][0]["text"] == "My customer id is C-100."
    second("What is my customer id?")
    assert ex.list_saved_files(str(tmp_path)) == ["session/s-1/scopes/agent/default/snapshots/snapshot_latest.json"]
    other = ex.build_agent("s-2", str(tmp_path), ScriptedModel([text_turn("x")]))
    assert len(other.messages) == 0  # a different session starts empty


def test_08_classic_file_session_manager(lesson, tmp_path):
    ex = lesson("08")
    first = ex.build_agent_classic("s-1", str(tmp_path), ScriptedModel([text_turn("ok")]))
    first("hello")
    second = ex.build_agent_classic("s-1", str(tmp_path), ScriptedModel([text_turn("ok")]))
    assert len(second.messages) == 2
    files = ex.list_saved_files(str(tmp_path))
    assert "session_s-1/session.json" in files
    count = 0
    for name in files:
        if "/messages/message_" in name:
            count = count + 1
    assert count == 2  # one JSON file per message
