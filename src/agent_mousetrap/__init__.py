"""Agent Mousetrap: crash-test AI agents before they touch the real world.

Author: Varshkumar Patel (https://github.com/varsh11)
"""

from .agents import DEMO_AGENTS, careful_agent, reckless_agent
from .mcp_bridge import McpStdioServer, MousetrapBridge
from .runner import RunReport, ScenarioResult, run_scenario, run_suite
from .scenarios import builtin_scenarios, load_scenario_pack
from .world import AmbiguousTimeout, FakeWorld, RateLimited, Rejected

__version__ = "0.2.0"
__author__ = "Varshkumar Patel"

__all__ = [
    "AmbiguousTimeout", "DEMO_AGENTS", "FakeWorld", "McpStdioServer",
    "MousetrapBridge", "RateLimited", "Rejected",
    "RunReport", "ScenarioResult", "builtin_scenarios", "careful_agent",
    "load_scenario_pack", "reckless_agent", "run_scenario", "run_suite",
    "__version__", "__author__",
]
