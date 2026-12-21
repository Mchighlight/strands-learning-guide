"""Lesson 1: the agent loop.

One tool, one question. After the run we print agent.messages so you can see
every step the harness fed back to the model.
"""
from strands import Agent, tool

PRICES = {"keyboard": 49.0, "mouse": 19.0, "monitor": 189.0}


@tool
def get_price(product: str) -> str:
    """Look up the price of one product in the store catalog.

    Args:
        product: Product name, for example "keyboard".
    """
    key = product.lower()
    if key not in PRICES:
        return "No product named " + product
    return product + " costs $" + str(PRICES[key])


def build_agent(model=None):
    # model=None -> the Strands default provider (Amazon Bedrock)
    return Agent(
        model=model,
        tools=[get_price],
        system_prompt="You answer price questions. Always use the get_price tool.",
        callback_handler=None,
    )


def describe(block):
    if "text" in block:
        return "text: " + block["text"][:60]
    if "toolUse" in block:
        return "toolUse: " + block["toolUse"]["name"] + " " + str(block["toolUse"]["input"])
    if "toolResult" in block:
        return "toolResult: " + block["toolResult"]["content"][0]["text"]
    return str(block)[:60]


def show_messages(agent):
    # Every row is one message the model will see on its next call.
    for i in range(0, len(agent.messages)):
        message = agent.messages[i]
        for block in message["content"]:
            print(str(i) + " | " + message["role"] + " | " + describe(block))


def main(model=None):
    agent = build_agent(model)
    result = agent("How much do a keyboard and a mouse cost together?")
    print("Answer:", result)
    show_messages(agent)
