import os
import subprocess
from pathlib import Path

from auth import hash_password, verify_password
from codexsiem.envfile import load_local_env, parse_env_line


ROOT = Path(__file__).resolve().parents[1]


def test_parse_env_line_skips_comments_and_blank_lines():
    assert parse_env_line("") is None
    assert parse_env_line("# SIEM_SESSION_SECRET=ignored") is None
    assert parse_env_line("SIEM_SESSION_SECRET=abc") == ("SIEM_SESSION_SECRET", "abc")
    assert parse_env_line('export SMTP_FROM="siem@example.com"') == ("SMTP_FROM", "siem@example.com")


def test_load_local_env_sets_missing_keys_only(tmp_path, monkeypatch):
    env_path = tmp_path / ".env"
    env_path.write_text(
        "SIEM_SESSION_SECRET=from-file\nSIEM_ADMIN_USERNAME=from-file\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("SIEM_SESSION_SECRET", "from-process")
    monkeypatch.delenv("SIEM_ADMIN_USERNAME", raising=False)

    assert load_local_env(env_path) is True
    assert os.environ["SIEM_SESSION_SECRET"] == "from-process"
    assert os.environ["SIEM_ADMIN_USERNAME"] == "from-file"


def test_load_local_env_missing_file_is_noop(tmp_path):
    assert load_local_env(tmp_path / ".env") is False


def test_dotenv_is_not_tracked_and_example_has_placeholders():
    tracked = subprocess.check_output(["git", "ls-files", ".env"], cwd=ROOT, text=True).strip()
    assert tracked == ""

    example = (ROOT / ".env.example").read_text(encoding="utf-8")
    assert "SIEM_SESSION_SECRET=replace-with-long-random-string" in example
    assert "SIEM_ADMIN_PASSWORD_HASH" in example
    assert "generate_local_secrets.py" in example
    gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
    assert ".env" in gitignore.splitlines()


def test_placeholder_session_secret_is_rejected(monkeypatch):
    import codexsiem.config as config

    monkeypatch.setattr(config, "SESSION_SECRET", "replace-with-long-random-string")
    monkeypatch.setattr(config, "ALLOW_INSECURE", False)
    try:
        config.validate_runtime_config()
    except SystemExit as exc:
        assert exc.code == 1
    else:
        raise AssertionError("placeholder SIEM_SESSION_SECRET should be rejected")


def test_generate_local_secrets_prints_usable_hash():
    result = subprocess.run(
        ["python3", str(ROOT / "scripts" / "generate_local_secrets.py")],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    values = {}
    password = ""
    lines = result.stdout.splitlines()
    for index, line in enumerate(lines):
        if line.startswith("SIEM_") and "=" in line:
            key, value = line.split("=", 1)
            values[key] = value
        if line.startswith("Admin password") and index + 1 < len(lines):
            password = lines[index + 1].strip()

    assert values["SIEM_SESSION_SECRET"]
    assert values["SIEM_SESSION_SECRET"] != "replace-with-long-random-string"
    assert values["SIEM_ADMIN_USERNAME"] == "admin"
    assert verify_password(password, values["SIEM_ADMIN_SALT"], values["SIEM_ADMIN_PASSWORD_HASH"])
    salt_hex, digest_hex = hash_password("another-password")
    assert salt_hex != values["SIEM_ADMIN_SALT"]
    assert digest_hex != values["SIEM_ADMIN_PASSWORD_HASH"]
