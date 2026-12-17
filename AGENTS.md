# Tallymint — repository agent instructions

## V2 owner priority override (2026-12-17)

Use [Product Experience V2 roadmap](docs/PRODUCT_EXPERIENCE_V2_ROADMAP.md) as the active outcome-based queue (TM-01–TM-15). The 488-item tracker remains historical evidence and a source of safety/release blockers; keep its validator and existing acceptance requirements. Prioritize TM-01–05, advance TM-10 blockers immediately, then remaining P0. Keep existing approved commercial policies and architecture; no unverified status promotions. Earlier queue instructions below are subordinate to this override.

## Objective and authority
Deliver the existing P0–P2 commercial master plan incrementally, with evidence for every ID. This is a Hong Kong IG/WhatsApp small-shop operations product, not an e-commerce storefront. Preserve the green brand, natural zh-HK wording, HKD, HKT presentation and the existing Python WSGI/SQLite/Vanilla JS stack. Do not invent prices, launch dates, test outcomes or commercial approvals.

Use the current user's instructions for commit/push authority. If authorized, commit and push **only your scoped, reviewed and tested changes** to main; otherwise leave them local with a clear diff. Never force-push, reset --hard, delete a local database, deploy production, make real payments, contact third parties, or stage unrelated user changes. P3 is excluded.

## Owner priority override (2026-12-16)

The master plan and tracker now classify the owner-selected inventory, order management, CRM and reporting scope and direct dependencies as P0. Follow those current IDs, not historic counts or P2 labels. Existing P0 safety/transaction/privacy/release guards take precedence; validate implemented features before adding new ones. Complete remaining P0 before P1/P2. This does not authorize live charging, policy changes or P3.

## Start once, then execute
1. Run git status --short --branch, git rev-parse HEAD, git fetch origin and check origin/main and exact-head Actions. Inspect existing dirty diffs. Do not assume local changes are yours. If a fast-forward would overwrite them, preserve them and work on a nonconflicting scope; report the conflict. Do not silently stash, discard or include them.
2. Read HANDOFF.md, docs/archive/DEEPSEEK_HANDOFF.md, the master plan and tracker schema. Run python validate_tracker.py. Use task_queue.py for bounded task context instead of repeatedly loading the entire 488-row register.
3. Bootstrap the actual test environment. Use repository virtualenv and CI-pinned Node browser dependencies; do not treat a missing browser binary as a reason to stop all development.
4. Choose a coherent set of related IDs and inspect existing source/tests. Implement missing behavior or validate existing behavior. Do not spend a whole round merely mapping files or producing a new roadmap.
5. Run targeted regression and browser paths, build canonical assets, update evidence for each affected ID, then continue the next executable batch within the available session. If a specific step is blocked, record why, continue an independent task, and keep truthful status.

## Mandatory UI/UX standard (owner-approved direction, 2026-12-16)
Read [docs/UI_UX_DESIGN_STANDARD.md](docs/UI_UX_DESIGN_STANDARD.md) before any merchant, admin, landing, onboarding, copy, accessibility or PWA UI work. Apply the human-centred, modern, readable, icon-first (not icon-only), natural zh-HK requirements incrementally. Keep existing brand and architecture, use real task-based acceptance and preserve all transaction/security invariants. Use the existing 64 UX + 28 PAGE-UX and related P0–P2 tracker rows; no duplicate register or status promotion based on design documents. In each affected batch include before/after flow evidence, responsive and keyboard tests, and explicit physical-device/user-testing gaps. P0 safety and merchant core workflows take precedence over cosmetic redesign.

## Compact task queries
- `python task_queue.py --ids F01 F02 F03 F04 F25 F26 PAGE-UX-13 PAGE-UX-14 PAGE-UX-15`
- `python task_queue.py --group original --priority P0 --limit 12`
- `python task_queue.py --group technical --limit 12`
- `python task_queue.py --group micro --limit 12`
- `python task_queue.py --group page --limit 12`
- `python task_queue.py --include-blocked --limit 12`
The queue is read-only and ranks pending tests, partial work, and unreviewed work within each priority. It does not resolve technical dependencies or replace the master plan. Explicit IDs show all tracker fields, including historical evidence and blockers. `python validate_tracker.py --write-summary` regenerates totals; `--check-actions` verifies cited workflows with gh. Do not modify requirements or invent a new status vocabulary.

## Execution and validation
- Use the latest row, not a stale prose summary. VERIFIED is not a reason to rewrite code; PARTIALLY IMPLEMENTED needs its residual gaps; IMPLEMENTED — TESTS PENDING requires relevant executed tests; NOT REVIEWED needs actual inspection; BLOCKED requires precise evidence; DEFERRED P3 stays deferred.
- 488 IDs must remain independently traceable: 270 original P0–P2, 7 original P3, 119 technical (including 2 deferred P3), 64 UX and 28 PAGE-UX. Related IDs may share implementation/tests but each requires its own acceptance outcome.
- Default first tasks: checkout, orders, onboarding, merchant payment proof; then drain remaining P0, P1 and P2, plus all technical/UI requirements. Active safety failures outrank visual polish.
- Source files: ui.js, core.js, page.html, web/admin.html, web/landing.html, server/. Never directly patch generated Tallymint.html or web/index.html. Run python build_frontend.py and update the PWA cache version when assets change. Review git diff and stage explicit files only.
- Tests: Python and JS targeted tests, browser E2E, tracker validator, launcher smoke and appropriate security/integration/concurrency/migration/restore tests. Run broader CI before marking release-sensitive acceptance. Verify Chromium/WebKit separately; they do not count as physical Safari/iPhone/Android testing.
- For a missing Playwright browser, use the existing local Node dependencies or the versions pinned in .github/workflows/ci.yml. On Windows: npm install --no-save --no-package-lock playwright@1.57.0 jsqr@1.4.0; npx playwright install chromium (and webkit where supported). Do not upgrade dependencies arbitrarily. If network or installation is unavailable, log it and run available unit/API tests while moving to independent tasks. Never fake browser results.
- Use UTF-8 explicitly in PowerShell/Python: chcp 65001; $env:PYTHONUTF8 = '1'; [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new(); use Get-Content -Encoding UTF8 or Python read_text(encoding='utf-8'). Do not perform text substitutions on mojibake.
- Before pushing: check local/remote divergence, preserve unrelated changes, include generated bundles/cache and relevant tests/docs together, and inspect staged diff. After pushing check exact-commit CI; repair regressions instead of accumulating unrelated changes. Historical green runs do not verify a new commit.

## Non-negotiable invariants
Persistent database authority for committed business state, demo sessions, onboarding, grants, coupons, payments, jobs and audit events. RAM is transient only. Keep private attachments in safe persistent storage until BLOB policy approval. Use server-side tenant/role/entitlement/Origin validation, immutable order/price and ledger evidence, integer minor currency units, transaction atomicity, revisions and idempotency. Distinguish inventory on hand/reserved/available, unpaid hold versus direct order, refund versus physical return, buyer payments versus platform subscription, coupon versus service redemption versus referral. Do not weaken HTTPS/cookies/CSRF to make tests pass. Plain HTTP is explicit trusted-LAN development only.

Maintain 14-day new trial policy from registration, old deadlines intact, HK$68 unapproved test price, manual billing, no Stripe, no live charging, no zero-due coupon or cross-plan redemption without approval. P3 and production release remain NO-GO until separate acceptance.

## End a session with usable work
Record the actual changed files, IDs, tests and counts, commit/CI, remaining gaps, blocked reasons and exact next ID in the canonical tracker and HANDOFF.md. If incomplete, preserve coherent tested increments rather than claim completion or request permission for every routine authorized change. Never count planning, file reads, cosmetic edits without validation or test skips as VERIFIED. A successful run of validate_tracker.py proves register structure, not product functionality.
