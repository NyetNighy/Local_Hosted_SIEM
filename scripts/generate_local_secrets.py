#!/usr/bin/env python3
"""Generate local CodexSIEM secrets for a gitignored .env file.

This script never writes secrets into git. By default it prints values for
manual copy. Pass --write to create a local .env from .env.example.
"""
from __future__ import annotations

import argparse
import secrets
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from auth import hash_password  # noqa: E402


PLACEHOLDER_SECRET = "replace-with-long-random-string"
EXAMPLE_PATH = ROOT / ".env.example"
ENV_PATH = ROOT / ".env"


def generate_session_secret() -> str:
    return secrets.token_urlsafe(48)


def generate_admin_credentials(username: str) -> tuple[str, str, str, str]:
    password = secrets.token_urlsafe(18)
    salt_hex, digest_hex = hash_password(password)
    return username, password, salt_hex, digest_hex


def env_has_placeholder_secret(path: Path) -> bool:
    if not path.is_file():
        return True
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped.startswith("SIEM_SESSION_SECRET="):
            value = stripped.split("=", 1)[1].strip().strip('"').strip("'")
            return value in {"", PLACEHOLDER_SECRET}
    return True


def render_env_file(
    session_secret: str,
    username: str,
    salt_hex: str,
    digest_hex: str,
) -> str:
    if EXAMPLE_PATH.is_file():
        lines = EXAMPLE_PATH.read_text(encoding="utf-8").splitlines()
    else:
        lines = [
            f"SIEM_SESSION_SECRET={PLACEHOLDER_SECRET}",
            "# SIEM_ADMIN_USERNAME=admin",
            "# SIEM_ADMIN_SALT=",
            "# SIEM_ADMIN_PASSWORD_HASH=",
        ]

    replacements = {
        "SIEM_SESSION_SECRET": session_secret,
        "SIEM_ADMIN_USERNAME": username,
        "SIEM_ADMIN_SALT": salt_hex,
        "SIEM_ADMIN_PASSWORD_HASH": digest_hex,
    }
    written_keys: set[str] = set()
    rendered: list[str] = []
    for line in lines:
        stripped = line.strip()
        candidate = stripped[1:].strip() if stripped.startswith("#") else stripped
        key = candidate.split("=", 1)[0].strip() if "=" in candidate else ""
        if key in replacements:
            rendered.append(f"{key}={replacements[key]}")
            written_keys.add(key)
        else:
            rendered.append(line)

    for key, value in replacements.items():
        if key not in written_keys:
            rendered.append(f"{key}={value}")
    return "\n".join(rendered) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate SIEM_SESSION_SECRET and hashed admin credentials for local use."
    )
    parser.add_argument(
        "--write",
        action="store_true",
        help="Create a gitignored .env file from .env.example using the generated values.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite an existing local .env when used with --write.",
    )
    parser.add_argument("--username", default="admin", help="Admin username to hash into .env.")
    args = parser.parse_args()

    if args.write and ENV_PATH.exists() and not args.force and not env_has_placeholder_secret(ENV_PATH):
        print(
            f"Refusing to overwrite existing {ENV_PATH}. Re-run with --write --force if needed.",
            file=sys.stderr,
        )
        return 1

    session_secret = generate_session_secret()
    username, password, salt_hex, digest_hex = generate_admin_credentials(args.username)

    print("Generated local secrets. Keep them out of git.")
    print(f"SIEM_SESSION_SECRET={session_secret}")
    print(f"SIEM_ADMIN_USERNAME={username}")
    print(f"SIEM_ADMIN_SALT={salt_hex}")
    print(f"SIEM_ADMIN_PASSWORD_HASH={digest_hex}")
    print("Admin password (store in a password manager; it is not written to .env):")
    print(password)
    print()
    print("Manual alternative:")
    print('  python -c "import secrets; print(secrets.token_urlsafe(48))"')
    print("  python -c \"from auth import hash_password; print(hash_password('choose-a-strong-password'))\"")

    if not args.write:
        print()
        print("Copy .env.example to .env and paste the generated values, or rerun with --write.")
        return 0

    ENV_PATH.write_text(
        render_env_file(session_secret, username, salt_hex, digest_hex),
        encoding="utf-8",
    )
    print(f"Wrote {ENV_PATH} (gitignored).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
