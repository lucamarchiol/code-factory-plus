"""Read-only checks for staged role catalogs and product PRs. Use a trusted factory checkout."""

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCK = json.loads((ROOT / "profiles/skills.lock.json").read_text(encoding="utf-8"))
POLICY = json.loads((ROOT / "profiles/permissions.json").read_text(encoding="utf-8"))
DESIGN = {
    "README.md",
    "AGENTS.md",
    ".gitignore",
    "GLOSSARY.md",
    "docs/SPEC.md",
    "docs/PRODUCT.md",
}
PLANNING = {"README.md", "docs/ROADMAP.md"}
RESERVED = {
    ".git",
    ".worktrees",
    ".tmp",
    ".hermes",
    ".agents",
    ".github",
    ".claude",
    ".cursor",
    "skill.md",
    "soul.md",
    "hermes.md",
    ".hermes.md",
    "claude.md",
    ".cursorrules",
    ".gitmodules",
}


def digest(folder):
    result = hashlib.sha256()
    for path in sorted(folder.rglob("*")):
        if path.is_symlink():
            raise ValueError(f"Link non ammesso: {path}")
        if path.is_dir():
            continue
        if not path.is_file():
            raise ValueError(f"File non regolare: {path}")
        result.update(path.relative_to(folder).as_posix().encode() + b"\0")
        result.update(hashlib.sha256(path.read_bytes()).digest())
    return result.hexdigest()


def tools_for(role):
    groups = [POLICY["common"], POLICY["roles"][role]["tools"]]
    return set(POLICY["research"].values()) | {
        name for group in groups for names in group.values() for name in names
    }


def surface(role, observed):
    if (
        not isinstance(observed, list)
        or not all(isinstance(n, str) and n for n in observed)
        or len(set(observed)) != len(observed)
    ):
        raise ValueError("Richiesto elenco JSON di nomi univoci")
    expected = tools_for(role)
    actual = set(observed)
    if expected != actual:
        raise ValueError(
            f"Strumenti mancanti: {sorted(expected - actual)}; non ammessi: {sorted(actual - expected)}"
        )


def catalog(role, folder):
    expected = LOCK[role]
    if folder.is_symlink() or not folder.is_dir():
        raise ValueError("Radice non valida")
    found = {}
    for path in folder.iterdir():
        if path.is_symlink():
            raise ValueError(f"Link: {path}")
        if path.name == "autonomous-ai-agents":
            if not path.is_dir():
                raise ValueError("Categoria non valida")
            children = list(path.iterdir())
            if not any(child.name == "hermes-agent" for child in children):
                raise ValueError("Categoria inattesa")
        else:
            children = [path]
        for entry in children:
            rel = entry.relative_to(folder).as_posix()
            if entry.is_symlink():
                raise ValueError(f"Link: {entry}")
            if rel in POLICY["seed_metadata"]:
                if (
                    not entry.is_file()
                    or hashlib.sha256(entry.read_bytes()).hexdigest()
                    != POLICY["seed_metadata"][rel]
                ):
                    raise ValueError(f"Metadati inattesi: {rel}")
                continue
            name = entry.name
            if (
                rel not in (name, "autonomous-ai-agents/hermes-agent")
                or name in found
                or name not in expected
            ):
                raise ValueError(f"Voce inattesa: {rel}")
            if not (entry / "SKILL.md").is_file() or digest(entry) != expected[name]:
                raise ValueError(f"Contenuto non approvato: {role}/{name}")
            found[name] = entry
    if set(found) != set(expected):
        raise ValueError(f"Skill mancanti: {sorted(set(expected) - set(found))}")


PROTECTED = {
    "agents.md",
    "agents.override.md",
    ".gitignore",
    ".gitattributes",
    "codeowners",
    "profiles",
    "skills",
    "ci",
    "cd",
    ".ci",
    ".circleci",
    "jenkinsfile",
    ".gitlab-ci.yml",
    "azure-pipelines.yml",
    ".buildkite",
    "deploy",
    "deployment",
    "deployments",
    "infrastructure",
    "infra",
    "terraform",
    "k8s",
    "kubernetes",
    "helm",
    "charts",
    "ansible",
    "secrets",
    ".ssh",
    ".aws",
    ".npmrc",
    ".pypirc",
    "credentials.json",
    ".venv",
    "node_modules",
    "__pycache__",
    ".vscode",
    ".devcontainer",
    ".mcp.json",
    "mcp.json",
    ".husky",
    ".githooks",
    ".docker",
    ".netrc",
    "readme.md",
    "glossary.md",
    "spec.md",
    "product.md",
    "security.md",
    "roadmap.md",
}


def allowed(role, path, doc):
    parts = path.casefold().split("/")
    if any(
        p in RESERVED
        or p in {"", ".", ".."}
        or p.startswith(".env")
        or p.endswith((".", " "))
        or ":" in p
        for p in parts
    ):
        return False
    if "\\" in path or not path.isprintable():
        return False
    if role == "software-architect":
        return path in DESIGN or bool(re.fullmatch(r"docs/adr/[^/]+[.]md", path))
    if role == "orchestrator":
        return path in PLANNING
    if role != "coder" or any(p in PROTECTED for p in parts):
        return False
    if parts[0] == "docs":
        return path == doc and bool(re.fullmatch(r"docs/features/[^/]+[.]md", path))
    if "docs" in parts or (
        len(parts) == 1 and parts[0].endswith((".md", ".rst", ".adoc"))
    ):
        return False
    return not any(
        p.endswith((".tf", ".tfvars", ".tf.json", ".pem", ".key", ".pfx", ".p12"))
        or re.match(
            r"^(deploy|release|dockerfile[.]prod|compose[.]prod|docker-compose[.]prod)([._-]|$)",
            p,
        )
        for p in parts
    )


def changes(role, repo, base, head, doc):
    if not all(re.fullmatch("[0-9a-f]{40}|[0-9a-f]{64}", oid) for oid in (base, head)):
        raise ValueError("Richiesti gli SHA completi della base e della PR")
    command = [
        "git",
        "-C",
        str(repo),
        "diff",
        "--no-relative",
        "--no-ext-diff",
        "--no-textconv",
        "--no-renames",
        "--ignore-submodules=none",
        "--raw",
        "-z",
        f"{base}...{head}",
        "--",
    ]
    entries = subprocess.check_output(command).decode("utf-8").split("\0")[:-1]
    if not entries or len(entries) % 2:
        raise ValueError("Diff vuoto o incompleto")
    denied = []
    for metadata, path in zip(entries[::2], entries[1::2]):
        before, after = metadata[1:].split()[:2]
        if not {before, after} <= {"000000", "100644", "100755"} or not allowed(
            role, path, doc
        ):
            denied.append(repr(path))
    if denied:
        raise ValueError("Fuori perimetro: " + ", ".join(denied))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    skills = modes.add_parser("catalog")
    skills.add_argument("role", choices=LOCK)
    skills.add_argument("folder", type=Path)
    diff = modes.add_parser("changes")
    diff.add_argument("role", choices=LOCK)
    diff.add_argument("repo", type=Path)
    diff.add_argument("base")
    diff.add_argument("head")
    diff.add_argument("--doc", default="")
    for action in ("surface", "tools"):
        sub = modes.add_parser(action)
        sub.add_argument("role", choices=LOCK)
        if action == "surface":
            sub.add_argument("snapshot", type=Path)
    args = parser.parse_args()
    try:
        if args.mode == "tools":
            print(json.dumps(sorted(tools_for(args.role))))
            return 0
        if args.mode == "surface":
            surface(args.role, json.loads(args.snapshot.read_text(encoding="utf-8")))
        elif args.mode == "catalog":
            catalog(args.role, args.folder)
        else:
            changes(args.role, args.repo, args.base, args.head, args.doc)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"STOP: {error}", file=sys.stderr)
        return 1
    print(f"OK: {args.mode} / {args.role}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
