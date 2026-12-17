"""Experimental PostgreSQL compatibility layer for the existing encrypted shop API.

All query text is trusted application source, never request data. Writes share a
transaction-level advisory lock to preserve SQLite's single-writer semantics.
This is a correctness-first bridge, not a horizontally scalable design.
"""
import os
import re
from contextlib import contextmanager
import psycopg
from psycopg import sql
from psycopg.pq import TransactionStatus
try:
    from .postgres_schema import SCHEMA, TABLES, EPHEMERAL
except ImportError:
    from postgres_schema import SCHEMA, TABLES, EPHEMERAL

LOCK_ID = 713684219
SCHEMAS = ("tallymint_runtime", "tallymint_stage")
class Row(dict):
    def __getitem__(self, key):
        if isinstance(key, int):
            return tuple(self.values())[key]
        return super().__getitem__(key)

def row_factory(cursor):
    names = [col.name for col in cursor.description] if cursor.description else []
    return lambda values: Row(zip(names, values))

def configured():
    return "TALLY_POSTGRES_DSN" in os.environ or os.environ.get("TALLY_POSTGRES_EXPERIMENTAL") == "1"

def settings():
    if os.environ.get("TALLY_POSTGRES_EXPERIMENTAL") != "1":
        raise RuntimeError("PostgreSQL runtime is experimental; explicit opt-in required")
    schema = os.environ.get("TALLY_POSTGRES_SCHEMA", "tallymint_runtime")
    if schema not in SCHEMAS:
        raise RuntimeError("Unsupported PostgreSQL schema")
    dsn = os.environ.get("TALLY_POSTGRES_DSN", "")
    if not dsn.strip():
        raise RuntimeError("PostgreSQL DSN is missing")
    return dsn, schema

def translate(query):
    # Existing application SQL uses positional placeholders and two reserved
    # PostgreSQL column names. Preserve single-quoted literals verbatim.
    # Psycopg processes percent markers even inside SQL string literals.
    parts = re.split(r"('(?:''|[^'])*')", query.replace("%", "%%"))
    for i in range(0, len(parts), 2):
        part = parts[i]
        part = re.sub(r'(?<!")\b(user|window)\b(?!")', r'"\1"', part)
        parts[i] = part.replace("?", "%s").replace("max(until,", "GREATEST(until,")
    return "".join(parts)

class Connection:
    def __init__(self, raw):
        self.raw = raw

    def begin(self):
        if self.raw.info.transaction_status != TransactionStatus.IDLE:
            raise RuntimeError("Nested PostgreSQL transactions are unsupported")
        # Under repeatable read the advisory lock SELECT would freeze a snapshot
        # before the previous writer commits. Fresh snapshots after waiting matter.
        self.raw.execute("BEGIN ISOLATION LEVEL READ COMMITTED")
        try:
            self.raw.execute("SELECT pg_advisory_xact_lock(%s)", (LOCK_ID,))
        except BaseException:
            self._abort()
            raise

    def commit(self):
        # COMMIT in an aborted PostgreSQL transaction silently means ROLLBACK.
        if self.raw.info.transaction_status != TransactionStatus.INTRANS:
            self._abort()
            raise RuntimeError("No healthy PostgreSQL transaction to commit")
        self.raw.execute("COMMIT")

    def rollback(self):
        if self.raw.info.transaction_status in (TransactionStatus.INTRANS, TransactionStatus.INERROR):
            self.raw.execute("ROLLBACK")

    def _abort(self):
        try:
            self.rollback()
        except psycopg.Error:
            # Preserve the original failure and discard a broken connection.
            self.raw.close()

    @contextmanager
    def _write(self):
        standalone = self.raw.info.transaction_status == TransactionStatus.IDLE
        if standalone:
            self.begin()
        try:
            yield
            if standalone:
                self.commit()
        except BaseException:
            if standalone:
                self._abort()
            raise

    def execute(self, query, params=()):
        if query == "BEGIN IMMEDIATE":
            self.begin()
            return None
        if query.lstrip().split(None, 1)[0].upper() in ("INSERT", "UPDATE", "DELETE"):
            with self._write():
                return self.raw.execute(translate(query), params)
        return self.raw.execute(translate(query), params)

    def executemany(self, query, params):
        with self._write(), self.raw.cursor() as cursor:
            cursor.executemany(translate(query), params)

@contextmanager
def connect():
    dsn, schema = settings()
    with psycopg.connect(dsn, autocommit=True, connect_timeout=10, row_factory=row_factory) as raw:
        raw.execute(sql.SQL("SET search_path TO {}, pg_catalog").format(sql.Identifier(schema)))
        raw.execute("SET lock_timeout TO '15s'")
        raw.execute("SET statement_timeout TO '60s'")
        raw.execute("SET idle_in_transaction_session_timeout TO '30s'")
        connection = Connection(raw)
        try:
            yield connection
        except BaseException:
            connection._abort()
            raise
        else:
            # Match SQLite close semantics: an uncommitted explicit transaction
            # must never be committed implicitly by the psycopg context manager.
            connection.rollback()

def initialize():
    dsn, schema = settings()
    with psycopg.connect(dsn, connect_timeout=10) as raw:
        raw.execute("SET TRANSACTION ISOLATION LEVEL READ COMMITTED")
        raw.execute("SET LOCAL statement_timeout TO '60s'")
        raw.execute("SET LOCAL idle_in_transaction_session_timeout TO '30s'")
        raw.execute("SET LOCAL lock_timeout TO '15s'")
        raw.execute("SELECT pg_advisory_xact_lock(%s)", (LOCK_ID,))
        present = raw.execute("SELECT 1 FROM information_schema.schemata WHERE schema_name=%s", (schema,)).fetchone()
        if not present:
            if schema != "tallymint_runtime":
                raise RuntimeError("Staging schema is missing; run the migration rehearsal first")
            raw.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
            raw.execute(sql.SQL("SET LOCAL search_path TO {}, pg_catalog").format(sql.Identifier(schema)))
            for statement in SCHEMA:
                raw.execute(statement)
        raw.execute(sql.SQL("SET LOCAL search_path TO {}, pg_catalog").format(sql.Identifier(schema)))
        raw.execute("CREATE TABLE IF NOT EXISTS admin_sessions (hash TEXT PRIMARY KEY, expires BIGINT NOT NULL)")
        raw.execute("CREATE TABLE IF NOT EXISTS admin_credentials(id INTEGER PRIMARY KEY CHECK(id=1),salt TEXT NOT NULL,pw TEXT NOT NULL,changed BIGINT NOT NULL)")
        for table, columns, _ in TABLES:
            existing = {row[0] for row in raw.execute(
                "SELECT column_name FROM information_schema.columns WHERE table_schema=%s AND table_name=%s",
                (schema, table))}
            if not set(columns).issubset(existing):
                raise RuntimeError("PostgreSQL runtime schema is incomplete: " + table)
        for table, columns in (("sessions", ("hash","user","expires","session_id","created","device")),
                               ("email_tokens", ("hash","user","kind","expires")),
                               ("attempts", ("key","window","count"))):
            existing = {row[0] for row in raw.execute(
                "SELECT column_name FROM information_schema.columns WHERE table_schema=%s AND table_name=%s",
                (schema, table))}
            if not set(columns).issubset(existing):
                raise RuntimeError("PostgreSQL runtime schema is incomplete: " + table)
