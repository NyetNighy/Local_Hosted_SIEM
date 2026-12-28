#!/usr/bin/env python3
"""Start CodexSIEM with uvicorn.

Usage:
  cp .env.example .env
  python scripts/generate_local_secrets.py --write
  python run_server.py --host 0.0.0.0 --port 8000

See docs/local-setup.md for SIEM_SESSION_SECRET and admin credential generation.
"""
from __future__ import annotations

import argparse
import os
import py_compile
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent

_BOOTSTRAP_REPAIR_SCRIPT = '''"""Bootstrap repair for CodexSIEM startup wrappers."""
from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPAIR_TARGETS = ("app.py", "main.py", "run_server.py", "startup_launcher.py", "scripts/run_server.py")


def main() -> int:
    parser = argparse.ArgumentParser(description="Bootstrap repair for CodexSIEM startup wrappers.")
    parser.add_argument("--include-application", action="store_true")
    include_application = parser.parse_args().include_application
    targets = list(REPAIR_TARGETS)
    if include_application:
        targets.append("application.py")
    result = subprocess.run(("git", "checkout", "--", *targets), cwd=ROOT)
    if result.returncode != 0:
        print("Bootstrap repair failed. Restore files from git manually.")
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
'''


def _try_compile(path: Path) -> bool:
    try:
        py_compile.compile(str(path), doraise=True)
        return True
    except py_compile.PyCompileError as exc:
        print(f"Warning: {path.name} is not parseable: {exc.msg}", file=sys.stderr)
        return False


def _ensure_repair_script_usable() -> bool:
    repair_path = ROOT / "scripts" / "repair_entrypoints.py"
    if _try_compile(repair_path):
        return True
    print("Repair script is corrupted; writing bootstrap repair implementation.", file=sys.stderr)
    repair_path.write_text(_BOOTSTRAP_REPAIR_SCRIPT, encoding="utf-8")
    return _try_compile(repair_path)


def _run_repair(include_application: bool) -> int:
    if not _ensure_repair_script_usable():
        return 1
    repair_cmd = [sys.executable, str(ROOT / "scripts" / "repair_entrypoints.py")]
    if include_application:
        repair_cmd.append("--include-application")
    return subprocess.call(repair_cmd, cwd=ROOT)


def main() -> int:
    parser = argparse.ArgumentParser(description="Start CodexSIEM")
    parser.add_argument("--host", default=os.getenv("SIEM_HOST", "0.0.0.0"))
    parser.add_argument("--port", type=int, default=int(os.getenv("SIEM_PORT", "8000")))
    parser.add_argument("--reload", action="store_true")
    parser.add_argument(
        "--auto-recover",
        action="store_true",
        help="Repair startup wrappers from local templates before starting.",
    )
    args = parser.parse_args()

    if args.auto_recover:
        repair_status = _run_repair(include_application=True)
        if repair_status != 0:
            print("Auto-recover failed before startup.", file=sys.stderr)
            return repair_status

    try:
        import uvicorn
    except ImportError:
        print("uvicorn is required. Install with: pip install -r requirements.txt", file=sys.stderr)
        return 1

    uvicorn.run("application:app", host=args.host, port=args.port, reload=args.reload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
