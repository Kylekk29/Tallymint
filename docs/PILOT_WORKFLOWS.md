# Merchant pilot and acceptance

Use staging with synthetic shops only. Keep Stripe disabled. There is no approved price, live customer acceptance, or production cutover.

## Trial and manual renewal

1. Start with an operator-issued invitation. Verify the shop's email. In 店舖, download a recovery kit, store it separately from existing exports and set up owner TOTP. Keep the eight emergency codes offline and separate.
2. Open 營運中心. Choose new stock or a reviewed one-way import. Import makes legacy document sync read-only for that shop. Resolve holds and pending drafts first. Export both the encrypted shop file and the separate operational JSON. The latter contains readable business data, so restrict access.
3. Create a supplier and issue a PO. Receive in two deliveries, check the new unit cost, place a hold and collect a deposit. Confirm the sale and collect the balance. Use different manual references. Check the downloadable receipt, issue a partial refund, choose whether to restock and compare the original-cost movements and cash report.
4. Add a consented customer alias, verify order history and export, then withdraw consent by deleting the alias. Never put contact details or bank credentials in reference fields. For retention, review aliases monthly and delete unnecessary ones. Keep a restricted deletion log outside the snapshot for recovery reconciliation.
5. Invite sales and stock employees in separate browser profiles. Confirm restricted records and owner keys are inaccessible. Revoke a member during an open session. Verify the next write fails. Close exported files and clear shared workstations.
6. At plan expiry, validate read and export, refuse new writes and preserve excess records. Verify the shop username independently and reconcile the bank statement externally before an operator grants access or issues an account-bound licence. Redeem once, refresh a second device and verify the same expiry. Reject a second redemption. Merchant customer payments never update SaaS entitlement.

## Account erasure

A confirmed deletion atomically removes the shop and creates a durable erasure job before contacting external providers. Username reuse is blocked while cleanup is outstanding. HTTP 202 means an operator must reconcile the job. Monitor erasure_jobs and resolve promptly. With workers stopped, verify the target environment and external subscription status independently before using the offline maintenance command python server/app.py retry-erasure USER --offline. Never run concurrent retries. After a timeout or interrupted cancellation, verify the provider state before retrying. Never replay restored jobs against production automatically. Reconcile backups and object versions separately within the retention window.

## Internal pricing hypotheses

These monthly HKD figures are proposals for interviews. They are not public offers. No provider price IDs are configured here.

| Tier | Proposed monthly HKD | Staff seats | Distinct images | Ledger SKUs | Ledger orders |
| --- | ---: | ---: | ---: | ---: | ---: |
| Trial | 0 | 1 | 60 | 30 | 30 |
| Starter | 68 | 2 | 1000 | 500 | 2500 |
| Pro | 148 | 5 | 4000 | 2000 | 10000 |
| Business | 298 | 20 | 20000 | 10000 | 25000 |

Order caps are cumulative, including expired reservations. Check the impact on established shops before launch. Images are counted by content hash, including legacy objects discovered at first upload. No automatic deletion on downgrade. Keep Stripe test-mode credentials and synthetic webhooks in an isolated sandbox if separately provisioned. Never infer settlement from a checkout redirect.
