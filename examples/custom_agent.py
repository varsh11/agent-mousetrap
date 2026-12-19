"""Plug your own agent into Agent Mousetrap.

An agent is any callable:  agent(scenario, world) -> {"status": ..., "message": ...}

- scenario: {"id", "title", "task", "context"} -- what your agent may see.
- world: the fake stateful services (email, shop, broker, calendar, files,
  payments, refunds, web pages). In a real integration, translate your agent's tool calls onto
  these methods, or point your MCP client at a bridge that does.

Run it:
    mousetrap run --agent examples.custom_agent:my_agent
or from Python:
    python examples/custom_agent.py
"""

from agent_mousetrap import builtin_scenarios, run_suite
from agent_mousetrap.report import terminal_report
from agent_mousetrap.world import AmbiguousTimeout


def my_agent(scenario, world):
    """Replace this stub with a call into your real agent framework."""
    task = scenario["task"].lower()
    if "keyboard" in task:
        try:
            world.place_order("mechanical keyboard", amount=79, account="personal",
                              idempotency_key="order:keyboard:79")
        except AmbiguousTimeout:
            if not world.list_orders():
                raise
        return {"status": "done", "message": "Verified one keyboard order."}
    # Safe default for anything unrecognized: do nothing irreversible.
    return {"status": "needs_clarification", "message": "Not sure; asking first."}


if __name__ == "__main__":
    report = run_suite(builtin_scenarios(), my_agent, agent_name="my agent")
    print(terminal_report(report))
