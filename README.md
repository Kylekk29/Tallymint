# Tallymint Cloud · IG 小店管家

Shared-account inventory, orders, shipping and cashbook web application for independent Instagram merchants. The hosted HTTPS application is the canonical client across browser, installable PWA and Windows launcher.

## Development handoff
Read [HANDOFF.md](HANDOFF.md) for the current product direction, launch commands, architecture, test status and next development priorities. Use main as the canonical branch.

## Start
- Read CLOUD_ARCHITECTURE.md and .env.example.
- Set a real domain, random admin token and backup encryption key. Configure SMTP for email verification, then start Docker Compose.
- Visit /admin to invite merchants. Confirm payment outside the app (FPS/bank transfer, etc.), then grant an account directly or generate an account-bound single-use renewal code.
- Stripe is retained but disabled by default. No Stripe account is required for manual billing.

## Run locally (Windows, macOS, Linux) or in private Codespaces

From the project root:
```bash
python -m pip install -r server/requirements.txt
python main.py
```
The launcher builds the web assets and starts the complete development API. On a local computer, open exactly https://localhost:8000. A short-lived self-signed certificate is generated for loopback only; your browser may display a certificate warning. Never accept unrelated certificate warnings. Local test data is stored in the Git-ignored .tallymint-local directory and survives restart. Use `python main.py --temporary` for disposable data, or `python main.py --port 8443` to change the port. Before first setup, a temporary admin password is printed in the terminal. Sign in at /admin → 安全設定 to set a persistent password (12–200 characters); subsequent local launches do not print it. Changing it revokes all admin sessions and disables bootstrap login and legacy bearer authorization. Stop the local server and run `python main.py --reset-admin-password` for interactive offline recovery without changing merchant data. Test verification and reset emails are printed, not delivered. Stop with Ctrl+C.

In Codespaces the same command detects the forwarded HTTPS hostname and uses disposable data. Keep the port Private and open the exact printed URL. The known Codespaces loopback Origin rewrite is handled only in its private preview middleware; other origins remain rejected. Local HTTPS and production retain exact Origin verification.

This development launcher binds only to loopback, clears inherited production settings, disables Stripe, and uses local SQLite and simulated mail. It is not a public deployment method. Use synthetic records only. For a real deployment, use the documented Docker Compose and HTTPS configuration with actual SMTP and backups. The old `python server/preview.py` remains a compatible development entry point (without auto-build).

## Build and verify
Run python build.py, node test.cjs (Node 22+) and python -m unittest discover -s server -p 'test_*.py'. For Windows, copy `desktop/Tallymint.ini.example` to `Tallymint.ini` beside the EXE and set `Server=https://your-domain/app`. The EXE opens the hosted app in the default browser; it is not a native offline executable. Install mobile PWA through the browser. Do not deploy static web files alone; use the API and persistent database.

## Security and limits
Two document formats currently coexist. Legacy Tallymint-1 records use client-side password-derived AES-GCM encryption; forgotten legacy encryption passwords cannot be recovered. Managed Tallymint-2 records use server-managed documents, with login passwords for authentication only; verified-email password reset preserves the business data. Neither format is a zero-knowledge service. Managed signup is gated by TALLY_ACCOUNT_V2 and requires verified email. Keep it disabled for production until launch gates pass. Product images are private; access expiry and managed document quotas and integrity checks are server-enforced. Legacy product/order counts remain client-side. Do not commit .env, signing keys, backups or merchant records. SQLite remains the default; independent security review, staging recovery drills and privacy compliance are required before live sales.

The legacy License-Desk and keys.py are retained for old offline builds; cloud codes are issued by the server, not the legacy signing tool. See CLOUD_ARCHITECTURE.md for limitations.

## Daily merchant workflow
營運總覽 → 今日工作台 shows Hong Kong day cash movements, active/expiring reservations, paid shipping/pickup queues and a read-only order-to-cashbook consistency check (not bank reconciliation). The first-order checklist derives progress from the actual shop records. 合併執貨清單 groups paid unfulfilled order lines by historical SKU and variant and exports CSV without customer addresses, names, payment account numbers or costs. No automatic state changes or telemetry are introduced by these views. Exports of shop documents include image references, not separate cloud image binaries; unsynced drafts are separate.
 
## Sync integrity
Operation receipts bind the exact request to its committed revision. Replays never claim a later writer's revision; reused IDs with different content or legacy unverifiable receipts return a conflict. SQLite adds receipt columns at startup without rewriting merchant ciphertext. Sync and password changes recheck sessions within their write transaction. See CLOUD_ARCHITECTURE.md.

## Device management
In 店舖設定 → 登入裝置管理, merchants can view active sessions, revoke another session or revoke all other sessions. Session IDs are separate from bearer-cookie hashes; existing sessions are migrated in place. Device names are approximate browser labels, not verified hardware identities. Revocation blocks subsequent authenticated requests, not already-downloaded files.

## Platform admin console
The responsive console separates merchant overview, manual subscription grants, invites, audit and security. Counts are based on at most 1,000 loaded merchants and active authorizations are not verified revenue. The deployment token remains required as an initial bootstrap and session signing secret; once a custom password is set it cannot log in or authorize a bearer request. Existing integrations using the legacy bearer must migrate before setting a custom password. Password changes are transactional and require the current password plus an authenticated cookie session. The single administrator model is not yet named accounts or MFA.
 
## Recovery safety
Stop both the app and scheduled backup writer before restoring. New archives omit active sessions and pending verification tokens; restore also strips them from older archives and checks SQLite integrity. All devices must sign in again. Admin credential hashes are omitted from backups and stripped on restore/migration. Before starting a restored production deployment, replace TALLY_ADMIN_TOKEN with a newly generated secret and set a new custom password from the private management console; never reuse the old bootstrap. Reconcile billing, redeemed codes, deletions and image objects against the recovery point before reopening access.

## Server-enforced storage allowance
Trial/free 4 MiB, Starter 16 MiB, Pro 32 MiB, Business 90 MiB of encoded document (legacy encrypted blob or managed JSON). The API enforces this at registration, sync and applicable password rotation; a downgraded existing document may remain the same encoded size or shrink until within the allowance. Managed trial permits 500 variants and unlimited orders within its document limit; managed updates also enforce applicable item and order serial limits. Legacy product/order counts remain client-side. Image storage is separate: provisional limits are 128 MiB/1,000 objects for trial/free, 512 MiB/3,000 for Starter, 2 GiB/10,000 for Pro and 5 GiB/30,000 for Business. Existing images count toward the limits, identical content is deduplicated, and downgrades do not delete existing data. Merchants can inspect current use in 店舖設定 → 查看雲端圖片用量. These are technical limits, not final public plan promises. Image usage currently scans the tenant's storage prefix, not a scalable metering ledger.

## PostgreSQL staging rehearsal (not a live backend)
Install server/requirements.txt, take a verified SQLite snapshot, and supply TALLY_MIGRATION_POSTGRES_DSN through the environment or secret manager for a dedicated disposable PostgreSQL database. Run `python server/migrate_postgres.py /path/to/snapshot.sqlite3 --rehearse`. The migration creates the new tallymint_stage schema, copies encrypted records, verifies row counts and ordered checksums, and rolls back on error. It refuses an existing staging schema and omits active sessions, email tokens and rate counters. The default app and Compose use SQLite; do not point production traffic at the staging schema. See CLOUD_ARCHITECTURE.md.

## Experimental PostgreSQL API runtime
For a disposable test environment only, set TALLY_POSTGRES_DSN and TALLY_POSTGRES_EXPERIMENTAL=1; run `python server/app.py init` and the existing API. The default schema is tallymint_runtime; choose TALLY_POSTGRES_SCHEMA=tallymint_stage explicitly to test a migrated snapshot. Missing/invalid settings fail closed rather than falling back to SQLite. Existing Compose remains SQLite by default. SQLite backup/restore refuses PostgreSQL mode; no production PostgreSQL backup or cutover is implemented. Do not run live merchant traffic on this experimental adapter.


## PostgreSQL recovery and transaction boundaries
See [the isolated database recovery drill](docs/POSTGRES_RECOVERY.md) and [owner key recovery design](docs/KEY_RECOVERY.md). The experimental runtime opens a connection per context. Writers start READ COMMITTED, take the shared transaction advisory lock before mutating rows, then commit or roll back. Connect, lock, statement and idle transaction limits are 10, 15, 60 and 30 seconds respectively. No automatic replay after failures. Check the original operation receipt and revision before retrying a sync, and reconcile any external effects separately. Tenant locking and automatic production failover remain open.
