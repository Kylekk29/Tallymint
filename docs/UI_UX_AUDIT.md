# Tallymint UI/UX audit — 2026-12-14

## Scope and evidence
Baseline main c5bc4d8 (P1 merge); exact head c8dfc73, CI 49195243211 and static security 49195243131 passed. Reviewed all 14 screenshots from browser artifact 16710271052: desktop/mobile landing, overview, demo order, first product, simple mobile product, login desktop/mobile, admin desktop/mobile and three public tracking views. Audited current merchant UI, styles, core flow interfaces, admin, landing and tracking source. Verified source hashes of core.js, ui.js and page.html against main; local baseline node test.cjs (21 groups), tests/merchant_ui.cjs and tests/specs.cjs passed. Screenshot review is not a real-device or human accessibility certification.

## Findings and changes
| Surface | Finding | Severity | Change |
|---|---|---|---|
| Overview | Mobile operations hidden below charts; cash labels and HK$ broken across lines | P1 | Task-first DOM order, stacked cash tiles, clear row buttons and recent order layout |
| Product catalogue | List mode implied every sale was a reservation; viewer right column wasted space | P1 | Use 加入訂單, 已預留; viewer single-column catalogue and read-only detail |
| Direct/hold checkout | Returning to cart discarded customer fields; duplicate submit/escape risk | P1 | Retain cart-specific fields only in volatile memory; reconfirm payment; guard active submit and focus errors |
| Orders | Search reset on render; all non-hold statuses green; no count | P1 | Persistent search, multi-word filtering, count, reset, time sorting and neutral/attention status styles |
| Customer | Search reset; vague result count | P2 | Persistent filter, result count and consistent 查看紀錄 |
| Fulfilment | Cross-page navigation could retain unrelated old search | P1 | Reset search when entering new queue, preserve when filtering within it |
| Cashbook/reports | Existing manual entry and gross margin/cash distinction retained; amounts not bank-confirmed | Review | Improve navigation and task detail; no accounting policy changes |
| Settings/permissions | Role descriptions contradicted server-side viewer projection; redundant viewer more menu | P0 UX/privacy | Correct descriptions, hide irrelevant routes, clear drafts on role/workspace reset |
| Modal | Errors below fold, keyboard focus lost, weak network feedback | P1 | Error focus/scroll, busy state, opener focus, single form submit |
| Admin | Mobile nav changed view without returning to top; errors offscreen | P1 | Skip link, focus heading and scroll, error focus and accessible alerts |
| Landing | Demo presented reservation as mandatory and unapproved price examples | P1 | Direct order/reservation choice; no speculative public price display |
| Public tracking | Existing status live region; refresh target small | P2 | 44px touch refresh and matching theme |
| Responsive/keyboard | Baseline only partial viewport coverage | P1 | Add all merchant pages at 320/390/820/1366; screenshots at 390/1366 |

## Verification and contrast follow-up
- First audit commit c24308b: full CI 49197984029 and static security 49197984013 passed, including Chromium checks across eight views at four widths (32 page/viewport combinations). Reviewed eight updated 390px screenshots from artifact 16710908588. These are synthetic screenshots, not physical-device testing.
- Measured outline contrast against white: merchant gold #e9a432 approximately 2.14:1; replace with #08785d approximately 5.45:1, and use #aff4ce on dark desktop sidebar. Admin and landing use the same dark green focus outline. Add computed outline-colour regression at four widths. This is a targeted contrast fix, not full accessibility certification. Initial follow-up CI 49198499841 exposed a test setup issue: pointer-mode programmatic focus did not activate :focus-visible. Updated regression to enter keyboard modality and assert :focus-visible, solid 3px outline and correct colour. Corrected follow-up CI pending.

## Constraints and further work
- Incremental audit, not WCAG 2.2 AA certification. Need screen-reader testing, zoom/reflow, high contrast, focus/target-size and colour contrast verification, Safari/WebKit and real devices. Focus restoration is best effort if a render replaces the opener.
- Measure clicks/time, real merchant feedback and large-catalog performance; screenshots are synthetic. No savings or revenue claims.
- PWA icon still uses older purple identity; review installed app branding separately. No new native client implied.
- Server expiry, independent post-refund return, restore rehearsal, production/legal review remain open. Editor remains broad trusted operational role. No live data, domain, billing or external messages changed.
- Merge only after exact CI passes.
