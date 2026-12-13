# Tallymint cloud pilot (not yet production-ready)

This branch adds an initial single-server API and HTTPS deployment scaffold. It is deliberately separate from the local-first v0.9 client.

## Important status

The existing browser client still uses its local IndexedDB vault. It does **not** yet call this API for registration, login, or synchronisation. Deploying this scaffold alone will not make existing desktop/mobile clients share data. The API is a foundation for the next integration step, not a finished SaaS release.

## Architecture target

- One shop identity and one canonical encrypted shop document on the server.
- All authorised devices for that shop use the same server account and dataset.
- Password authentication is server-side; the encrypted document remains encrypted with the shop's client-side key.
- Product photos are cached locally by the browser/PWA and uploaded as part of the encrypted shop document in this first pilot. A later release should move image blobs to object storage with content hashes and per-shop access control.
- Optimistic concurrency uses the current document IV as a version token. If another device has saved first, the server rejects the stale write with HTTP 409 instead of silently overwriting data.

## API scaffold

- POST /api/register — invite-only account creation
- POST /api/login — login
- POST /api/logout — revoke current session
- GET /api/shop — fetch the canonical encrypted shop document
- PUT /api/shop — compare-and-swap encrypted document update
- GET /api/health — health check

The server stores only the encrypted document and a password verifier. It does not need the shop decryption password.

## Run locally

Requires Python 3.12 and Docker Compose.

1. Set TALLY_DOMAIN to a domain pointed at the server.
2. Set TALLY_ORIGIN to the exact HTTPS origin.
3. Run docker compose up --build -d.
4. Generate an invitation on the server: python server/app.py invite --days 90 --valid 7.
5. Configure monitoring, backups and restore testing before any real customer data is used.

The server uses SQLite for a single-node pilot, not a horizontally scaled production deployment. Keep the volume persistent and encrypted at rest. Use off-site encrypted backups. Never expose the SQLite file or invite token.

## Required before commercial launch

- Integrate the browser client with these endpoints; remove local IndexedDB as the authoritative shop database.
- Add conflict-resolution UI and retry queue; never silently discard unsaved changes.
- Move photos to private object storage with signed upload/download URLs and image thumbnails.
- Add account recovery, email verification, MFA option, audit logs, subscription billing, cancellation and licence enforcement.
- Add migrations, automated API/browser tests, rate limiting at proxy, monitoring, alerting and restore drills.
- Obtain privacy/legal review for Hong Kong Personal Data (Privacy) Ordinance compliance, retention, deletion and cross-border hosting.
- Replace SQLite with managed PostgreSQL before multi-instance scaling.
- Configure a real domain, server, backups, billing and support contact.

Do not advertise this branch as a finished paid SaaS.