# Tallymint · IG Shop Manager 0.9

Local-first Traditional Chinese inventory and order application. Open Tallymint.html with a current desktop browser. It opens in a fictional demo. Select 登入 then 首次使用？建立店舖 for encrypted local storage. Read GUIDE.txt before testing. See PILOT.md for market validation.

## Deployment

Serve only the contents of web/ at a stable HTTPS origin to offer a web app for mobile installation. Keep source, licence issuer, owner keys, backups and merchant data outside the published directory. Build output is already included. No external JavaScript dependencies, analytics, automatic payment processing, shared database or Instagram login. Do not use multiple independent copies against the same inventory. Changing origin requires a manual backup and restore.

## Rebuild and test

Run python3 build.py from this directory with Python 3.10+ to rebuild Tallymint.html, web/ and License-Desk.html from the source. Run node test.cjs using Node 22+ for the business logic, encryption and simulated UI tests. Test the browser on the target devices separately.

The optional unsigned Windows x64 launcher opens the adjacent Tallymint.html via the default browser. Build on Debian x86-64 with GCC 14, binutils, libLLVM-19 and Python 3 using bash desktop/build.sh. Windows alternative with Visual Studio Developer Command Prompt

    cl /O1 /GS- /Zl desktop\Launcher.c /link /nodefaultlib /entry:start /subsystem:windows kernel32.lib shell32.lib user32.lib /out:Tallymint.exe

## Data and licensing

Shop content is stored as an AES-GCM encrypted JSON snapshot per username in IndexedDB. Account names, salts and record metadata remain visible. A PBKDF2-SHA256 password-derived key is held in memory while signed in. No password recovery. The local store uses transactional compare-and-swap on the last IV to catch conflicting edits in other tabs. A fresh backup is essential after each session. Never process untrusted backup files. This pilot has not had an independent security review.

The client checks signed ECDSA P-256 licences for the local shop ID and device time. public.json is the verification key. The matching signing key is deliberately excluded. Only use keys.py in a new distribution with an empty owner/ folder and Python cryptography installed. It rotates the public key and requires rebuilding and reissuing every licence. Keep owner/ offline and never commit it.

## Limits

Local pilot only. No automatic transfer, settlement, direct message, courier dispatch, cross-device synchronisation, shared roles or background server job. Waiting list supports full allocation to a pickup hold only. Confirm funds and refunds separately. Stock checks and expiry apply while running or on reopening. Account reset, modified software or a changed system clock can defeat local limits. Maximum encrypted snapshot size is about 95 MB. The limits are pilot product settings, not a throughput benchmark. No native mobile binary is included.


## Tallymint Cloud

This repository includes a single-server cloud API, shared shop account, revisioned sync, private product-image storage, Stripe Checkout/Portal integration, admin invite portal and deployment scaffolding. See CLOUD_ARCHITECTURE.md. The Windows launcher opens the hosted HTTPS app using desktop/Tallymint.ini; it is not a native offline client. Configure Stripe, domain, server and object storage before selling subscriptions.
