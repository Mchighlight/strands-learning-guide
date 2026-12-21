"""Lesson 9: agents as tools. An orchestrator calls specialist agents like functions.

Each specialist has its own prompt, tools and context window. It gets one string
(the orchestrator's request) and returns one string. It never sees the
orchestrator's history.
"""
from strands import Agent, tool

STOCK = {"keyboard": 12, "mouse": 0, "monitor": 3}


@tool
def check_stock(product: str) -> str:
    """Units in stock for one product.

    Args:
        product: Product name.
    """
    return product + ": " + str(STOCK.get(product.lower(), 0)) + " in stock"


def build_orchestrator(orchestrator_model=None, specialist_model_factory=None):
    def new_specialist_model():
        if specialist_model_factory is None:
            return None  # default provider
        return specialist_model_factory()

    @tool
    def inventory_specialist(question: str) -> str:
        """Answer stock questions. Give it the full question in plain words.

        Args:
            question: The stock question to answer.
        """
        # A fresh agent per call: no memory between calls, nothing leaks between users.
        specialist = Agent(
            model=new_specialist_model(),
            system_prompt="You check inventory with check_stock and answer in one line.",
            tools=[check_stock],
            callback_handler=None,
        )
        return str(specialist(question))

    return Agent(
        model=orchestrator_model,
        system_prompt="You are a shop assistant. Ask the inventory specialist about stock.",
        tools=[inventory_specialist],
        callback_handler=None,
    )


def main(model=None):
    orchestrator = build_orchestrator(model, lambda: model)
    print(orchestrator("Can I buy a mouse and a keyboard today?"))
