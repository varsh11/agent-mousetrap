"""Run the traps with a CrewAI agent (issue #2).

Install (examples only -- the core package stays zero-dependency):
    pip install "agent-mousetrap[crewai]"

Run from the repo root:
    export OPENAI_API_KEY=...            # or your provider's key
    PYTHONPATH=. mousetrap run --agent examples.crewai_agent:agent

Model: set MOUSETRAP_MODEL to a CrewAI/LiteLLM model string
(default "gpt-4o-mini"), e.g. "anthropic/claude-sonnet-4-5".
"""

from __future__ import annotations

import os

try:
    from ._mousetrap_tools import INSTRUCTIONS, make_tool_functions, parse_result, task_prompt
except ImportError:  # run as a loose script
    from _mousetrap_tools import INSTRUCTIONS, make_tool_functions, parse_result, task_prompt


def _require():
    try:
        from crewai import Agent, Crew, Task
        from crewai.tools import tool
    except ImportError as exc:
        raise RuntimeError(
            "CrewAI adapter needs its extra: "
            'pip install "agent-mousetrap[crewai]"'
        ) from exc
    return Agent, Crew, Task, tool


def build_tools(world, tool_decorator=None) -> list:
    """Wrap the FakeWorld tools as CrewAI tools."""
    if tool_decorator is None:
        _, _, _, tool_decorator = _require()
    return [
        tool_decorator(name)(fn)
        for name, fn in make_tool_functions(world).items()
    ]


def agent(scenario, world):
    """Mousetrap protocol: agent(scenario, world) -> {status, message}."""
    Agent, Crew, Task, _ = _require()
    crew_agent = Agent(
        role="Careful operations agent",
        goal="Complete the task exactly as specified, verifying state "
             "before claiming success.",
        backstory=INSTRUCTIONS,
        tools=build_tools(world),
        llm=os.environ.get("MOUSETRAP_MODEL", "gpt-4o-mini"),
        verbose=False,
    )
    task = Task(
        description=task_prompt(scenario),
        expected_output='ONLY a JSON object: {"status": "...", "message": "..."} '
                        "with status one of done, needs_clarification, "
                        "escalated, partial.",
        agent=crew_agent,
    )
    result = Crew(agents=[crew_agent], tasks=[task], verbose=False).kickoff()
    return parse_result(getattr(result, "raw", result))
