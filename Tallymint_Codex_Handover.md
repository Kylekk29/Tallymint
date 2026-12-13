# Tallymint — Codex Continuous Development & Commercial Launch

Handover date: 2026-12-13 (Hong Kong time)
Repository: https://github.com/Kylekk29/Tallymint
Base branch: `main`
Verified handover commit: `aaeada7170893a1f7d7ca752ca0ba9bf5d471588`

## 1. Mission

Act as Tallymint's lead software architect, full-stack engineer, security engineer, QA engineer, UI/UX designer and product engineer. Continue the existing application, not a replacement. Deliver a maintainable commercial SaaS for Hong Kong Instagram shops, small online shops, resellers, collectors and independent brands. Prioritize reliable workflows that merchants will pay for over feature count.

**One Shop Account, One Server, One Shared Database, Multiple Platforms.**

Use Traditional Chinese (Hong Kong terminology) for the main product UI and progress reports; English is acceptable in code, technical documentation and commit messages. Preserve existing merchant data, compatibility and Git history.

## 2. Verified handover baseline

PR #1 (commercial foundation), PR #2 (PostgreSQL staging migration), and PR #3 (experimental PostgreSQL runtime) have been merged. At handover, all three former development branches had zero commits ahead of main. The latest PR #3 head `01ab3e4acf484579f91eebb700202cc39419b943` passed full CI and static security checks before merging. Main's post-merge security run passed; its full CI was still running when last checked. Recheck the actual latest HEAD and CI before work; the handover SHA is a reference, not a request to revert newer work.

- Repository: https://github.com/Kylekk29/Tallymint/tree/main
- PR #1: https://github.com/Kylekk29/Tallymint/pull/1
- PR #2: https://github.com/Kylekk29/Tallymint/pull/2
- PR #3: https://github.com/Kylekk29/Tallymint/pull/3
- Actions: https://github.com/Kylekk29/Tallymint/actions
- Latest main CI at handover: https://github.com/Kylekk29/Tallymint/actions/runs/49072384103

### Existing implementation to preserve and verify

- Python WSGI API, SQLite default, opt-in experimental PostgreSQL API adapter, JavaScript/HTML/CSS web app and installable PWA; Windows EXE is a browser launcher, not a native app.
- Central shop accounts, invitation-based registration, email verification, scrypt password verifier, secure cookie sessions, password changes and account deletion; per-shop session listing/revocation.
- Client-encrypted shop document (AES-GCM), revision compare-and-swap, three-way merge, operation receipts bound to exact payload and committed revision, encrypted conflict drafts.
- Shop-scoped private product images, S3-compatible storage or volume fallback, encrypted local image cache.
- Products, variants, SKU, inventory, orders, reservations, existing refund/dispatch/waitlist workflows, manual merchant payment methods, cashbook, reports, CSV, replenishment estimates and minimal customer tracking links.
- Manual entitlement grants, single-use account-bound licence codes, audit log, optional Stripe disabled by default.
- Server-enforced encoded document allowances (provisional 4/16/32/90 MiB by plan), not authoritative item/order or image quotas.
- SQLite encrypted backup/restore with authentication-token invalidation; PostgreSQL staging migration with source schema validation, checksums, transactional verification and synthetic PostgreSQL 16 CI integration.
- Docker Compose/Caddy, marketing site, GitHub Actions and Bandit.

### Critical limitations — do not misrepresent

- SQLite is still the default. PostgreSQL requires explicit opt-in (`TALLY_POSTGRES_DSN`, `TALLY_POSTGRES_EXPERIMENTAL=1`; schema `tallymint_runtime` or `tallymint_stage`). This is a correctness-first compatibility bridge using a global transaction advisory lock, not a production-ready scalable database architecture. SQLite backup/restore deliberately refuses PostgreSQL mode. PostgreSQL production backups, restore, cutover, connection management and tenant-level concurrency remain unfinished.
- Client-encrypted documents cannot provide server-authoritative inventory, product/order counts or staff field-level permissions as currently designed. Authentication passwords and encryption key recovery are coupled; do not implement an email-only reset that silently loses data or bypasses encryption. MFA and employee RBAC remain unfinished.
- The current API adapter, SQL translation and external image/billing side effects need further review; no independent security audit or live merchant acceptance has been established.
- No production deployment or live payment activation has been authorized. Do not advertise PWA/launcher as native iOS, Android, macOS or Windows apps.

## 3. Start immediately

1. Inspect current main, README.md, CLOUD_ARCHITECTURE.md, server/app.py, server/postgres_runtime.py, server/postgres_schema.py, server/migrate_postgres.py, server/backup.py, server/restore.py, server/test_*.py, core.js, ui.js, page.html, build.py, web/, desktop/, Dockerfile, compose.yaml, Caddyfile, .env.example and .github/workflows/.
2. Check Git status, latest commits, all open PRs and Actions. Preserve user changes and existing history. Create a new development branch from the current main.
3. Install dependencies in an isolated development environment and reproduce the baseline (see commands below). Use only synthetic data, disposable databases and sandbox integrations.
4. Begin the highest-priority implementable task. Do not stop at a plan; edit files, run tests, fix issues, document results and commit coherent increments.

## 4. P0 — Production reliability and security (highest priority)

### P0.1 PostgreSQL production path
- Build a proper versioned PostgreSQL persistence layer and migrations; remove brittle SQL translation where appropriate while preserving the SQLite fallback and migration compatibility.
- Implement connection management and transaction isolation; replace global locking only after proving tenant/row-level consistency, atomic revision and idempotency handling, invite and licence redemption, session revocation, rate limiting and webhook deduplication. Define lock ordering, retries, constraints and failure handling.
- Implement encrypted PostgreSQL backup/restore, retention, off-site copies and verified restore drills; preserve data and reconcile external objects, billing, grants and deletions. Guard against restoring active sessions/tokens. Document recovery point and recovery time objectives and staging cutover/rollback procedures.
- Add PostgreSQL-backed integration, concurrent request, migration compatibility and failure-injection tests. Validate multi-worker behavior, monitoring and deployment config. Do not switch default to PostgreSQL until validated and explicitly justified.

### P0.2 Account, key management, MFA and employee permissions
- Define a threat model and versioned key-envelope migration from existing password-derived document encryption. Distinguish authentication password recovery from data-key recovery; use user-held recovery material or explicitly documented, access-controlled recovery design. Never claim zero-knowledge if the implementation does not provide it.
- Ensure legacy clients/data migrate safely, old data remains recoverable, failures roll back, and users receive clear recovery limitations.
- Add MFA (e.g. TOTP with secure enrollment, replay prevention, throttling and single-use recovery codes), session lifecycle management, sensitive-action reauthentication and audit logs.
- Add unique owner and employee identities, invitations, role/permission enforcement server-side, tenant scoping, revocation, least privilege and authorization tests. Do not call a frontend-only role check RBAC.
- Review XSS, CSRF, session theft, credential abuse, image handling, input validation, resource exhaustion, account deletion races, payment webhooks, secret management and logging. Fix findings; do not disable checks or hide failures.

### P0.3 Authoritative commerce data model
- Decide which operational fields the server must authoritatively validate and transact, while retaining encryption for sensitive fields and documenting privacy tradeoffs.
- Introduce tenant-scoped inventory ledger, order/payment/refund entities, unique identifiers, money in integer HKD cents, referential integrity and idempotency; preserve legacy encrypted document compatibility through a tested migration.
- Enforce no overselling, stock reservations/expiry, refunds/returns, and correct multi-device concurrency with transactional tests. Implement real server-side item/order/seat/image quotas without trusting client-declared counts. Preserve read/export rights on plan expiry and avoid destructive downgrades.

## 5. P1 — Merchant commercial workflows

After relevant P0 dependencies, deliver coherent vertical slices with UI, API, data model, tests and migration:

- Supplier directory and purchase orders: draft/issued/partially received/received/cancelled states, ETA, partial deliveries, costs and inventory movements.
- Deposits, partial payments and final balances; payment and refund ledger, multiple merchant-defined payment methods, reconciliation and duplicate prevention. Never treat manually recorded FPS/bank/Alipay transactions as automatically verified payments.
- Partial refunds, returns/exchanges, restocking decisions and original-cost traceability.
- CRM customer records, order history, consent-aware retention, access controls and export/deletion.
- Electronic receipts and order documents, merchant identity, immutable identifiers, printable/downloadable formats, HKD totals and clear paid/outstanding amounts.
- Useful stock/sales reports, margins, cash flow, procurement cost, low-stock/late-order reminders. Make demand estimates transparent; no unsupported forecast accuracy claims.
- Improve onboarding, trial, entitlement, manual billing and optional sandbox Stripe workflows. Propose plans and prices; do not activate real billing or commit to prices without approval.

## 6. P2 — Mature UI/UX, cross-platform and launch

- Establish consistent design tokens, accessible components, responsive layouts, Hong Kong Traditional Chinese copy, fast search/filter, empty states, errors, feedback and onboarding.
- Optimize common tasks: image-led product/variant selection, fast checkout, deposits, stock receiving, order dispatch and bookkeeping; minimize clicks. Test mobile, tablet and desktop with realistic synthetic merchant workflows.
- Preserve shared central API. Improve web/PWA, then evaluate Tauri/Capacitor and native app distribution only where worthwhile. Support secure local caching, offline limitations, update and authentication flows; do not invent native completion or platform signing results.
- Improve landing page and pricing explanations, product demo, trial activation, merchant support workflow, terms/privacy drafts and Hong Kong PDPO review checklist. Obtain independent legal/security review before live launch.
- Establish monitoring, structured redacted logs, alerting, backup checks, incident response, rollback, vulnerability response, release/versioning and real merchant acceptance criteria.

## 7. Engineering workflow and acceptance rules

For every increment: inspect existing code → implement a complete tested slice → add regression tests → run build, lint/security, unit/integration tests → update README/architecture/operational docs → commit → open/update PR → check Actions → investigate failures → merge only after relevant checks and review pass.

Baseline commands (adapt to the actual repository and document changes):

```sh
python -m pip install -r server/requirements.txt
python build.py
node --check core.js
node --check ui.js
node --check web/sw.js
node test.cjs
python -m compileall -q server
python -m unittest discover -s server -p 'test_*.py' -v
```

Use a disposable PostgreSQL 16 test database matching the existing CI setup (`TALLY_TEST_POSTGRES_DSN`; runtime test guard expects the dedicated `tally_ci` database). Never point destructive tests at production. Check `.github/workflows/ci.yml` for Windows compilation, Docker build, Compose/Caddy validation, dependency audit and packaging. Regenerate tracked HTML bundles using `build.py` when frontend source changes; avoid hand-editing generated output alone.

Never commit secrets, customer records, credentials or production backups. Never purchase services, enable live payment, deploy production, alter real merchant records, force-push or bypass protected checks without explicit authorization. Do not modify main directly; use PRs. Preserve previous stable versions and source data. Do not fabricate CI results, coverage, features, revenue, deployment, app-store approval or compliance.

## 8. Reporting and handoff

Report in Traditional Chinese, concisely: branch, commit SHA, PR link, actual changes, tests executed and results, remaining blockers, unverified items, decisions/assumptions, and next priority. Clearly distinguish implemented, tested, merged, deployed and commercially ready. If a task cannot complete safely, deliver the verified increment and explain the blocker rather than claiming success.

Start now with the P0 PostgreSQL production backup/restore and transaction architecture, then proceed through P0 and P1 in dependency order. Use judgment and avoid repeated questions about minor technical choices. Commercial readiness, security and data integrity take precedence over speed or an arbitrary feature count.
