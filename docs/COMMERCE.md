# Operational ledger v1

Use the authenticated owner endpoint `/api/commerce` or the staff endpoint `/api/staff/commerce`. The API derives tenant, principal, role and plan from the current session under a write transaction. Clients must never supply authority. GET returns a role-filtered snapshot for reading and export. POST returns the affected ID, then the client refreshes the snapshot. Every mutation must include expected_shop matching the authenticated shop and a fresh UUID `op`. Persist the same request and UUID across retries. A changed payload or principal under the same shop and UUID fails. The ledger, materialized counts and operation receipt commit together. A failed request rolls back all three.

## Cutover and privacy

This ledger is authoritative only for its own operations. The legacy encrypted document remains unchanged. Never run two checkouts against the same physical stock. Freeze the legacy checkout on every device, resolve outstanding holds and drafts, export an encrypted snapshot and reconcile a physical count. An owner can then import opening records as `{action:"import",op,revision,items:[{sku,name,qty,cost,price}]}` in a single atomic batch of up to 500 SKUs into an empty ledger. Include variant labels in the display name, give each variant a distinct SKU and convert amounts to integer HKD cents. Duplicate normalized SKUs abort the entire batch. Compare the opening movements with counted stock before selling. No automatic transfer of historical orders, customer records or encrypted notes. A successful import checks the legacy revision, removes active tracking projections and blocks further legacy document sync writes using the durable import receipt. Owner password rotation and recovery still reseal the legacy document. Historical migration remains open.

Products, aliases, timestamps, payment references, actor identifiers and transaction values are readable by the application server. Use customer aliases with explicit consent and supplier display names only. Keep private addresses, contact information, payment credentials and notes out of operational fields. Customer deletion removes the alias and unlinks prior orders in one transaction. Financial history and hashed replay receipts remain. Deletion and consent withdrawal must also be reconciled against exports and isolated restores. No automatic retention schedule for inactive CRM records yet.

## Operations

- Owners manage every action. Stock staff can create items and suppliers, issue purchase orders, receive goods or cancel the outstanding balance. They see procurement costs and stock movements without customer or payment records. Sales staff see order, alias, item and payment records without procurement or cost information. Sales staff may create customers, orders and payments, confirm or cancel reservations. Only owners can import, delete customers, refund, return or exchange.
- All records have immutable UUIDs. Each order or purchase contains one SKU. For a direct sale the server snapshots current unit price and cost and decrements stock. A hold of 1–10080 minutes increases reserved quantity instead. The next ledger read or fresh write expires overdue holds inside the same transaction. Confirmation releases the reservation and decrements stock. Cancellation or expiry releases the reservation only. Deposits on expired or cancelled orders require manual reconciliation and refund.
- Purchase orders progress from draft to issued to partial or received. Cancelling a partial order preserves goods already received. Receipt updates physical stock and the last purchase cost. This is a last-cost estimate, without FIFO or weighted-average accounting.
- Payment and refund records use positive integer cents and a unique case-insensitive method/reference pair per shop. Use a stable merchant reference, including for cash. Record deposits and final balances separately. These records are manual entries, without external verification. Match each reference to merchant statements before closing. Payment totals cannot exceed the original order value. Refunds cannot exceed collections. A return changes quantities only. Restocking reverses original cost for reporting. An exchange atomically records a return and a new sale. Record actual refunds and new collections separately.
- Lifetime sales equal sold order values less refunds. Margin subtracts the original cost of units sold excluding physically restocked returns. Cash is collections less refunds, including deposits. Procurement cost is received quantity times purchase price. Outstanding balances, taxes, operating expenses and supplier payments need separate reconciliation. Low stock means three or fewer available units. A late purchase has outstanding goods past its Hong Kong ETA.

## Provisional enforced ledger limits

| Plan | SKUs | Cumulative orders |
| --- | ---: | ---: |
| Trial | 30 | 30 |
| Starter | 500 | 2500 |
| Pro | 2000 | 10000 |
| Business | 10000 | 25000 |

Cancelled and expired orders count to preserve immutable history. A downgrade never deletes existing records. Expired accounts can still read/export. The full-snapshot endpoint and global writer lock require load testing and pagination before broad use. No scheduled reminders, automatic bank settlement, or production acceptance is implied.

Run `python -m unittest discover -s server -p test_commerce.py`. The same contract runs against PostgreSQL when TALLY_TEST_POSTGRES_DSN points to an isolated disposable tally_ci database. The tests recreate tallymint_runtime.
