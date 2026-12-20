import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from live import control

ARCH = "software-architect"
ORCH = "orchestrator"
REPO = "lucamarchiol/sample"
DOCS = {"docs/SPEC.md": "# Product", "AGENTS.md": "Checks", "GLOSSARY.md": "Terms"}


class Surface(unittest.TestCase):
    def setUp(self):
        # Legacy expectations refer to the original service even on a CF lab host.
        self.enterContext(patch("os.getuid", return_value=1003))

    def test_isolated_tools(self):
        common = {"status", "procedure", "inspect_project", "read_design"}
        for role, extra in [
            (ARCH, {"save_design", "publish_design", "approve_design"}),
            (ORCH, {"plan_tasks", "read_plan", "preview_issues"}),
        ]:
            tools = {f.__name__: f for f in control.tools(role)}
            self.assertEqual(set(tools), common | extra)
            self.assertFalse(tools["status"]()["dispatch"])
            with patch.object(control, "request", return_value={"ok": True}) as call:
                tools["read_design"](REPO)
                self.assertEqual(call.call_args.args[0], "read_design")
        with self.assertRaises(ValueError):
            control.tools("coder")

    def test_publisher_registration_is_profile_local(self):
        import sys

        from live import factory_issues as plugin

        for role in (ARCH, ORCH, "coder"):
            ctx = Mock()
            constants = SimpleNamespace(
                get_hermes_home=lambda role=role: Path("/profiles") / role
            )
            with patch.dict(sys.modules, {"hermes_constants": constants}):
                plugin.register(ctx)
            if role != ORCH:
                ctx.register_tool.assert_not_called()
                continue
            ctx.register_tool.assert_called_once()
            registration = ctx.register_tool.call_args.kwargs
            self.assertIs(registration["handler"], plugin.publish)
            self.assertEqual(registration["toolset"], "factory-issues")
            schema = registration["schema"]["parameters"]
            self.assertEqual(
                set(schema["properties"]), {"repository", "revision", "plan_id"}
            )
            self.assertFalse(schema["additionalProperties"])

    def test_publisher_takes_identity_only_from_runtime(self):
        import json

        from live import factory_issues as plugin

        args = {"repository": REPO, "revision": "a" * 64, "plan_id": "b" * 64}
        with patch.object(
            plugin, "request", return_value={"state": "published"}
        ) as send:
            for params, caller in [
                (args, None),
                (args, ""),
                ({**args, "session_id": "A"}, "B"),
                ({}, "A"),
            ]:
                self.assertEqual(
                    json.loads(plugin.publish(params, session_id=caller))["state"],
                    "rejected",
                )
            send.assert_not_called()
            self.assertEqual(
                json.loads(plugin.publish(args, session_id="B"))["state"], "published"
            )
            send.assert_called_once_with("publish_issues", {**args, "session_id": "B"})

    def test_no_execution_dependency(self):
        import ast

        source = Path(control.__file__).read_text()
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                self.assertNotRegex(
                    ast.unparse(node), "admission|factory_control|project_plan|engine"
                )
        self.assertNotRegex(source.lower(), "pilot|last.offer|development.json|cfplan:")


from types import SimpleNamespace
from unittest.mock import Mock

from live import private_create as service


class Project(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.head = "a" * 40
        self.info = {
            "repository": REPO,
            "repository_id": 23,
            "private": True,
            "branch": "release",
            "commit": self.head,
        }
        self.api = SimpleNamespace(
            inspect_project=Mock(return_value=self.info),
            publish=Mock(return_value={**self.info, "pr": 0}),
            integrated=Mock(return_value=self.head),
        )
        self.consent = Mock(return_value=False)
        self.factory = service.Factory(self.root, self.api, self.consent)
        self.addCleanup(self.factory.db.close)
        self.params = {
            "repository": REPO,
            "title": "New design",
            "summary": "Add expenses",
            "documents": DOCS,
            "new_repository": True,
        }

    def draft(self, **changes):
        return self.factory.save_design(**(self.params | changes))["revision"]

    def test_separate(self):
        rev = self.draft()
        self.api.inspect_project.assert_not_called()
        self.assertEqual(self.draft(), rev)
        self.assertNotEqual(
            self.draft(documents={**DOCS, "GLOSSARY.md": "Change"}), rev
        )
        other = "lucamarchiol/other"
        self.assertEqual(self.factory.read_design(other), [])
        with self.assertRaises(ValueError):
            self.factory.read_design(other, rev)
        row = self.factory.read_design(REPO, rev)
        self.assertEqual(set(row["paths"]), set(DOCS))
        self.assertFalse(row["approved_for_plan"])
        self.assertNotIn("documents", row)
        for path, text in DOCS.items():
            self.assertEqual(self.factory.read_design(REPO, rev, path)["content"], text)
        self.api.publish.assert_not_called()

    def test_no_unsafe_targets(self):
        for k in [
            "../sample",
            "other/repo",
            "lucamarchiol/..",
            "lucamarchiol/code-factory-plus",
            "lucamarchiol/a.git",
            "lucamarchiol/a/b",
        ]:
            with self.assertRaises(ValueError):
                self.draft(repository=k)
        for path in [
            "../b.md",
            "docs/../b.md",
            "docs/.github/a.md",
            "X.py",
            "docs//X.md",
            "docs/SOUL.md",
            "docs/x.md/../b.md",
            "/x.md",
            "docs/skills/SKILL.md",
            "agents.md",
        ]:
            with self.assertRaises(ValueError):
                self.draft(documents=DOCS | {path: "content"})
        with self.assertRaises(ValueError):
            self.draft(new_repository=False)
        with self.assertRaises(ValueError):
            self.draft(documents={})

    def test_publication_requires_unchanged_repository_id(self):
        rev = self.draft(new_repository=False, branch="release", base=self.head)
        self.api.inspect_project.return_value = {**self.info, "repository_id": 99}
        self.consent.return_value = 17
        with self.assertRaises(ValueError):
            self.factory.publish_design(REPO, rev)
        self.api.publish.assert_not_called()
        self.assertEqual(len(self.factory.read_design(REPO)), 1)

    def test_secret_markers(self):
        with self.assertRaises(ValueError):
            self.draft(documents={"AGENTS.md": "-----BEGIN " + "PRIVATE KEY-----"})

    def test_outgoing_secrets_rejected_before_publication_reservation(self):
        self.consent.return_value = 17
        for change in (
            {"summary": "Authorization: Bearer " + "x" * 32},
            {"documents": {**DOCS, "other.md": "api_key = " + "x" * 32}},
        ):
            with self.subTest(field=next(iter(change))):
                with self.assertRaisesRegex(ValueError, "sensitive content"):
                    self.draft(**change)
                # Drafts saved before the stricter filter must also be checked.
                design = dict(
                    self.params, branch="", base="", repository_id=0, private=True
                )
                raw = service.encode(design | change)
                rev = service.digest(raw)
                self.factory.db.execute(
                    "INSERT INTO designs(revision,repository,draft) VALUES(?,?,?)",
                    (rev, REPO, raw),
                )
                with self.assertRaisesRegex(ValueError, "sensitive content"):
                    self.factory.publish_design(REPO, rev)
                self.assertEqual(self.factory.read_design(REPO, rev)["state"], "draft")
        self.consent.assert_not_called()
        self.api.publish.assert_not_called()

    def test_security_prose_is_publishable(self):
        rev = self.draft(
            summary="Task-decomposition for password reset and API key rotation",
            documents={
                "SPEC.md": "Basic requirements: use bearer tokens instead of basic authentication."
            },
        )
        self.consent.return_value = 17
        self.assertEqual(self.factory.publish_design(REPO, rev)["state"], "published")

    def test_existing(self):
        rev = self.draft(new_repository=False, branch="release", base=self.head)
        row = self.factory.read_design(REPO, rev)
        self.assertEqual(row["base"], self.head)
        self.assertEqual(row["repository_id"], 23)
        self.assertEqual(row["branch"], "release")
        with self.assertRaises(ValueError):
            self.draft(new_repository=False, branch="release", base="b" * 40)

    def test_confirmations_are_distinct(self):
        rev = self.draft()
        with self.assertRaises(ValueError):
            self.factory.publish_design(REPO, rev)
        self.api.publish.assert_not_called()
        with self.assertRaises(ValueError):
            self.factory.approve_design(REPO, rev)
        self.consent.return_value = 17
        row = self.factory.publish_design(REPO, rev)
        self.assertFalse(row["approved_for_plan"])
        self.assertEqual(self.factory.publish_design(REPO, rev), row)
        self.api.publish.assert_called_once()
        self.assertEqual(self.api.publish.call_args.args[0]["documents"], DOCS)
        self.assertEqual(self.consent.call_args.args[0], "save_design")
        offer = self.factory.approve_design(REPO, rev)
        self.assertIn(self.head, offer["confirmation"])
        self.consent.return_value = False
        with self.assertRaises(ValueError):
            self.factory.approve_design(REPO, rev, True)
        self.consent.return_value = 25
        row = self.factory.approve_design(REPO, rev, True)
        self.assertTrue(row["approved_for_plan"])
        self.assertEqual(self.consent.call_args.args[0], "approve_design")
        self.assertEqual(
            self.factory.read_design(REPO, rev)["approved_commit"], self.head
        )

    def test_uncertain_publication_never_retried(self):
        rev = self.draft()
        self.consent.return_value = 17
        self.api.publish.side_effect = TimeoutError("private provider data")
        first = self.factory.publish_design(REPO, rev)
        self.assertEqual(first["state"], "reconcile_required")
        self.assertNotIn("private provider data", str(first))
        self.assertEqual(self.factory.publish_design(REPO, rev), first)
        self.api.publish.assert_called_once()

    def test_writer_reports_unverified_publication_immediately(self):
        import io

        self.consent.return_value = 17
        self.api.publish.side_effect = [ValueError("GitHub verification failed"), {}]
        for title in ("Provider failure", "Incomplete receipt"):
            rev = self.draft(title=title)
            args = {"repository": REPO, "revision": rev}
            request = service.encode(["publish_design", args]) + "\n"
            result = service.handle(
                "writer", io.BytesIO(request.encode()), self.factory
            )
            self.assertEqual(result["state"], "reconcile_required")
            self.assertEqual(result, self.factory.read_design(REPO, rev))
            self.assertEqual(result, self.factory.publish_design(REPO, rev))
        self.assertEqual(self.api.publish.call_count, 2)

    def test_only_approved_current_commit(self):
        rev = self.draft()
        for stage in ["draft", "published", "stale"]:
            with self.assertRaises(ValueError):
                self.factory.plan_tasks(REPO, rev, self.head, {}, [])
            if stage == "draft":
                self.consent.return_value = 15
                self.factory.publish_design(REPO, rev)
            if stage == "published":
                self.consent.return_value = 23
                self.factory.approve_design(REPO, rev, True)
                self.api.inspect_project.return_value = {
                    **self.info,
                    "commit": "f" * 40,
                }

    def test_dynamic_user_private_root(self):
        private = self.root / "private" / "cf-create"
        private.mkdir(parents=True, mode=0o700)
        state = self.root / "cf-create"
        state.symlink_to(private)
        self.assertEqual(service.state_root(state), private)
        state.unlink()
        state.symlink_to(self.root)
        with self.assertRaises(ValueError):
            service.state_root(state)

    def test_socket_contract(self):
        import io
        import json

        def invoke(op, params):
            return service.handle(
                "writer",
                io.BytesIO((json.dumps([op, params]) + "\n").encode()),
                self.factory,
            )

        rev = invoke("save_design", self.params)["revision"]
        self.assertEqual(
            invoke("read_design", {"repository": REPO, "revision": rev})["state"],
            "draft",
        )
        for op in ("_row", "start", "execute", "submit_feature", "approve_plan"):
            with self.assertRaises(ValueError):
                invoke(op, {})

    def test_new_supersedes_only_same_branch(self):
        self.consent.return_value = 17
        first = self.draft()
        self.factory.publish_design(REPO, first)
        self.factory.approve_design(REPO, first, True)
        rev = self.draft(
            new_repository=False,
            branch="release",
            base=self.head,
            documents={"docs/SPEC.md": "Timeout: 120"},
        )
        self.api.publish.return_value = {**self.info, "pr": 12, "commit": "b" * 40}
        self.factory.publish_design(REPO, rev)
        self.assertTrue(self.factory.read_design(REPO, first)["approved_for_plan"])
        self.api.integrated.return_value = "c" * 40
        self.consent.return_value = 36
        self.factory.approve_design(REPO, rev, True)
        self.assertEqual(self.factory.read_design(REPO, first)["state"], "superseded")
        self.assertEqual(
            self.factory.read_design(REPO, rev)["previous_revision"], first
        )
        with self.assertRaises(ValueError):
            self.factory.plan_tasks(REPO, first, self.head, {}, [])
        with self.assertRaises(ValueError):
            self.factory.approve_design(REPO, first, True)

        self.api.integrated.return_value = "d" * 40
        self.factory.approve_design(REPO, rev)
        self.consent.return_value = 40
        renewed = self.factory.approve_design(REPO, rev, True)
        self.assertEqual(renewed["previous_revision"], first)
        self.assertEqual(self.factory.read_design(REPO, first)["state"], "superseded")

    def test_renewal_requires_new_offer_and_unused_consent_for_verified_tip(self):
        rev = self.draft()
        self.consent.return_value = 17
        self.factory.publish_design(REPO, rev)
        self.factory.approve_design(REPO, rev)
        self.consent.return_value = 20
        original = self.factory.approve_design(REPO, rev, True)
        with self.assertRaises(ValueError):
            self.factory.approve_design(REPO, rev, True)

        tip = "b" * 40
        self.api.integrated.return_value = tip
        self.consent.return_value = 30
        with self.assertRaises(ValueError):
            self.factory.approve_design(REPO, rev, True)
        offer = self.factory.approve_design(REPO, rev)
        self.assertIn(f"{rev} release {tip}", offer["confirmation"])
        self.api.integrated.return_value = "c" * 40
        with self.assertRaises(ValueError):
            self.factory.approve_design(REPO, rev, True)
        self.api.integrated.return_value = tip
        self.factory.approve_design(REPO, rev)
        for refused in (False, 20):
            self.consent.return_value = refused
            with self.assertRaises(ValueError):
                self.factory.approve_design(REPO, rev, True)
        self.assertEqual(self.factory.read_design(REPO, rev), original)
        self.consent.return_value = 30
        renewed = self.factory.approve_design(REPO, rev, True)
        self.consent.assert_called_with("approve_design", offer["confirmation"])
        self.assertEqual(renewed, dict(original, approved_commit=tip))
        self.api.integrated.return_value = self.head
        self.factory.approve_design(REPO, rev)
        self.consent.return_value = 20
        with self.assertRaises(ValueError):
            self.factory.approve_design(REPO, rev, True)
        self.assertEqual(self.factory.read_design(REPO, rev), renewed)
        history = self.factory.db.execute(
            "SELECT approved_commit,consent_id FROM approval_history WHERE revision=?",
            (rev,),
        )
        self.assertEqual([tuple(row) for row in history], [(self.head, 20)])

    def test_superseded_during_approval_cannot_be_reactivated(self):
        rev = self.draft()
        self.consent.return_value = 17
        self.factory.publish_design(REPO, rev)
        self.factory.approve_design(REPO, rev, True)
        self.api.integrated.return_value = "b" * 40
        self.factory.approve_design(REPO, rev)

        def supersede(*args):
            self.factory.db.execute(
                "UPDATE designs SET state='superseded' WHERE revision=?", (rev,)
            )
            return 29

        self.consent.side_effect = supersede
        with self.assertRaises(ValueError):
            self.factory.approve_design(REPO, rev, True)
        self.assertEqual(self.factory.read_design(REPO, rev)["state"], "superseded")


class Roles(unittest.TestCase):
    def test_role_entry(self):
        from live import planning_profile

        for role in (ARCH, ORCH):
            previous = {
                "mcp_servers": {"factory": {}},
                "kanban": {"dispatch_in_gateway": False},
                "agent": {"disabled_toolsets": ["terminal", "kanban"]},
            }
            fresh = planning_profile.configure(role, previous, "/opt/python", "a" * 40)
            self.assertEqual(previous["mcp_servers"]["factory"], {})
            self.assertEqual(
                "factory-issues" in fresh.get("plugins", {}).get("enabled", []),
                role == ORCH,
            )
            self.assertEqual(
                "factory-issues" in fresh["platform_toolsets"]["cli"], role == ORCH
            )
            conf = fresh["mcp_servers"]["factory"]
            self.assertEqual(
                conf["tools"]["include"], [f.__name__ for f in control.tools(role)]
            )
            self.assertIn(
                "/opt/code-factory-v2/current/live/mcp_entry.py", conf["args"]
            )
            self.assertFalse(conf["sampling"]["enabled"])
            with self.assertRaises(ValueError):
                planning_profile.configure(role, {}, "/opt/python", "a" * 40)

    def test_stop_after_rejection(self):
        root = Path(__file__).resolve().parents[1]
        spec = (
            root / "profiles/software-architect/skills/to-spec/SKILL.md"
        ).read_text()
        for reason in (
            "confirmation_expired",
            "confirmation_service_error",
            "receipt_unreadable",
            "repository_unavailable",
        ):
            self.assertIn(reason, spec)
        for operation in (control.publish_design, control.approve_design):
            self.assertIn("non ripetere", operation.__doc__.lower())
        self.assertIn(
            "non ripetere",
            (root / "profiles/software-architect/SOUL.md").read_text().lower(),
        )

    def test_policy(self):
        root = Path(__file__).resolve().parents[1]
        for path in [
            "live/control.py",
            "live/private_create.py",
            "live/cf-create@.service",
            "live/cf-spec@.service",
            "profiles/software-architect/SOUL.md",
            "profiles/orchestrator/SOUL.md",
            "profiles/orchestrator/skills/to-tickets/SKILL.md",
        ]:
            text = (root / path).read_text().lower()
            self.assertNotRegex(
                text, "pilot|p_8fca4e4f|cf2-native|cfplan:|autorizzo lo sviluppo"
            )
        spec = (
            root / "profiles/software-architect/skills/to-spec/SKILL.md"
        ).read_text()
        plan = (root / "profiles/orchestrator/skills/to-tickets/SKILL.md").read_text()
        for name in ["publish_design", "approve_design", "save_design"]:
            self.assertIn(name, spec)
        for name in [
            "plan_tasks",
            "read_plan",
            "cut_review",
            "Technical-Engineering Breakdown",
            "Task Decomposition",
        ]:
            self.assertIn(name, plan)

    def test_catalog(self):
        from types import SimpleNamespace
        from unittest.mock import patch

        with TemporaryDirectory() as d:
            catalog = Path(d).resolve()
            base = catalog / ORCH / "skills/to-tickets"
            (base / "templates").mkdir(parents=True)
            (base / "SKILL.md").write_text("test")
            (base / "templates/cut.md").write_text("cut")
            (base / "templates/contracts.md").symlink_to(base / "templates/cut.md")
            stat = Path.stat

            def owned(p, *args, **kw):
                s = stat(p, *args, **kw)
                if p.is_relative_to(catalog):
                    return SimpleNamespace(st_uid=0, st_mode=s.st_mode)
                return s

            with (
                patch.object(control, "CATALOG", catalog),
                patch.object(Path, "stat", owned),
            ):
                get = control.catalog(ORCH)
                self.assertEqual(get("to-tickets/templates/cut.md"), "cut")
                for name in [
                    "../SKILL.md",
                    "to-tickets/templates/contracts.md",
                    "cf-flow",
                ]:
                    with self.assertRaises(ValueError):
                        get(name)
                (base / "templates/cut.md").chmod(0o666)
                with self.assertRaises(ValueError):
                    get("to-tickets/templates/cut.md")


class MCP(unittest.IsolatedAsyncioTestCase):
    async def test_list_envelopes(self):
        import json
        import sys

        try:
            from mcp import ClientSession, StdioServerParameters
            from mcp.client.stdio import stdio_client
        except ImportError:
            self.skipTest("MCP SDK not installed")
        program = """
import sys
sys.path.insert(0,sys.argv[1])
from live import control as c
def call(op,args):
    if args['repository']=='denied':return {'state':'rejected','reason':'repository'}
    if args.get('plan_id'):return {'plan_id':args['plan_id']}
    return [{'index':i} for i in range(int(args['repository']))]
c.request=call
c.serve(c.ORCH)
"""
        args = ["-I", "-B", "-c", program, str(Path(__file__).resolve().parents[1])]
        async with (
            stdio_client(
                StdioServerParameters(command=sys.executable, args=args)
            ) as channels,
            ClientSession(*channels) as client,
        ):
            await client.initialize()

            def content(response):
                self.assertFalse(response.is_error)
                self.assertEqual(len(response.content), 1)
                item = response.content[0]
                assert item.type == "text"
                return json.loads(item.text)

            for count in (0, 1, 3):
                result = await client.call_tool(
                    "read_plan", {"repository": str(count), "revision": "a" * 64}
                )
                self.assertEqual(
                    content(result),
                    {"plans": [{"index": i} for i in range(count)], "total": count},
                )
                designs = await client.call_tool(
                    "read_design", {"repository": str(count)}
                )
                self.assertEqual(
                    content(designs),
                    {"revisions": [{"index": i} for i in range(count)], "total": count},
                )
            args = {"repository": "1", "revision": "a" * 64, "plan_id": "b" * 64}
            detail = await client.call_tool("read_plan", args)
            self.assertEqual(content(detail), {"plan_id": args["plan_id"]})
            denied = await client.call_tool(
                "read_plan", {"repository": "denied", "revision": "a" * 64}
            )
            self.assertEqual(
                content(denied), {"state": "rejected", "reason": "repository"}
            )

    async def test_real_clients(self):
        import json
        import sys

        try:
            from mcp import ClientSession, StdioServerParameters
            from mcp.client.stdio import stdio_client
        except ImportError:
            self.skipTest("MCP SDK not installed")
        with TemporaryDirectory() as d:
            # In-process isolated broker fixture shared between two real, separate stdio servers.
            program = """
import io,sys,json
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from live import control as c, private_create as m
def call(op,args):
    factory=m.Factory(Path(sys.argv[2]),None,lambda *_:False)
    try:
        return m.handle('writer',io.BytesIO((json.dumps([op,args])+chr(10)).encode()),factory)
    except ValueError as exc:
        return {'state':'rejected','reason':str(exc)}
    finally:factory.db.close()
c.request=call
c.serve(sys.argv[3])
"""
            for role in (ARCH, ORCH):
                args = [
                    "-I",
                    "-B",
                    "-c",
                    program,
                    str(Path(__file__).resolve().parents[1]),
                    d,
                    role,
                ]
                async with (
                    stdio_client(
                        StdioServerParameters(command=sys.executable, args=args)
                    ) as channels,
                    ClientSession(*channels) as client,
                ):
                    await client.initialize()
                    names = {t.name for t in (await client.list_tools()).tools}
                    self.assertEqual(names, {fn.__name__ for fn in control.tools(role)})
                    if role == ARCH:
                        res = await client.call_tool(
                            "save_design",
                            {
                                "repository": REPO,
                                "title": "example",
                                "summary": "new app",
                                "documents": DOCS,
                                "new_repository": True,
                            },
                        )
                        self.assertFalse(res.is_error)
                        rev = json.loads(res.content[0].text)["revision"]
                    else:
                        res = await client.call_tool(
                            "read_design",
                            {
                                "repository": REPO,
                                "revision": rev,
                                "path": "GLOSSARY.md",
                            },
                        )
                        self.assertFalse(res.is_error)
                        row = json.loads(res.content[0].text)
                        self.assertEqual(row["content"], DOCS["GLOSSARY.md"])
                        self.assertFalse(row["approved_for_plan"])
                        denied = await client.call_tool(
                            "plan_tasks",
                            {
                                "repository": REPO,
                                "revision": rev,
                                "commit": "a" * 40,
                                "breakdown": {},
                                "tasks": [],
                            },
                        )
                        self.assertEqual(
                            json.loads(denied.content[0].text)["reason"],
                            "exact planning approval required",
                        )
