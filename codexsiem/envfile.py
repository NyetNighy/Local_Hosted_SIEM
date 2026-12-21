"""Load an optional local .env file without overriding the process environment."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Optional, Tuple


DEFAULT_ENV_PATH = Path(__file__).resolve().parent.parent / ".env"


def parse_env_line(line: str) -> Optional[Tuple[str, str]]:
    stripped = line.strip()
    if not stripped or stripped.startswith("#"):
        return None
    if stripped.startswith("export "):
        stripped = stripped[7:].strip()
    if "=" not in stripped:
        return None
    key, value = stripped.split("=", 1)
    key = key.strip()
    if not key:
        return None
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
        value = value[1:-1]
    return key, value


def load_local_env(path: Optional[Path] = None) -> bool:
    """Load KEY=VALUE pairs from a local .env file.

    Existing environment variables win, so exported values and test fixtures
    are never replaced by file contents. Missing files are ignored.
    """
    env_path = path or DEFAULT_ENV_PATH
    if not env_path.is_file():
        return False
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        parsed = parse_env_line(raw_line)
        if parsed is None:
            continue
        key, value = parsed
        os.environ.setdefault(key, value)
    return True
