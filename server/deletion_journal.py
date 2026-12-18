"""Deletion intents kept outside the restorable SQLite application database."""

import sqlite3
from contextlib import closing
from hashlib import sha256


def _key(user):
    return sha256(user.encode("utf-8")).hexdigest()


def record(data, user, requested):
    data.mkdir(parents=True, exist_ok=True)
    journal = data / "deletion-journal.sqlite3"
    with closing(sqlite3.connect(journal, timeout=20)) as c, c:
        journal.chmod(0o600)
        c.execute("CREATE TABLE IF NOT EXISTS deletion_intents (shop_hash TEXT PRIMARY KEY, requested INTEGER NOT NULL)")
        c.execute("""INSERT INTO deletion_intents VALUES (?, ?) ON CONFLICT(shop_hash)
                     DO UPDATE SET requested=max(deletion_intents.requested, excluded.requested)""",
                  (_key(user), requested))


def remove(data, user):
    """Forget an operator-cancelled deletion intent.

    Only call this after the same account's deletion schedule has been
    recovered in a committed transaction. Kept as a separate journal file so
    a restored pre-deletion database cannot silently revive a deleted shop.
    """
    journal = data / "deletion-journal.sqlite3"
    if not journal.exists():
        return
    with closing(sqlite3.connect(journal, timeout=20)) as c, c:
        c.execute("CREATE TABLE IF NOT EXISTS deletion_intents (shop_hash TEXT PRIMARY KEY, requested INTEGER NOT NULL)")
        c.execute("DELETE FROM deletion_intents WHERE shop_hash=?", (_key(user),))


def contains(data, user):
    journal = data / "deletion-journal.sqlite3"
    if not journal.exists():
        return False
    with closing(sqlite3.connect(journal.resolve().as_uri() + "?mode=ro", uri=True)) as c:
        return c.execute("SELECT 1 FROM deletion_intents WHERE shop_hash=?", (_key(user),)).fetchone() is not None


def check_restore(data, snapshot):
    """Fail closed for archives that would return a deleted shop to service."""
    journal = data / "deletion-journal.sqlite3"
    if not journal.exists():
        return
    with closing(sqlite3.connect(journal.resolve().as_uri() + "?mode=ro", uri=True)) as c:
        intents = dict(c.execute("SELECT shop_hash, requested FROM deletion_intents"))
    if not intents:
        return
    table_names = {row[0] for row in snapshot.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if "shops" not in table_names:
        return
    starts = {}
    if "trial_records" in table_names:
        starts = dict(snapshot.execute("SELECT user, started FROM trial_records"))
    for (user,) in snapshot.execute("SELECT user FROM shops"):
        requested = intents.get(_key(user))
        if requested is not None and starts.get(user, 0) <= requested:
            raise ValueError("Backup contains an account with a later deletion request")
