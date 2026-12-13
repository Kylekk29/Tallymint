"""Database connections, schema initialization and audit logging."""

import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

try:
    from . import extensions, postgres_runtime, settings
except ImportError:
    import extensions, postgres_runtime, settings


def now():
    return int(time.time())


@contextmanager
def db():
    if postgres_runtime.configured():
        with postgres_runtime.connect() as c:
            yield c
        return
    Path(settings.DB).parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(settings.DB, timeout=20, isolation_level=None)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    c.execute("PRAGMA busy_timeout=20000")
    try:
        yield c
    finally:
        c.close()


def init():
    if postgres_runtime.configured():
        postgres_runtime.initialize()
        return
    with db() as c:
        c.execute("PRAGMA journal_mode=WAL")
        c.executescript("""CREATE TABLE IF NOT EXISTS shops(user TEXT PRIMARY KEY,salt TEXT NOT NULL,pw TEXT NOT NULL,document TEXT NOT NULL,iv TEXT NOT NULL,until INTEGER NOT NULL);
  CREATE TABLE IF NOT EXISTS invites(hash TEXT PRIMARY KEY,expires INTEGER NOT NULL,until INTEGER NOT NULL);
  CREATE TABLE IF NOT EXISTS sessions(hash TEXT PRIMARY KEY,user TEXT NOT NULL REFERENCES shops(user),expires INTEGER NOT NULL);
  CREATE TABLE IF NOT EXISTS attempts(key TEXT PRIMARY KEY,window INTEGER NOT NULL,count INTEGER NOT NULL);
  CREATE TABLE IF NOT EXISTS operations(user TEXT NOT NULL,op_id TEXT NOT NULL,created INTEGER NOT NULL,PRIMARY KEY(user,op_id));
  CREATE TABLE IF NOT EXISTS webhook_events(id TEXT PRIMARY KEY,created INTEGER NOT NULL);
  CREATE TABLE IF NOT EXISTS admin_audit(id INTEGER PRIMARY KEY AUTOINCREMENT,created INTEGER NOT NULL,action TEXT NOT NULL,target TEXT NOT NULL,detail TEXT NOT NULL);
  CREATE TABLE IF NOT EXISTS email_tokens(hash TEXT PRIMARY KEY,user TEXT NOT NULL,kind TEXT NOT NULL,expires INTEGER NOT NULL);
  CREATE TABLE IF NOT EXISTS license_codes(hash TEXT PRIMARY KEY,user TEXT NOT NULL,plan TEXT NOT NULL,days INTEGER NOT NULL,expires INTEGER NOT NULL,created INTEGER NOT NULL,redeemed INTEGER);
  CREATE TABLE IF NOT EXISTS public_orders(hash TEXT PRIMARY KEY,user TEXT NOT NULL REFERENCES shops(user) ON DELETE CASCADE,expires INTEGER NOT NULL,body TEXT NOT NULL);CREATE INDEX IF NOT EXISTS public_orders_user ON public_orders(user);""")
        cols = {x["name"] for x in c.execute("PRAGMA table_info(shops)")}
        for name, decl in (
            ("revision", "INTEGER NOT NULL DEFAULT 1"),
            ("email", "TEXT NOT NULL DEFAULT ''"),
            ("plan", "TEXT NOT NULL DEFAULT 'trial'"),
            ("status", "TEXT NOT NULL DEFAULT 'active'"),
            ("stripe_customer", "TEXT NOT NULL DEFAULT ''"),
            ("stripe_subscription", "TEXT NOT NULL DEFAULT ''"),
            ("email_verified", "INTEGER NOT NULL DEFAULT 1"),
        ):
            if name not in cols:
                c.execute(f"ALTER TABLE shops ADD COLUMN {name} {decl}")
        # Existing receipts lack a reliable committed revision; leave them unverifiable.
        c.execute("BEGIN IMMEDIATE")
        cols = {x["name"] for x in c.execute("PRAGMA table_info(operations)")}
        if "committed_revision" not in cols:
            c.execute("ALTER TABLE operations ADD COLUMN committed_revision INTEGER")
        if "request_hash" not in cols:
            c.execute("ALTER TABLE operations ADD COLUMN request_hash TEXT")
        cols = {x["name"] for x in c.execute("PRAGMA table_info(sessions)")}
        for name, decl in (
            ("session_id", "TEXT"),
            ("created", "INTEGER NOT NULL DEFAULT 0"),
            ("device", "TEXT NOT NULL DEFAULT ''"),
        ):
            if name not in cols:
                c.execute(f"ALTER TABLE sessions ADD COLUMN {name} {decl}")
        c.execute(
            "UPDATE sessions SET session_id=lower(hex(randomblob(16))) WHERE session_id IS NULL"
        )
        c.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS session_public_id ON sessions(session_id)"
        )
        c.execute(
            "CREATE INDEX IF NOT EXISTS session_user_expiry ON sessions(user,expires)"
        )
        extensions.initialize(c)
        c.commit()


def audit(c, action, target, detail=""):
    c.execute(
        "INSERT INTO admin_audit(created,action,target,detail) VALUES(?,?,?,?)",
        (now(), action, str(target)[:80], str(detail)[:240]),
    )
    c.execute("DELETE FROM admin_audit WHERE created<?", (now() - 180 * 86400,))
