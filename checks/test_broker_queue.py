"""Exercise the request boundary with isolated broker instances and a shared state root."""

import io
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from live import private_create as service


class BrokerQueue(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def test_write_requests_wait_instead_of_overlapping(self):
        started = threading.Barrier(6)
        guard = threading.Lock()
        active = peak = 0

        class Broker:
            root = self.root

            def save_design(self, index):
                nonlocal active, peak
                with guard:
                    active += 1
                    peak = max(active, peak)
                time.sleep(0.025)
                with guard:
                    active -= 1
                return index

        def run(index):
            data = service.encode(["save_design", {"index": index}]) + "\n"
            started.wait(timeout=5)
            return service.handle("writer", io.BytesIO(data.encode()), Broker())

        with ThreadPoolExecutor(6) as pool:
            self.assertEqual(list(pool.map(run, range(6))), list(range(6)))
        self.assertEqual(peak, 1)

    def test_expired_queue_never_runs_the_operation(self):
        import fcntl
        import os
        from unittest.mock import Mock, patch

        factory = Mock(root=self.root)
        fd = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            with (
                patch.object(service.time, "monotonic", side_effect=[0, 0, 1000]),
                self.assertRaisesRegex(ValueError, "broker_busy"),
            ):
                service.handle(
                    "writer", io.BytesIO(b'["publish_design",{}]\n'), factory
                )
            factory.publish_design.assert_not_called()
        finally:
            os.close(fd)

    def test_bounded_socket_overlap(self):
        from configparser import ConfigParser

        for name, minimum in (("cf-create.socket", 8), ("cf-spec.socket", 2)):
            config = ConfigParser()
            config.read(Path(service.__file__).with_name(name))
            sock = config["Socket"]
            with self.subTest(name=name):
                self.assertTrue(sock.getboolean("Accept"))
                self.assertEqual(sock["SocketMode"], "0660")
                self.assertEqual(sock["SocketGroup"], "codefactory")
                self.assertIn(sock.getint("MaxConnections"), range(minimum, 17))

    def test_reads_do_not_queue_behind_mutations(self):
        from unittest.mock import Mock, patch

        factory = Mock(root=self.root)
        with patch.object(
            service.fcntl, "flock", side_effect=AssertionError("reader took write lock")
        ):
            for op in ("read_plan", "read_design", "inspect_project"):
                request = (service.encode([op, {}]) + "\n").encode()
                service.handle("writer", io.BytesIO(request), factory)
                getattr(factory, op).assert_called_once_with()

    def test_preview_retries_transient_reads_only(self):
        from unittest.mock import patch

        from live import control

        args = ("lucamarchiol/sample", "a" * 64, "b" * 64)
        unavailable = {"state": "unavailable", "reason": "broker_unavailable"}
        pending = {
            "state": "reconcile_required",
            "reason": "issue_pending",
            "retry": "preview_issues",
        }
        complete = {"state": "published"}
        with (
            patch("time.sleep"),
            patch.object(
                control, "request", side_effect=[unavailable, pending, complete]
            ) as request,
        ):
            self.assertEqual(control.preview_issues(*args), complete)
            self.assertEqual(
                [x.args[0] for x in request.call_args_list], ["preview_issues"] * 3
            )
            self.assertTrue(
                all(
                    x.args[1]
                    == dict(
                        zip(("repository", "revision", "plan_id"), args, strict=True)
                    )
                    for x in request.call_args_list
                )
            )
        for response, attempts in [
            (unavailable, 3),
            ({"state": "rejected", "reason": "stale project"}, 1),
            ({"state": "reconcile_required", "reason": "dependency_missing"}, 1),
        ]:
            with (
                patch("time.sleep"),
                patch.object(control, "request", return_value=response) as request,
            ):
                self.assertEqual(control.preview_issues(*args), response)
                self.assertEqual(request.call_count, attempts)

    def test_no_replay_after_lost_reply(self):
        from unittest.mock import MagicMock, patch

        from live import control

        for op, reason in (
            ("read_plan", "broker_unavailable"),
            ("publish_design", "outcome_unknown"),
            ("publish_issues", "outcome_unknown"),
            ("preview_issues", "broker_unavailable"),
        ):
            sock = MagicMock()
            sock.makefile.return_value.__enter__.return_value.readline.return_value = (
                b""
            )
            with patch.object(control.socket, "socket") as constructor:
                constructor.return_value.__enter__.return_value = sock
                result = control.request(op, {})
            self.assertEqual(result["reason"], reason)
            self.assertNotIn("started", result)
            self.assertNotIn("confirmation", result)
            sock.sendall.assert_called_once()
