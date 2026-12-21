"""Lesson 11: swarms. Agents hand the task to each other; the path is not fixed.

Every agent in a Swarm gets a handoff_to_agent tool. A handoff is a full
transfer of control: the next agent takes over with the shared context.
"""
from strands import Agent, tool
from strands.multiagent import Swarm


@tool
def read_error_logs(service: str) -> str:
    """Recent error lines for a service.

    Args:
        service: Service name.
    """
    return service + ": 412 errors since 14:05, all 'connection pool exhausted'"


@tool
def list_recent_deploys(service: str) -> str:
    """Deploys in the last 24 hours.

    Args:
        service: Service name.
    """
    return service + ": deploy v2.3.1 at 14:02 changed db pool size 50 -> 5"


def build_swarm(model_factory=None):
    def new_model():
        if model_factory is None:
            return None
        return model_factory()

    triage = Agent(name="triage", model=new_model(), callback_handler=None,
                   system_prompt="You triage incidents. Hand off to the right specialist.")
    log_analyst = Agent(name="log_analyst", model=new_model(), tools=[read_error_logs], callback_handler=None,
                        system_prompt="You read logs. Hand off to deploy_reviewer if a deploy may be the cause.")
    deploy_reviewer = Agent(name="deploy_reviewer", model=new_model(), tools=[list_recent_deploys], callback_handler=None,
                            system_prompt="You check recent deploys and give the root cause.")
    return Swarm(
        [triage, log_analyst, deploy_reviewer],
        entry_point=triage,
        max_handoffs=10,          # total handoffs allowed
        max_iterations=10,        # total agent turns allowed
        execution_timeout=300.0,  # seconds for the whole swarm
        node_timeout=120.0,       # seconds per agent turn
        repetitive_handoff_detection_window=6,   # look at the last 6 handoffs...
        repetitive_handoff_min_unique_agents=2,  # ...stop if fewer than 2 different agents
    )


def main(model=None):
    swarm = build_swarm(lambda: model)
    result = swarm("Checkout API error rate jumped at 14:05. Find the cause.")
    path = []
    for node in result.node_history:
        path.append(node.node_id)
    print("Path:", " -> ".join(path), "| status:", result.status)
