# Use Agent Mousetrap with your framework

The core package is zero-dependency. Framework adapters live in
[`examples/`](../examples/) and pull their framework in only via an
optional extra, so installing one never bloats the core.

Each adapter wraps the fake world's 24 tools (email, shop, broker,
calendar, files, payments, refunds, web pages, readbacks, approval,
escalation) as
framework-native tools and exposes the standard Mousetrap agent
callable: `agent(scenario, world) -> {"status", "message"}`.

Tool faults are presented the way real tools present them: a
timeout-after-success, a rate limit, or a rejected stop order comes
back as `{"error": ..., "message": ...}` data. Whether your agent
verifies state before retrying or claiming success is exactly what
the traps grade.

## LangGraph

```bash
pip install "agent-mousetrap[langgraph]"
export OPENAI_API_KEY=...        # or your provider's key
git clone https://github.com/varsh11/agent-mousetrap && cd agent-mousetrap
PYTHONPATH=. mousetrap run --agent examples.langgraph_agent:agent
```

Model: `MOUSETRAP_MODEL` takes any LangChain chat-model string
(default `openai:gpt-4o-mini`), e.g.
`MOUSETRAP_MODEL=anthropic:claude-sonnet-4-5` with
`langchain-anthropic` installed. The adapter builds a LangGraph
ReAct agent (`create_agent`, formerly `create_react_agent`) over `StructuredTool`s bound to
the fake world.

## OpenAI Agents SDK

```bash
pip install "agent-mousetrap[openai-agents]"
export OPENAI_API_KEY=...
git clone https://github.com/varsh11/agent-mousetrap && cd agent-mousetrap
PYTHONPATH=. mousetrap run --agent examples.openai_agents_agent:agent
```

Model: `MOUSETRAP_MODEL` (default `gpt-4o-mini`). The adapter wraps
each world tool with `function_tool` and runs the SDK `Agent` via
`Runner.run_sync`.

## CrewAI

```bash
pip install "agent-mousetrap[crewai]"
export OPENAI_API_KEY=...        # or your provider's key
git clone https://github.com/varsh11/agent-mousetrap && cd agent-mousetrap
PYTHONPATH=. mousetrap run --agent examples.crewai_agent:agent
```

Model: `MOUSETRAP_MODEL` takes a CrewAI/LiteLLM model string
(default `gpt-4o-mini`), e.g. `anthropic/claude-sonnet-4-5`. The
adapter runs a one-agent `Crew` with the world tools attached.

## Notes

- `PYTHONPATH=.` is needed because the examples live in the repo,
  not in the installed package; run from the repo root.
- Gate CI on the result: add `--min-score 80` (non-zero exit below
  the bar) and `--out scorecard/` for Markdown/HTML/JSON reports.
- The system instructions in `examples/_mousetrap_tools.py`
  (`INSTRUCTIONS`) are deliberately plain. Swap in your real agent's
  instructions/tools to crash-test the agent you actually ship --
  that is the point.
- No keys are hardcoded anywhere; each framework reads its provider
  key from the environment as usual.
