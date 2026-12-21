"""Lesson 10: graph workflows. You fix the order; Strands runs it.

    research --> analysis --+
        |                   +--> report
        +----> summary -----+

analysis and summary both depend only on research, so they run in parallel.
report waits for both.
"""
from strands import Agent
from strands.multiagent import GraphBuilder


def build_graph(model_factory=None):
    def new_model():
        if model_factory is None:
            return None
        return model_factory()

    researcher = Agent(name="researcher", model=new_model(), callback_handler=None,
                       system_prompt="List 3 key facts about the topic as bullets.")
    analyst = Agent(name="analyst", model=new_model(), callback_handler=None,
                    system_prompt="Name the most important pattern in the facts, in two sentences.")
    summarizer = Agent(name="summarizer", model=new_model(), callback_handler=None,
                       system_prompt="Summarize the facts in one sentence.")
    writer = Agent(name="writer", model=new_model(), callback_handler=None,
                   system_prompt="Write a short report from the analysis and the summary.")

    builder = GraphBuilder()
    builder.add_node(researcher, "research")
    builder.add_node(analyst, "analysis")
    builder.add_node(summarizer, "summary")
    builder.add_node(writer, "report")
    builder.add_edge("research", "analysis")
    builder.add_edge("research", "summary")
    builder.add_edge("analysis", "report")
    builder.add_edge("summary", "report")
    builder.set_execution_timeout(600)  # seconds for the whole graph
    return builder.build()


def main(model=None):
    graph = build_graph(lambda: model)
    result = graph("Remote work in small companies")
    order = []
    for node in result.execution_order:
        order.append(node.node_id)
    print("Order:", " -> ".join(order))
    print(result.results["report"].result)
