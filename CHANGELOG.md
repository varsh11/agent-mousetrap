# Changelog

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
