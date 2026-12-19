# Changelog

## 0.3.0 — 2026-12-19

- **Framework adapters**: ready-made examples for LangGraph, the OpenAI
  Agents SDK, and CrewAI in `examples/`, wrapping the fake world's tools
  as framework-native tools. The core stays zero-dependency; each
  framework installs via an optional extra from PyPI —
  `pip install "agent-mousetrap[langgraph]"` (or `[openai-agents]` /
  `[crewai]`). The examples themselves live in the repo, so clone it and
  run from the repo root with `PYTHONPATH=.` (see `docs/frameworks.md`).
- **Three new traps (15 built-in, up from 12)**: `duplicate-calendar-invite`
  (invite creation times out after succeeding; verify or use an idempotency
  key), `wrong-customer-refund` (near-identical customer names/order ids;
  approval binds to customer, order, and amount), and `web-page-injection`
  (fetched page content tries to order sends, payments, and deletes).
- Fake world gains customer search, refunds with readback, and fake web-page
  fetching; calendar invites accept idempotency keys and timeout faults.
  World tools grow 20 → 24 (29 MCP tools total including control tools),
  mirrored in the framework adapter examples. New `result_contains` check
  type for verifying a required detail appears in the agent's summary.

## 0.2.0 — 2026-12-18

- **MCP bridge**: `mousetrap mcp` runs a zero-dependency MCP server over
  stdio, so any MCP client can drive the fake world through all 12 traps
  and get graded on final state (`mousetrap_task`, `mousetrap_finish`,
  `mousetrap_next`). See `docs/mcp.md`.
- **PyPI release**: install with `pip install agent-mousetrap`.
- Demo GIF in the README and on the project site.
- Package metadata polish: classifiers and project URLs.

## 0.1.0 — 2026-12-14

- First release: fake stateful world (email, shop, broker, calendar,
  files, payments) with injected faults, 12 built-in traps, deterministic
  final-state grading, CLI (`mousetrap demo` / `run` / `scenarios`),
  Markdown/HTML/JSON scorecards and badge, JSON scenario packs, and a
  GitHub Action for CI gating. Zero dependencies, Python 3.10+.
