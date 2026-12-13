# Owner recovery and access control

## Implemented bridge for Tallymint-1

An authenticated, verified owner re-enters the password and any enabled factor in 店舖. The browser derives the existing document key locally, wraps it with an independent random 256-bit AES-GCM key and verifies the envelope by opening the existing document. AAD binds the recovery format, shop login and legacy salt. No existing document is rewritten at enrollment. The downloadable Tallymint-Recovery-1 kit contains the wrapping key and a separate 256-bit bearer token. Store it offline. Never email it to support.

The server stores the token digest and ciphertext. Presenting the token and enabled second factor releases the envelope and document with a five-minute replacement ticket bound to the current revision. The wrapping key remains in the browser. A bearer token exposed to the API is sensitive because the ticket can authorize replacing the document even without decrypting it. Use TLS and never log request bodies. The browser verifies decryption and re-encryption before submitting the new verifier input and ciphertext. Reset revokes owner and staff sessions and invalidates outstanding invitations, verification links, pending enrollment, tickets and the kit itself. Re-enroll after reset or password change. Old exports still require the previous password. An interrupted download requires re-enrollment. Lost password and kit together cannot be recovered through email.

This compatibility bridge does not implement the proposed independent data key and signature protocol below. Authenticated servers still see passwords. Do not claim zero-knowledge. See [factor and membership controls](IDENTITY.md).

## Current exposure

- In core.js (keyFor, seal, openSealed, decrypt), Tallymint-1 encrypts the entire shop under a PBKDF2-SHA256 password key (600,000 iterations). AES-GCM authenticates the username. A stolen export supports offline password guessing.
- ui.js sends the same password to /api/login before local decryption. server/app.py stores a separate scrypt verifier. A malicious server or injected script can capture credentials or decrypted data. This is not zero-knowledge. A stolen session also exposes private image routes, even without the document key.
- /api/auth/password/change replaces the verifier and document at the current revision and revokes other sessions. Changing the verifier alone strands the document. Email verification proves mailbox access only.
- IndexedDB shops, pending drafts and images have distinct lifetimes (ui.js vault, savePending, writeImageCache). Session revocation cannot recall downloaded copies.

## Proposed Tallymint-2 protocol

1. Give each existing owner and shop immutable, independent random IDs. Use a random 32-byte shop data key and a separate random 32-byte recovery secret generated in the browser. Store only encrypted key envelopes on the server. Keep recovery material out of URLs, telemetry, support tickets and browser persistence.
2. Use AES-256-GCM with a fresh 12-byte nonce per encryption and a 128-bit tag. Authenticate a fixed-order UTF-8 JSON array of format, shop ID, key generation and purpose. For envelopes also bind owner ID, wrapping generation and KDF profile. Use separate purposes for documents, drafts, image cache and each wrap type. Validate exact field sets, lengths and allowlisted versions before expensive work.
3. Wrap the same data key twice. Derive the password wrapping key with the existing PBKDF2 profile and a new random 16-byte salt independent of authentication. Derive the recovery wrapping key via HKDF-SHA256 with a separate random salt and purpose. Keep raw keys in memory only. The login password still reaches the API. A database thief can attack the password wrap independently of MFA.
4. For lost passwords require a short-lived, single-use verified mailbox challenge plus the enrolled second factor if enabled. This authorizes only a scoped recovery exchange. Require proof of recovery possession before replacing credentials, e.g. sign a server nonce using a separate signing key derived with independent HKDF context from the recovery secret. Bind nonce to owner, shop, revision, generation, expiry and action. Register the public key at enrollment. Never transmit the recovery secret or data key. Specify and independently review signing interoperability before enabling this path.
5. Locally unwrap, authenticate and validate the current document. Confirm new wraps with a round trip. Atomically consume the challenge, advance revision, replace verifier and wraps, rotate recovery material and revoke all sessions and pending auth challenges. Require fresh login. For suspected compromise rotate the data key and reseal the document as well. Old backups remain readable with their original secrets.

Owner warning before enrollment or reset: 「請將復原金鑰另存於安全地方。電郵驗證及雙重驗證備用碼不能解密店舖資料。若遺失密碼及復原金鑰，客服無法還原資料。」

## Migration and rollback

- Ship additive schema and dual readers first. Preserve strict v1 validation in server/app.py valid_file. Require explicit v2 support on login and writes for upgraded shops, including password changes. Reject stale service workers and downgrade attempts. Keep offline import of old files separate from replacing live data.
- Require recent owner authentication, resolve pending drafts on all devices or export encrypted copies, and verify a downloadable v1 snapshot against the current revision. Warn that old exports still require the old password. Rebuild image caches after upgrade. Never silently delete pending drafts.
- Decrypt v1 locally, reseal unchanged state, verify equality after opening both wraps and require the owner to re-enter the saved recovery secret. Stage only ciphertext. Fetch and verify staged bytes before promotion. Reserve explicit envelope overhead so migration never truncates over-quota shops.
- In one transaction recheck active owner, session, generation and revision, record a payload-bound operation receipt, install envelopes and document, increment revision and invalidate sessions. Preserve public links and existing receipts. Concurrent edits abort migration. On lost acknowledgement check committed state after login before retrying. Discard expired staging rows.
- Before commit, abort leaves v1 intact. After commit, roll back software only to a dual-reader build. Freeze writes if verification fails. Recover from a verified snapshot in isolation and reconcile newer revisions before any replacement. Never restore old sessions, revoked memberships or consumed recovery credentials. Quarantine restored tenants until reconciled against post-backup security events.

## MFA and employee boundaries

- Require fresh password verification to begin TOTP enrollment. Encrypt seeds with an independently managed versioned server key. Expire pending enrollment and activate only after a valid code. Store the accepted time step atomically and require strictly newer steps. Throttle by identity and IP across workers. Before completion issue only a short-lived challenge, no session, document or image access.
- Show random backup codes once, store only digests and consume conditionally in the login transaction. Require recent step-up for factor changes, recovery rotation, employee administration, deletion and sensitive exports. Rotate sessions and notify the owner on security changes. Audit actor, tenant, action, outcome and time without secrets.
- Bind sessions to distinct principals and active memberships. Require one owner per tenant. Use expiring, single-use invitations bound to tenant, intended verified identity and role. Check seat limits atomically at acceptance. Recheck membership and permission inside every mutation and scope every resource lookup, including images, by tenant. Revocation invalidates sessions and outstanding invitations.
- Keep whole-document routes, key envelopes, billing and grants inaccessible to employees. Provide narrow server-authoritative views first, e.g. stock clerks may receive goods but cannot export customers or issue refunds. Never share an owner password or whole-shop key.

## Release gates

Test v1 imports and v2 round trips across browsers, wrong secrets, modified metadata, cross-shop swaps, stale clients, concurrent migration and edits, failed commits, lost responses, pending drafts and isolated restore. Race duplicate TOTP, backup code and invite requests across workers. Verify revoked sessions, wrong-tenant image IDs, expired challenges and employee calls to owner routes fail on SQLite and PostgreSQL. Require independent security review before rollout.
