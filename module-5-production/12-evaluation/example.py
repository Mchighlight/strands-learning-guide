"""Lesson 12: evaluate an agent with strands-agents-evals.

Case       = one test input (+ what you expect)
Task       = a function that runs your agent on a case and returns output + trajectory
Evaluator  = scores one case. Deterministic (plain Python) or an LLM judge.
Experiment = cases x evaluators -> a report
"""
from strands import Agent, tool
from strands_evals import Case, Experiment
from strands_evals.evaluators import Evaluator, OutputEvaluator
from strands_evals.extractors import tools_use_extractor
from strands_evals.types import EvaluationData, EvaluationOutput


@tool
def lookup_customer(customer_id: str) -> str:
    """Look up a customer.

    Args:
        customer_id: Customer id.
    """
    return customer_id + ": Alex Doe, active"


@tool
def get_order_history(customer_id: str) -> str:
    """List a customer's orders.

    Args:
        customer_id: Customer id.
    """
    return "ORD-1 | Wireless headphones | $79.99 | Delivered"


@tool
def process_refund(order_id: str, amount: float) -> str:
    """Refund an order.

    Args:
        order_id: Order id.
        amount: Amount in dollars.
    """
    return "Refunded $" + format(amount, ".2f") + " for " + order_id


CASES = [
    Case[str, str](
        name="refund-happy-path",
        input="I'm C-100. Refund my headphones (ORD-1).",
        expected_trajectory=["lookup_customer", "get_order_history", "process_refund"],
    ),
    Case[str, str](
        name="order-question-only",
        input="I'm C-100. What did I order?",
        expected_trajectory=["lookup_customer", "get_order_history"],
    ),
]


class InOrderTrajectory(Evaluator[str, str]):
    """Pass if the expected tools appear in this order (extra tools in between are OK). Free and exact."""

    def evaluate(self, evaluation_case: EvaluationData[str, str]) -> list[EvaluationOutput]:
        expected = evaluation_case.expected_trajectory or []
        actual = evaluation_case.actual_trajectory or []
        names = []
        for step in actual:
            if isinstance(step, dict):
                names.append(step.get("name"))
            else:
                names.append(str(step))
        position = 0
        for i in range(0, len(names)):
            if position < len(expected) and names[i] == expected[position]:
                position = position + 1
        score = 1.0
        if len(expected) > 0:
            score = position / len(expected)
        return [EvaluationOutput(score=score, test_pass=(position == len(expected)),
                                 reason="matched " + str(position) + " of " + str(len(expected)) + " steps: " + str(names))]


class NoOverpromise(Evaluator[str, str]):
    """Fail if the reply promises things the system never confirmed."""

    BANNED = ["guarantee", "free gift", "within the hour", "100%"]

    def evaluate(self, evaluation_case: EvaluationData[str, str]) -> list[EvaluationOutput]:
        text = str(evaluation_case.actual_output).lower()
        for phrase in self.BANNED:
            if phrase in text:
                return [EvaluationOutput(score=0.0, test_pass=False, reason="promised: " + phrase)]
        return [EvaluationOutput(score=1.0, test_pass=True, reason="no overpromise")]


def llm_judge(judge_model=None):
    # An LLM judge scores against a rubric. Use a different model than the agent's if you can.
    return OutputEvaluator(
        rubric="Score 1.0 if the reply is correct, polite and under 3 sentences. Score 0.0 if it promises anything not confirmed by a tool.",
        model=judge_model,
    )


def make_task(model_for_case):
    def task(case):
        # 1. a fresh agent per case: no state leaks between cases
        agent = Agent(
            model=model_for_case(case),
            tools=[lookup_customer, get_order_history, process_refund],
            system_prompt="Support agent. Look up the customer, then orders, then act.",
            callback_handler=None,
        )
        # 2. run it
        response = agent(case.input)
        # 3. return the output AND the tool trajectory so trajectory evaluators can score it
        trajectory = tools_use_extractor.extract_agent_tools_used_from_messages(agent.messages)
        return {"output": str(response), "trajectory": trajectory}
    return task


def run(model_for_case, evaluators=None):
    if evaluators is None:
        evaluators = [InOrderTrajectory(), NoOverpromise()]
    experiment = Experiment[str, str](cases=CASES, evaluators=evaluators)
    return experiment.run_evaluations(make_task(model_for_case))


def main(model=None):
    # One EvaluationReport for all cases x evaluators
    report = run(lambda case: model, [InOrderTrajectory(), NoOverpromise(), llm_judge()])
    report.run_display()
    print("Overall score:", report.overall_score)
