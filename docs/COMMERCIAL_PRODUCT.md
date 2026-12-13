# Tallymint — commercial product strategy and launch gates

This is a product hypothesis and engineering decision record, not evidence of market demand or an approved price list. Keep the current safety gates and central architecture.

## The product to sell

A Hong Kong IG shop operator should be able to answer four questions immediately: what can I sell, who owes me money, which orders need delivery, and what did I actually earn? Sell a single daily workflow, not a collection of modules.

- 10-minute migration: existing SKU CSV import with a preview, duplicate detection and explicit starting stock; guided first product and first real order. Existing import is a foundation, not proof of migration usability.
- DM-to-order desk: fast search and product photos, copy a localized order summary and share a revocable customer tracking link without requiring a storefront. Keep customer messages manual initially; do not promise Instagram/WhatsApp API integration.
- Money confidence: distinguish order total, deposits, paid balance, shipping cost, actual cash movement and refunds. Server-authoritative events with immutable historical line prices; never silently rewrite old transactions.
- Dispatch desk: pick/pack/ship queues, local pickup and SF-style delivery workflows, printable packing summary and tracking links. No courier integration claims before contracts/API validation.
- Data ownership: reliable CSV export, explain exactly what image and customer data is included, migration/recovery drills and merchant data deletion verification.
- Merchant collaboration: independent owner identity, shop memberships, least-privilege staff access, scoped audit history. Keep an owner-only MVP until isolation and permission tests pass.

## Daily value increment
Implemented a Hong Kong day-boundary action desk, first-order onboarding, deadline-ordered payment follow-up, paid-only consolidated picking with a privacy-minimized CSV, and read-only reconciliation for the existing full-payment/full-refund model. These are real workflow features, not estimates of time saved. Compare the same 10-order scenario with a shop's existing workflow: measure elapsed time, incorrect picks, missed follow-ups, and cashbook exceptions before and after; record results only with participant consent. Do not invent ROI or retention, or use private customer data for product analytics. CSV and read-only access remain available after subscription expiry. Future deposits/partial refunds must update the reconciliation rules together with server-side event semantics.

## Pilot and evidence

Proposed design-partner pilot after P0 gates: 3–5 consenting shops, synthetic sandbox first, then carefully authorized real data in a staged deployment. No paid acquisition before a working onboarding and support workflow. Suggested trial targets (not measured outcomes): first valid SKU and order within 10 minutes; 4 of 5 operators complete order-to-dispatch unaided; zero unreconciled stock/ledger differences on scripted cases; every participant can export and recover a test shop. Measure activation, weekly active merchant workflows, repeat order usage, support burden, churn reasons and voluntary willingness to pay. Avoid storing customer content in analytics; start with aggregated counts only, with documented retention and access controls.

## Commercial constraints

Pricing HK$39/79/149 remains an unvalidated proposal. Validate total cost per shop (storage, DB, backup, SMTP, support, payment fees) and actual willingness to pay before publishing. Keep manual billing until duplicate charging, refund, and webhook reconciliation tests pass. Plan limits must be transparent; never lock a shop out of existing records or export after expiry.

## Release order

P0: secure data and recovery, bounded resources, accounting invariants, cross-tenant and browser regression. P1: the merchant daily workflow and stable identity/membership; stage migration and verify rollback. P2: monitored HTTPS/SMTP and production-like backup restore, support runbook, privacy/compliance review and consented pilot. P0 is not complete merely because CI is green. Maintain a public launch gate checklist; no production deployment or real charging without Kyle's explicit authorization.
