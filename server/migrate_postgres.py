#!/usr/bin/env python3
"""One-way SQLite → PostgreSQL rehearsal. Never replaces a live database."""
import argparse
import hashlib
import json
import os
import sqlite3
import sys
from contextlib import closing, contextmanager
from pathlib import Path
import psycopg
from psycopg import sql
try:
    from .postgres_schema import SCHEMA, TABLES, EPHEMERAL
except ImportError:
    from postgres_schema import SCHEMA, TABLES, EPHEMERAL

@contextmanager
def source_snapshot(path):
    """Read an existing SQLite file in a consistent, read-only transaction."""
    path = Path(path).resolve(strict=True)
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as conn:
        conn.execute("PRAGMA query_only=ON")
        conn.execute("BEGIN")
        if conn.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise ValueError("Source SQLite integrity check failed")
        if conn.execute("PRAGMA foreign_key_check").fetchone() is not None:
            raise ValueError("Source SQLite foreign-key check failed")
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        # Fixed statements preserve the migration guard without interpolating SQL identifiers.
        for name, query in (
            ("identities", "SELECT 1 FROM identities LIMIT 1"),
            ("admin_accounts", "SELECT 1 FROM admin_accounts LIMIT 1"),
            ("staff_accounts", "SELECT 1 FROM staff_accounts LIMIT 1"),
        ):
            if name in tables and conn.execute(query).fetchone():
                raise ValueError("PostgreSQL cannot preserve SQLite identity, membership and MFA data")
        yield conn

def sqlite_rows(conn, table, columns, keys):
    # Every identifier comes from the static schema allowlist, never CLI input.
    if (table, columns, keys) not in TABLES:
        raise ValueError("Unknown migration table")
    actual = {row[0] for row in conn.execute("SELECT name FROM pragma_table_info(?)", (table,))}
    if not set(columns).issubset(actual):
        raise ValueError("Missing migration columns in " + table)
    query = 'SELECT ' + ','.join('"' + c + '"' for c in columns)
    query += ' FROM "' + table + '" ORDER BY ' + ','.join('"' + c + '"' for c in keys)
    return conn.execute(query)

def checksum(rows):
    """Ordered, length-delimited canonical rows; never prints merchant data."""
    digest = hashlib.sha256()
    count = 0
    for row in rows:
        encoded = json.dumps(list(row), ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode()
        digest.update(len(encoded).to_bytes(8, "big"))
        digest.update(encoded)
        count += 1
    return count, digest.hexdigest()

def migrate(source_path, dsn):
    if not dsn:
        raise ValueError("TALLY_MIGRATION_POSTGRES_DSN is required")
    report = {}
    with source_snapshot(source_path) as source, psycopg.connect(dsn, connect_timeout=10) as target:
        with target.transaction():
            # No IF NOT EXISTS: never overwrite or merge with a prior target schema.
            target.execute("CREATE SCHEMA tallymint_stage")
            target.execute("SET LOCAL search_path TO tallymint_stage, pg_catalog")
            for statement in SCHEMA:
                target.execute(statement)
            for table, columns, keys in TABLES:
                expected = checksum(sqlite_rows(source, table, columns, keys))
                insert = sql.SQL("INSERT INTO {} ({}) VALUES ({})").format(
                    sql.Identifier("tallymint_stage", table),
                    sql.SQL(",").join(map(sql.Identifier, columns)),
                    sql.SQL(",").join(sql.Placeholder() for _ in columns))
                with target.cursor() as cursor:
                    for row in sqlite_rows(source, table, columns, keys):
                        cursor.execute(insert, row)
                with target.cursor(name="migration_verify") as cursor:
                    # Server-side cursor bounds memory during verification.
                    ordering = [sql.Identifier(k) if k == "id" and table == "admin_audit"
                                else sql.SQL('{} COLLATE "C"').format(sql.Identifier(k)) for k in keys]
                    cursor.itersize = 1
                    cursor.execute(sql.SQL("SELECT {} FROM {} ORDER BY {}").format(
                        sql.SQL(",").join(map(sql.Identifier, columns)),
                        sql.Identifier("tallymint_stage", table),
                        sql.SQL(",").join(ordering)))
                    actual = checksum(cursor)
                if expected != actual:
                    raise ValueError("Row verification failed for " + table)
                report[table] = expected[0]
            for table in EPHEMERAL:
                count = target.execute(sql.SQL("SELECT count(*) FROM {}").format(
                    sql.Identifier("tallymint_stage", table))).fetchone()[0]
                if count:
                    raise ValueError("Ephemeral credentials were unexpectedly copied")
                report[table] = 0
            target.execute("""SELECT setval(pg_get_serial_sequence('tallymint_stage.admin_audit','id'),
                COALESCE(max(id),1), count(*)>0) FROM tallymint_stage.admin_audit""")
    return report

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", help="Path to a verified SQLite snapshot")
    parser.add_argument("--rehearse", action="store_true", required=True,
                        help="Create a new isolated staging schema; never switch the app")
    args = parser.parse_args()
    try:
        report = migrate(args.source, os.environ.get("TALLY_MIGRATION_POSTGRES_DSN"))
    except (OSError, ValueError, sqlite3.Error, psycopg.Error) as exc:
        # Do not print connection strings, query values or merchant records.
        print("Migration aborted (" + type(exc).__name__ + "); inspect the source and target configuration.", file=sys.stderr)
        return 1
    print(json.dumps({"verified_rows":report,"runtime_switched":False},sort_keys=True))
    return 0

if __name__ == "__main__":
    sys.exit(main())
