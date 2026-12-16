import base64
import os
import sqlite3
import sys
import tempfile
import time
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import Mock, patch

from cryptography.exceptions import InvalidTag

import backup
import restore


class BackupSecurityTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.folder = root / "backups"
        self.db = root / "source.sqlite3"
        self.enterContext(patch.object(backup, "DB", self.db))
        self.enterContext(patch.object(backup, "DATA", root))
        self.enterContext(patch.dict(os.environ, {
            "TALLY_BACKUP_KEY": base64.b64encode(os.urandom(32)).decode(),
        }, clear=True))
        with closing(sqlite3.connect(self.db)) as connection:
            connection.execute("CREATE TABLE sample(v TEXT)")

    def test_health_requires_matching_archive_key_and_destination(self):
        with self.assertRaises(FileNotFoundError):
            backup.check_health()
        backup.main()
        backup.check_health()
        from operations import backup_status
        status = backup_status(self.folder.parent)
        self.assertEqual(status["state"],"recent")
        self.assertFalse(status["offsite"])
        self.assertEqual(len(status["sha256"]),64)
        for name, value in (("TALLY_BACKUP_KEY", base64.b64encode(os.urandom(32)).decode()),
                            ("TALLY_BACKUP_S3_BUCKET", "other")):
            with patch.dict(os.environ, {name: value}), self.assertRaises(RuntimeError):
                backup.check_health()
        with patch.object(time, "time", return_value=time.time() + 27 * 3600):
            self.assertEqual(backup_status(self.folder.parent)["state"],"stale")
            with self.assertRaisesRegex(RuntimeError, "stale"):
                backup.check_health()
        target = next(self.folder.glob("*.enc"))
        target.write_bytes(b"truncated")
        with self.assertRaises(RuntimeError):
            backup.check_health()
        target.unlink()
        with self.assertRaises(RuntimeError):
            backup.check_health()

    def test_offsite_failure_never_marks_local_archive_as_uploaded(self):
        os.environ["TALLY_BACKUP_S3_BUCKET"] = "offsite"
        boto = Mock()
        self.enterContext(patch.dict(sys.modules, {"boto3": boto}))
        client = boto.client.return_value
        client.list_objects_v2.return_value = {}
        client.put_object.side_effect = OSError("offline")
        with self.assertRaisesRegex(OSError, "offline"):
            backup.main()
        self.assertEqual(len(list(self.folder.glob("*.enc"))), 1)
        with self.assertRaises(FileNotFoundError):
            backup.check_health()
        client.put_object.side_effect = None
        backup.main()
        backup.check_health()
        self.assertEqual(len(list(self.folder.glob("*.enc"))), 2)

    def test_empty_database_and_interrupted_write_never_publish_archives(self):
        with patch.object(os, "fsync", side_effect=OSError("disk failure")):
            with self.assertRaisesRegex(OSError, "disk failure"):
                backup.main()
        self.db.write_bytes(b"")
        with self.assertRaisesRegex(RuntimeError, "schema"):
            backup.main()
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_verify_and_restore_to_an_independent_target(self):
        with closing(sqlite3.connect(self.db)) as connection, connection:
            connection.execute("INSERT INTO sample VALUES ('backup record')")
        backup.main()
        archive = next(self.folder.glob("*.enc"))
        dest = self.folder.parent / "isolated-target"
        db = dest / "target.sqlite3"
        stale_image = dest / "images" / "demo" / "later.jpg"
        stale_image.parent.mkdir(parents=True)
        stale_image.write_bytes(b"post-snapshot image")
        with closing(sqlite3.connect(db)) as connection, connection:
            connection.execute("CREATE TABLE sample(v TEXT)")
            connection.execute("INSERT INTO sample VALUES ('target record')")

        with patch.dict(os.environ, {"TALLY_DB": str(db), "TALLY_DATA": str(dest)}):
            verify_args = ["restore.py", "--verify-only", str(archive)]
            with patch.object(sys, "argv", verify_args):
                restore.main()
                wrong_key = base64.b64encode(os.urandom(32)).decode()
                with patch.dict(os.environ, {"TALLY_BACKUP_KEY": wrong_key}), self.assertRaises(InvalidTag):
                    restore.main()
            self.assertEqual(stale_image.read_bytes(), b"post-snapshot image")
            with closing(sqlite3.connect(db)) as connection:
                self.assertEqual(connection.execute("SELECT v FROM sample").fetchone(), ("target record",))

            connect = sqlite3.connect

            def fail_target_open(path, *args, **kwargs):
                if path == db:
                    raise sqlite3.OperationalError("target offline")
                return connect(path, *args, **kwargs)

            with patch.object(sys, "argv", ["restore.py", str(archive)]):
                with patch.object(sqlite3, "connect", side_effect=fail_target_open), self.assertRaisesRegex(sqlite3.OperationalError, "target offline"):
                    restore.main()
                self.assertEqual(stale_image.read_bytes(), b"post-snapshot image")
                restore.main()
        self.assertFalse(stale_image.exists())
        with closing(sqlite3.connect(db)) as connection:
            self.assertEqual(connection.execute("SELECT v FROM sample").fetchone(), ("backup record",))
            self.assertEqual(connection.execute("PRAGMA integrity_check").fetchone(), ("ok",))
