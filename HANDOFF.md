# Tallymint — commercial development handoff

Updated 2026-12-14. Canonical branch: main. Repository: Kylekk29/Tallymint.
This update started from main at a8ceb28. Always fetch current main and current Actions results; this snapshot is not a substitute for live verification.

## P0 verification increment — 2026-12-14 (HKT)

- Baseline inspected: main 48743085930d9437374d9b5f3ac226eb3f170bfe. Actions 49135549289 passed build, API, Chromium and launcher checks; security lint 49135549269 failed B608 in migrate_postgres.py. The flagged table names were fixed constants, not request data.
- Reproduced with the actual client update/rebase function and a mocked 409 response: second device's draft TM-00001 was committed as TM-00002, but checkout/arrival-waitlist confirmation displayed the draft number. Fix 4194149 resolves the committed order by stable ID. Both generated bundles match locally built blob hashes. Existing 19 JS groups, merchant UI (including new regression) and specs passed locally. Added desktop/mobile two-context browser case for concurrent hold serials and the last available unit. CI results for the new branch are not yet verified; inspect the exact current SHA.
- Replaced the migration guard's interpolated SQL with fixed statements, preserving refusal to migrate nonempty unsupported identity, admin and staff tables. New regression checks all three empty/nonempty cases. Local migration tests: 4 passed, 1 PostgreSQL test skipped. Existing ledger tests: 5 passed. Local SQLite tests used a test-only fail-closed import adapter for unavailable psycopg; no PostgreSQL connection was simulated or claimed. No dependency changes or adapter committed.
- Local full Chromium flow was attempted; loopback health returned 200 but browser navigation was blocked by environment administrator policy. No physical-device tests, full CSV-to-report walkthrough, click counts, or new CI pass claimed. No production data, domain, billing or DM changes.
- Open P0: direct orders still require hold; implement explicit direct unpaid/paid and independent reservation conversion, separate payment/delivery, atomic last-unit contention, cancellation/refund/expiry rules on locked server state, with old snapshot compatibility. Viewer responses still expose costs, customers and payment instructions; implement least-privilege server projections and consistent UI/export gates. Do not claim safe merchant onboarding. Next: check exact branch CI and merge only if successful and main has not diverged. Then implement direct-order domain increment; test both SQLite and PostgreSQL where supported, concurrent browser workflows and legacy history. P1 CSV column mapping/preview and daily workbench follow.

## 2026-12-14 handoff

These notes supersede older progress entries below. The target is a general small-shop app. Keep everyday screens simple, use the illustrated storefront style and show identifiers only when useful. The customer-facing app uses Hong Kong Traditional Chinese. Legal pages use formal English.

- A product needs no preset colour or size. Up to six labelled values describe one variant. Preserve existing colour and size fields for historical orders and CSV compatibility. Advanced settings retain editable merchant codes and reorder controls. Automatic codes remain in exports.
- Payments, refunds and shipping are recorded by the merchant after the real action. Tallymint does not move funds, verify bank deposits or book deliveries. Retain the distinction between dispatched and collected orders. Public tracking links are bearer links.
- SQLite staff access lives in server/staff.py. A verified owner creates a username and password under 設定 → 新增員工. The full login combines the stable shop slug, underscore and suffix. Login ignores case. No separate shop or email is needed. Viewer is the default. Both roles can read costs, customer data and payment instructions. Editor can update operational records. Pausing, removing and resetting revoke sessions. Restored staff start paused. Separate cross-shop access remains in server/workspaces.py.
- Merchant owners and named platform administrators can enrol with an authenticator QR code generated locally in web/totp.js or use manual entry. Direct staff accounts do not yet have MFA. Admin recovery removes all named administrators and invitations. Protect the separate MFA key and rehearse recovery before any deployment.
- English /privacy and /terms name Kyle Huang and info@tallymint.store. The signup notice links both documents before submission. Treat them as Hong Kong pilot drafts pending review. No external email delivery was tested. The local python main.py launcher uses simulated mail and self-signed HTTPS. Keep local logs, keys and databases private.
- Run python build.py after source changes. It regenerates both app bundles and embeds artwork from web/landing.html. Keep the browser QR scripts in the static allowlist. The WSGI backend requires a restart for Python changes. Production rollout remains separate.
- Local verification included 80 passing Python tests with 48 skips, the launcher smoke test, 19 JS groups, merchant UI and specs tests, responsive landing and tracking checks and Chromium registration, product, employee, administrator and MFA flows. Both QR payloads were decoded locally with jsQR. Physical phone scanning, PostgreSQL, production SMTP, Docker and Linux deployment were not verified locally. Check CI for the pushed SHA.
- Before live use, review narrower staff permissions for costs and customer records, test recovery with real deployment configuration and verify production mail and privacy arrangements. Preserve the existing migration block for unsupported SQLite identities.

## Product direction and approved decisions

- Hong Kong Instagram and small independent merchants; Traditional Chinese (zh-HK) with natural local wording, HKD and Hong Kong order/fulfillment conventions. Responsive web/PWA and Windows launcher share a central API and database in production.
- Preserve Tallymint branding. Build a practical merchant workspace: inventory and variant images, reservations/orders, customers, dispatch/pickup, payment records, cashbook, reports, settings and platform administration. Demo uses fictional data only.
- Owner login passwords authenticate; new managed shop documents are not encrypted with the login password. Password reset must preserve business data. Keep private login email separate from public shop contact. New signup without invitation in the managed mode; verified email required. Do not silently reintroduce password-dependent data encryption or claim zero-knowledge.
- Product direction: independent personal identity, shop workspace and membership model; SQLite keeps one original shop per owner login. Owners can create shop-scoped employees or grant cross-shop membership to verified owners. Ownership transfer is not implemented.
- Managed trial: 90 days, 500 variants, unlimited orders subject to 4 MiB document limit. Proposed pricing HK$39 Starter, HK$79 Pro, HK$149 Business; not approved public prices or actual charges. Manual subscription/license grants first, Stripe off by default.

## Source of truth and branch policy

Work from current main only. The old commercial-hardening, PostgreSQL foundation/runtime/recovery, HK product redesign and inventory UX histories are incorporated in main. PR #6 (dev/merchant-workflows) was closed unmerged and its final two commits diverge from main. Inspect its implementation for reusable concepts (supplier purchasing, deposits, partial refunds, staff permissions, operational ledger, recovery, modularization); selectively port compatible improvements after review. Do not merge wholesale or overwrite main with its conflicting password-encrypted model. No branch deletion or force-push. Use short-lived branches only if required for isolated risky changes; return validated work to main.

## Run on Windows, Linux, macOS and Codespaces

```
git pull origin main
python -m pip install -r server/requirements.txt
python main.py
```

main.py builds the frontend then starts the full isolated development API. Local: https://localhost:8000; /admin and /demo are available. Self-signed loopback certificate may cause browser warning; verify exact localhost and do not disable browser security globally. Local records survive restarts in ignored .tallymint-local/. Initial admin secret rotates each launch until a custom password is set in /admin → 安全設定. Persistent local custom password survives restart; stop the app and use python main.py --reset-admin-password for interactive recovery. Temporary preview data still resets. Test email links print in terminal, not sent. `python main.py --temporary` uses disposable records; `--port 8443` changes port. Codespaces detects private forwarded HTTPS URL, uses temporary SQLite and limited same-origin proxy normalization. Keep forwarded port private. Production remains Docker Compose/Caddy with real HTTPS, secrets, SMTP, backups and persistent data; do not deploy main.py as public production server.

## Implementation map

- main.py, server/preview.py: local development launcher and test mail; tests/local_smoke.py and server/test_preview.py test launch/origin/TLS.
- page.html, core.js, ui.js, public.json, build.py: source and generator; Tallymint.html and web/index.html generated. Edit source then regenerate, do not independently edit generated bundles. web/landing.html, web/admin.html, web/sw.js: landing/admin/PWA.
- server/app.py, server/managed_validation.py: WSGI API, account/session, schema validation, revision/idempotency, image privacy, license/admin and reset/migration.
- server/postgres_schema.py, server/postgres_runtime.py, server/migrate_postgres.py, server/postgres_backup.py, server/backup.py, server/restore.py: database and backup/recovery. SQLite default, PostgreSQL experimental and requires staging verification.
- PRODUCT_REDESIGN.md, PILOT.md, CLOUD_ARCHITECTURE.md, README.md, docs/POSTGRES_RECOVERY.md: history and operational context. Where legacy documentation conflicts, check actual code and approved product direction above.

## Verified status at baseline

GitHub Actions run 49098512453: Windows and Ubuntu local HTTPS launcher/admin smoke jobs passed; main CI client tests, Python API tests, Chromium integration, Windows launcher build, Compose/Caddy and Docker build passed; dependency audit/package steps were still running at last inspection. Static security run 49098512438 passed. macOS is designed to work but no macOS smoke run observed. No production deployment or production DB/SMTP test has been performed. Earlier failure causes: Ubuntu 26.04 Playwright incompatibility (runner pinned 24.04), managed write attempted legacy iv (fixed), hash-only login test navigation and transient toast assertions (fixed). Do not describe launch readiness as proven.

## 2026-12-13 P0 security increment

- Inspected the canonical main commit and tracked file tree, API validation/authentication and redemption paths, launcher and selected UI sources. Baseline Actions 49098798929 (CI) and 49098798933 (static security) both completed successfully. CI steps including Chromium, Windows/Linux smoke, Docker/Caddy, dependency audit and packaging succeeded.
- JSON request boundary now rejects duplicate keys (including nested objects), non-finite numbers, incomplete bodies and nesting beyond 64 levels; parser recursion becomes a controlled bad request. License redemption rechecks the authenticated session and verification state within its write transaction before consuming the code.
- Added API regression tests for malformed JSON and a simulated session revocation before license redemption. A second review strengthened the malformed JSON cases by adding invalid fields to otherwise valid sync requests and checking that the revision never advances, avoiding false positives from missing required fields. Seven isolated Python tests of the exact replacement JSON parser passed locally; the full repository suite must be verified in Actions for this commit. The local execution environment cannot clone the private repository (DNS unavailable). No frontend source changed and no local bundle rebuild was necessary. README now distinguishes legacy encryption and managed account recovery/quotas.
- Remaining P0: inspect all other mutating endpoints for stale authentication and external-effect races (account deletion, image upload, email verification, admin writes); investigate rate-limit cleanup, storage abuse, stronger accounting invariants and recovery. UI source review is partial; visually verify accessibility/dialog naming and desktop/mobile workflows. Do not mark P0 complete or enable production signup. P1/P2 remain gated.

## 2026-12-13 P0 transaction authorization increment

- Confirmed baseline b35981204d47c89992b165cbf1c4170a06cba013: CI 49099229587 and static security 49099229604 both completed successfully, including Windows/Linux smoke, browser, API/PostgreSQL, Docker and dependency audit.
- Admin invite creation, license issuance and grants now recheck authorization inside the writer transaction. Invite and audit writes are atomic. Admin durations reject booleans, strings and fractional numbers; grant paths must match exactly.
- Email verification resend rechecks the session and verification state under the writer lock, replaces tokens atomically and sends mail only after commit.
- Account deletion and image upload recheck current session state inside the writer transaction and share the existing SQLite/PostgreSQL writer lock to prevent stale requests and racing uploads from recreating images after deletion. Deletion also rechecks the password verifier; upload rechecks entitlement and verification. Stripe cancellation and object storage remain non-transactional external effects. Holding the global writer lock across external I/O is a correctness-first interim trade-off, not a scalable production design; implement a durable deletion state/outbox and per-tenant locking before commercial launch.
- Added four regression methods for revocation, invite/audit rollback, and invalid admin durations. No frontend source changes; complete new tests are pending Actions confirmation. No live data, Stripe calls or deployment.
- P0 still open: per-shop image quotas and image decoding, durable account deletion/reconciliation, session checks on remaining Stripe paths, rate-counter cleanup, managed accounting transitions, full restore and UI/accessibility review. Stripe remains disabled by default.

## 2026-12-13 P0 storage control and commercial UX increment

- Baseline 7335bdfd: CI 49099571451 and static security 49099571486 succeeded. Implemented per-tenant byte/object limits for local and S3 images, based on actual stored objects, including existing data. Duplicate content and non-growing repairs remain permitted after downgrade; storage errors fail closed. Atomic local writes preserve the previous file on a failed replacement. S3 deletion checks per-object errors and verifies the prefix is empty; local deletion no longer ignores failures.
- Added authenticated image usage API and settings dialog, accessible dialog naming, provisional plan limits documented in README. Rebuilt both generated client bundles using the exact textual build.py transformation (baseline output compared byte-for-byte before change). Added four Python regression methods including mocked paginated S3 and local failure handling, plus Chromium settings regression. New commit CI still needs confirmation; no production calls.
- Storage scans and global writer locks are interim; replace with a transactionally reserved quota ledger, bounded per-tenant locking and orphan reconciliation before scale. Full image decoding/pixel limits, S3 versioned deletion, safe backup consistency, merchant-controlled image reclamation and durable deletion workflow remain open. No actual cloud storage or real merchant pilot validated.
- Commercial direction recorded in docs/COMMERCIAL_PRODUCT.md; hypotheses and pilot targets are not public promises. Prioritize everyday merchant outcomes over feature count. No actual pricing, marketing campaign, payment or production activation authorized.

## 2026-12-13 daily merchant value increment

- Verified previous commit 8dac2b9: CI 49100060739 and static security 49100060664 completed successfully. Implemented today desk using HK dates and actual recorded cash, active/expiring hold follow-up, shipping and pickup queues, first-order guidance, combined paid-only pick list with private fields omitted from CSV, and read-only order-to-ledger exception check. No stored schema changes or invented bank reconciliation. Corrected misleading document export text: cloud images are references, and unsynced drafts are separate.
- Added two deterministic client tests and expanded Chromium desktop/mobile workflow regression. Both generated bundles rebuilt via the exact build.py textual transformation and checked against the pre-change baseline. Latest CI pending. No live customer metrics, deployment or actual billing.
- The read-only ledger check detects inconsistencies but does not enforce historical immutability, event transitions or bank settlement. P0 is still open; do not activate production. Next: enforce server-side historical integrity without blocking legacy correction/privacy erasure, strengthen stock and payment events, verify backups including images, and design independent identity/shop memberships. Pilot measure actual task times, accuracy and renewal intent; no claims of actual customer savings until evidence.

## 2026-12-13 platform admin console increment

- Baseline 8deada3 CI 49100725233 and static security 49100725225 both succeeded. Redesigned admin into responsive navigation, overview metrics and merchant filtering, manual billing confirmation, invite, audit and security pages. Active paid-plan entitlement is not revenue; list is bounded to 1,000 merchants and truncation is explicit. Removed unnecessary Stripe identifiers from the list.
- Persistent salted scrypt admin password (SQLite and experimental PostgreSQL singleton credential table); authenticated cookie session plus current password required, CSRF and rate checks remain in place, password update/audit and revocation atomic. First custom password disables bootstrap login and legacy bearer API; environment secret still signs sessions. Local interactive offline recovery is available with the server stopped. Credential hashes excluded from recovery/migration archives; use a fresh deployment bootstrap after restoring. No actual deployment or credential change performed.
- Added API regression covering restart, bootstrap rejection, revocation, merchant isolation, CSRF and offline recovery, plus browser password change and login. Admin is maintained directly as web/admin.html, no merchant bundle changes. Added encrypted SQLite backup/restore credential-stripping assertions and desktop merchant filter/grant confirmation plus mobile admin browser regression. Latest CI pending. Named administrator roles, MFA, production recovery runbook validation, full pagination and security audit remain outstanding.

## Local P0/P1 increment after a8ceb28

- Managed writes compare the locked prior document against order, cash and stock deltas. Historical discrepancies remain visible. Tracking projections are derived on the server. Image backup and restore validate content hashes and managed references. No bank reconciliation or live billing.
- SQLite adds identity, workspace and membership records at startup. Existing verified managed accounts can join other shops as editors or viewers. Each can read the full document. Named platform roles use TOTP. Merchant TOTP requires TALLY_MFA_KEY (preview creates a local key). Follow README.md before restoring or resetting administrator access. PostgreSQL migration rejects SQLite identity records.
- Merchant login shows a second factor only on challenge. Empty shops start with product creation or CSV import. Merchant cash and inventory charts and administrator trial and expiry charts derive from actual loaded records. No new runtime JS dependencies. Include `node tests/merchant_ui.cjs` in local regression.
- Pilot only. No production changes. Before launch verify a real staging restore with key escrow, reconcile membership and MFA changes, review image storage and remote object recovery, conduct independent access-control review, and test on physical devices. Historical priorities below are the original roadmap, not an assertion that all items remain open.

## Original roadmap (prioritized)

P0: check latest CI/logs, reproduce reported failures, improve test coverage; security audit of account isolation, recovery/session expiry and revocation, administrator access, rate limits, input/financial/inventory invariants, concurrency, data export and backup restore. Verify real Windows/Linux launch and browser UX. Never relax CSRF/HTTPS to fix development bugs.

P1: personal identity/workspace/membership schema with migration, clear roles, separate named admin identities and MFA; safe legacy conversion; preserve history and old records, use transactional migration and rollback rehearsal. Strengthen product/order forms, onboarding, mobile/iPad/desktop, stock list/photo views, fulfillment queues, privacy and accessibility. Review useful unmerged merchant workflows against current model; avoid duplicate sources of truth. Server-authoritative commercial operations and accounting invariants before real customer use.

P2: real SMTP and production deployment rehearsal, encrypted storage/backup restore, operational monitoring, license/renewal workflows, customer pilot with consent and fictional records initially, measurable business validation. No claims of paying customers or real revenue without evidence.

## Engineering workflow

1. Read current repository, commits and Actions; reproduce before claiming a bug fixed. Inspect related source and docs. Use GitHub connector or Codex/local repo when available.
2. Make coherent changes in source, regenerate bundles, add tests and inspect diffs. Commands: `python build.py`; `node test.cjs` (Node 22+); `python -m unittest discover -s server -p "test_*.py"`; `python tests/local_smoke.py`; Chromium `node tests/browser.cjs` after installing Playwright 1.57.0 and chromium. CI covers additional PostgreSQL, deployment/build and security checks. Never fabricate a test result.
3. Commit actual changes with clear messages, push validated work to main using a checked expected head. Preserve history; no destructive operations, secrets or live data without explicit authorization. Keep managed signup production flag off until gates pass.
4. Recheck Actions, fix failures, update this handoff when architecture, implementation or test status changes. Final report in Traditional Chinese: changes, actual test outcomes, commit/link, unresolved risks and next priority. Do not repeatedly ask for permission for routine approved development; ask only for genuinely necessary external credentials or destructive/production actions. No background promises.
