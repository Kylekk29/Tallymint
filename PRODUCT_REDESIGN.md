# HK product redesign — staged delivery

Historical design snapshot. Refer to [the current handoff](HANDOFF.md) and [merchant guide](docs/MERCHANT-GUIDE.md) for the 60-day trial, automatic URLs and current deployment status.

First increment: Hong Kong copy, landing page, transparent **proposed** pricing, overview dashboard, admin summaries and isolated in-memory /demo mutations. Existing authentication remains in place; do not promise self-service or password reset until the backend migration passes tests.

Next security gate: separate stable personal identities (verified login email) from shop membership and public contact fields; password hashes independent of data; authorized revisioned plaintext/server-managed documents; no plaintext client-side persistence by default; one-time hashed password reset tokens, expiry, rate limits, session revocation and no account enumeration. Legacy ciphertext must be migrated only after successful decryption with the existing password, preserve rollback backup and revision, reject downgrades, do not delete ciphertext until verified. Keep cross-tenant authorization, image privacy, HTTPS, backup encryption, audit logs, SQLite and PostgreSQL tests. Admin authentication and open signup require separate implementation, abuse controls and deployment verification.

Pilot proposed 90 days, HK$39 Starter, HK$79 Pro, HK$149 Business (not yet offered); no payment promises or unimplemented functionality in marketing.

## Account backend increment
Opt-in TALLY_ACCOUNT_V2=1 introduces managed documents, verified unique email sign-in, 90-day self-service registration, password reset and explicit authenticated legacy conversion. Do not enable until SMTP, encrypted backups, restore and browser integration have been validated. Legacy conversion decrypts the exact stored ciphertext on the server and checks the expected revision; existing legacy users without a unique verified email must resolve that before conversion. No legacy ciphertext can overwrite a managed document. Managed documents are readable by the server; protect database storage and backups. Personal identity/membership tables and frontend integration are separate outstanding work.

Legacy migration now requires a fresh successful verification within 24 hours, not only the historical email_verified flag. Reset tokens use a URL fragment rather than a server-visible query string. /shop/<slug> serves the application shell, not shop data.

## Frontend opt-in
New signup and reset screens and /shop/<slug> sign-in entry use TALLY_ACCOUNT_V2=1. Managed drafts remain in memory; image cache uses an ephemeral session key. Separate identity/membership tables remain outstanding. Public pricing is proposed pending deployment validation.

Managed pilot entitlement: 90 days, 500 variants, unlimited orders subject to 4 MiB document quota. Server rejects new writes beyond applicable item limits; legacy quotas remain unchanged. Public and login emails are distinct, but the storage model still supports exactly one workspace per account. No actual payment plan has been activated.

Admin now uses a short-lived server-side revocable cookie session in the browser (legacy bearer API retained). Admin password rotation invalidates existing sessions; backups and restores omit admin sessions. This still uses a single platform secret; named administrator accounts and MFA are not yet implemented.

Session audit: managed accounts resume from the secure server session on refresh; explicit login rotates the browser's previous session; /demo never resumes an authenticated session. Workspace mismatch falls back to login. Signed-out app screens use focused authentication layout instead of interactive-looking sample data. Legacy accounts still require password for decryption.

Merchant UX: new derived customer records and fulfillment queues, mobile More navigation, Hong Kong shipping labels, refresh regression. Customer records are derived from existing order customer identifiers, not a standalone CRM or Instagram integration.

Managed-data audit: server-side schema validation checks duplicate SKU/variants, item and order identities, stock reservation totals, line totals, monetary bounds, tenant-scoped image URLs, date formats and prototype-shaped keys. Rejects invalid snapshots without revision changes; new managed registration accepts empty business records only. Legacy conversion requires validation and is rejected without changes if data needs repair. No automatic repair of merchant records.

Real-browser regression detected a remaining legacy IV lookup in managed PUT /api/shop (HTTP 500). Replaced with format-aware file_iv. Added server-side successful managed-write assertions in the integrity test; no production data affected.
