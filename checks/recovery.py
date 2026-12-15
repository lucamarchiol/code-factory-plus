"""No provider, no automatic dispatch. Real Hermes leases on an isolated scratch board."""

import json
import os
import sys
import tempfile
import time
from pathlib import Path


def require(ok):
    if not ok:
        raise ValueError("invariant")


def run(root):
    require(
        os.getuid() == 1003
        and root == Path("/srv/code-factory-plus/lab/cf2-20261215")
        and root.resolve() == root
    )
    os.umask(0o077)
    with tempfile.TemporaryDirectory(dir=root / "homes") as tmp:
        home = Path(tmp) / ".hermes"
        os.chdir(tmp)
        os.environ.update(HOME=tmp, HERMES_HOME=str(home))
        from hermes_cli import kanban_db as k
        from hermes_cli.config import get_config_path, save_config
        from hermes_cli.kanban_db_connect import connect

        require(get_config_path().parent.resolve() == home)
        save_config({"kanban": {"dispatch_in_gateway": False, "dispatch_profiles": []}})
        path = k.init_db()
        require(Path(path).resolve().is_relative_to(home))
        db = connect(db_path=path)

        def create(n, parents=()):
            return k.create_task(
                db,
                title="lab " + str(n),
                initial_status="blocked",
                parents=parents,
                assignee="coder",
                completion_contract="local-only",
                idempotency_key="repo:" + str(n),
            )

        a = create(42)
        require(create(42) == a)
        b = create(43, [a])
        require(k.unblock_task(db, b))
        require(not k.claim_task(db, b))
        require(k.unblock_task(db, a))
        first = k.claim_task(db, a, ttl_seconds=1, expect_assignee="coder")
        require(first and not k.claim_task(db, a))
        require(first.claim_expires <= time.time() + 3)
        time.sleep(max(0, first.claim_expires - time.time() + 1.1))
        require(k.release_stale_claims(db, failure_limit=3) == 1)
        second = k.claim_task(db, a, expect_assignee="coder")
        require(second and second.current_run_id != first.current_run_id)
        require(
            not k.complete_task(
                db, a, summary="late", expected_run_id=first.current_run_id
            )
        )
        require(
            k.request_review(
                db,
                a,
                summary="fixture only",
                reviewer="reviewer",
                expected_run_id=second.current_run_id,
            )
        )
        r = k.claim_review_task(db, a, ttl_seconds=1, expect_assignee="reviewer")
        require(r and not k.claim_review_task(db, a))
        require(r.claim_expires <= time.time() + 3)
        time.sleep(max(0, r.claim_expires - time.time() + 1.1))
        require(k.release_stale_claims(db, failure_limit=4) == 1)
        state = k.get_task(db, a)
        print(
            json.dumps(
                {
                    "id": a,
                    "dependent": b,
                    "after_review_expiry": state.status,
                    "role": state.assignee,
                    "coder_runs": [first.current_run_id, second.current_run_id],
                    "stale_coder_completion": False,
                    "parent_blocked": bool(k.unsatisfied_parents(db, b)),
                }
            ),
            flush=True,
        )
        require(state.status == "review" and state.assignee == "reviewer")
        review = k.claim_review_task(db, a, expect_assignee="reviewer")
        require(
            review
            and not k.complete_task(
                db, a, summary="late", expected_run_id=r.current_run_id
            )
        )
        require(
            k.complete_task(
                db,
                a,
                summary="isolated local-only test",
                expected_run_id=review.current_run_id,
            )
        )
        k.recompute_ready(db)
        require(not k.unsatisfied_parents(db, b))
        print(
            json.dumps(
                {
                    "review_runs": [r.current_run_id, review.current_run_id],
                    "stale_review_completion": False,
                    "parent": k.get_task(db, a).status,
                    "dependent": k.get_task(db, b).status,
                    "active": db.execute(
                        "select count(*) from tasks where current_run_id is not null"
                    ).fetchone()[0],
                }
            )
        )
        db.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
