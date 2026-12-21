"""Lesson 6: steering. Check the agent while it runs, and correct it.

RefundWorkflowHandler (deterministic): before process_refund runs, read the
ledger of earlier tool calls and return Proceed, Guide or Interrupt.
ToneGuardrailHandler (LLM-based): a second model judges each reply.
"""
import re

from strands import Agent
from strands.vended_plugins.steering import (
    Guide,
    Interrupt,
    LedgerProvider,
    LLMSteeringHandler,
    Proceed,
    SteeringHandler,
)

from shop_tools import get_order_history, lookup_customer, process_refund

MANAGER_LIMIT = 500.00


def succeeded(tool_calls, name):
    for call in tool_calls:
        if call["tool_name"] == name and call["status"] == "success":
            return True
    return False


def order_amount(tool_calls, order_id):
    # Find "ORD-1 | item | $79.99" in the last successful get_order_history result.
    for call in tool_calls:
        if call["tool_name"] == "get_order_history" and call["status"] == "success":
            text = str(call.get("result"))
            match = re.search(re.escape(order_id) + r" \|[^|]*\| \$(\d+\.\d\d)", text)
            if match:
                return float(match.group(1))
    return None


class RefundWorkflowHandler(SteeringHandler):
    name = "refund-workflow"

    def __init__(self):
        # LedgerProvider records every tool call: name, input, status, result
        super().__init__(context_providers=[LedgerProvider()])

    async def steer_before_tool(self, *, agent, tool_use, **kwargs):
        # 1. only refunds are checked
        if tool_use["name"] != "process_refund":
            return Proceed(reason="Not a refund")
        # data.get(key) takes NO default in strands 1.70; .get("ledger", {}) raises,
        # and steering swallows handler errors, so the check would silently never run.
        ledger = self.steering_context.data.get("ledger") or {}
        tool_calls = ledger.get("tool_calls", [])
        # 2. workflow order: lookup, then order history, then refund
        if not succeeded(tool_calls, "lookup_customer"):
            return Guide(reason="Look up the customer with lookup_customer before any refund.")
        if not succeeded(tool_calls, "get_order_history"):
            return Guide(reason="Check the order with get_order_history before any refund.")
        # 3. the amount must match the order
        order_id = tool_use["input"]["order_id"]
        amount = float(tool_use["input"]["amount"])
        actual = order_amount(tool_calls, order_id)
        if actual is None:
            return Guide(reason="Order " + order_id + " is not in this customer's order history.")
        if amount != actual:
            return Guide(reason="Refund amount must be $" + format(actual, ".2f") + " for " + order_id + ".")
        # 4. big refunds need a human
        if amount > MANAGER_LIMIT:
            return Interrupt(reason="Refund of $" + format(amount, ".2f") + " needs manager approval.")
        return Proceed(reason="Refund workflow validated")


class ToneGuardrailHandler(LLMSteeringHandler):
    def __init__(self, judge_model=None):
        super().__init__(
            system_prompt=(
                "You review a support agent's reply. Guide it if it promises dates the system did not confirm, "
                "ignores the customer's frustration, or offers compensation outside policy. Otherwise proceed."
            ),
            model=judge_model,  # can be a different, cheaper provider than the agent's model
        )


def build_agent(model=None, use_tone_judge=False, judge_model=None):
    plugins = [RefundWorkflowHandler()]
    if use_tone_judge:
        plugins.append(ToneGuardrailHandler(judge_model))
    return Agent(
        model=model,
        tools=[lookup_customer, get_order_history, process_refund],
        plugins=plugins,
        system_prompt="You are a support agent for an online electronics store. Be brief.",
        callback_handler=None,
    )


def main(model=None):
    agent = build_agent(model, use_tone_judge=True)
    result = agent("I'm customer C-100. Please refund my headphones order.")
    while result.stop_reason == "interrupt":
        answers = []
        for interrupt in result.interrupts:
            ok = input(interrupt.reason["message"] + " Approve? (y/N): ").lower() == "y"
            answers.append({"interruptResponse": {"interruptId": interrupt.id, "response": ok}})
        result = agent(answers)
    print(result)
