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


def catalog(role, folder):
    expected = LOCK[role]
    if folder.is_symlink() or {p.name for p in folder.iterdir()} != set(expected):
        raise ValueError(
            f"Catalogo inatteso per {role}: richieste {', '.join(expected)}"
        )
    for name, fingerprint in expected.items():
        skill = folder / name
        if (
            skill.is_symlink()
            or not (skill / "SKILL.md").is_file()
            or digest(skill) != fingerprint
        ):
            raise ValueError(f"Contenuto non approvato: {role}/{name}")


def allowed(role, path, scope, doc):
    parts = path.casefold().split("/")
    if any(
        p in RESERVED or p in {"", ".", ".."} or p.startswith(".env") for p in parts
    ):
        return False
    if "\\" in path or not path.isprintable():
        return False
    if role == "software-architect":
        return path in DESIGN or bool(re.fullmatch(r"docs/adr/[^/]+[.]md", path))
    if role == "orchestrator":
        return path in PLANNING
    if role != "coder" or parts[0] == "profiles":
        return False
    if any(p in {"agents.md", "agents.override.md", ".gitignore"} for p in parts):
        return False
    if parts[0] == "docs":
        return path == doc and bool(re.fullmatch(r"docs/features/[^/]+[.]md", path))
    return parts[0] not in {"readme.md", "glossary.md"} and path in scope


def changes(role, repo, base, head, scope, doc):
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
            role, path, scope, doc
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
    diff.add_argument("--allow", action="append", default=[])
    diff.add_argument("--doc", default="")
    args = parser.parse_args()
    try:
        if args.mode == "catalog":
            catalog(args.role, args.folder)
        else:
            changes(
                args.role, args.repo, args.base, args.head, set(args.allow), args.doc
            )
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"STOP: {error}", file=sys.stderr)
        return 1
    print(f"OK: {args.mode} / {args.role}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
