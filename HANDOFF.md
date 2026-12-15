# Tallymint — commercial development handoff

## Latest handoff — merchant checkout, orders and owner guide

- Product baseline `d2a92722ce063cf8dbb5f0af09f4184593f1a26d` on `main`. Workbench opens original records directly; narrow checkout exposes both the basket and direct checkout; confirmed orders offer order number, reply preview and next sale. Order filters are inclusive Hong Kong dates with 25 rows per page.
- SQLite `onboarding_progress` is created on app start. Owner tutorial actions are revision-checked. Checklist uses committed shop records. No trial activation or billing data is changed by the guide. Existing SQLite data and old backups need no conversion.
- Settings subscription has three entries (pay/renew, redeem, history). Private proof, receipts and review remain under their linked records. The admin list pages the existing response capped at 1,000 shops. Public pricing is still unapproved.
- Chromium demonstrated that a lost HK$1 sale response, including reload, can be reconciled to the original order, with one payment only. Owner skip/reload/resume and Windows/Linux Launcher were exercised. Chromium/WebKit simulated layouts are not physical mobile or Safari verification.
- Use `python validate_tracker.py` for 488 IDs, or `--check-actions` to check historical VERIFIED run references. Key follow-up IDs: `F01` real devices, `F22` large order lists/date filters, `C12` onboarding restore and cross-device UI, `J12` merchant-browser upload/retry. Retain per-ID acceptance in the tracker. Production remains NO-GO.

## Continuous development — Batch A (2026-12-15)

- Starting remote main `3b3816435269d49dde54177ae40cac284661e762`: Tallymint CI [49551752346](https://github.com/Kylekk29/Tallymint/actions/runs/49551752346) failed on the Linux cookie assertion and a missing Settings action. Windows launcher was cancelled by the matrix.
- Launcher smoke now parses attributes and checks local TLS, HTTP upstream with an external HTTPS Origin, explicit plain LAN HTTP, simulated private Codespaces forwarding, and production refusal of development HTTP. These cases passed on the local Windows checkout. No live Nginx staging or live Codespace was used.
- Restored the Settings entry for cloud image usage. The prior browser run reached that missing entry after passing sign-up, verification and email preferences.
- Production release remains NO-GO.

## Start here

- [Documentation index](docs/README.md) groups merchant, operations, engineering and test references. [DeepSeek handoff](DEEPSEEK_HANDOFF.md) gives the full scope, acceptance criteria, and do-not-rebuild list.
- [Master plan](Tallymint_Commercial_Master_Plan_v2.1_P0-P2.md) defines requirements. [Tracker](docs/COMMERCIAL_DEVELOPMENT_TRACKER.md) records per-ID status and evidence. [Release acceptance](docs/V1_RELEASE_ACCEPTANCE.md) controls release.
- `python main.py --temporary` runs an isolated local HTTPS test server. The Windows virtual environment entry point is `.venv\Scripts\python.exe`. Use only fictional records. See [deployment and local configuration](docs/VPS.md) for explicit development LAN/proxy modes.
- Edit `page.html`, `core.js`, and `ui.js` as needed. Run `python build_frontend.py`. Merchant navigation is in `ui.js`, admin is in `web/admin.html`, and public landing is in `web/landing.html`.
- Keep hosted commercial policy, Coupon, Service Redemption, billing and Demo flows on their current code paths. Current public trials run 14 days from registration; verification gates use. Older saved deadlines stay in place. Experimental PostgreSQL remains outside production scope. Approved payment facts and release gates are in the [operator runbook](docs/VPS.md).
- Historical handoffs and earlier estimates are available through the repository history for `HANDOFF.md`. Current release and testing evidence is in [CHANGELOG](docs/CHANGELOG.md) and [TEST_REPORT](docs/TEST_REPORT.md).
