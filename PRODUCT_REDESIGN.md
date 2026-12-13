# HK product redesign — staged delivery

First increment: Hong Kong copy, landing page, transparent **proposed** pricing, overview dashboard, admin summaries and isolated in-memory /demo mutations. Existing authentication remains in place; do not promise self-service or password reset until the backend migration passes tests.

Next security gate: separate stable personal identities (verified login email) from shop membership and public contact fields; password hashes independent of data; authorized revisioned plaintext/server-managed documents; no plaintext client-side persistence by default; one-time hashed password reset tokens, expiry, rate limits, session revocation and no account enumeration. Legacy ciphertext must be migrated only after successful decryption with the existing password, preserve rollback backup and revision, reject downgrades, do not delete ciphertext until verified. Keep cross-tenant authorization, image privacy, HTTPS, backup encryption, audit logs, SQLite and PostgreSQL tests. Admin authentication and open signup require separate implementation, abuse controls and deployment verification.

Pilot proposed 90 days, HK$39 Starter, HK$79 Pro, HK$149 Business (not yet offered); no payment promises or unimplemented functionality in marketing.
