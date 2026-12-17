# Tallymint Cloud — shop workspaces and revisioned documents

## Architecture
Development entry point `main.py` delegates to `server/development.py` and the deterministic `build_frontend.py` asset generator. Production uses Gunicorn directly with `server.app:application`, behind host Nginx on the VPS (upstream http://127.0.0.1:5555). The local WSGI runner, synthetic mail and temporary TLS certificate are development-only. No framework or database migration is implied by the launcher rename.

Independent received returns reuse immutable stock movement history. Under the revision lock, a refunded order must have exactly one matching original delivery per line; positive linked return movements cumulatively cannot exceed original quantity, and no cash delta is accepted. No schema change or legacy history rewrite. Unverifiable old orders fail closed. Concurrent returns are serialized by revision CAS; an uncertain response uses the existing operation-receipt recovery.

Managed reservation expiry is enforced by the server at login/read/write and public tracking, using the existing transaction and revision counter. The Compose expiry worker scans shop slugs in batches, rechecks due documents under the shared writer lock, and repeats after 30 seconds. This is correctness-first and requires load testing for large catalogs/tenant counts; no new expiry index or schema migration. Client clocks do not authorize expired managed orders; legacy encrypted records remain opaque. Public token revocation is preserved.

New managed orders support an explicit direct origin with an unpaid confirmed-order state and no expiry; a hold can convert to unpaid or paid without a new ID. The locked snapshot transition validator checks cash and stock deltas, including atomic paid-and-collected pickup. No existing document migration is required. Expiry still depends on a client sync, with a server deadline check that prevents payment or conversion after expiry.

Viewer access is a server-side allowlisted inventory projection rather than a full revisioned document. Both shop-scoped staff login and workspace GET use this projection. Product image reads are limited to currently referenced images. Editors continue using the full operational document; do not treat this role as least-privilege access.

Staff display names live in SQLite `staff_profiles` (login, stable random id, modifiable display name); staff sessions and shop roles remain in `staff_accounts`/`staff_sessions`. Managed shop PUT calls `merchant_actors.prepare()` then stamps newly added `orders`, `money` and `moves` records with the server-owned `merchantActorV1` snapshot (`id` + `name`). Clients cannot supply or change historical snapshots; old clients that omit the field still work, old records without a trusted actor stay unknown, and deletion/recreation of a login gets a different stable id. Actor snapshots for amendment, hold-extension and address-change events are not yet complete (Tracker F19).

The hosted web app is the canonical client for Windows, macOS, iOS and Android. SQLite assigns each login a stable identity and an owned workspace. Managed shops can grant other verified identities viewer or editor access. The server stores one revisioned document per shop (legacy ciphertext or managed JSON). See README.md for access and recovery boundaries. Clients submit compare-and-swap writes. Each order has a random internal ID and a human-readable sequential TM number. Concurrent order creation therefore cannot collapse into one record or reuse a serial number: the three-way merge assigns a fresh TM number when two devices created an order from the same sequence. On a revision conflict, separate fields and separate ID-keyed records can merge, while same-field edits, delete-vs-edit, and ambiguous list edits are rejected. Managed conflict drafts stay in tab memory. Legacy conflict drafts are encrypted locally.

Product photos are uploaded separately to private S3-compatible object storage or, for a single-node pilot, the persistent server volume. Image URLs are shop-scoped and require an authenticated session. Private images are fetched only through an authenticated request and are not placed in the browser HTTP cache or Service Worker CacheStorage. The client stores previously viewed images in per-account IndexedDB encrypted with the shop data key; logout clears that image cache.

## Deployment
1. Follow [VPS deployment and release checks](docs/VPS.md) for host Nginx, SMTP, MFA secrets and backups.
2. Copy .env.example to .env. Set TALLY_DOMAIN and generate a long random TALLY_ADMIN_TOKEN.
3. Configure SMTP (host, port, credentials and verified sender) for required email verification. Keep `TALLY_ENABLE_STRIPE=0`. Rehearse the manual Billing Centre with fictional transfers while pricing and payment instructions await approval.
4. Configure a private S3-compatible bucket for production image storage. If omitted, images use the persistent volume.
5. Run docker compose up -d --build.
6. Secure /admin with a named owner and MFA. The new example allows public managed registration. Invitations apply when TALLY_OPEN_SIGNUP=0.
7. Verify `/api/health`, register a test shop, sign in from a second browser, upload images, test manual payment review and redemption, and restore a backup with synthetic merchant data and payment proofs.

## API and admin
- `POST /api/register` creates a shop. Managed clients can omit both the top-level `user` and `file.user` to allocate a unique slug under the database writer lock. Compatible clients may still supply matching explicit identifiers. The response carries the canonical `file.user` and, when verification is required, `verification_mail_sent`. HTTP 201 with a false delivery flag means the account exists and the signed-in user can resend.
- `POST /api/login` authenticates the shop owner or staff. Production requires working SMTP. Before verification, shop data endpoints are gated and the allowed account endpoints support recovery.
- `POST /api/auth/verify/confirm` and `POST /api/auth/verify/request` confirm or resend a one-use 24-hour email link. Password reset request and confirm use a one-use 30-minute link and a generic request response. Failed SMTP resends preserve previously usable links. An SMTP success flag indicates relay acceptance. Confirm delivery separately using a test inbox.
- `GET /api/email/preferences` and `PUT /api/email/preferences` expose `marketing_email` and `update_email` to the verified managed SQLite owner. PUT requires both boolean fields. Neither flag triggers a mail campaign. Restores reset both preferences to off.
- `GET /api/shop` and `PUT /api/shop` serve canonical revisioned documents and updates. Vault format depends on account type. Managed documents are readable by the app server.
- POST /api/images and GET /api/images/{shop}/{sha256}: private image storage.
- `/admin` exposes merchant records, payment review, coupons, service redemption, invitations, grants, audit and administrator security.
- `GET /api/admin/licenses` lists issued one-time subscription codes by masked ID. `POST /api/admin/licenses` issues a generic or shop-bound code. `POST /api/licenses/redeem` atomically redeems a valid code once, with plaintext excluded from storage. This grant is independent of the manual payment receipt.
- CLI: python server/app.py invite --days 14 --valid 7.

## Commercial policy, billing and demo

| Module | Storage and behavior |
| --- | --- |
| `server/commercial_policy.py` | Stores policy versions and per-shop trial records in SQLite. `GET /api/signup/options` exposes the active trial policy. Version `2026-12-15.1` calculates 14 days from registration for new public signup. Email verification remains required and existing deadlines are preserved. |
| `server/commercial_codes.py` | Manages coupons and separate service redemption records. The billing request reserves a coupon against a server-priced quote. Approval consumes that reservation, with rejection or expiry releasing it. Service redemption records a distinct entitlement; cross-plan redemption and zero-due coupons are rejected by default. |
| `server/billing.py` | Verified owners use `/api/billing/requests` and `/api/billing/receipts`. Proof metadata is stored in SQLite and files are held under `TALLY_DATA/billing_proofs`, with an authenticated admin route for viewing. Approval compares amount and reference with confirmed external payment and records receipt, entitlement and audit in the same writer transaction. |
| `server/demo.py` | `/demo` shares the merchant frontend and uses a distinct cookie and SQLite file at `TALLY_DATA/demo/demo.sqlite3`. The API enforces revisions, idempotency, quotas and a 24-hour TTL. The expiry worker prunes sessions and reset affects only the current visitor. Demo data is outside merchant backups and the demo cannot send mail, create billing records or publish tracking links. |

The manual Billing Centre and the commercial coupon and service-redemption APIs are SQLite features. The experimental PostgreSQL adapter does not offer parity for these endpoints.

## Important production limits
- The server stores a scrypt password verifier and either a legacy client-encrypted document or a server-readable managed document. HTTPS protects login and sync in transit.
- SQLite is for one server instance and a modest pilot only. Use persistent storage, off-server encrypted backups and tested restore procedures. The Compose backup sidecar creates an AES-256-GCM authenticated archive of the merchant database, local images and private payment proofs daily. If TALLY_S3_BUCKET is configured, it also snapshots the private cloud image objects. The sidecar currently prunes archives older than 14 days locally and in the off-site daily/ prefix when bucket permissions allow. Production retention still needs approval. Generate TALLY_BACKUP_KEY with openssl rand -base64 32 and keep it separately. Stop all writers before restore and verify S3 encryption and recovery in isolation. See the [recovery procedure](docs/ROLLBACK.md).
- S3 bucket must be private, encrypted at rest and configured with least-privilege credentials.
- Stripe is optional and disabled by default. When disabled, Checkout, Portal and webhook routes are unavailable. Manual grants and redemption are independent of Stripe. Expired accounts can read and export but cannot modify cloud data.
- Verified managed accounts support password reset and SQLite supports optional TOTP. Email verification is enabled by default in Compose and requires a working SMTP sender. Existing migrated accounts are grandfathered as verified. Admin invite and manual grant actions are audit-logged. Password changes revoke other sessions. A successful account deletion removes the active account, product images and private payment proof files. Older encrypted backup copies follow the archive cleanup described above.
- The Windows EXE must open the configured hosted HTTPS URL; opening a local file:// HTML file cannot use the secure cloud session cookie.
- Encoded document, image and applicable managed document quotas are enforced server-side. Legacy document item and order counts are client-side.
- Review privacy notice, terms, retention, processor arrangements and Hong Kong PDPO compliance before real customer onboarding.

## Tests
Run python -m unittest discover -s server -p 'test_*.py', node test.cjs and python build_frontend.py. CI performs build, syntax checks, client tests, API tests and dependency audit.


## Windows client

The Windows EXE is a lightweight launcher for the same hosted HTTPS application used by the website and mobile PWA. Copy desktop/Tallymint.ini.example to Tallymint.ini beside the EXE and set the Server value to your actual HTTPS deployment URL. This launcher opens the default browser; it is not a native embedded WebView or an offline-capable Windows executable.


## Merchant data and privacy

Legacy Tallymint-1 encrypts the shop document in the client using the original data password. Tallymint-2 stores a server-readable document independent of the login password. The service also retains the shop identity, optional contact email, subscription status, revision metadata and private product images. Images use authenticated shop-scoped URLs. Protect the database, object storage and backups, confirm retention and deletion procedures, and complete privacy review before accepting real merchant records. See the [V1 acceptance gates](docs/V1_RELEASE_ACCEPTANCE.md).


## Marketing website
The landing page is at `/`, the persistent public demo at `/demo`, and the merchant workspace at `/app`. `/app#login` and `/app#register` open the matching forms. Existing `/index.html` remains available. Configure the Windows launcher URL with `/app`.


## Inventory Intelligence
Reports > 智能補貨 displays a transparent trailing 28-day paid-unit rate and seven-day forecast when a variant has at least 14 observed days and sales on at least three days. Otherwise only the low-stock threshold applies. Target = max(low threshold, ceiling(daily units × (lead days + buffer days))); suggested = max(0, target − available − manually recorded inbound). Refunds and unpaid orders are excluded; committed reservations reduce availability. This is descriptive, not a validated predictive model; stockouts, seasonality and promotions can bias it. Procurement remains manual. Legacy items use the first order date as a rough observation start. CSV export available.


## Customer order portal
Order detail allows the merchant to explicitly publish a 30-day bearer link. The token is stored in the shop document and hashed on the server. A minimal public projection is synchronized atomically with the shop revision, excluding customer identity, address, phone, payment accounts and costs. Anyone holding the link can view the order lines, total, status and dispatch tracking. Links can be revoked while merchant access is active; deleting the account or erasing customer data removes its links. Public status is merchant-reported, not live carrier tracking. Customer projections are server-readable by design and included in encrypted backups. Browser and live privacy testing required before rollout.

## Transaction and replay hardening
Startup adds nullable committed_revision and request_hash columns to operations, preserving existing encrypted data. New successful writes record their original committed revision and SHA-256 of the canonical JSON request in the same transaction. Identical retries return the recorded revision even after another device writes; changed payloads or pre-migration receipts fail closed with 409 (reload and reconcile). Receipts retain the existing 30-day pruning policy. Sync and password change recheck the session inside the write transaction; login checks the current password verifier before creating a session. These protections do not replace a full inventory ledger, PostgreSQL migration or independent security review.

## Session management
The SQLite startup migration assigns each session an independent public identifier and adds a creation timestamp and coarse device label. Existing cookies remain valid until expiry unless revoked. GET /api/auth/sessions lists at most 50 active sessions scoped to the current shop; POST /api/auth/sessions/revoke accepts exactly one public id or all_others:true, preserves the current session, and rechecks authentication under the write lock. The API does not expose session bearer hashes or raw user-agent/IP. Session management remains available to expired/unverified shops for security. This is shop-level session control, not employee RBAC or MFA, and cannot revoke copies already downloaded or requests that have already completed.

## Recovery security
Backup snapshots omit session and pending email-token rows without changing the live database. Restore validates the authenticated archive and SQLite integrity, clears those rows even in legacy archives, checks the required S3 bucket setting before writing data, and restores the database via SQLite's backup API rather than copying over a possibly stale WAL database. Stop app, expiry and backup workers, retain a pre-restore recovery point, and rehearse recovery on an isolated environment. Object-store and database restore are not one atomic transaction; reconcile images, payments, grants, redeemed codes and post-snapshot deletions before allowing merchants to reconnect. This does not yet implement PostgreSQL recovery or point-in-time recovery.

## Encrypted document allowance
DOCUMENT_LIMITS defines provisional server-side plan allowances in encoded bytes (MiB = 1048576 bytes): trial/free 4, starter 16, pro 32, business 90. Registration uses the trial limit. PUT /api/shop and password rotation validate against the current locked database row, rejecting growth above the greater of plan allowance and current usage with HTTP 413. Existing oversized records are not truncated or locked out of password rotation when their encrypted size stays the same. GET /api/entitlement includes document_storage. No plaintext or untrusted client-declared count is used. These limits do not enforce product/order counts or image-object storage; those require a different authoritative data model and image accounting. Final allowances require load testing and commercial review.

## PostgreSQL migration foundation
The new PostgreSQL schema preserves the opaque encrypted document, revision, operation receipts, hashed licence/invite records, public order projections, billing identifiers and audit history. It deliberately does not move sessions, verification tokens or rate-limit counters. The rehearsal opens SQLite read-only in a consistent transaction and checks integrity/foreign keys before creating a fresh tallymint_stage schema inside a PostgreSQL transaction. Explicit column lists and ordered row checksums validate the transfer without printing merchant records; BIGINT supports timestamps past 2038. Existing target schema causes a hard failure; no overwrite, no live cutover, no automatic deletion. The source remains authoritative. The CI uses an isolated PostgreSQL 16 service with synthetic data. The eventual runtime adapter still needs PostgreSQL-native concurrency semantics, atomic rate limiting and idempotency, tenant isolation, migrations, backup/restore, load and multi-worker tests. Reconcile public links, billing and grants at actual cutover. No production deployment is authorized by this rehearsal.

## Experimental PostgreSQL runtime adapter
The optional adapter uses parameterized psycopg queries, PostgreSQL-native schema and transaction-scoped advisory locking to preserve existing SQLite single-writer behavior. Explicit transactions and standalone mutations participate in the same lock, and rate limiting returns its count atomically. The existing API test contract is exercised on an isolated PostgreSQL 16 service with concurrent compare-and-swap and rate-counter tests. Legacy SQLite-specific schema tests remain SQLite-only. Runtime defaults to SQLite; PostgreSQL requires explicit opt-in and a fixed allowlisted schema. No automatic live migration or fallback is performed. This bridge deliberately serializes writes globally; it is not scalable multi-tenant architecture. External image/billing side effects, per-tenant locking, schema versioning, PostgreSQL backup/restore and production failover remain outstanding. Existing SQLite backup scripts refuse to run when the PostgreSQL DSN is present.


## PostgreSQL recovery and transaction boundaries
See [the isolated database recovery drill](docs/POSTGRES_RECOVERY.md) and [current account recovery safeguards](#recovery-security). The experimental runtime opens a connection per context. Writers start READ COMMITTED, take the shared transaction advisory lock before mutating rows, then commit or roll back. Connect, lock, statement and idle transaction limits are 10, 15, 60 and 30 seconds respectively. No automatic replay after failures. Check the original operation receipt and revision before retrying a sync, and reconcile any external effects separately. Tenant locking and automatic production failover remain open.
