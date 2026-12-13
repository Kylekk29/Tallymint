# Tallymint Cloud · IG 小店管家

Shared-account inventory, orders, shipping and cashbook web application for independent Instagram merchants. The hosted HTTPS application is the canonical client across browser, installable PWA and Windows launcher.

## Start
- Read CLOUD_ARCHITECTURE.md and .env.example.
- Set a real domain, random admin token and backup encryption key. Configure SMTP for email verification, then start Docker Compose.
- Visit /admin to invite merchants. Confirm payment outside the app (FPS/bank transfer, etc.), then grant an account directly or generate an account-bound single-use renewal code.
- Stripe is retained but disabled by default. No Stripe account is required for manual billing.

## Deployment and code layout
See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for host choice, local and Docker start commands, verified environment variables, Cloudflare limits and a module map. The backend splits into settings, database, security, mail, storage, billing, erasure, identity, commerce, objects, extensions and app (WSGI router plus CLI), with experimental postgres_runtime and migrate_postgres modules; it is plain WSGI (`server.app:application`), not Flask.

## Build and verify
Run python build.py, node test.cjs (Node 22+) and python -m unittest discover -s server -p 'test_*.py'. For Windows, copy `desktop/Tallymint.ini.example` to `Tallymint.ini` beside the EXE and set `Server=https://your-domain/app`. The EXE opens the hosted app in the default browser; it is not a native offline executable. Install mobile PWA through the browser. Do not deploy static web files alone; use the API and persistent database.

## Security and limits
Shop records are encrypted on the client with a password-derived AES-GCM key and synchronized using revision checks. Product images are private and locally cached with encryption. The server receives the login password over HTTPS for authentication; this is not zero-knowledge protection. No recovery of forgotten encryption passwords. Do not commit .env, signing keys, backups or merchant records. Product/order count limits are client-side, while access expiry is enforced by the server. Pilot database is single-node SQLite. Browser integration, restore drills, independent security review and privacy compliance are required before live sales.

The legacy License-Desk and keys.py are retained for old offline builds; cloud codes are issued by the server, not the legacy signing tool. See CLOUD_ARCHITECTURE.md for limitations.

## Sync integrity
Operation receipts bind the exact request to its committed revision. Replays never claim a later writer's revision; reused IDs with different content or legacy unverifiable receipts return a conflict. SQLite adds receipt columns at startup without rewriting merchant ciphertext. Sync and password changes recheck sessions within their write transaction. See CLOUD_ARCHITECTURE.md.

## Device management
In 店舖設定 → 登入裝置管理, merchants can view active sessions, revoke another session or revoke all other sessions. Session IDs are separate from bearer-cookie hashes; existing sessions are migrated in place. Device names are approximate browser labels, not verified hardware identities. Revocation blocks subsequent authenticated requests, not already-downloaded files.

## Recovery safety
Stop both the app and scheduled backup writer before restoring. New archives omit active sessions and pending verification tokens; restore also strips them from older archives and checks SQLite integrity. All devices must sign in again. Reconcile billing, redeemed codes, deletions and image objects against the recovery point before reopening access.

## Server-enforced storage allowance
Trial/free 4 MiB, Starter 16 MiB, Pro 32 MiB, Business 90 MiB of base64-encoded encrypted document. The API enforces this at registration, sync and password rotation; a downgraded existing document may remain the same encoded size or shrink until within the allowance. This is a provisional technical storage policy, not a final price plan. Product/order counts remain client-side; image storage is not included.

## PostgreSQL staging rehearsal (not a live backend)
Install server/requirements.txt, take a verified SQLite snapshot, and supply TALLY_MIGRATION_POSTGRES_DSN through the environment or secret manager for a dedicated disposable PostgreSQL database. Run `python server/migrate_postgres.py /path/to/snapshot.sqlite3 --rehearse`. The migration creates the new tallymint_stage schema, copies encrypted records, verifies row counts and ordered checksums, and rolls back on error. It refuses an existing staging schema and omits active sessions, email tokens and rate counters. The default app and Compose use SQLite; do not point production traffic at the staging schema. See CLOUD_ARCHITECTURE.md.

## Experimental PostgreSQL API runtime
For a disposable test environment only, set TALLY_POSTGRES_DSN and TALLY_POSTGRES_EXPERIMENTAL=1; run `python server/app.py init` and the existing API. The default schema is tallymint_runtime; choose TALLY_POSTGRES_SCHEMA=tallymint_stage explicitly to test a migrated snapshot. Missing/invalid settings fail closed rather than falling back to SQLite. Existing Compose remains SQLite by default. SQLite backup/restore refuses PostgreSQL mode; no production PostgreSQL backup or cutover is implemented. Do not run live merchant traffic on this experimental adapter.


## PostgreSQL recovery and transaction boundaries
See [the isolated database recovery drill](docs/POSTGRES_RECOVERY.md) and [owner key recovery design](docs/KEY_RECOVERY.md). The experimental runtime opens a connection per context. Writers start READ COMMITTED, take the shared transaction advisory lock before mutating rows, then commit or roll back. Connect, lock, statement and idle transaction limits are 10, 15, 60 and 30 seconds respectively. No automatic replay after failures. Check the original operation receipt and revision before retrying a sync, and reconcile any external effects separately. Tenant locking and automatic production failover remain open.

## Merchant pilot

Run the current server initialization before opening traffic. The additive operations schema v1 supports SQLite and experimental PostgreSQL. Read [pilot acceptance and provisional pricing](docs/PILOT_WORKFLOWS.md), [ledger semantics](docs/COMMERCE.md), [MFA and employee permissions](docs/IDENTITY.md) and [recovery limitations](docs/KEY_RECOVERY.md). Set an independent TALLY_MFA_KEY in the environment for owner TOTP. Build clients with python build.py. Test with node test.cjs, node test-merchant.cjs and python -m unittest discover -s server.

The ledger is online only. Merchant aliases, inventory, prices, references and transactions in it are server-readable. Legacy private documents remain encrypted. An explicit stock import freezes legacy sync and revokes public links. Review physical counts, resolve drafts and holds, and export first. Keep the legacy history. Separate operational exports are readable JSON. Never commit them or recovery kits.

## Local synthetic pilot

From the repository root, install the server requirements in an isolated Python environment, run `python build.py`, then `python server/local_pilot.py`. Open http://localhost:8765/app#register in Chrome. Use only fictional data and a unique test password. The loopback launcher accepts local registration without an invitation for 14 days of free trial access, with no email delivery, external payments or remote storage. It ignores inherited TALLY and Stripe settings. Local SQLite and generated key files are under .local-pilot. For /admin use the private local admin-token.txt there. Never expose this launcher via a tunnel or public proxy. Stop with Ctrl+C when running in the foreground.

Cloud registration remains invitation-based by default. Rebuild all clients before upgrading. Older clients must refresh before image upload, account deletion and recovery setup because those actions now require expected_shop. To run the optional browser smoke test use Playwright for Python and installed Chrome with `python tests/merchant_smoke.py`.
