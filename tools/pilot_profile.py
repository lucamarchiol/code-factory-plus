import pathlib
import sys

from gateway.session_policy import _resolve_toolsets
from hermes_cli.config import get_config_path, load_config, save_config

role = sys.argv[1]
p = pathlib.Path("/home/codefactory/.hermes/profiles") / role
assert get_config_path().resolve() == p / "config.yaml"
before = pathlib.Path("/home/codefactory/.cf-pre-automation") / (role + ".yaml")
assert before.exists() and (p / "config.yaml").resolve() == p / "config.yaml"
d = load_config()
assert d["model"]["default"] == "gpt-6.3-astra" and set(d.get("mcp_servers") or {}) <= {
    "factory"
}
allow = (
    ["status", "procedure"]
    + ([] if role == "orchestrator-assistant" else ["tasks"])
    + (
        ["submit_feature", "await_feature", "read_design", "plan_tasks"]
        if role == "orchestrator"
        else ["read_design", "save_design"]
        if role == "software-architect"
        else []
    )
)
d["mcp_servers"] = {
    "factory": dict(
        command=sys.executable,
        args=[
            "-I",
            *(["-u"] if role == "orchestrator" else []),
            "-B",
            "/opt/cf-pilot/factory_control.py",
            role,
            *(
                [
                    "build-"
                    + __import__("hashlib")
                    .sha256(
                        pathlib.Path("/opt/cf-pilot/factory_control.py").read_bytes()
                    )
                    .hexdigest()[:12]
                ]
                if role in ("orchestrator", "software-architect")
                else []
            ),
        ],
        tools=dict(include=allow),
        sampling=dict(enabled=False),
    )
}
sets = (
    ["mcp-factory"]
    + (["clarify"] if role in ("orchestrator", "software-architect") else [])
    + (["search"] if role != "orchestrator-assistant" else [])
)
d["agent"]["disabled_toolsets"] = [
    "project",
    "catalog",
    "mobile_device",
    "file",
    "terminal",
    "cronjob",
    "code_execution",
    "delegation",
    "kanban",
    "connections",
    "browser",
    "computer_use",
    "memory",
    "session_search",
    "skills",
    "bot_room",
    "discord_admin",
    "onboarding",
    "context_engine",
]
d["platform_toolsets"] = {x: sets for x in ("cli", "acp", "api_server")}
s = _resolve_toolsets({}, d, "gui", False)
print(role, s, allow, flush=True)
assert s <= set(["factory", "desktop_ui", "clarify", "search"]) and "factory" in s
if "--apply" in sys.argv:
    save_config(d)
n = load_config()
assert (
    n["mcp_servers"]["factory"]["tools"]["include"] == allow
    and n["kanban"]["dispatch_in_gateway"] == False
)
