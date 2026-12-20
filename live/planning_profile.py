"""Offline render by default. Apply only with the intended Hermes profile loaded."""

import copy
import re
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from live.control import tools


def native_config(role, previous, python, release):
    """Render only the lab overlay. Never enable terminal, dispatch or unattended work."""
    blocked = {
        "kanban",
        "terminal",
        "file",
        "code_execution",
        "delegation",
        "connections",
    }
    if (
        role not in ("product-architect", "technical-lead")
        or not re.fullmatch("[0-9a-f]{40}", release)
        or not Path(python).is_absolute()
        or previous.get("kanban", {}).get("dispatch_in_gateway") is not False
        or not blocked.issubset(previous.get("agent", {}).get("disabled_toolsets", []))
        or previous.get("mcp_servers")
        or previous.get("platform_toolsets")
        != {key: ["skills", "clarify"] for key in ("cli", "acp")}
    ):
        raise ValueError("unexpected planning profile")
    config = copy.deepcopy(previous)
    config["mcp_servers"] = {
        "factory": {
            "command": python,
            "args": [
                "-I",
                "-B",
                "/opt/cf/planning/live/native_entry.py",
                role,
                "build-" + release,
            ],
            "tools": {"include": [fn.__name__ for fn in tools(role)]},
            "sampling": {"enabled": False},
            "timeout": 165,
        }
    }
    config["skills"] = {
        **config.get("skills", {}),
        "external_dirs": [f"/opt/cf/releases/{release}/native/{role}/skills"],
    }
    for key in ("cli", "acp"):
        config["platform_toolsets"][key] = ["skills", "clarify", "mcp-factory"]
    if role == "technical-lead":
        plugins = config.setdefault("plugins", {})
        if (
            "factory-issues" in plugins.get("disabled", [])
            or "factory-issues" in config["agent"]["disabled_toolsets"]
        ):
            raise ValueError("publisher disabled")
        enabled = plugins.setdefault("enabled", [])
        if "factory-issues" not in enabled:
            enabled.append("factory-issues")
        # GUI uses the CLI toolset; only Desktop history can prove consent.
        config["platform_toolsets"]["cli"].append("factory-issues")
    return config


def configure(role, previous, python, release):
    if role not in ("software-architect", "orchestrator"):
        raise ValueError("legacy profile required")
    allow = [fn.__name__ for fn in tools(role)]
    config = copy.deepcopy(previous)
    if (
        config.get("kanban", {}).get("dispatch_in_gateway") is not False
        or set(config.get("mcp_servers") or {}) != {"factory"}
        or not re.fullmatch("[a-f0-9]{40}", release)
    ):
        raise ValueError("check profile before activation")
    config["mcp_servers"]["factory"] = {
        "command": python,
        "args": [
            "-I",
            "-B",
            "/opt/code-factory-v2/current/live/mcp_entry.py",
            role,
            "build-" + release,
        ],
        "tools": {"include": allow},
        "sampling": {"enabled": False},
        "timeout": 165,
    }
    disabled = config["agent"]["disabled_toolsets"]
    for key in (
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
        "project",
        "catalog",
        "mobile_device",
    ):
        if key not in disabled:
            disabled.append(key)
    extra = []
    if role == "orchestrator":
        plugins = config.setdefault("plugins", {})
        enabled = plugins.setdefault("enabled", [])
        if (
            not isinstance(enabled, list)
            or "factory-issues" in plugins.get("disabled", [])
            or "factory-issues" in disabled
        ):
            raise ValueError("check issue plugin policy")
        if "factory-issues" not in enabled:
            enabled.append("factory-issues")
        extra.append("factory-issues")
    config["platform_toolsets"] = {
        platform: ["mcp-factory", "clarify", "search", *extra]
        for platform in ("cli", "acp", "api_server")
    }
    return config


def main(role, apply):
    from gateway.session_policy import _resolve_toolsets
    from hermes_cli.config import get_config_path, load_config, save_config

    tools(role)
    expected = Path("/home/codefactory/.hermes/profiles") / role / "config.yaml"
    current = Path("/opt/code-factory-v2/current").resolve(strict=True)
    if (
        get_config_path().resolve() != expected
        or current != Path(__file__).resolve().parents[1]
    ):
        raise SystemExit("wrong profile or release")
    desired = configure(role, load_config(), sys.executable, current.name)
    enabled = set(_resolve_toolsets({}, desired, "gui", False))
    if role == "orchestrator":
        enabled.discard("factory-issues")  # actual discovery checked after restart
    if "factory" not in enabled or enabled - {
        "factory",
        "desktop_ui",
        "clarify",
        "search",
    }:
        raise SystemExit("unexpected toolsets")
    print(role, current.name, desired["mcp_servers"]["factory"]["tools"]["include"])
    if apply:
        save_config(desired)
        actual = load_config()
        keys = ["mcp_servers", "agent", "kanban", "platform_toolsets"]
        if role == "orchestrator":
            keys.append("plugins")
        for k in keys:
            if actual[k] != desired[k]:
                raise SystemExit("profile readback mismatch")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:] == ["--apply"])
