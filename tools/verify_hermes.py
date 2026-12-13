"""Check a trusted Hermes checkout and the proposed role catalogs, never an active profile."""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import check


def verify_role(role, source, home):
    import json

    from hermes_constants import get_hermes_home
    from tools.mcp.handlers import _make_tool_filter
    from tools.mcp.schema import mcp_prefixed_tool_name
    from tools.skills_sync import sync_skills
    from tools.skills_tool import find_all_skills, skill_view
    from tools.toolsets import (
        _select_tool_names,
        create_custom_toolset,
        resolve_toolset,
    )

    if get_hermes_home().resolve() != home:
        raise ValueError("Richiesta home temporanea vuota")
    sync_skills(quiet=True)
    policy = check.POLICY
    expected = set(check.LOCK[role])
    for name in sorted(expected - {"hermes-agent"}):
        native = policy["hermes_skills"].get(name)
        folder = (
            source / "skills" / native
            if native
            else check.ROOT / "profiles" / role / "skills" / name
        )
        shutil.copytree(folder, home / "skills" / name, symlinks=True)
    check.catalog(role, home / "skills")
    seen = {entry["name"] for entry in find_all_skills(skip_disabled=True)}
    if seen != expected:
        raise ValueError(f"Catalogo visibile diverso: {sorted(seen ^ expected)}")
    for name in seen:
        result = json.loads(skill_view(name, preprocess=False))
        if not result.get("success") or not result.get("content"):
            raise ValueError(f"Non caricabile: {name}")
    names = set()
    for groups in [
        policy["common"],
        policy["roles"][role]["tools"],
        {"search": [policy["research"]["native_search"]]},
    ]:
        for group, tools in groups.items():
            if not set(tools) <= set(resolve_toolset(group, include_registry=False)):
                raise ValueError(f"Strumenti non trovati in {group}: {tools}")
            names.update(tools)
    create_custom_toolset("cf_probe", "Isolated verification", tools=sorted(names))
    selected = _select_tool_names(["cf_probe"], [], quiet_mode=True)
    if selected != names:
        raise ValueError("Selezione Hermes diversa dal profilo")
    cfg = policy["mcp_filter"]
    accept = _make_tool_filter("research", cfg)
    if accept("write") or accept("admin") or cfg["sampling"]["enabled"]:
        raise ValueError("Filtro MCP non ristretto")
    mapped = {
        mcp_prefixed_tool_name("research", n)
        for n in ("tavily_search", "tavily_extract")
        if accept(n)
    }
    check.surface(role, sorted(selected | mapped))
    import runtime
    from agent.reasoning_effort import route_effort
    from agent.transports.codex import _resolve_reasoning
    from hermes_cli.config_defaults import DEFAULT_CONFIG
    from hermes_constants import parse_reasoning_effort, resolve_reasoning_config

    for key in runtime.PLAN["dispatcher"]["kanban"]:
        if key not in DEFAULT_CONFIG["kanban"]:
            raise ValueError(f"Chiave Kanban non riconosciuta: {key}")
    row = runtime.PLAN["roles"][role]
    for reason in [None, *row["triggers"]]:
        cfg = runtime.resolve(role, reason)
        model = cfg["model"]["default"]
        effort = cfg["agent"]["reasoning_effort"]
        parsed = parse_reasoning_effort(effort)
        if resolve_reasoning_config(cfg, model) != parsed:
            raise ValueError(f"Override effort inatteso: {role}/{effort}")
        if route_effort(
            effort, cfg["model"]["provider"], model
        ) != effort or _resolve_reasoning(model, {"reasoning_config": parsed}) != (
            effort,
            True,
        ):
            raise ValueError(f"Effort alterato: {role}/{effort}")
    print(role, model, row["default"], "->", row["ceiling"])

    print(
        f"{role}: {len(seen)} skills, {len(names)} native tool names, {len(mapped)} MCP mappings"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("--probe", choices=check.LOCK, help=argparse.SUPPRESS)
    args = parser.parse_args()
    source = args.checkout.resolve()
    if args.probe:
        home = Path.cwd() / "profile"
        if (
            os.environ.get("HERMES_HOME") != str(home)
            or not (Path.cwd() / ".factory-test").is_file()
        ):
            raise ValueError("Probe interna senza isolamento")
        home.mkdir()
        (home / ".no-bundled-skills").touch()
        sys.path.insert(0, str(source))
        verify_role(args.probe, source, home)
        return

    def git(*args):
        return subprocess.check_output(
            ["git", "-C", str(source), *args], text=True
        ).strip()

    if git("rev-parse", "HEAD") != check.POLICY["hermes_commit"] or git(
        "status", "--porcelain", "--untracked-files=no"
    ):
        raise ValueError("Usare il checkout Hermes fissato, senza modifiche tracciate")
    for role in check.LOCK:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root / ".factory-test").touch()
            env = {
                "HOME": str(root),
                "HERMES_HOME": str(root / "profile"),
                "TMPDIR": str(root),
                "PATH": os.defpath,
            }
            if role in {"coder", "reviewer", "orchestrator", "orchestrator-assistant"}:
                env["HERMES_KANBAN_BOARD"] = "probe"
            subprocess.run(
                [
                    sys.executable,
                    "-E",
                    "-s",
                    "-B",
                    str(Path(__file__).resolve()),
                    str(source),
                    "--probe",
                    role,
                ],
                check=True,
                cwd=root,
                env=env,
                timeout=60,
            )


if __name__ == "__main__":
    main()
