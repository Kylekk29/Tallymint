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
    return bool(os.environ.get("TALLY_POSTGRES_DSN"))

def settings():
    if os.environ.get("TALLY_POSTGRES_EXPERIMENTAL") != "1":
        raise RuntimeError("PostgreSQL runtime is experimental; explicit opt-in required")
    schema = os.environ.get("TALLY_POSTGRES_SCHEMA", "tallymint_runtime")
    if schema not in SCHEMAS:
        raise RuntimeError("Unsupported PostgreSQL schema")
    return os.environ["TALLY_POSTGRES_DSN"], schema

def translate(query):
    # Existing application SQL uses positional placeholders and two reserved
    # PostgreSQL column names. Preserve single-quoted literals verbatim.
    parts = re.split(r"('(?:''|[^'])*')", query)
    for i in range(0, len(parts), 2):
        part = parts[i]
        part = re.sub(r'(?<!")\b(user|window)\b(?!")', r'"\1"', part)
        parts[i] = part.replace("?", "%s").replace("max(until,", "GREATEST(until,")
    return "".join(parts)

class Connection:
    def __init__(self, raw):
        self.raw = raw

    def begin(self):
        self.raw.execute("BEGIN")
        try:
            self.raw.execute("SELECT pg_advisory_xact_lock(%s)", (LOCK_ID,))
        except BaseException:
            self.raw.execute("ROLLBACK")
            raise

    def commit(self):
        self.raw.execute("COMMIT")

    def rollback(self):
        self.raw.execute("ROLLBACK")

    def execute(self, query, params=()):
        if query == "BEGIN IMMEDIATE":
            self.begin()
            return None
        write = query.lstrip().split(None, 1)[0].upper() in ("INSERT", "UPDATE", "DELETE")
        standalone = write and self.raw.info.transaction_status == TransactionStatus.IDLE
        if standalone:
            self.begin()
        try:
            cursor = self.raw.execute(translate(query), params)
            if standalone:
                self.commit()
            return cursor
        except BaseException:
            if standalone:
                self.rollback()
            raise

    def executemany(self, query, params):
        standalone = self.raw.info.transaction_status == TransactionStatus.IDLE
        if standalone:
            self.begin()
        try:
            with self.raw.cursor() as cursor:
                cursor.executemany(translate(query), params)
            if standalone:
                self.commit()
        except BaseException:
            if standalone:
                self.rollback()
            raise

@contextmanager
def connect():
    dsn, schema = settings()
    with psycopg.connect(dsn, autocommit=True, connect_timeout=10, row_factory=row_factory) as raw:
        raw.execute(sql.SQL("SET search_path TO {}, pg_catalog").format(sql.Identifier(schema)))
        raw.execute("SET lock_timeout TO '15s'")
        raw.execute("SET statement_timeout TO '60s'")
        yield Connection(raw)

def initialize():
    dsn, schema = settings()
    with psycopg.connect(dsn, connect_timeout=10) as raw:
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
