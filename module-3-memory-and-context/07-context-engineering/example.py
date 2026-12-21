"""Lesson 7: context engineering. Keep the context window small on purpose.

Current API (strands 1.70):
  1. context_manager="auto"          -> one line: offload big results + summaries + early compression
  2. ContextManager(strategies=[...]) -> choose your own rules (Offload.truncate / summarize / drop)
  3. ContextOffloader plugin          -> one huge tool result: store it, keep a preview
The videos also show SlidingWindowConversationManager and SummarizingConversationManager.
They still work, but conversation_manager= is deprecated and goes away in v2.0.
"""
from strands import Agent, tool
from strands.agent.conversation_manager import SlidingWindowConversationManager, SummarizingConversationManager
from strands.experimental.context_manager import ContextManager, Offload
from strands.vended_plugins.context_offloader import ContextOffloader


@tool
def get_sales_report(month: str) -> str:
    """Return the full sales report for a month (very long).

    Args:
        month: Month name, for example "May".
    """
    lines = []
    for i in range(0, 3000):
        lines.append("row " + str(i) + ": order ORD-" + str(i) + " $" + str(i % 97) + ".00")
    return "\n".join(lines)


def strategy_agent(model=None):
    # Rules are checked in order on every model call.
    return Agent(
        model=model,
        tools=[get_sales_report],
        context_manager=ContextManager(strategies=[
            # 1. any single tool result over 2,500 tokens -> head/tail preview (original kept in a stash)
            Offload.truncate("tool_results").when(block_threshold=2500),
            # 2. context 85% full -> summarize older messages, keep the newest 10 untouched
            Offload.summarize("*").when(context_utilization=0.85, preserve_recent=10),
        ]),
        callback_handler=None,
    )


# ---- the classic managers from the videos (deprecated in v2.0, still work in 1.x) ----
def sliding_window_agent(model=None, window_size=20):
    # Drops the oldest messages. Never splits a toolUse from its toolResult.
    return Agent(
        model=model,
        conversation_manager=SlidingWindowConversationManager(window_size=window_size, should_truncate_results=True),
        callback_handler=None,
    )


def summarizing_agent(model=None, summarizer_model=None):
    # Near the limit: summarize the oldest 30% of messages, always keep the last 10 as they are.
    # A separate (cheaper) agent writes the summary.
    summarizer = Agent(model=summarizer_model, callback_handler=None)
    return Agent(
        model=model,
        conversation_manager=SummarizingConversationManager(
            summary_ratio=0.3,
            preserve_recent_messages=10,
            summarization_agent=summarizer,
            proactive_compression={"compression_threshold": 0.85},  # act at 85% full, before overflow
        ),
        callback_handler=None,
    )


def offloading_agent(model=None):
    # Results over ~2,500 tokens are stored outside the context; the model gets a preview
    # plus a retrieve_offloaded_content tool to read more when it needs to.
    return Agent(
        model=model,
        tools=[get_sales_report],
        plugins=[ContextOffloader(max_result_tokens=2500, preview_tokens=500)],
        callback_handler=None,
    )


def auto_agent(model=None):
    # The one-line production default.
    return Agent(model=model, tools=[get_sales_report], context_manager="auto", callback_handler=None)


def context_chars(agent):
    total = 0
    for message in agent.messages:
        total = total + len(str(message["content"]))
    return total


def main(model=None):
    agent = offloading_agent(model)
    print(agent("What was the total of the first 3 orders in the May sales report?"))
    print("Characters in context:", context_chars(agent))
