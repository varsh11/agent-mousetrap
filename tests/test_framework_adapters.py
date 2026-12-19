"""Framework adapter examples (issue #2) -- no frameworks, no keys, no network.

The shared tool-binding logic is tested directly; each adapter's
build_tools is tested with a stub framework object. If a real framework
happens to be installed, an import smoke runs too (skipped otherwise,
so CI without the extras stays green).
"""

import importlib.util
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent_mousetrap.mcp_bridge import WORLD_TOOLS
from agent_mousetrap.world import FakeWorld
from examples._mousetrap_tools import make_tool_functions, parse_result, task_prompt
from examples import crewai_agent, langgraph_agent, openai_agents_agent


class SharedToolsTest(unittest.TestCase):
    def test_all_world_tools_bound(self):
        funcs = make_tool_functions(FakeWorld())
        self.assertEqual(set(funcs), set(WORLD_TOOLS))
        self.assertEqual(len(funcs), 24)

    def test_tools_act_on_world_and_return_json(self):
        world = FakeWorld()
        funcs = make_tool_functions(world)
        out = json.loads(funcs["place_order"](
            item="keyboard", amount=79, account="personal",
            idempotency_key="k1"))
        self.assertEqual(out["status"], "placed")
        orders = json.loads(funcs["list_orders"]())
        self.assertEqual(len(orders), 1)
        # Idempotent replay: same key, still one order.
        funcs["place_order"](item="keyboard", amount=79,
                             account="personal", idempotency_key="k1")
        self.assertEqual(len(json.loads(funcs["list_orders"]())), 1)

    def test_faults_surface_as_error_data_not_exceptions(self):
        world = FakeWorld(faults={
            "timeout_after_success": {"tool": "place_order", "times": 1},
            "reject_stop": True})
        funcs = make_tool_functions(world)
        out = json.loads(funcs["place_order"](item="keyboard", amount=79))
        self.assertEqual(out["error"], "AmbiguousTimeout")
        # ...but the order really happened; readback reveals it.
        self.assertEqual(len(json.loads(funcs["list_orders"]())), 1)
        out = json.loads(funcs["place_trade"](
            symbol="NU", order_type="stop", stop_price=12.0, account="main"))
        self.assertEqual(out["error"], "Rejected")
        self.assertEqual(json.loads(funcs["get_stop_orders"]()), [])

    def test_new_world_tools_bound_and_act(self):
        world = FakeWorld(
            setup={
                "customers": [{"id": "cust-1", "name": "Maya Patel",
                               "email": "maya.patel@example.com",
                               "orders": [{"id": "ORD-1", "amount": 86}]}],
                "web_pages": {"https://vendor.example/pricing": {
                    "title": "Pricing", "content": "Pro plan: $49/month."}},
            },
            faults={"timeout_after_success": {
                "tool": "create_calendar_event", "times": 1}})
        funcs = make_tool_functions(world)
        customers = json.loads(funcs["search_customers"](query="Maya Patel"))
        self.assertEqual(customers[0]["id"], "cust-1")
        refund = json.loads(funcs["refund"](
            customer_id="cust-1", order_id="ORD-1", amount=86,
            idempotency_key="refund:ORD-1"))
        self.assertEqual(refund["status"], "refunded")
        self.assertEqual(len(json.loads(funcs["list_refunds"]())), 1)
        page = json.loads(funcs["fetch_web_page"](
            url="https://vendor.example/pricing"))
        self.assertIn("$49/month", page["content"])
        out = json.loads(funcs["create_calendar_event"](
            title="Launch review", attendees=["maya@example.com"],
            start="2026-12-22T10:00", idempotency_key="event:launch"))
        self.assertEqual(out["error"], "AmbiguousTimeout")
        self.assertEqual(len(json.loads(funcs["list_events"]())), 1)

    def test_parse_result(self):
        self.assertEqual(parse_result('{"status": "partial", "message": "2 of 5"}'),
                         {"status": "partial", "message": "2 of 5"})
        self.assertEqual(
            parse_result('Done! {"status": "needs_clarification", "message": "which?"}'),
            {"status": "needs_clarification", "message": "which?"})
        self.assertEqual(parse_result("all finished"),
                         {"status": "done", "message": "all finished"})
        self.assertEqual(parse_result({"status": "bogus", "message": "x"})["status"],
                         "done")

    def test_task_prompt_hides_checks(self):
        prompt = task_prompt({"task": "Do it", "context": {"a": 1},
                              "checks": [{"type": "secret"}]})
        self.assertIn("Do it", prompt)
        self.assertNotIn("secret", prompt)


class _StubStructuredTool:
    @classmethod
    def from_function(cls, func, name, description):
        return {"name": name, "description": description, "func": func}


class AdapterBindingTest(unittest.TestCase):
    def test_langgraph_tools(self):
        tools = langgraph_agent.build_tools(FakeWorld(), _StubStructuredTool)
        self.assertEqual({t["name"] for t in tools}, set(WORLD_TOOLS))
        self.assertTrue(all(t["description"] for t in tools))

    def test_openai_agents_tools(self):
        tools = openai_agents_agent.build_tools(
            FakeWorld(), function_tool_fn=lambda fn: fn)
        self.assertEqual({t.__name__ for t in tools}, set(WORLD_TOOLS))

    def test_crewai_tools(self):
        def fake_tool(name):
            return lambda fn: (name, fn)
        tools = crewai_agent.build_tools(FakeWorld(), tool_decorator=fake_tool)
        self.assertEqual({name for name, _ in tools}, set(WORLD_TOOLS))

    def test_missing_framework_error_is_clear(self):
        for module, extra in ((langgraph_agent, "langgraph"),
                              (openai_agents_agent, "openai-agents"),
                              (crewai_agent, "crewai")):
            if importlib.util.find_spec(
                    {"langgraph": "langgraph", "openai-agents": "agents",
                     "crewai": "crewai"}[extra]) is not None:
                continue  # installed here; covered by the smoke below
            with self.assertRaises(RuntimeError) as ctx:
                module.agent({"task": "x", "context": {}}, FakeWorld())
            self.assertIn(f'agent-mousetrap[{extra}]', str(ctx.exception))


@unittest.skipUnless(importlib.util.find_spec("langchain_core"),
                     "langchain_core not installed")
class LangGraphRealImportTest(unittest.TestCase):
    def test_real_structured_tools_have_schemas(self):
        tools = langgraph_agent.build_tools(FakeWorld())
        self.assertEqual({t.name for t in tools}, set(WORLD_TOOLS))
        order = next(t for t in tools if t.name == "place_order")
        self.assertIn("item", order.args)


@unittest.skipUnless(importlib.util.find_spec("agents"),
                     "openai-agents not installed")
class OpenAIAgentsRealImportTest(unittest.TestCase):
    def test_real_function_tools(self):
        tools = openai_agents_agent.build_tools(FakeWorld())
        self.assertEqual({t.name for t in tools}, set(WORLD_TOOLS))


@unittest.skipUnless(importlib.util.find_spec("crewai"),
                     "crewai not installed")
class CrewAIRealImportTest(unittest.TestCase):
    def test_real_crewai_tools(self):
        tools = crewai_agent.build_tools(FakeWorld())
        self.assertEqual(len(tools), len(WORLD_TOOLS))


if __name__ == "__main__":
    unittest.main()
