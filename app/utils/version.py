from __future__ import annotations
import os
import subprocess
from datetime import datetime, timezone

STARTED_AT = datetime.now(timezone.utc)

def git_rev() -> str:
    try:
        out = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd="/opt/vpnbot")
        return out.decode().strip()
    except Exception:
        return "no-git"

def runtime_info() -> str:
    return f"started_at_utc={STARTED_AT.isoformat()} pid={os.getpid()} rev={git_rev()}"
