"""Module 4: multi-agent patterns, offline."""
from guide_kit import ScriptedModel, text_turn, tool_turn


def test_09_specialist_is_isolated_and_fresh(lesson):
    ex = lesson("09")
    specialist_models = []

    def factory():
        model = ScriptedModel([tool_turn("check_stock", {"product": "mouse"}), text_turn("Mouse: out of stock.")])
        specialist_models.append(model)
        return model

    orchestrator_model = ScriptedModel([
        tool_turn("inventory_specialist", {"question": "Is the mouse in stock?"}),
        tool_turn("inventory_specialist", {"question": "Is the mouse in stock?"}),
        text_turn("Sorry, the mouse is out of stock."),
    ])
    orchestrator = ex.build_orchestrator(orchestrator_model, factory)
    orchestrator("I already told you I use Linux. Can I buy a mouse today?")
    assert len(specialist_models) == 2  # one fresh specialist per call
    for model in specialist_models:
        # the specialist saw only the question string, not the user's earlier words
        assert model.calls[0]["messages_in"] == 1
        assert model.calls[0]["last_text"] == "Is the mouse in stock?"
    result = orchestrator.messages[2]["content"][0]["toolResult"]["content"][0]["text"]
    assert result.strip() == "Mouse: out of stock."


def test_10_graph_order_and_inputs(lesson):
    ex = lesson("10")
    models = {}
    replies = ["FACTS", "PATTERN", "SUMMARY", "REPORT"]
    created = []

    def factory():
        model = ScriptedModel([text_turn(replies[len(created)])])
        created.append(model)
        return model

    graph = ex.build_graph(factory)
    result = graph("Remote work")
    order = []
    for node in result.execution_order:
        order.append(node.node_id)
    assert order[0] == "research"
    assert sorted(order[1:3]) == ["analysis", "summary"]
    assert order[3] == "report"
    report_input = created[3].calls[0]["last_text"]
    # the report node gets the original task plus each dependency's output, labeled by node id
    assert "Remote work" in report_input
    assert "analysis" in report_input and "PATTERN" in report_input
    assert "summary" in report_input and "SUMMARY" in report_input
    assert str(result.results["report"].result).strip() == "REPORT"


def test_11_swarm_handoffs(lesson):
    ex = lesson("11")
    scripts = [
        [tool_turn("handoff_to_agent", {"agent_name": "log_analyst", "message": "Check checkout logs"}), text_turn("Handed off.")],
        [tool_turn("read_error_logs", {"service": "checkout"}),
         tool_turn("handoff_to_agent", {"agent_name": "deploy_reviewer", "message": "Pool exhausted since 14:05"}),
         text_turn("Handed off.")],
        [tool_turn("list_recent_deploys", {"service": "checkout"}), text_turn("Root cause: v2.3.1 cut the db pool from 50 to 5.")],
    ]
    created = []

    def factory():
        model = ScriptedModel(scripts[len(created)])
        created.append(model)
        return model

    swarm = ex.build_swarm(factory)
    result = swarm("Checkout API error rate jumped at 14:05.")
    path = []
    for node in result.node_history:
        path.append(node.node_id)
    assert path == ["triage", "log_analyst", "deploy_reviewer"]
    assert str(result.status).lower().endswith("completed")
    assert "handoff_to_agent" in created[0].calls[0]["tools"]
