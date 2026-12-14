"""Separate reservation expiry worker. No merchant data or credentials are logged."""
import time
import logging
try:
    from . import app
except ImportError:
    import app

def run():
    while True:
        try:
            count=app.expire_due_shops()
            if count:logging.info("Expired %d reservations",count)
        except Exception:
            # A later sweep retries. Reads and writes still enforce the deadline.
            logging.error("Reservation expiry sweep failed; will retry")
        time.sleep(30)

if __name__=="__main__":
    logging.basicConfig(level=logging.INFO)
    run()
