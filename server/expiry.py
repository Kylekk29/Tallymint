"""Separate reservation expiry worker. No merchant data or credentials are logged."""
import time
import logging
try:
    from . import app
except ImportError:
    import app

def run():
    next_cleanup = 0
    while True:
        try:
            count=app.expire_due_shops()
            purged=app.purge_due_accounts()
            if purged:logging.info("Purged %d scheduled accounts",purged)
            if not app.postgres_runtime.configured() and time.monotonic() >= next_cleanup:
                with app.db() as connection:
                    connection.execute("DELETE FROM trial_claims WHERE expires<=?", (app.now(),))
                next_cleanup = time.monotonic() + 3600
            if not app.postgres_runtime.configured():
                with app.db() as connection:
                    if connection.execute("SELECT 1 FROM billing_requests WHERE status IN ('quoted','awaiting_payment') AND quoted_until<? LIMIT 1",(app.now(),)).fetchone():
                        connection.execute("BEGIN IMMEDIATE")
                        try:app.billing.expire_due(connection,app.now());connection.commit()
                        except Exception:connection.rollback();raise
            if not app.postgres_runtime.configured():
                with app.demo.connect(app.DATA) as demo_db:
                    demo_db.execute("BEGIN IMMEDIATE")
                    try:app.demo.cleanup(demo_db,app.now());demo_db.commit()
                    except Exception:demo_db.rollback();raise
            if count:logging.info("Expired %d reservations",count)
        except Exception:
            # A later sweep retries. Reads and writes still enforce the deadline.
            logging.error("Reservation expiry sweep failed; will retry")
        time.sleep(30)

if __name__=="__main__":
    logging.basicConfig(level=logging.INFO)
    run()
