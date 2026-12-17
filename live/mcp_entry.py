"""Stable MCP entry, atomically selected immutable release."""

import sys
from pathlib import Path

if __name__ == "__main__":
    p = Path("/opt/code-factory-v2/current").resolve(strict=True)
    if (
        p.parent != Path("/opt/code-factory-v2/releases")
        or p.stat().st_uid
        or p.stat().st_mode & 0o022
        or not sys.flags.isolated
    ):
        raise SystemExit("release")
    sys.path.insert(0, str(p))
    if sys.argv[1] in ("software-architect", "orchestrator"):
        from live.control import main
    else:
        from live.execution_control import main

    main()
