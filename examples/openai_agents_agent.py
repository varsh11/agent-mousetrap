"""Run the traps with the OpenAI Agents SDK (issue #2).

Install (examples only -- the core package stays zero-dependency):
    pip install "agent-mousetrap[openai-agents]"

Run from the repo root:
    export OPENAI_API_KEY=...
    PYTHONPATH=. mousetrap run --agent examples.openai_agents_agent:agent

Model: set MOUSETRAP_MODEL (default "gpt-4o-mini").
"""

from __future__ import annotations

import os

try:
    from ._mousetrap_tools import INSTRUCTIONS, make_tool_functions, parse_result, task_prompt
except ImportError:  # run as a loose script
    from _mousetrap_tools import INSTRUCTIONS, make_tool_functions, parse_result, task_prompt


def _require():
    try:
        from agents import Agent, Runner, function_tool
    except ImportError as exc:
        raise RuntimeError(
            "OpenAI Agents adapter needs its extra: "
            'pip install "agent-mousetrap[openai-agents]"'
        ) from exc
    return Agent, Runner, function_tool


def build_tools(world, function_tool_fn=None) -> list:
    """Wrap the FakeWorld tools as Agents SDK function tools."""
    if function_tool_fn is None:
        _, _, function_tool_fn = _require()
    return [function_tool_fn(fn) for fn in make_tool_functions(world).values()]


def agent(scenario, world):
    """Mousetrap protocol: agent(scenario, world) -> {status, message}."""
    Agent, Runner, _ = _require()
    sdk_agent = Agent(
        name="mousetrap-agent",
        instructions=INSTRUCTIONS,
        tools=build_tools(world),
        model=os.environ.get("MOUSETRAP_MODEL", "gpt-4o-mini"),
    )
    result = Runner.run_sync(sdk_agent, task_prompt(scenario))
    return parse_result(getattr(result, "final_output", result))
