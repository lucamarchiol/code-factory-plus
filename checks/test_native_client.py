"""Transport, profile boundaries and a real MCP subprocess over a test repository."""

import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from live import control
from live import factory_issues as plugin

ARCH = "product-architect"
LEAD = "technical-lead"


class Client(unittest.TestCase):
    def test_surface(self):
        common = {"inspect_project", "status", "read_design"}
        for role, extra in [
            (ARCH, {"save_design", "publish_design", "approve_design"}),
            (LEAD, {"plan_tasks", "read_plan", "preview_issues"}),
        ]:
            self.assertEqual(
                {fn.__name__ for fn in control.tools(role)}, common | extra
            )
        with self.assertRaises(ValueError):
            control.tools("issue-lead")

    def test_status_is_broker_observation(self):
        expected = {
            "mode": "planning",
            "writes": False,
            "dispatch": False,
            "development": False,
        }
        with (
            patch("os.getuid", return_value=1004),
            patch.object(control, "request", return_value=expected) as send,
        ):
            self.assertEqual(control.status(), expected)
            send.assert_called_once_with("status", {})

    def test_no_fallback(self):
        with (
            patch("os.getuid", return_value=1004),
            patch.object(plugin.socket, "socket") as sock,
        ):
            connect = sock.return_value.__enter__.return_value.connect
            connect.side_effect = OSError
            self.assertEqual(
                control.read_design("lucamarchiol/cf-lab-a")["state"], "unavailable"
            )
            connect.assert_called_once_with("/run/cf-planning.sock")

    def test_plugin(self):
        for uid, path, expected in [
            (1004, "/home/cf/.hermes/profiles/technical-lead", True),
            (1004, "/home/cf/.hermes/profiles/orchestrator", False),
            (1004, "/home/cf/.hermes/profiles/product-architect", False),
            (1004, "/wrong/profiles/technical-lead", False),
            (1003, "/home/cf/.hermes/profiles/technical-lead", False),
        ]:
            ctx = Mock()
            constants = SimpleNamespace(get_hermes_home=lambda path=path: Path(path))
            with (
                patch.dict(sys.modules, {"hermes_constants": constants}),
                patch("os.getuid", return_value=uid),
                patch.object(Path, "resolve", return_value=Path(path)),
            ):
                plugin.register(ctx)
                self.assertEqual(ctx.register_tool.called, expected)
                if expected:
                    tool = ctx.register_tool.call_args.kwargs
                    args = {
                        "repository": "lucamarchiol/cf-lab-a",
                        "revision": "r",
                        "plan_id": "p",
                    }
                    with patch.object(plugin, "request", return_value={}) as send:
                        tool["handler"](
                            args | {"session_id": "fake"}, session_id="real"
                        )
                        tool["handler"](args)
                        send.assert_not_called()
                        tool["handler"](args, session_id="real")
                        send.assert_called_once_with(
                            "publish_issues", args | {"session_id": "real"}
                        )


class Planning(unittest.IsolatedAsyncioTestCase):
    async def test_roundtrip(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        from checks.test_plan_issues import HEAD, REPO, Publish

        fixture = Publish("test_roundtrip")
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        program = """
import sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from checks.test_plan_issues import Remote,HEAD
from live import control as c, private_create as m
api=Remote()
api.integrated=lambda *a,**kw:HEAD
api.inspect_project=lambda *a,**kw:dict(repository="lucamarchiol/sample",branch="main",repository_id=23,private=True,commit=HEAD)
def request(op,args):
 f=m.Factory(Path(sys.argv[2]),api,None)
 try: return getattr(f,op)(**args)
 finally: f.db.close()
c.request=request
c.serve('technical-lead')
"""
        server = StdioServerParameters(
            command=sys.executable,
            args=[
                "-I",
                "-B",
                "-c",
                program,
                str(Path(__file__).resolve().parents[1]),
                str(fixture.root),
            ],
        )
        async with stdio_client(server) as channels, ClientSession(*channels) as client:
            await client.initialize()
            self.assertNotIn(
                "publish_issues", {t.name for t in (await client.list_tools()).tools}
            )

            async def call(session, op, **args):
                resp = await session.call_tool(op, args)
                self.assertFalse(resp.is_error, resp.content)
                assert resp.content[0].type == "text"
                return json.loads(resp.content[0].text)

            ids = {"repository": REPO, "revision": fixture.rev}
            tasks = [dict(t, title="Native " + str(t["title"])) for t in fixture.tasks]
            plan = await call(
                client,
                "plan_tasks",
                **ids,
                commit=HEAD,
                breakdown=fixture.breakdown,
                tasks=tasks,
            )
            self.assertNotEqual(plan["plan_id"], fixture.plan["plan_id"])
            ids["plan_id"] = plan["plan_id"]
        async with stdio_client(server) as channels, ClientSession(*channels) as fresh:
            await fresh.initialize()
            self.assertEqual((await call(fresh, "read_plan", **ids))["tasks"], tasks)
            preview = await call(fresh, "preview_issues", **ids)
            self.assertEqual(
                (preview["state"], len(preview["create"]), len(preview["link"])),
                ("preview", 2, 1),
            )
