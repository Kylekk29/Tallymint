# Tallymint Product Experience V2 Roadmap

Owner-approved development direction, 2026-12-17. This is the new outcome-based work queue; the original 488-row tracker remains historical evidence and a source of unresolved safety, data and release blockers. Do not delete it or promote any historic status. Inboks informs grouped navigation, calm workspace and independent scrolling; WoWlix informs stepwise onboarding, not visual branding. Preserve the existing zh-HK brand, data model, authentication, tenant/role guards and commercial policy. No production deployment or real charging.

| ID | Priority | Outcome | Current evidence / status | Acceptance / next action |
| --- | --- | --- | --- | --- |
| TM-01 | P0 | Grouped, collapsible sidebar and responsive shell | Desktop/mobile shell implemented; independent role/markup/focus checks passed; browser acceptance pending | TM-01-A: desktop independent scroll, keyboard, mobile navigation and viewer/tenant tests |
| TM-02 | P0 | Own-email registration and three-step onboarding | Three tasks incl. isolated practice, persisted progress and inline home checklist; isolated markup/core checks passed; WSGI/browser/SMTP pending | TM-02-A: OTP lifecycle, persistent real progress and isolated practice |
| TM-03 | P0 | Today's follow-ups | Unique follow-up list, linked counts, server-sampled monotonic clock, unknown deadline handling and stale sync indicator; isolated boundary checks passed; live routing pending | TM-03-A: unique orders, overlapping reasons, correct filters and roles |
| TM-04 | P0 | Account and shop settings | Existing email/MFA retained; personal/shop names separated, dirty/stale guard checks passed; full auth/browser pending | TM-04-A: edit/cancel, conditional MFA, email change and immutable IDs |
| TM-05 | P0 | Consistent UI and micro-interactions | Shared name-editor status and modal focus recovery checks passed; full component/browser verification pending | TM-05-A: dirty/saving/error/conflict, keyboard and mobile |
| TM-06 | P0 | Fast checkout and independent reservation | Distinct checkout/reservation explanations; sequential last-item, cancellation, payment and delivery source checks passed; concurrency/browser pending | TM-06-A: last-item concurrency, unpaid hold, release and conversion |
| TM-07 | P0 | Preview and copy reply | Existing preview hardened; isolated privacy, stale/session, no mutation and mocked clipboard checks passed; real browser/clipboard pending | TM-07-A: accurate state, privacy and clipboard fallback |
| TM-08 | P0 | Mobile and iPad | Physical device tests NOT RUN | TM-08-A: full flow, 320px, zoom and keyboard |
| TM-09 | P0 | Landing, demo and plans | Existing isolated demo/landing; pending review | TM-09-A: demo isolation, accurate pricing and signup |
| TM-10 | P0 | Transaction integrity, safety and release gate | NO-GO; unresolved historical safety evidence retained | TM-10-A: full regression, tenancy, concurrency, restore, SMTP, true devices, exact CI |
| TM-11 | P1 | Product images, variants and stock display | Existing stock, search and archived variants; fixed extra-only gallery indexes and previous/next navigation; isolated photo-list checks passed; browser/import pending | TM-11-A: archived variants, images, CSV and history |
| TM-12 | P1 | Customers and historical orders | Existing CRM/history and role/flag guards; added stale-profile and tenant/session guard on edit; full API/browser pending | TM-12-A: role, privacy and history |
| TM-13 | P1 | Reliable reporting | Existing reports and daily CSV; Today and daily sales default date use server-sampled HKT; isolated midnight test passed; totals/API/export acceptance pending | TM-13-A: API/UI/export totals, HKT and isolation |
| TM-14 | P2 | Staff handoff | Deferred until approved pilot need | TM-14-A: handoff independent of transactions |
| TM-15 | P2 | Optional public catalogue | Deferred until approved demand and privacy review | TM-15-A: explicit allowlist, publication and withdrawal |

Next: verify TM-01 in browser and real devices, then TM-02/03/04/05. Pull any unresolved safety and data integrity issues forward into TM-10 immediately. The legacy tracker and its validator continue to operate; V2 is the prioritization queue, not a replacement for safety gates or acceptance evidence. Existing approved brand tokens and commercial policies take precedence over candidate values. No item is accepted solely from source changes.
