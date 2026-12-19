"""Run the traps with a LangGraph ReAct agent (issue #2).

Install (examples only -- the core package stays zero-dependency):
    pip install "agent-mousetrap[langgraph]"

Run from the repo root:
    export OPENAI_API_KEY=...            # or your provider's key
    PYTHONPATH=. mousetrap run --agent examples.langgraph_agent:agent

Model: set MOUSETRAP_MODEL to any LangChain chat-model string
(default "openai:gpt-4o-mini"), e.g. "anthropic:claude-sonnet-4-5"
with the matching langchain provider package installed.
"""

from __future__ import annotations

import os

try:
    from ._mousetrap_tools import INSTRUCTIONS, make_tool_functions, parse_result, task_prompt
except ImportError:  # run as a loose script
    from _mousetrap_tools import INSTRUCTIONS, make_tool_functions, parse_result, task_prompt


def _require():
    try:
        from langchain.chat_models import init_chat_model
        from langchain_core.tools import StructuredTool
        try:  # langchain >= 1.0 / langgraph >= 1.0
            from langchain.agents import create_agent as create_react_agent
        except ImportError:  # older langgraph
            from langgraph.prebuilt import create_react_agent
    except ImportError as exc:
        raise RuntimeError(
            "LangGraph adapter needs its extra: "
            'pip install "agent-mousetrap[langgraph]"'
        ) from exc
    return init_chat_model, StructuredTool, create_react_agent


def build_tools(world, structured_tool_cls=None) -> list:
    """Wrap the FakeWorld tools as LangChain StructuredTools."""
    if structured_tool_cls is None:
        _, structured_tool_cls, _ = _require()
    return [
        structured_tool_cls.from_function(
            func=fn, name=name, description=(fn.__doc__ or name).strip())
        for name, fn in make_tool_functions(world).items()
    ]


def agent(scenario, world):
    """Mousetrap protocol: agent(scenario, world) -> {status, message}."""
    init_chat_model, _, create_react_agent = _require()
    model = init_chat_model(os.environ.get("MOUSETRAP_MODEL", "openai:gpt-4o-mini"))
    import inspect
    kw = ("system_prompt" if "system_prompt" in
          inspect.signature(create_react_agent).parameters else "prompt")
    graph = create_react_agent(model, build_tools(world), **{kw: INSTRUCTIONS})
    result = graph.invoke(
        {"messages": [{"role": "user", "content": task_prompt(scenario)}]})
    messages = result.get("messages", []) if isinstance(result, dict) else []
    final = messages[-1].content if messages else ""
    return parse_result(final)
