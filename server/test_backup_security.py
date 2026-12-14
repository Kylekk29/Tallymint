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

import backup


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
        for name, value in (("TALLY_BACKUP_KEY", base64.b64encode(os.urandom(32)).decode()),
                            ("TALLY_BACKUP_S3_BUCKET", "other")):
            with patch.dict(os.environ, {name: value}), self.assertRaises(RuntimeError):
                backup.check_health()
        with patch.object(time, "time", return_value=time.time() + 27 * 3600):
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
