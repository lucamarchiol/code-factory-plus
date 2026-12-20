"""CF planning MCP only. No fallback to a legacy service or to execution."""

import os
import re
import socket
import sys
from pathlib import Path

if __name__ == "__main__":
    p = Path("/opt/cf/planning").resolve(strict=True)
    script = Path(__file__).resolve(strict=True)
    if (
        not sys.flags.isolated
        or os.getuid() != 1004
        or socket.gethostname().split(".")[0] != "hermes-100"
        or len(sys.argv) != 3
        or sys.argv[1] not in ("product-architect", "technical-lead")
        or p.parent != Path("/opt/cf/releases")
        or not re.fullmatch("[0-9a-f]{40}", p.name)
        or sys.argv[2] != "build-" + p.name
        or script != p / "live/native_entry.py"
        or any(
            x.stat().st_uid or x.stat().st_mode & 0o022
            for x in (script, *script.parents)
        )
    ):
        raise SystemExit("wrong planning release, host or role")
    os.umask(0o077)
    sys.path.insert(0, str(p))
    from live.control import serve

    serve(sys.argv[1])
