# Tallymint Cloud · IG 小店管家

**Start here:** [Current overview](docs/PROJECT_CONSOLIDATED_SUMMARY.md) · [documentation index](docs/README.md) · [Tracker](docs/COMMERCIAL_DEVELOPMENT_TRACKER.md) · [latest handoff](HANDOFF.md). Requirements: [Master Plan](Tallymint_Commercial_Master_Plan_v2.1_P0-P2.md). Owner decisions: [R01](Tallymint_Product_Owner_Decisions_R01.md), [R02](Tallymint_Product_Owner_Decisions_R02.md), [R03](Tallymint_Product_Owner_Decisions_R03.md), [R04](Tallymint_Product_Owner_Decisions_R04.md); execution prompt [v3.1](Tallymint_Full_Product_Refinement_Master_Prompt_v3.1.md). Production remains **NO-GO**. The [P0 acceptance report](docs/P0_COMMERCIAL_ACCEPTANCE_REPORT.md) is a `6a88905` historical snapshot, not current status.

Shop inventory, orders, shipping and cashbook web application for independent Instagram merchants. The hosted HTTPS application is the canonical client across browser, installable PWA and Windows launcher.

## Documentation

V2 pilot (fictional data only): `python main.py --experience-v2` enables staff handoffs and opt-in read-only public catalogues in a disposable private preview. Both production flags default to off. Catalogue links expire in seven days, can be revoked, are rotated on republish and are excluded from restored backups. See [V2 pilot guide](docs/V2_PILOT_GUIDE.md).

**Active development queue:** [Product Experience V2 roadmap](docs/PRODUCT_EXPERIENCE_V2_ROADMAP.md). The legacy tracker is retained as evidence and a source of unresolved risks; it is not the primary development queue.

[docs/README.md](docs/README.md) is the complete index; the table below lists selective starting points.

| Reader | Start here |
| --- | --- |
| New reader | [Current overview](docs/PROJECT_CONSOLIDATED_SUMMARY.md), then [documentation index](docs/README.md) and [Tracker](docs/COMMERCIAL_DEVELOPMENT_TRACKER.md) |
| Merchant or pilot tester | [Merchant guide](docs/MERCHANT-GUIDE.md) for registration, first order, staff and renewal |
| Email operator | [Email guide](docs/EMAIL-GUIDE.html) for webmail, SMTP, account messages and delivery testing |
| VPS operator | [VPS runbook](docs/VPS.md) for setup, launch checks, monitoring, backup and recovery |
| Developer | [AGENTS](AGENTS.md), [Cloud architecture](CLOUD_ARCHITECTURE.md), [UI/UX standard](docs/UI_UX_DESIGN_STANDARD.md), then [latest handoff](HANDOFF.md); the release gate is [V1 acceptance](docs/V1_RELEASE_ACCEPTANCE.md) |
| Pilot owner | [Pilot notes](PILOT.md) and [commercial master plan](Tallymint_Commercial_Master_Plan_v2.1_P0-P2.md) |
| Release reviewer | [Commercial engineering tracker](docs/COMMERCIAL_DEVELOPMENT_TRACKER.md), [acceptance gates](docs/V1_RELEASE_ACCEPTANCE.md), [test evidence](docs/TEST_REPORT.md) and [changelog](docs/CHANGELOG.md) |

## Start
- Follow the [VPS deployment and release checks](docs/VPS.md). The default Compose stack binds HTTP to 127.0.0.1:5555 for host Nginx. Supply HTTPS, SMTP, independent admin, MFA and backup secrets.
- Normal sign-in and registration use the standalone `/login` and `/register` pages. Unauthenticated `/app` and `/shop/<slug>` visits redirect to `/login`. The old auth modal and legacy encrypted-account compatibility login UI were removed by owner direction; legacy Tallymint-1 encrypted data is not deleted and remains handled by existing server/backup-import compatibility.
- The example environment selects public managed registration. Policy `2026-12-15.1` gives new public accounts 14 days from registration. Email verification is now deferred and non-blocking under the owner's 2026-12-17 direction: a new owner can log in, add products, place orders and change the login email while unverified, with a persistent reminder and resend/change links until confirmed. The open public registration page does not display a trial-length promise. Existing shops retain their stored deadlines, including legacy 60-day trials. Under R04, each new owner chooses an explicit unique login name; public shop display names may repeat and are never used as the account identity. Existing login names and shop URLs remain unchanged. On SQLite, verification claims one public trial per mailbox every 365 days. A keyed fingerprint survives account deletion. Keep `TALLY_MFA_KEY` stable. Set `TALLY_OPEN_SIGNUP=0` to require a single-use invitation from `/admin`. Each account has a separate rate-limit bucket for each named action (default 10 attempts per 15 minutes; `TALLY_ACCOUNT_ACTION_LIMIT` overrides the limit for deployments). Existing IP and password-reset limits remain in force.
- The manual Billing Centre lets verified owners obtain a server quote, upload proof of an external FPS or bank transfer, track review and view the receipt. An authorized platform administrator confirms actual receipt of funds before approval updates the entitlement. HK$68 is an unapproved test price (`pricing_approved=false`), payment instructions are unconfigured by default, and Stripe stays off.
- Coupon codes apply to a quote. Service redemption codes grant an entitlement. One-time subscription codes can be shop-bound or generic. Referral codes record attribution when enabled. See the [merchant guide](docs/MERCHANT-GUIDE.md) for the corresponding screens.
- The hosted `/demo` uses fictional data in a separate SQLite database. Committed changes survive page reload and a server restart on the same data volume until the 24-hour session expires. The reset action restores only the current demo session.

Managed SQLite owners can independently opt into Tallymint promotions and product updates at registration or later in shop settings. Both default to off. The owner's GET and PUT /api/email/preferences use boolean marketing_email and update_email fields. No campaign sender is enabled. Account verification and password reset are independent of these choices. Restores reset optional email preferences to off.

## Run locally (Windows, macOS, Linux) or in private Codespaces

From the project root:
```bash
python -m pip install -r server/requirements.txt
python main.py
```
The launcher builds the web assets and starts the complete development API. With no explicit transport setting, environment override, Codespaces marker or `.env` transport preference, `python main.py` now defaults to direct **plain HTTP** development at `http://localhost:8000` (fictional data only). It does not start a Python HTTPS server; production TLS is terminated by Nginx. `--plain-http` remains an explicit equivalent, `--https` opts into local TLS, and `--http --origin ...` keeps the private HTTP upstream mode for an Nginx-terminated preview. The development launcher is not the production server. Local test data is stored in the Git-ignored .tallymint-local directory and survives restart. Use `python main.py --temporary` for disposable data, or `python main.py --port 8443` to change the port. Before first setup, a temporary admin password is printed in the terminal. Sign in at /admin → 安全設定 to set a persistent password (12–200 characters); subsequent local launches do not print it. Changing it revokes all admin sessions and disables bootstrap login and legacy bearer authorization. Stop the local server and run `python main.py --reset-admin-password` for interactive offline recovery without changing merchant data. Test verification and reset emails are printed, not delivered. Stop with Ctrl+C.

If the Git-ignored project `.env` contains complete `TALLY_SMTP_*` settings, `python main.py` now uses that configured SMTP for account emails (for example Resend) and prints only a non-secret delivery-mode line. Without complete SMTP settings it falls back to `[LOCAL EMAIL PREVIEW — NOT SENT]` output in the server log. Local runs remain fictional-data only and are not a production deployment.

In Codespaces the same command detects the forwarded HTTPS hostname and uses disposable data. Keep the port Private and open the exact printed URL. The known Codespaces loopback Origin rewrite is handled only in its private preview middleware; other origins remain rejected. Local and production requests use the server-side trusted origin matcher.
Write requests accept the configured `TALLY_ORIGIN` plus exact `127.0.0.1`, `localhost` and `tallymint.shop` origins over either HTTP or HTTPS, with any valid port. Use comma-separated `TALLY_ALLOWED_ORIGINS` for extra exact HTTPS origins. Wildcards, paths, credentials, malformed ports and non-trusted HTTP domains are rejected. The trusted names above are the deliberate standard for both local and production origin checks; they do not disable authentication, secure cookies, CSRF checks or tenant/role enforcement.

To test on another device on a trusted private network, run `python main.py --host 0.0.0.0 --lan-ip 192.168.1.20 --temporary` (replace the example IP with your computer's LAN IPv4 address). Open exactly the printed HTTPS IP URL on both devices. The temporary certificate includes that IP, and the API checks the Origin against the trusted/configured list. The LAN IP is accepted through `TALLY_ORIGIN`; the default remains loopback. Do not expose this development server to the Internet; use fictional data and restrict firewall access to the trusted network.

For an Nginx-terminated HTTPS development/staging preview, use `python main.py --http --origin https://test.example.com --port 8000` (replace the example with the exact browser HTTPS origin). Point Nginx at `http://127.0.0.1:8000`. If the proxy is on a separate trusted private network, explicitly add `--host 0.0.0.0` and firewall the upstream to that proxy only. This mode does not generate a TLS certificate. Secure cookies, external HTTPS links and exact Origin/CSRF checks remain enabled. Direct HTTP browser login is not supported; simulated email and development credentials remain unchanged. For production use the existing Compose/Gunicorn HTTP upstream on 127.0.0.1:5555.

To avoid repeating flags, add these settings to the Git-ignored project-root `.env` (not a new file if one already exists):

```dotenv
TALLY_DEV_HOST=0.0.0.0
TALLY_DEV_PORT=8000
TALLY_DEV_HTTP=1
TALLY_DEV_ORIGIN=https://tallymint.shop
```

Then run `python main.py`. Change the origin to your actual HTTPS test domain. Explicit command-line options override process environment, which overrides the file. Use `--https --host 127.0.0.1` for a local TLS override. These four launcher settings do not import production credentials or alter Compose. Keep the upstream port restricted to Nginx.

This development launcher defaults to loopback, clears inherited production settings, disables Stripe, and uses local SQLite. Account emails use SMTP from `.env` when complete, otherwise the simulated log preview. It is not a public deployment method. Use synthetic records only. For a real deployment, use the documented Docker Compose and HTTPS configuration with actual SMTP and backups. `main.py` calls `build_frontend.build_frontend()` and `server.development.run_development_server()` directly. Frontend assets are regenerated on normal development startup, not when requesting help or resetting the admin password. The old `python server/preview.py` remains a compatibility entry point (without auto-build). Production runs the WSGI API under Gunicorn in Docker, behind host Nginx HTTPS; neither FastAPI nor Flask is currently used.

### Optional direct HTTP LAN development mode

For trusted local/LAN browser testing only, `python main.py` now serves direct plain HTTP by default; adding `--plain-http` explicitly is equivalent. With `--host 0.0.0.0 --lan-ip <private-ip>` (and no explicit transport) the launcher keeps its opt-in local TLS LAN mode. Direct HTTP prints a warning, uses non-`Secure` development cookie names, keeps HttpOnly/SameSite=Strict and origin CSRF checks, and is rejected by production configuration (`TALLY_DEV_INSECURE_HTTP=1`). Never use direct HTTP on untrusted networks or in production; production TLS remains terminated by Nginx.

## Build and verify
Run `python build_frontend.py` (old `python build.py` remains a compatibility alias), node test.cjs (Node 22+) and python -m unittest discover -s server -p 'test_*.py'. For Windows, copy `desktop/Tallymint.ini.example` to `Tallymint.ini` beside the EXE and set `Server=https://your-domain/app`. The EXE opens the hosted app in the default browser; it is not a native offline executable. Install mobile PWA through the browser. Do not deploy static web files alone; use the API and persistent database.

## Security and limits
Two stored document formats remain in the server for data compatibility. Managed Tallymint-2 records use server-managed documents, with login passwords for authentication only; password reset with an eight-digit email code (10 minutes) and, if enabled, an existing MFA factor or recovery code preserves the business data. Neither format is a zero-knowledge service. Per owner direction, the standalone web login now signs in only to managed accounts; the legacy Tallymint-1 encrypted-account browser login UI and `/app#login` compatibility entry were removed. Existing legacy data is not deleted and the existing backup-import path remains available for an owner with the backup password. Managed signup is gated by TALLY_ACCOUNT_V2 and still sends a verification email; verification is deferred and non-blocking, so unverified owners can use the shop while reminders remain. Keep production gated until launch gates pass. Product images are private; access expiry and managed document quotas and integrity checks are server-enforced. Legacy product/order counts remain client-side. Do not commit .env, signing keys, backups or merchant records. SQLite remains the default; independent security review, staging recovery drills and privacy compliance are required before live sales.

The legacy License-Desk and keys.py are retained for old offline builds; cloud codes are issued by the server, not the legacy signing tool. See CLOUD_ARCHITECTURE.md for limitations.

## Uncertain sync recovery
If a save loses its response, do not create a replacement order. Use the original confirmation or 核對及重試原提交: the client freezes the exact request and operation ID and checks the server receipt first. Reload retains only an opaque operation marker in this tab; the explicit recovery action checks the receipt and fences an uncommitted operation. No managed customer data is persisted for recovery. If the tab's storage is cleared or the merchant uses another device, inspect order/cashbook records manually before recreating an order. Automatic recovery is limited to 24 hours.

## Reservation expiry
Managed holds expire by server time. The authenticated shop API and public tracking materialize due holds under the writer transaction; stale writes receive the latest revision. Docker Compose runs a separate 30-second expiry worker so holds are also released without visitors. Physical stock and money are unchanged. An offline browser may display stale quantities until it reconnects. Local preview enforces the deadline on API access. Legacy encrypted documents remain client-expired only.

## Direct sales and reservations
Create a direct order as unpaid or already paid; for immediate pickup, record actual receipt and handoff in one confirmation. Reservations are optional and have an expiry; convert an existing reservation to a formal order without re-entering lines or changing its ID. Both allocate available stock, but only handoff deducts physical stock. Refunds record money; restocking requires confirmation of returned sellable goods. All payments are merchant-reported.

## Received returns
After refunding an already delivered order, open it and use 確認收到退貨. Enter only sellable quantities actually received this time. A linked stock movement records each SKU and quantity; the server caps cumulative returns by proven delivered quantities and rejects over-return. Cashbook is unchanged. Existing simultaneous full refund/restock stays supported. Old orders without reliable delivery evidence require manual review; do not infer or invent return history.

## CSV import preview
Map merchant CSV headings to SKU, name, selling price, physical stock and optional fields. Review each row and before/after values. Duplicate SKUs and errors block the entire import. Existing photos and unmapped optional fields are retained. Revision conflicts reject rather than automatically rebase. Limits: 1,000 data rows, 100 columns, 2 MB.

## UI and accessibility
The task-first overview puts Today’s Workbench before charts. Search queries and filters are retained within the current workspace, and an unfinished cart is visible on other pages. Checkout back-navigation keeps customer/fulfilment fields in memory only; payment status must be reconfirmed. See [docs/UI_UX_AUDIT.md](docs/UI_UX_AUDIT.md) for audit scope, evidence and open acceptance criteria.

## Daily merchant workflow
Today’s workbench opens cash and order detail lists and separates urgent and overdue reservation follow-up. Amounts are merchant-entered ledger records, not bank-confirmed balances.
營運總覽 → 今日工作台 shows Hong Kong day cash movements, active/expiring reservations, paid shipping/pickup queues and a read-only order-to-cashbook consistency check (not bank reconciliation). The first-order checklist derives progress from the actual shop records. 合併執貨清單 groups paid unfulfilled order lines by historical SKU and variant and exports CSV without customer addresses, names, payment account numbers or costs. No automatic state changes or telemetry are introduced by these views. Exports of shop documents include image references, not separate cloud image binaries; unsynced drafts are separate.
 
## Sync integrity
Operation receipts bind the exact request to its committed revision. Replays never claim a later writer's revision; reused IDs with different content or legacy unverifiable receipts return a conflict. SQLite adds receipt columns at startup without rewriting merchant ciphertext. Sync and password changes recheck sessions within their write transaction. See CLOUD_ARCHITECTURE.md.

## Device management
In 店舖設定 → 登入裝置管理, merchants can view active sessions, revoke another session or revoke all other sessions. Session IDs are separate from bearer-cookie hashes; existing sessions are migrated in place. Device names are approximate browser labels, not verified hardware identities. Revocation blocks subsequent authenticated requests, not already-downloaded files.

## Platform admin console
The responsive console separates merchant overview, subscriptions and grants, payment review, coupons, service redemption, invites, audit and security. The merchant list searches, filters, sorts and paginates the first 1,000 merchants returned by the API. In 付款審核, the review queue, exceptions and recent payments are shown separately. Approval requires a manually entered external payment reference and amount. Entitlement counts describe access. Approved Billing Centre receipts record verified external payments. The deployment token remains required as an initial bootstrap and session signing secret; once a custom password is set it cannot log in or authorize a bearer request. Existing integrations using the legacy bearer must migrate before setting a custom password. Password changes are transactional and require the current password plus an authenticated cookie session. On SQLite, set the shared password first, sign back in and open 安全設定 to enrol a named owner with an authenticator. This revokes shared sessions and disables shared access. Use the next six-digit code to sign in. The owner can issue one-hour invitations to operators (merchant administration) or auditors (read-only). Offline local reset removes all named administrators and invitations. Enrol them again after recovery.

## Managed workspaces and MFA

SQLite startup assigns stable identity and workspace IDs in one transaction without rewriting existing shop data. Each registered shop owner retains their original shop. A verified managed account can also join multiple managed shops. Under 設定 → 切換店舖及管理成員, confirm the exact account slug with the intended person before granting immediate access. Viewers receive only an inventory projection (product specs, sales price, physical stock, reserved and available counts); no costs, contacts, payment details, orders, cash history or exports. Editors remain trusted operational users with full document access. Editors may also upload images and change inventory, orders and cashbook entries. Settings, membership and subscriptions remain owner-only. Removing a member blocks subsequent access. Previously downloaded copies cannot be withdrawn. Switching applies to one tab and a reload returns to the original shop.

A verified owner can use 設定 → 新增員工 to create a shop-specific login such as `kylestore_alex` with a password of 10–200 characters. The prefix is the stable shop slug, not the display name. Staff sign in directly without registering a shop or supplying an email. Usernames are case-insensitive. Staff default to viewer, with the same document visibility described above. Owners can pause, resume, change permissions, reset passwords and remove accounts. Pausing, resetting and removal revoke all staff sessions. Restored employee accounts start paused. Review them and reset credentials before resuming. Direct staff logins do not support MFA or email recovery.

Merchant and platform administrator authenticator setup generates QR codes in the browser using the bundled MIT-licensed qrcode-generator 2.0.4. Manual key entry remains available.

For merchant TOTP, set TALLY_MFA_KEY to a separate base64-encoded 32-byte random secret (generate with `openssl rand -base64 32`). Store it separately from the database and backup key. Local preview creates its own key in the preview data directory. Use 設定 → 登入雙重認證 and confirm within five minutes. Save the eight one-use recovery codes offline. Password reset requires MFA when enabled and preserves MFA. Recovery without access to the required mailbox or recovery factors is handled by contacting support by email; no bypass is provided. Restoring an archive requires the original MFA key. Pending enrolments, recovery codes, sessions and administrator credentials are removed. Reconcile membership and factor changes since the snapshot before reopening. Use the authenticator to disable and re-enrol if replacement codes are needed.

Managed sync checks order transitions, cash entries, stock changes and public tracking projections against the locked revision. Record corrections as new entries. Historical discrepancies remain visible. The 7/14/30-day chart uses Hong Kong calendar dates, including today. Expense totals include refunds. Stock counts use available quantities.
 
## Recovery safety
Stop the app, expiry and scheduled backup workers before restoring. New archives omit active sessions and pending verification tokens; restore also strips them from older archives and checks SQLite integrity. All devices must sign in again. Admin credential hashes are omitted from backups and stripped on restore/migration. Before starting a restored production deployment, replace TALLY_ADMIN_TOKEN with a newly generated secret and set a new custom password from the private management console; never reuse the old bootstrap. Verify and reconcile payment requests, private proofs, receipts, redeemed codes, deletions and image objects against the recovery point before reopening access. See the [recovery procedure](docs/ROLLBACK.md).

## Server-enforced storage allowance
Trial/free 4 MiB, Starter 16 MiB, Pro 32 MiB, Business 90 MiB of encoded document (legacy encrypted blob or managed JSON). The API enforces this at registration, sync and applicable password rotation; a downgraded existing document may remain the same encoded size or shrink until within the allowance. Managed trial permits 500 variants and unlimited orders within its document limit; managed updates also enforce applicable item and order serial limits. Legacy product/order counts remain client-side. Image storage is separate: provisional limits are 128 MiB/1,000 objects for trial/free, 512 MiB/3,000 for Starter, 2 GiB/10,000 for Pro and 5 GiB/30,000 for Business. Existing images count toward the limits, identical content is deduplicated, and downgrades do not delete existing data. Merchants can inspect current use in 店舖設定 → 查看雲端圖片用量. These are technical limits, not final public plan promises. Image usage currently scans the tenant's storage prefix, not a scalable metering ledger.

## PostgreSQL staging rehearsal (not a live backend)
Install server/requirements.txt, take a verified SQLite snapshot, and supply TALLY_MIGRATION_POSTGRES_DSN through the environment or secret manager for a dedicated disposable PostgreSQL database. Run `python server/migrate_postgres.py /path/to/snapshot.sqlite3 --rehearse`. The rehearsal refuses databases with SQLite identities or named administrators because that target cannot preserve the new access model. For older compatible snapshots the migration creates the new tallymint_stage schema, copies encrypted records, verifies row counts and ordered checksums, and rolls back on error. It refuses an existing staging schema and omits active sessions, email tokens and rate counters. The default app and Compose use SQLite; do not point production traffic at the staging schema. See CLOUD_ARCHITECTURE.md.

## Experimental PostgreSQL API runtime
For a disposable test environment only, set TALLY_POSTGRES_DSN and TALLY_POSTGRES_EXPERIMENTAL=1; run `python server/app.py init` and the existing API. The default schema is tallymint_runtime; choose TALLY_POSTGRES_SCHEMA=tallymint_stage explicitly to test a migrated snapshot. Missing/invalid settings fail closed rather than falling back to SQLite. Existing Compose remains SQLite by default. SQLite backup/restore refuses PostgreSQL mode; no production PostgreSQL backup or cutover is implemented. Do not run live merchant traffic on this experimental adapter.


## PostgreSQL recovery and transaction boundaries
See [the isolated database recovery drill](docs/POSTGRES_RECOVERY.md). For account recovery and the distinction between legacy encryption and managed accounts, see [Security and limits](#security-and-limits). The experimental runtime opens a connection per context. Writers start READ COMMITTED, take the shared transaction advisory lock before mutating rows, then commit or roll back. Connect, lock, statement and idle transaction limits are 10, 15, 60 and 30 seconds respectively. No automatic replay after failures. Check the original operation receipt and revision before retrying a sync, and reconcile any external effects separately. Tenant locking and automatic production failover remain open.
