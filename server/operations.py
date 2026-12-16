"""Operational status for the private admin overview. Never return storage paths."""
from contextlib import closing
import hashlib
import re
import shutil
import sqlite3
import time


def record_backup(archive, offsite):
    with archive.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    stat = archive.stat()
    with closing(sqlite3.connect(archive.parent / "jobs.sqlite3")) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS completed (
            file TEXT PRIMARY KEY, finished INTEGER NOT NULL, size INTEGER NOT NULL,
            modified INTEGER NOT NULL, sha256 TEXT NOT NULL, offsite INTEGER NOT NULL)""")
        db.execute("INSERT INTO completed VALUES(?,?,?,?,?,?)",
                   (archive.name, int(time.time()), stat.st_size, stat.st_mtime_ns, digest, int(offsite)))


def backup_status(root):
    folder = root / "backups"
    path = folder / "jobs.sqlite3"
    if not path.is_file() or path.is_symlink():
        return {"state": "unknown"}
    try:
        with closing(sqlite3.connect(path.resolve().as_uri()+"?mode=ro", uri=True, timeout=.2)) as db:
            row = db.execute("SELECT file,finished,size,modified,sha256,offsite FROM completed ORDER BY finished DESC,rowid DESC LIMIT 1").fetchone()
        if not row:
            return {"state": "unknown"}
        name, finished, size, modified, digest, offsite = row
        if not re.fullmatch(r"tallymint-\d{8}-\d{6}-[a-f0-9]{12}\.tar\.gz\.enc", name) or not re.fullmatch("[a-f0-9]{64}", digest):
            return {"state": "invalid"}
        target = folder / name
        if target.is_symlink() or not target.is_file():
            return {"state": "missing"}
        stat = target.stat()
        if (size, modified) != (stat.st_size, stat.st_mtime_ns):
            return {"state": "changed"}
        # The backup worker publishes this marker only after its job record.
        # The app deliberately has no backup key: check publication, not HMAC validity.
        marker = folder / ".last-success"
        if marker.is_symlink() or not marker.is_file():
            return {"state": "unknown"}
        with marker.open("rb") as stream:
            published = stream.read(256)
        if not re.fullmatch(re.escape(name.encode("ascii")) + rb" [a-f0-9]{64}", published):
            return {"state": "invalid"}
        age = int(time.time()) - finished
        return dict(state="recent" if 0 <= age <= 26*3600 else "stale",
                    finished=finished, sha256=digest, offsite=bool(offsite))
    except (sqlite3.Error, OSError, TypeError, ValueError):
        return {"state": "unavailable"}


def disk_status(root):
    try:
        usage = shutil.disk_usage(root)
        return dict(free=usage.free, total=usage.total,
                    state="low" if usage.free*10 < usage.total else "ok")
    except OSError:
        return {"state": "unavailable"}
