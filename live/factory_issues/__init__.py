"""Session-bound issue publisher for the planning role; socket client shared with MCP."""

import json
import os
import socket
from pathlib import Path

FIELDS = ("repository", "revision", "plan_id")


def request(operation, params):
    data = json.dumps([operation, params], ensure_ascii=False).encode() + b"\n"
    if len(data) > 1000000:
        raise ValueError("request too large; keep documents separate")
    try:
        with socket.socket(socket.AF_UNIX) as s:
            s.settimeout(150)
            s.connect(
                "/run/cf-planning.sock"
                if os.getuid() == 1004
                else "/run/cf-create.sock"
            )
            s.sendall(data)
            with s.makefile("rb") as stream:
                raw = stream.readline(4000000)
        if raw.endswith(b"\n"):
            result = json.loads(raw)
            if isinstance(result, dict) or (
                operation in ("read_plan", "read_design") and isinstance(result, list)
            ):
                return result
    except (OSError, ValueError):
        pass
    if operation in (
        "status",
        "read_plan",
        "read_design",
        "inspect_project",
        "preview_issues",
    ):
        return {"state": "unavailable", "reason": "broker_unavailable"}
    # Failure may follow an effective write. Never reconnect and replay.
    return {"state": "reconcile_required", "reason": "outcome_unknown"}


def publish(args, *, session_id=None):
    # The model can supply only these three IDs. Never accept caller context
    # via arguments, ambient environment, or the latest active conversation.
    if (
        not isinstance(session_id, str)
        or not session_id.strip()
        or len(session_id) > 256
        or not isinstance(args, dict)
        or set(args) != set(FIELDS)
        or any(not isinstance(value, str) or not value for value in args.values())
    ):
        return json.dumps(
            {"state": "rejected", "reason": "invalid_request", "started": False}
        )
    return json.dumps(request("publish_issues", {**args, "session_id": session_id}))


def register(ctx):
    from hermes_constants import get_hermes_home

    home = get_hermes_home().resolve()
    if os.getuid() == 1004:
        if home != Path("/home/cf/.hermes/profiles/technical-lead"):
            return
    elif home.name != "orchestrator" or home.parent.name != "profiles":
        return
    ctx.register_tool(
        name="publish_issues",
        toolset="factory-issues",
        schema={
            "name": "publish_issues",
            "description": "Solo dopo conferma Desktop dell'anteprima nella stessa sessione. Non ripetere: verificare con preview_issues. Nessun avvio.",
            "parameters": {
                "type": "object",
                "properties": {k: {"type": "string"} for k in FIELDS},
                "required": list(FIELDS),
                "additionalProperties": False,
            },
        },
        handler=publish,
    )
