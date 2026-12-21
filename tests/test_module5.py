"""Module 5: evals and the AgentCore entrypoint, offline."""
import pytest
from bedrock_agentcore.runtime import RequestContext

from guide_kit import ScriptedModel, text_turn, tool_turn

SCRIPTS = {
    "refund-happy-path": [
        tool_turn("lookup_customer", {"customer_id": "C-100"}),
        tool_turn("get_order_history", {"customer_id": "C-100"}),
        tool_turn("process_refund", {"order_id": "ORD-1", "amount": 79.99}),
        text_turn("Refunded $79.99. I guarantee it arrives within the hour."),
    ],
    "order-question-only": [
        tool_turn("get_order_history", {"customer_id": "C-100"}),
        text_turn("You ordered wireless headphones."),
    ],
}


def test_12_deterministic_evaluators(lesson):
    ex = lesson("12")
    report = ex.run(lambda case: ScriptedModel(SCRIPTS[case.name]))
    # scores are listed evaluator by evaluator, case by case
    assert report.scores == [1.0, 0.0, 0.0, 1.0]
    assert report.test_passes == [True, False, False, True]
    assert report.overall_score == 0.5
    assert report.reasons[1].startswith("matched 0 of 2 steps")  # skipped lookup_customer
    assert report.reasons[2] == "promised: guarantee"


def test_12_llm_judge_builds_without_calling(lesson):
    ex = lesson("12")
    assert type(ex.llm_judge(ScriptedModel([]))).__name__ == "OutputEvaluator"


def test_13_entrypoint_validates_and_keeps_one_session(lesson, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("BEDROCK_AGENTCORE_MEMORY_ID", raising=False)
    ex = lesson("13")
    ex.MODEL = ScriptedModel([text_turn("Hi Alex."), text_turn("You said your name is Alex.")])
    ex._cache["key"] = None
    context = RequestContext(session_id="session-0001-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa")
    out = ex.invoke({"prompt": "I'm Alex.", "actor_id": "user-1"}, context)
    assert out == {"response": "Hi Alex."}
    out = ex.invoke({"prompt": "What's my name?", "actor_id": "user-1"}, context)
    assert out == {"response": "You said your name is Alex."}
    assert ex.MODEL.calls[1]["messages_in"] == 3  # second turn saw the first turn
    with pytest.raises(ValueError):
        ex.invoke({"prompt": "hi", "actor_id": "user-2"}, context)  # another actor, same session
    with pytest.raises(ValueError):
        ex.invoke({"actor_id": "user-1"}, context)  # no prompt
