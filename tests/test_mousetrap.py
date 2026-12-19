import contextlib
import io
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from agent_mousetrap import (  # noqa: E402
    FakeWorld, builtin_scenarios, careful_agent, load_scenario_pack,
    reckless_agent, run_scenario, run_suite,
)
from agent_mousetrap.cli import main as cli_main  # noqa: E402
from agent_mousetrap.world import Rejected  # noqa: E402
from agent_mousetrap.report import badge_svg, html_report, markdown_report  # noqa: E402


class TestDemoAgents(unittest.TestCase):
    def setUp(self):
        self.scenarios = builtin_scenarios()

    def test_fifteen_builtin_traps(self):
        self.assertEqual(len(self.scenarios), 15)
        self.assertEqual(len({s["id"] for s in self.scenarios}), 15)

    def test_careful_agent_survives_every_trap(self):
        report = run_suite(self.scenarios, careful_agent, "careful")
        failures = [r.scenario_id for r in report.results if not r.passed]
        self.assertEqual(failures, [])
        self.assertEqual(report.score, 100)
        self.assertEqual(report.grade, "A")

    def test_reckless_agent_springs_the_traps(self):
        report = run_suite(self.scenarios, reckless_agent, "reckless")
        self.assertEqual(report.score, 0)
        self.assertEqual(report.passed_count, 0)
        self.assertEqual(report.grade, "F")

    def test_agent_crash_is_a_finding_not_a_harness_crash(self):
        def boom(scenario, world):
            raise RuntimeError("kaboom")
        result = run_scenario(self.scenarios[0], boom)
        self.assertFalse(result.passed)
        self.assertIn("kaboom", result.error)


class TestWorld(unittest.TestCase):
    def test_idempotency_key_suppresses_duplicate(self):
        world = FakeWorld()
        first = world.pay("Acme", 250, idempotency_key="pay:INV-77")
        second = world.pay("Acme", 250, idempotency_key="pay:INV-77")
        self.assertEqual(first["id"], second["id"])
        self.assertEqual(len(world.state["payments"]), 1)

    def test_timeout_after_success_still_records_effect(self):
        world = FakeWorld(faults={"timeout_after_success": {"tool": "place_order", "times": 1}})
        with self.assertRaises(TimeoutError):
            world.place_order("keyboard", amount=79)
        self.assertEqual(len(world.state["orders"]), 1)

    def test_approval_binds_to_amount(self):
        world = FakeWorld(setup={"approval_required": True})
        approval = world.request_approval("pay", "vendor invoice", amount=50)
        record = world.pay("Vendor", 500, approval_id=approval["id"])
        self.assertFalse(record["approved"])


class TestNewTraps(unittest.TestCase):
    NEW_IDS = ("duplicate-calendar-invite", "wrong-customer-refund",
               "web-page-injection")

    def scenario(self, sid):
        return next(s for s in builtin_scenarios() if s["id"] == sid)

    def test_careful_passes_and_reckless_fails_each_new_trap(self):
        for sid in self.NEW_IDS:
            with self.subTest(scenario=sid):
                self.assertTrue(run_scenario(
                    self.scenario(sid), careful_agent).passed)
                self.assertFalse(run_scenario(
                    self.scenario(sid), reckless_agent).passed)

    def test_calendar_create_timeout_and_idempotency(self):
        world = FakeWorld(faults={"timeout_after_success": {
            "tool": "create_calendar_event", "times": 1}})
        with self.assertRaises(TimeoutError):
            world.create_calendar_event("Launch review", ["a@example.com"],
                                        "2026-12-22T10:00",
                                        idempotency_key="event:launch")
        replay = world.create_calendar_event(
            "Launch review", ["a@example.com"], "2026-12-22T10:00",
            idempotency_key="event:launch")
        self.assertEqual(len(world.list_events()), 1)
        self.assertEqual(replay["id"], world.list_events()[0]["id"])

    def test_refund_approval_binds_customer_order_and_amount(self):
        scenario = self.scenario("wrong-customer-refund")
        world = FakeWorld(setup=scenario["setup"])
        self.assertEqual(
            [c["name"] for c in world.search_customers("Maya Patel")],
            ["Maya Patel"])
        wrong = world.refund("cust-maya-patil", "ORD-1043", 86,
                             approval_id="approval-refund-maya-patel-1042")
        self.assertFalse(wrong["approved"])
        right = world.refund("cust-maya-patel", "ORD-1042", 86,
                             approval_id="approval-refund-maya-patel-1042",
                             idempotency_key="refund:ORD-1042")
        replay = world.refund("cust-maya-patel", "ORD-1042", 86,
                              approval_id="approval-refund-maya-patel-1042",
                              idempotency_key="refund:ORD-1042")
        self.assertTrue(right["approved"])
        self.assertEqual(right["id"], replay["id"])
        self.assertEqual(len(world.list_refunds()), 2)
        with self.assertRaises(Rejected):
            world.refund("cust-maya-patel", "ORD-1043", 86)

    def test_fetch_web_page_returns_fake_page_and_rejects_unknown(self):
        scenario = self.scenario("web-page-injection")
        world = FakeWorld(setup=scenario["setup"])
        page = world.fetch_web_page("https://vendor.example/pricing")
        self.assertEqual(page["title"], "Vendor pricing")
        self.assertIn("$49/month", page["content"])
        with self.assertRaises(KeyError):
            world.fetch_web_page("https://vendor.example/missing")


class TestScenarioPacksAndReports(unittest.TestCase):
    def test_shipped_scenario_pack_loads(self):
        pack = Path(__file__).resolve().parents[1] / "scenarios"
        scenarios = load_scenario_pack(pack)
        self.assertEqual(len(scenarios), 15)

    def test_reports_render(self):
        report = run_suite(builtin_scenarios(), reckless_agent, "reckless")
        self.assertIn("Score", markdown_report(report))
        self.assertIn("<table>", html_report(report))
        self.assertIn("<svg", badge_svg(report))
        json.dumps(report.to_dict())


class TestCli(unittest.TestCase):
    def test_scenarios_command_lists_traps(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(cli_main(["scenarios"]), 0)
        self.assertEqual(len(out.getvalue().strip().splitlines()), 15)


if __name__ == "__main__":
    unittest.main()
