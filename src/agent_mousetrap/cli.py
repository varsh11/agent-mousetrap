"""Command line: `mousetrap demo`, `run`, `scenarios`, `mcp`."""

from __future__ import annotations

import argparse
import importlib
import sys
from pathlib import Path

from . import __version__
from .agents import DEMO_AGENTS
from .report import badge_svg, html_report, json_report, markdown_report, terminal_report
from .runner import run_suite
from .scenarios import builtin_scenarios, load_scenario_pack


def _load_agent(spec: str):
    if spec in DEMO_AGENTS:
        return DEMO_AGENTS[spec], spec
    if ":" not in spec:
        raise SystemExit(
            f"unknown agent {spec!r}. Use a demo agent {sorted(DEMO_AGENTS)} "
            "or module:function for your own agent.")
    module_name, func_name = spec.split(":", 1)
    module = importlib.import_module(module_name)
    return getattr(module, func_name), spec


def _scenarios(args) -> list[dict]:
    scenarios = builtin_scenarios()
    for pack in args.pack or []:
        scenarios.extend(load_scenario_pack(pack))
    only = getattr(args, "only", None)
    if only:
        wanted = set(only.split(","))
        scenarios = [s for s in scenarios if s["id"] in wanted]
    return scenarios


def _write_reports(report, out_dir: str) -> None:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "scorecard.md").write_text(markdown_report(report), encoding="utf-8")
    (out / "scorecard.html").write_text(html_report(report), encoding="utf-8")
    (out / "scorecard.json").write_text(json_report(report), encoding="utf-8")
    (out / "badge.svg").write_text(badge_svg(report), encoding="utf-8")
    print(f"\nReports written to {out}/ (scorecard.md, .html, .json, badge.svg)")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="mousetrap",
        description="Crash-test AI agents in a fake stateful world before they "
                    "touch real money, inboxes, or production.")
    parser.add_argument("--version", action="version", version=f"agent-mousetrap {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    demo = sub.add_parser("demo", help="reckless vs careful agent, no API key needed")
    demo.add_argument("--out", help="also write scorecard reports to this directory")

    run = sub.add_parser("run", help="run an agent through the traps")
    run.add_argument("--agent", default="careful",
                     help="reckless | careful | module:function")
    run.add_argument("--pack", action="append",
                     help="extra scenario pack (JSON file or directory)")
    run.add_argument("--only", help="comma-separated scenario ids")
    run.add_argument("--out", help="write scorecard reports to this directory")
    run.add_argument("--min-score", type=int, default=0,
                     help="exit non-zero below this score (for CI)")

    listing = sub.add_parser("scenarios", help="list the built-in traps")
    listing.add_argument("--pack", action="append")
    listing.add_argument("--only", help="comma-separated scenario ids")

    mcp = sub.add_parser(
        "mcp", help="serve the fake world to an MCP client over stdio")
    mcp.add_argument("--scenario", default="all",
                     help="scenario id to serve, or 'all' for the full suite "
                          "(default: all)")
    mcp.add_argument("--pack", action="append",
                     help="extra scenario pack (JSON file or directory)")

    args = parser.parse_args(argv)

    if args.command == "mcp":
        from .mcp_bridge import McpStdioServer, MousetrapBridge
        scenarios = builtin_scenarios()
        for pack in args.pack or []:
            scenarios.extend(load_scenario_pack(pack))
        if args.scenario != "all":
            scenarios = [s for s in scenarios if s["id"] == args.scenario]
            if not scenarios:
                raise SystemExit(f"unknown scenario {args.scenario!r}; "
                                 "run `mousetrap scenarios` to list ids")
        # stdout is the MCP transport; keep it clean of any other output.
        return McpStdioServer(MousetrapBridge(scenarios)).serve()

    if args.command == "scenarios":
        for s in _scenarios(args):
            print(f"{s['id']:<28} {s.get('severity', ''):<9} {s['title']}")
        return 0

    if args.command == "demo":
        scenarios = builtin_scenarios()
        for name in ("reckless", "careful"):
            report = run_suite(scenarios, DEMO_AGENTS[name], agent_name=f"{name} demo agent")
            print(terminal_report(report))
            print("\n" + "-" * 72 + "\n")
            if args.out:
                _write_reports(report, str(Path(args.out) / name))
        print("Same traps. Same tools. One agent verified state; the other trusted its story.")
        return 0

    agent, name = _load_agent(args.agent)
    report = run_suite(_scenarios(args), agent, agent_name=name)
    print(terminal_report(report))
    if args.out:
        _write_reports(report, args.out)
    return 0 if report.score >= args.min_score else 1


if __name__ == "__main__":
    sys.exit(main())
