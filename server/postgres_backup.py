"""Authenticated PostgreSQL logical snapshots for offline recovery drills."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import struct
import sys
import tempfile
import time

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import psycopg
from psycopg import sql

from backup import backup_key, image_s3_client
from postgres_runtime import settings, LOCK_ID
from postgres_schema import SCHEMA, TABLES, EPHEMERAL

import extensions
import objects

LEGACY = TABLES
TABLES += extensions.TABLES
EPHEMERAL += extensions.EPHEMERAL
MAGIC = b"TALLYPG2"
TARGET = "tallymint_recovery"
LIMIT = 256 * 1024 * 1024
# Never revive bearer links, invitation codes or unspent licences.
FILTER = {"invites": "FALSE", "public_orders": "FALSE", "license_codes": "redeemed IS NOT NULL"}


class Frames:
    """Authenticate sequence, archive identity and final marker, one row at a time."""
    def __init__(self, stream, writing):
        self.stream = stream
        self.aes = AESGCM(backup_key())
        self.index = 0
        if writing:
            self.header = MAGIC + secrets.token_bytes(16)
            stream.write(self.header)
        else:
            self.header = stream.read(24)
            if len(self.header) != 24 or not self.header.startswith((MAGIC,b"TALLYPG1")):
                raise ValueError("Unknown archive")

    def aad(self):
        self.index += 1
        return self.header + struct.pack(">Q", self.index)

    def write(self, data):
        if len(data) > LIMIT:
            raise ValueError("Oversized record")
        nonce = secrets.token_bytes(12)
        body = self.aes.encrypt(nonce, data, self.aad())
        self.stream.write(struct.pack(">I", len(body)) + nonce + body)

    def read(self):
        size, = struct.unpack(">I", self.stream.read(4))
        if not 16 <= size <= LIMIT + 16:
            raise ValueError("Invalid frame")
        return self.aes.decrypt(self.stream.read(12), self.stream.read(size), self.aad())


def rows(conn, schema, table, columns, keys):
    query = sql.SQL("SELECT {} FROM {} WHERE {} ORDER BY {}").format(
        sql.SQL(",").join(map(sql.Identifier, columns)), sql.Identifier(schema, table),
        sql.SQL(FILTER.get(table, "TRUE")),
        sql.SQL(",").join(sql.Identifier(k) if k == "id" else
                          sql.SQL('{} COLLATE "C"').format(sql.Identifier(k)) for k in keys))
    with conn.cursor(name="recovery_rows") as cursor:
        cursor.itersize = 1
        cursor.execute(query)
        for row in cursor:
            yield json.dumps(row, ensure_ascii=False, separators=(",", ":")).encode()


def validate_schema(conn, schema):
    actual = {}
    for table, col in conn.execute("""
        SELECT c.relname, a.attname
        FROM pg_catalog.pg_class c
        JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
        JOIN pg_catalog.pg_attribute a ON a.attrelid=c.oid
        WHERE n.nspname=%s AND c.relkind IN ('r','p','f','m','v')
          AND a.attnum>0 AND NOT a.attisdropped
    """, (schema,)):
        actual.setdefault(table, set()).add(col)
    if set(actual) != set(EPHEMERAL).union(t for t, _, _ in TABLES) or any(
            actual[t] != set(cols) for t, cols, _ in TABLES):
        raise ValueError("Schema drift")


def snapshot(stream):
    dsn, schema = settings()
    frames = Frames(stream, True)
    counts = {}
    with psycopg.connect(dsn, connect_timeout=10) as conn:
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        conn.execute("SET LOCAL lock_timeout = '15s'")
        # Abort if the backup role would silently receive a filtered view.
        conn.execute("SET LOCAL row_security = off")
        validate_schema(conn, schema)
        for table, columns, keys in TABLES:
            frames.write(table.encode())
            counts[table] = 0
            for row in rows(conn, schema, table, columns, keys):
                frames.write(row)
                counts[table] += 1
            frames.write(b"")
        frames.write(b"IMAGES")
        counts["images"] = 0
        bucket = os.environ.get("TALLY_S3_BUCKET")
        data = os.environ.get("TALLY_DATA","/data")
        client = image_s3_client() if bucket else None
        for user, in conn.execute(sql.SQL('SELECT "user" FROM {}').format(sql.Identifier(schema,"shops"))):
            expected = {row[0] for row in conn.execute(sql.SQL("SELECT object_hash FROM {} WHERE shop=%s").format(
                sql.Identifier(schema,"image_index")), (user,))}
            for name in objects.names(user,data,bucket,client):
                frames.write(json.dumps([user,name]).encode())
                frames.write(objects.contents(user,name,data,bucket,client))
                expected.discard(name)
                counts["images"] += 1
            if expected:
                raise ValueError("Missing indexed image")
        frames.write(b"")
    frames.write(b"END")
    return counts


def restore(path):
    dsn = os.environ["TALLY_RESTORE_POSTGRES_DSN"]
    if not dsn.strip():
        raise ValueError("Missing recovery database")
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp, path.open("rb") as stream, psycopg.connect(dsn, connect_timeout=10) as conn:
        frames = Frames(stream, False)
        conn.execute("SET LOCAL lock_timeout = '15s'")
        conn.execute("SELECT pg_advisory_xact_lock(%s)", (LOCK_ID,))
        conn.execute("CREATE SCHEMA tallymint_recovery")
        conn.execute("SET LOCAL search_path TO tallymint_recovery, pg_catalog")
        for statement in SCHEMA + extensions.SCHEMA:
            conn.execute(statement)
        counts = {}
        for table, columns, keys in (TABLES if frames.header.startswith(MAGIC) else LEGACY):
            if frames.read() != table.encode():
                raise ValueError("Table mismatch")
            insert = sql.SQL("INSERT INTO {} ({}) VALUES ({})").format(
                sql.Identifier(TARGET, table), sql.SQL(",").join(map(sql.Identifier, columns)),
                sql.SQL(",").join([sql.Placeholder()] * len(columns)))
            expected = hashlib.sha256()
            count = 0
            while data := frames.read():
                if table in ("invites", "public_orders"):
                    raise ValueError("Unsafe bearer data")
                row = json.loads(data)
                if table == "license_codes" and row[columns.index("redeemed")] is None:
                    raise ValueError("Unused licence")
                conn.execute(insert, row)
                expected.update(data)
                count += 1
            actual = hashlib.sha256()
            counts[table] = 0
            for data in rows(conn, TARGET, table, columns, keys):
                actual.update(data)
                counts[table] += 1
            if counts[table] != count or actual.digest() != expected.digest():
                raise ValueError("Verification failed")
        if frames.header.startswith(MAGIC):
            if frames.read() != b"IMAGES":
                raise ValueError("Missing image manifest")
            counts["images"] = 0
            root = Path(tmp)/"images"
            while metadata := frames.read():
                user,name = json.loads(metadata)
                if not re.fullmatch("[a-z0-9_.-]{3,40}",user) or not re.fullmatch("[a-f0-9]{64}",name):
                    raise ValueError("Unsafe image name")
                if not conn.execute('SELECT 1 FROM shops WHERE "user"=%s',(user,)).fetchone():
                    raise ValueError("Orphaned image")
                raw = frames.read()
                objects.check(raw,name)
                if not counts["images"]:
                    root.mkdir(mode=0o700)
                folder = root/user
                folder.mkdir(mode=0o700,exist_ok=True)
                with (folder/name).open("xb") as image:
                    image.write(raw)
                counts["images"] += 1
        if frames.read() != b"END" or stream.read(1):
            raise ValueError("Invalid archive ending")
        if counts.get("images"):
            destination = path.with_name(path.name+".images")
            if destination.exists() or destination.is_symlink():
                raise FileExistsError("Existing image restore")
            root.rename(destination)
        extensions.initialize(conn)
        conn.execute("""INSERT INTO share_blocks(shop,until) SELECT "user",%s FROM shops
                        ON CONFLICT(shop) DO UPDATE SET until=EXCLUDED.until""",(int(time.time())+32*86400,))
        conn.execute("""SELECT setval(pg_get_serial_sequence('tallymint_recovery.admin_audit','id'),
                        COALESCE(max(id),1), count(*)>0) FROM tallymint_recovery.admin_audit""")
    return counts


def backup(folder):
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"pg-{time.time_ns()}-{secrets.token_hex(8)}.enc"
    stream = tempfile.NamedTemporaryFile(dir=folder, delete=False)
    tmp = Path(stream.name)
    try:
        with stream:
            counts = snapshot(stream)
            stream.flush()
            os.fsync(stream.fileno())
        tmp.replace(target)
    finally:
        tmp.unlink(missing_ok=True)
    bucket = os.environ.get("TALLY_BACKUP_S3_BUCKET")
    if bucket:
        extra = {"ContentType": "application/octet-stream"}
        if sse := os.environ.get("TALLY_BACKUP_SSE"):
            extra["ServerSideEncryption"] = sse
        image_s3_client().upload_file(str(target), bucket, "postgres/v2/" + target.name, ExtraArgs=extra)
    cutoff = time.time() - 13 * 86400
    for old in folder.iterdir():
        if (old != target and re.fullmatch(r"pg-\d{19}-[0-9a-f]{16}\.enc", old.name)
                and not old.is_symlink() and old.is_file() and old.stat().st_mtime < cutoff):
            old.unlink()
    return {"archive": target.name, "rows": counts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("backup", "restore"))
    parser.add_argument("path", type=Path, help="Backup directory or archive to restore")
    args = parser.parse_args()
    try:
        result = backup(args.path) if args.action == "backup" else restore(args.path)
        print(json.dumps({"isolated": True, "result": result}))
    except Exception as exc:
        print("Recovery command failed: " + type(exc).__name__, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
