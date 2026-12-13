# Deployment

Practical start-up, host and environment notes for the Tallymint backend. The app is a plain WSGI callable (`server.app:application`), not Flask, and the default database is single-node SQLite. See [CLOUD_ARCHITECTURE.md](../CLOUD_ARCHITECTURE.md) for the data model and limits.

## Choose a host

For a single-node pilot, run the existing Linux image with Docker Compose on a plain VPS (for example Hetzner) or on Fly.io; both start the same `linux/amd64` image unchanged. Use Cloudflare in front as CDN, DNS and TLS only, not as the compute host. Do not horizontally scale this SQLite deployment, and do not treat the experimental PostgreSQL adapter as a production multi-instance backend.

## Local development (Linux/macOS)

Run from the repository root.

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r server/requirements.txt
python server/app.py init
python server/app.py invite --days 14 --valid 7
gunicorn --bind 0.0.0.0:8000 --workers 2 --threads 2 --timeout 120 server.app:application
```

- `TALLY_ORIGIN` must match the public HTTPS origin; it is used in verification links and Stripe redirect URLs.
- `TALLY_DATA` defaults to `data/`; SQLite defaults to `data/tallymint.sqlite3`.
- The session cookie is `Secure`, so a full browser login needs HTTPS (or the loopback launcher described below).

## Local development (Windows)

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r server/requirements.txt
python server\app.py init
```

- gunicorn does not run natively on Windows (it depends on Unix-only modules). Use one of:
  - `python server/local_pilot.py` — loopback only. It opens `http://localhost:8765/app#register`, writes `pilot.sqlite3`, `mfa.key` and `admin-token.txt` under `.local-pilot`, and refuses non-loopback requests. Never expose it through a tunnel or public proxy.
  - Run gunicorn inside Docker or WSL using the Linux instructions above.
- `local_pilot.py` initializes its own database on start; `python server\app.py init` is for the gunicorn/Docker paths.

## Docker Compose (recommended for a pilot)

```sh
cp .env.example .env
# edit .env, then:
docker compose up -d --build
```

What runs:

- `app` — builds the image, runs `python server/app.py init` then gunicorn `server.app:application` on port 8000 (from the image `CMD`). Data is on the `tally_data` volume (`/data`).
- `backup` — the same image, waits for `app` to be healthy, then loops `python server/backup.py; sleep 86400` to write encrypted archives.
- `proxy` — `caddy:2` on ports 80/443, using the bundled `Caddyfile` for automatic TLS and reverse proxy to `app:8000`.

Required secrets in `.env`: `TALLY_DOMAIN`, `TALLY_ADMIN_TOKEN` and `TALLY_BACKUP_KEY` (base64 for 32 random bytes). Set SMTP while email verification is on (`TALLY_REQUIRE_EMAIL_VERIFICATION` defaults to 1 in Compose). Add `TALLY_MFA_KEY` for owner TOTP; it is forwarded by Compose but is not listed in `.env.example`.

Keep `data/` and backups on persistent volumes and never commit them. `.gitignore` already excludes `data/`, `.env*`, backups and recovery kits.

## Environment variables actually read by the code

Verified by grepping `os.environ` / `os.getenv` in `server/`. Defaults are the code defaults unless noted.

| Variable | Default | Purpose |
| --- | --- | --- |
| `TALLY_DB` | `data/tallymint.sqlite3` | SQLite file path (Docker sets `/data/tallymint.sqlite3`). |
| `TALLY_DATA` | `data` | Persistent directory for local images and backups. |
| `TALLY_ORIGIN` | empty | Public origin used in verification links and Stripe return URLs; strip trailing slash. |
| `TALLY_OPEN_SIGNUP` | `0` | `1` allows registration without an invite. |
| `TALLY_REQUIRE_EMAIL_VERIFICATION` | `0` (Compose: `1`) | `1` requires a verified email before writes and private images. |
| `TALLY_ADMIN_TOKEN` | empty | Bearer token for `/admin` and admin API; empty disables admin access. |
| `TALLY_MFA_KEY` | empty | Base64 32-byte AES key for owner TOTP secrets; missing key makes MFA fail closed. |
| `TALLY_SMTP_HOST` | empty | SMTP host; with `TALLY_SMTP_FROM`, enables email delivery. |
| `TALLY_SMTP_PORT` | `587` | SMTP port; `465` uses implicit TLS, otherwise STARTTLS when enabled. |
| `TALLY_SMTP_FROM` | empty | Verified sender address. |
| `TALLY_SMTP_USER` | empty | SMTP username; if set, the code logs in with the password. |
| `TALLY_SMTP_PASSWORD` | empty | SMTP password. |
| `TALLY_SMTP_STARTTLS` | `1` | `1` upgrades non-465 connections with STARTTLS. |
| `TALLY_S3_BUCKET` | empty | Private image bucket; empty stores images under `TALLY_DATA/images`. |
| `TALLY_S3_ENDPOINT` | empty | Custom S3-compatible endpoint; empty uses the AWS default. |
| `TALLY_S3_REGION` | `auto` | S3 region passed to boto3. |
| `TALLY_S3_ACCESS_KEY` | unset | S3 access key ID. |
| `TALLY_S3_SECRET_KEY` | unset | S3 secret access key. |
| `TALLY_ENABLE_STRIPE` | `0` | `1` enables Checkout, Portal and webhook routes. |
| `STRIPE_SECRET_KEY` | empty | Stripe API secret key. |
| `STRIPE_WEBHOOK_SECRET` | empty | Signing secret for `/api/webhooks/stripe`. |
| `STRIPE_PRICE_STARTER` | empty | Stripe price ID mapped to the `starter` plan. |
| `STRIPE_PRICE_PRO` | empty | Stripe price ID mapped to the `pro` plan. |
| `STRIPE_PRICE_BUSINESS` | empty | Stripe price ID mapped to the `business` plan. |
| `TALLY_POSTGRES_DSN` | unset | Presence switches the app to the experimental PostgreSQL runtime. |
| `TALLY_POSTGRES_EXPERIMENTAL` | unset | Must be `1` to activate the PostgreSQL runtime. |
| `TALLY_POSTGRES_SCHEMA` | `tallymint_runtime` | Allowlisted to `tallymint_runtime` or `tallymint_stage`. |

Read by the backup sidecar and migration script, not the API runtime:

- `TALLY_BACKUP_KEY` (required, base64 32 bytes), `TALLY_BACKUP_S3_BUCKET` (optional off-site upload), `TALLY_BACKUP_SSE` (optional server-side encryption header) — `server/backup.py`.
- `TALLY_MIGRATION_POSTGRES_DSN` — `server/migrate_postgres.py` rehearsal only; it never switches the live app.

## Cloudflare: what does and does not work

Cloudflare Workers with Python (Pyodide) is not a drop-in for this app:

- Workers run per-request in V8 isolates, not a long-lived WSGI process, so there is no gunicorn listener. An adaptor exists for WSGI/ASGI, but the app must still run request-scoped.
- The Worker filesystem is an ephemeral in-memory filesystem; data is lost when the isolate is destroyed. The SQLite file and local product images would not persist.
- Package support is pure Python plus PyEmscripten/Pyodide wheels. Whether `cryptography`, `psycopg` and `boto3` resolve cleanly should be verified against current Pyodide/Workers docs.
- Outbound sockets now exist in Python Workers (routed through a Node bridge, used for Hyperdrive/Postgres), but there is no persistent background loop; scheduled work uses Cron Triggers. Raw SMTP egress from Workers should be treated as unsupported — use an HTTP email API instead.

A real Workers port is a rewrite, not a deploy target: a Worker handler/adaptor replaces the WSGI server, SQLite becomes D1 or Durable Objects SQLite (or Postgres via Hyperdrive), local image files move to R2, SMTP becomes an HTTP email API, and the backup loop becomes Cron Triggers writing to R2.

Cloudflare Containers runs the existing `linux/amd64` Docker image in a full Linux environment, with a Worker routing HTTP to it. Outbound Internet can be enabled, and with it enabled non-HTTP connections on other ports reach the Internet directly, so outbound SMTP 587/465 and PostgreSQL can work — verify current platform limits and egress policy first. However, container local disk is ephemeral by default (a restart gets a fresh disk from the image), and containers start on demand and stop when idle (scale to zero). That does not suit a SQLite file, a local image volume or the long-running `backup` sleep loop; use R2/D1 or an external database, R2 for images, and an external scheduler or Cron for backups.

Verdict: keep the Docker/WSGI app on a plain VPS (for example Hetzner) with Compose, or on Fly.io; both run the existing image unchanged. Cloudflare is a good CDN/DNS/TLS front door in front of that origin (proxy plus Caddy), not the compute host.

## Project layout (server)

| Module | Responsibility |
| --- | --- |
| `settings.py` | Environment read once at import (DB, DATA, ORIGIN, validation regexes, plan and document limits). Tests patch these module attributes. |
| `database.py` | `now()`, `db()` connection context manager (SQLite or experimental PostgreSQL), `init()` schema, `audit()`. |
| `security.py` | `digest`/`derive`, `client_ip`, rate limiting, session cookie/auth/issue, file validation and document quota. |
| `mail.py` | SMTP delivery and verification-link construction; reads SMTP env at call time. |
| `storage.py` | Private image persistence to an S3-compatible bucket or local `TALLY_DATA/images`. |
| `billing.py` | Stripe Checkout/Portal requests and webhook processing. |
| `erasure.py` | Idempotent `finish_erasure` cleanup after a committed account-deletion job. |
| `identity.py` | Owner TOTP (via `TALLY_MFA_KEY`) and tenant-scoped staff credentials/sessions. |
| `commerce.py` | Operational ledger reads/writes with role filtering. |
| `objects.py` | Offline image enumeration and checksums for quotas and the restore drill. |
| `extensions.py` | Additive operational schema and shared handlers (recovery, commerce desk). |
| `app.py` | Response/file helpers, the WSGI router `application`, route handlers, compatibility re-exports (`init`, `db`, `auth`, ...), and the CLI (`init`, `invite`, `renew`, `retry-erasure`). |
| `postgres_runtime.py` | Experimental PostgreSQL compatibility layer. |
| `migrate_postgres.py` | One-way SQLite → PostgreSQL rehearsal into `tallymint_stage`. |

The email module is deliberately named `mail.py`, not `email.py`, so it does not shadow the standard-library `email` package used by `email.message.EmailMessage`.

## Verify before shipping

Run from the repository root:

```sh
python build.py
node test.cjs
node test-merchant.cjs
python -m compileall -q server
cd server && python -m unittest discover -v
```

Optional browser smoke test (needs Playwright for Python and installed Chrome): `python tests/merchant_smoke.py`.

## Related docs

- [CLOUD_ARCHITECTURE.md](../CLOUD_ARCHITECTURE.md) and [.env.example](../.env.example)
- [PILOT_WORKFLOWS.md](PILOT_WORKFLOWS.md) — pilot acceptance and pricing
- [COMMERCE.md](COMMERCE.md) — ledger semantics
- [IDENTITY.md](IDENTITY.md) — MFA and staff permissions
- [KEY_RECOVERY.md](KEY_RECOVERY.md) and [POSTGRES_RECOVERY.md](POSTGRES_RECOVERY.md) — recovery
- [PROMOTION.md](PROMOTION.md) — recruitment copy (Chinese)
