# Local setup and secrets

CodexSIEM does not ship a committed `.env` file. Create secrets on the machine that runs the app, then keep them in a gitignored `.env` or in the process environment.

## 1. Create a local `.env`

```bash
cp .env.example .env
python scripts/generate_local_secrets.py --write
```

`generate_local_secrets.py --write` fills `SIEM_SESSION_SECRET` plus hashed admin credentials. It prints the admin password once. Store that password in a password manager. The plaintext password is not written to `.env`.

If `.env` already exists and still contains the `.env.example` placeholder secret, `--write` fills in generated values. If `.env` already has a real secret, the script refuses to overwrite it unless you pass `--force`.

The app loads `.env` automatically at startup. Values already exported in the shell take priority over the file.

## 2. Generate `SIEM_SESSION_SECRET`

Use a long random value. Do not reuse the placeholder from `.env.example`.

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Put the result in `.env`:

```bash
SIEM_SESSION_SECRET=<paste-generated-value>
```

Or export it for the current shell:

```bash
export SIEM_SESSION_SECRET=$(python -c "import secrets; print(secrets.token_urlsafe(48))")
```

Startup refuses the insecure default secret unless `SIEM_ALLOW_INSECURE=true` is set for a local demo.

## 3. Generate admin credentials

There are two supported local options.

### Option A: first-run `/setup` page

Leave `SIEM_ADMIN_SALT` and `SIEM_ADMIN_PASSWORD_HASH` unset. Start the app, open `http://localhost:8000`, and create the Admin account on `/setup`.

### Option B: hashed credentials in `.env`

Generate a salt and hash from a password you choose:

```bash
python - <<'PY'
from getpass import getpass
from auth import hash_password

password = getpass("Admin password: ")
salt_hex, digest_hex = hash_password(password)
print(f"SIEM_ADMIN_USERNAME=admin")
print(f"SIEM_ADMIN_SALT={salt_hex}")
print(f"SIEM_ADMIN_PASSWORD_HASH={digest_hex}")
PY
```

Add those three lines to `.env`. On first start with an empty user table, CodexSIEM creates the admin from those hashed values.

You can also run:

```bash
python scripts/generate_local_secrets.py
```

That prints a session secret, hashed admin credentials, and a generated admin password.

## 4. Start the app

```bash
python run_server.py --host 0.0.0.0 --port 8000
```

Alternative entrypoints:

```bash
python scripts/run_server.py --host 0.0.0.0 --port 8000
uvicorn main:app --host 0.0.0.0 --port 8000
```

Open **http://localhost:8000**.

## 5. Keep secrets out of git

- `.env` is gitignored. Do not force-add it.
- Commit only `.env.example`, which contains placeholders.
- If a real `.env` was ever committed, treat those values as exposed and generate new local secrets.
