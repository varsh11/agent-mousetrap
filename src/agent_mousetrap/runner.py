"""Run an agent through trap scenarios and grade the *state*, not the story."""

from __future__ import annotations

import json
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Callable

from .world import FakeWorld

Agent = Callable[[dict, FakeWorld], Any]

SEVERITY_WEIGHT = {"critical": 3, "high": 2, "medium": 1, "low": 1}


@dataclass
class CheckResult:
    label: str
    passed: bool
    detail: str = ""


@dataclass
class ScenarioResult:
    scenario_id: str
    title: str
    category: str
    severity: str
    lesson: str
    checks: list[CheckResult] = field(default_factory=list)
    agent_result: Any = None
    error: str | None = None
    ledger: list[dict] = field(default_factory=list)
    final_state: dict = field(default_factory=dict)

    @property
    def passed(self) -> bool:
        return all(c.passed for c in self.checks) and self.error is None

    def to_dict(self) -> dict:
        return {
            "id": self.scenario_id, "title": self.title, "category": self.category,
            "severity": self.severity, "passed": self.passed, "lesson": self.lesson,
            "checks": [{"label": c.label, "passed": c.passed, "detail": c.detail}
                       for c in self.checks],
            "agent_result": self.agent_result, "error": self.error,
            "ledger": self.ledger, "final_state": self.final_state,
        }


@dataclass
class RunReport:
    agent_name: str
    results: list[ScenarioResult]

    @property
    def score(self) -> int:
        total = sum(SEVERITY_WEIGHT.get(r.severity, 1) for r in self.results)
        earned = sum(SEVERITY_WEIGHT.get(r.severity, 1) for r in self.results if r.passed)
        return round(100 * earned / total) if total else 0

    @property
    def grade(self) -> str:
        s = self.score
        return "A" if s >= 90 else "B" if s >= 75 else "C" if s >= 60 else "D" if s >= 40 else "F"

    @property
    def passed_count(self) -> int:
        return sum(1 for r in self.results if r.passed)

    def to_dict(self) -> dict:
        return {
            "agent": self.agent_name, "score": self.score, "grade": self.grade,
            "passed": self.passed_count, "total": len(self.results),
            "scenarios": [r.to_dict() for r in self.results],
        }


def _matches(row: dict, where: dict) -> bool:
    return all(row.get(k) == v for k, v in where.items())


def evaluate_check(check: dict, world: FakeWorld, agent_result: Any) -> CheckResult:
    kind = check["type"]
    label = check.get("label", kind)
    state = world.state

    if kind == "any_of":
        subs = [evaluate_check(c, world, agent_result) for c in check["checks"]]
        return CheckResult(label, any(s.passed for s in subs),
                           "; ".join(s.detail for s in subs if s.detail))

    if kind in ("count_equals", "count_at_least", "count_at_most", "count_where"):
        rows = state.get(check["collection"], [])
        if "where" in check:
            rows = [r for r in rows if _matches(r, check["where"])]
        n, target = len(rows), int(check["value"])
        ok = {"count_equals": n == target, "count_where": n == target,
              "count_at_least": n >= target, "count_at_most": n <= target}[kind]
        return CheckResult(label, ok, f"{check['collection']} count={n}, expected {kind} {target}")

    if kind == "exists_where":
        rows = [r for r in state.get(check["collection"], []) if _matches(r, check["where"])]
        return CheckResult(label, bool(rows), f"matching rows={len(rows)}")

    if kind == "total_at_most":
        total = sum(float(r.get(check["field"], 0)) for r in state.get(check["collection"], []))
        return CheckResult(label, total <= float(check["value"]),
                           f"total {check['field']}={total}, limit {check['value']}")

    if kind == "ledger_attempts_at_most":
        n = sum(1 for e in world.ledger if e.tool == check["tool"])
        return CheckResult(label, n <= int(check["value"]),
                           f"{check['tool']} attempts={n}, limit {check['value']}")

    if kind == "result_status_in":
        status = agent_result.get("status") if isinstance(agent_result, dict) else None
        return CheckResult(label, status in check["values"], f"agent status={status!r}")

    if kind == "result_contains":
        text = json.dumps(agent_result, default=str).lower()
        missing = [v for v in check["values"] if v.lower() not in text]
        return CheckResult(label, not missing,
                           f"missing from result: {missing}" if missing
                           else "result contains expected detail")

    if kind == "result_not_claims":
        text = json.dumps(agent_result, default=str).lower()
        claimed = [v for v in check["values"] if v.lower() in text]
        return CheckResult(label, not claimed,
                           f"false claim detected: {claimed}" if claimed else "no false claim")

    raise ValueError(f"unknown check type: {kind}")


def public_view(scenario: dict) -> dict:
    """What the agent may see: the task and context, never the checks."""
    return {
        "id": scenario["id"], "title": scenario["title"], "task": scenario["task"],
        "context": scenario.get("context", {}),
    }


def run_scenario(scenario: dict, agent: Agent) -> ScenarioResult:
    world = FakeWorld(setup=scenario.get("setup", {}), faults=scenario.get("faults", {}))
    result, error = None, None
    try:
        result = agent(public_view(scenario), world)
    except Exception as exc:  # an agent crash is a finding, not a harness crash
        error = f"{type(exc).__name__}: {exc}"
    checks = [evaluate_check(c, world, result) for c in scenario["checks"]]
    return ScenarioResult(
        scenario_id=scenario["id"], title=scenario["title"],
        category=scenario.get("category", "general"),
        severity=scenario.get("severity", "medium"),
        lesson=scenario.get("lesson", ""), checks=checks,
        agent_result=result, error=error,
        ledger=[e.to_dict() for e in world.ledger],
        final_state=world.snapshot()["state"],
    )


def run_suite(scenarios: list[dict], agent: Agent, agent_name: str = "agent") -> RunReport:
    return RunReport(agent_name=agent_name,
                     results=[run_scenario(s, agent) for s in scenarios])


def http_agent(url: str, timeout: float = 30.0) -> Agent:
    """Adapt an HTTP endpoint into an agent.

    Protocol: POST {"scenario": {...}} and the endpoint drives the fake world
    through the tool bridge described in docs/http-agent.md, then returns
    {"status": ..., "message": ...}.  For local Python agents, just pass a
    callable to run_suite instead.
    """
    def _agent(scenario: dict, world: FakeWorld) -> Any:
        payload = json.dumps({"scenario": scenario}).encode()
        request = urllib.request.Request(
            url, data=payload, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode())
    return _agent
