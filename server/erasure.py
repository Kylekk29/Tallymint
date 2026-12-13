"""Idempotent completion of a committed account-erasure job."""

import urllib.parse

try:
    from . import billing, database, storage
except ImportError:
    import billing, database, storage


def finish_erasure(user):
    # The committed job blocks username reuse while external effects are pending.
    # Retry only with app workers stopped so no duplicate deleter can outlive the job.
    try:
        with database.db() as c:
            row = c.execute(
                "SELECT subscription FROM erasure_jobs WHERE shop=?", (user,)
            ).fetchone()
            if not row:
                return True
            if c.execute("SELECT 1 FROM shops WHERE user=?", (user,)).fetchone():
                return False
            if row[0]:
                if not billing.stripe_enabled():
                    return False
                billing.stripe_delete(
                    "subscriptions/" + urllib.parse.quote(row[0], safe="")
                )
                c.execute(
                    "UPDATE erasure_jobs SET subscription='' WHERE shop=?", (user,)
                )
            storage.delete_images(user)
            c.execute("DELETE FROM erasure_jobs WHERE shop=?", (user,))
            return True
    except Exception:
        return False
