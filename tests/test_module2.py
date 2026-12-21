"""Module 2: hooks, skills and steering, offline."""
from guide_kit import ScriptedModel, text_turn, tool_turn


def tool_results(agent):
    out = []
    for message in agent.messages:
        for block in message["content"]:
            if "toolResult" in block:
                out.append((block["toolResult"]["status"], block["toolResult"]["content"][0]["text"]))
    return out


def test_05_delete_needs_approval_and_denial_cancels(lesson):
    ex = lesson("05")
    ex.FILES.clear()
    ex.FILES.update({"report.txt": "x", "notes.txt": "y"})
    model = ScriptedModel([tool_turn("delete_file", {"path": "report.txt"}), text_turn("OK, I kept report.txt.")])
    agent = ex.build_agent(model)
    asked = []

    def ask(reason):
        asked.append(reason["path"])
        return "n"

    result = ex.run_with_approval(agent, "Delete report.txt", ask)
    assert asked == ["report.txt"]
    assert "report.txt" in ex.FILES  # cancel_tool kept the file
    assert tool_results(agent) == [("error", "User denied deleting report.txt")]
    assert str(result).strip() == "OK, I kept report.txt."


def test_05_delete_approved_runs_the_tool(lesson):
    ex = lesson("05")
    ex.FILES.clear()
    ex.FILES.update({"report.txt": "x"})
    model = ScriptedModel([tool_turn("delete_file", {"path": "report.txt"}), text_turn("Deleted.")])
    ex.run_with_approval(ex.build_agent(model), "Delete report.txt", lambda reason: "y")
    assert "report.txt" not in ex.FILES


def test_05_limit_tool_counts_cancels_the_fourth_call(lesson):
    ex = lesson("05")
    turns = []
    for i in range(0, 4):
        turns.append(tool_turn("list_files", {}))
    turns.append(text_turn("Stopping."))
    agent = ex.build_agent(ScriptedModel(turns), max_calls=3)
    agent("List files again and again")
    results = tool_results(agent)
    assert len(results) == 4
    assert results[3] == ("error", "list_files hit the 3-call limit. Do NOT call it again.")
    # counts reset for the next request
    agent.model = ScriptedModel([tool_turn("list_files", {}), text_turn("ok")])
    agent("List files once")
    assert tool_results(agent)[-1][0] == "success"


def test_05_skills_progressive_disclosure(lesson):
    ex = lesson("05")
    model = ScriptedModel([tool_turn("skills", {"skill_name": "refund-processing"}), text_turn("I will follow the refund steps.")])
    agent = ex.build_skills_agent(model)
    agent("I want a refund")
    first_prompt = model.calls[0]["system_prompt"]
    # 1. at start: names + descriptions only, not the full steps
    assert "<name>refund-processing</name>" in first_prompt
    assert "within 30 days of delivery" not in first_prompt
    # 2. after activation the full SKILL.md body is in context (as the tool result)
    assert "within 30 days of delivery" in tool_results(agent)[0][1]
    assert agent.tool_names == ["skills"]


def test_06_steering_guides_then_interrupts(lesson):
    ex = lesson("06")
    model = ScriptedModel([
        tool_turn("process_refund", {"order_id": "ORD-1", "amount": 79.99}),   # too early -> Guide
        tool_turn("lookup_customer", {"customer_id": "C-100"}),
        tool_turn("get_order_history", {"customer_id": "C-100"}),
        tool_turn("process_refund", {"order_id": "ORD-1", "amount": 70.0}),    # wrong amount -> Guide
        tool_turn("process_refund", {"order_id": "ORD-1", "amount": 79.99}),   # ok -> Proceed
        tool_turn("process_refund", {"order_id": "ORD-2", "amount": 650.0}),   # > $500 -> Interrupt
        text_turn("Refunded ORD-1. ORD-2 needs a manager."),
    ])
    agent = ex.build_agent(model)
    result = agent("I'm C-100, refund my orders")
    assert result.stop_reason == "interrupt"
    assert result.interrupts[0].reason == {"message": "Refund of $650.00 needs manager approval."}
    result = agent([{"interruptResponse": {"interruptId": result.interrupts[0].id, "response": False}}])
    results = tool_results(agent)
    statuses = []
    for i in range(0, len(results)):
        statuses.append(results[i][0])
    assert statuses == ["error", "success", "success", "error", "success", "error"]
    assert results[0][1].startswith("Tool call cancelled. Look up the customer")
    assert results[3][1].startswith("Tool call cancelled. Refund amount must be $79.99")
    assert results[5][1] == "Manual approval denied: Refund of $650.00 needs manager approval."


def test_06_tone_judge_is_a_plugin(lesson):
    ex = lesson("06")
    agent = ex.build_agent(ScriptedModel([text_turn("hi")]), use_tone_judge=True)
    assert sorted(agent.tool_names) == ["get_order_history", "lookup_customer", "process_refund"]
    names = []
    for plugin in [ex.RefundWorkflowHandler(), ex.ToneGuardrailHandler()]:
        names.append(type(plugin).__name__)
    assert names == ["RefundWorkflowHandler", "ToneGuardrailHandler"]
