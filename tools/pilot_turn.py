"""One supervised, tool-free Hermes turn. Run only as the pilot service user."""

import os, sys, pathlib, subprocess, re, pwd

if (
    not sys.flags.isolated
    or not __debug__
    or pwd.getpwuid(os.getuid()).pw_name != "codefactory"
    or os.uname().nodename.split(".")[0] != "hermes-100"
):
    raise SystemExit("wrong interpreter, user or host")
if len(sys.argv) != 3:
    raise SystemExit("ROLE PROMPT")
role = sys.argv[1]
assert role in (
    "coder",
    "reviewer",
    "software-architect",
    "orchestrator",
    "orchestrator-assistant",
)
root = pathlib.Path("/srv/code-factory-plus")
profile = root / "lab/.hermes/profiles" / role
catalog = root / "catalog" / role
for file in ["SOUL.md", "config.yaml"]:
    assert (
        (catalog / file).stat().st_uid == 0
        and not (catalog / file).stat().st_mode & 0o022
        and (catalog / file).read_bytes() == (profile / file).read_bytes()
    )
config = (catalog / "config.yaml").read_text()
effort = re.search(r"reasoning_effort: (\w+)", config)[1]
assert "default: gpt-6.3-astra" in config and "provider: openai-codex" in config
cred = (
    subprocess.check_output(
        [
            sys.executable,
            "-I",
            "-B",
            "-c",
            "from hermes_cli.auth_codex import resolve_codex_runtime_credentials;from hermes_cli.auth import _codex_access_token_is_expiring;c=resolve_codex_runtime_credentials(read_only=True);assert c['base_url']=='https://chatgpt.com/backend-api/codex' and not _codex_access_token_is_expiring(c['api_key'],120);print(c['api_key'])",
        ],
        env=dict(
            os.environ,
            HOME="/home/codefactory",
            HERMES_HOME="/home/codefactory/.hermes",
        ),
        cwd="/home/codefactory",
    )
    .decode()
    .strip()
)
os.environ["HERMES_HOME"] = str(profile)
from run_agent import AIAgent

agent = AIAgent(
    model="gpt-6.3-astra",
    provider="openai-codex",
    api_key=cred,
    base_url="https://chatgpt.com/backend-api/codex",
    api_mode="codex_responses",
    enabled_toolsets=[],
    skip_memory=True,
    skip_context_files=True,
    skip_background_review=True,
    quiet_mode=True,
    max_iterations=1,
    reasoning_config={"effort": effort, "enabled": True},
    ephemeral_system_prompt=(catalog / "SOUL.md").read_text(),
    run_budget_seconds=80,
)
print(
    role,
    agent.provider,
    agent.model,
    effort,
    agent.api_mode,
    len(agent.tools),
    flush=True,
)
assert (
    not agent.tools
    and agent.provider == "openai-codex"
    and agent.model == "gpt-6.3-astra"
)
if len(sys.argv) > 2:
    r = agent.run_conversation(sys.argv[2])
    assert (
        r.get("completed")
        and not r.get("failed")
        and r.get("api_calls") == 1
        and not agent.tools
    )
    print(str(r["final_response"])[:4000])
