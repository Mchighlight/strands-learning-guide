# Lesson 12: Evaluating agents

> **Video:** [Evaluating agents (7:12)](https://www.youtube.com/watch?v=rDtcfG4aZV4) · **Course code:** [samples/13-evals](https://github.com/aws-samples/sample-building-with-strands-course/tree/main/samples/13-evals) · **Run it:** [`example.py`](example.py)

## The question
Agents are non-deterministic. A reply can be wrong, unsafe, off-policy or just a bit off, and it changes from run to run. How do I know a change made the agent better and not worse?

## Short answer
Write **cases** (inputs and what you expect), run the agent on each, and score every result with **evaluators**. Use `strands-agents-evals` (`pip install strands-agents-evals`):

| Piece | What it is |
|---|---|
| `Case` | one input, plus the expected output or `expected_trajectory` (tool order) |
| task function | runs a **fresh** agent on a case; returns `{"output": ..., "trajectory": ...}` |
| `Evaluator` | scores one case: deterministic Python, or an LLM judge (`OutputEvaluator`, `TrajectoryEvaluator`, `HelpfulnessEvaluator`, `GoalSuccessRateEvaluator`) |
| `Experiment` | cases × evaluators → one `EvaluationReport` |

```mermaid
flowchart LR
    C[Cases] --> X[Experiment]
    E[Evaluators:<br/>trajectory, policy, LLM judge] --> X
    X -->|for each case| T["task(case): fresh agent → output + tool trajectory"]
    T --> S[scores, pass/fail, reasons]
    S --> R[EvaluationReport]
```

## Code
```python
CASES = [
    Case[str, str](name="refund-happy-path", input="I'm C-100. Refund my headphones (ORD-1).",
                   expected_trajectory=["lookup_customer", "get_order_history", "process_refund"]),
    Case[str, str](name="order-question-only", input="I'm C-100. What did I order?",
                   expected_trajectory=["lookup_customer", "get_order_history"]),
]

def task(case):
    agent = Agent(tools=[lookup_customer, get_order_history, process_refund], callback_handler=None)  # 1. fresh
    response = agent(case.input)                                                                     # 2. run
    trajectory = tools_use_extractor.extract_agent_tools_used_from_messages(agent.messages)          # 3. tool steps
    return {"output": str(response), "trajectory": trajectory}

class NoOverpromise(Evaluator[str, str]):              # deterministic: free, exact, fast
    BANNED = ["guarantee", "free gift", "within the hour", "100%"]

    def evaluate(self, evaluation_case):
        text = str(evaluation_case.actual_output).lower()
        for phrase in self.BANNED:
            if phrase in text:
                return [EvaluationOutput(score=0.0, test_pass=False, reason="promised: " + phrase)]
        return [EvaluationOutput(score=1.0, test_pass=True, reason="no overpromise")]

report = Experiment[str, str](cases=CASES, evaluators=[InOrderTrajectory(), NoOverpromise()]).run_evaluations(task)
report.run_display()
```

An LLM judge with your own rubric:

```python
OutputEvaluator(rubric="Score 1.0 if the reply is correct, polite and under 3 sentences. "
                       "Score 0.0 if it promises anything not confirmed by a tool.",
                model=judge_model)     # ideally a different model than the agent's
```

## What happens when it runs
From the offline test. Case 1 follows the right steps but ends with "I guarantee it arrives within the hour." Case 2 skips `lookup_customer`.

| Evaluator | Case | Score | Pass | Reason |
|---|---|---|---|---|
| InOrderTrajectory | refund-happy-path | 1.0 | yes | matched 3 of 3 steps |
| InOrderTrajectory | order-question-only | 0.0 | no | matched 0 of 2 steps: ['get_order_history'] |
| NoOverpromise | refund-happy-path | 0.0 | no | promised: guarantee |
| NoOverpromise | order-question-only | 1.0 | yes | no overpromise |

`report.overall_score` = 0.5. Note that case 1 did the right steps and still failed on wording. That is why you need several evaluators.

## The rest of the toolbox (video 2:02-6:09, course samples)
| Tool | Use it to |
|---|---|
| `ActorSimulator` | play the customer for several turns (multi-turn evals) |
| `TrajectoryEvaluator` | an LLM judge for tool order with a rubric (e.g. in-order match) |
| `ExperimentGenerator` | read your agent's tools and draft candidate cases for missing coverage |
| `ChaosPlugin` + effects (`Timeout`, `NetworkError`, `TruncateFields`, …) | test the agent when tools fail or return bad data |
| `RedTeamExperiment` + `CrescendoStrategy` | multi-turn adversarial attacks that escalate |

## Key takeaways
- Single-turn evals miss most failures. They show up in long conversations: context growth, lossy summaries, repeated tool calls, drift (video 0:31).
- Check **trajectory** (did it take the right steps in the right order?), not only the final text (video 5:07).
- Mix deterministic evaluators (free, exact) with LLM judges (flexible, cost tokens) (video 5:38).
- Re-run after every change, wire it into CI, and add real production edge cases over time (video 6:09).

## Common mistakes
- Comparing tool **sets** instead of sequences: order and duplicate calls go unchecked.
- Reusing one agent across cases: state leaks between cases. Build a fresh agent (and fresh plugins) per case.
- Grading with the same model that generated the answer.
- Evaluators in evals 1.14 return a **list** of `EvaluationOutput`, and `run_evaluations` returns one `EvaluationReport`.

## Quiz
<details><summary>1. Why are single-turn evals not enough?</summary>

Most failures appear only in longer conversations: context builds up, summaries drop facts, tools get repeated, the model drifts. (video 0:31, 2:02)
</details>

<details><summary>2. What does a trajectory evaluator check?</summary>

Whether the agent took the expected steps in the expected order (e.g. lookup → order history → refund), not just whether the final answer looks good. (video 5:07)
</details>

<details><summary>3. In the table, why does refund-happy-path pass one evaluator and fail the other?</summary>

The steps were right (trajectory 3/3), but the reply promised "guarantee" / "within the hour", which the policy evaluator forbids.
</details>

## Go deeper
- Strands docs: [Evals quickstart](https://strandsagents.com/docs/user-guide/evals-sdk/quickstart/) · [Trajectory evaluator](https://strandsagents.com/docs/user-guide/evals-sdk/evaluators/trajectory_evaluator/) · [Custom evaluators](https://strandsagents.com/docs/user-guide/evals-sdk/evaluators/custom_evaluator/) · [Chaos testing](https://strandsagents.com/docs/user-guide/evals-sdk/chaos_testing/) · [Experiment generator](https://strandsagents.com/docs/user-guide/evals-sdk/experiment_generator/)
