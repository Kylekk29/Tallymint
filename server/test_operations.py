import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from operations import backup_status, record_backup


class BackupStatusTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.folder = self.root / 'backups'
        self.folder.mkdir()
        self.archive = self.folder / 'tallymint-20261216-020000-123456abcdef.tar.gz.enc'
        self.archive.write_bytes(b'fixture')
        self.marker = self.folder / '.last-success'

    def mark(self, archive=None):
        self.marker.write_bytes((archive or self.archive).name.encode() + b' ' + b'a' * 64)

    def test_no_record(self):
        self.assertEqual(backup_status(self.root)['state'], 'unknown')

    def test_job_without_marker(self):
        record_backup(self.archive, True)
        self.assertNotEqual(backup_status(self.root)['state'], 'recent')

    def test_previous_marker(self):
        record_backup(self.archive, True)
        self.mark(self.folder / 'tallymint-20261215-020000-123456abcdef.tar.gz.enc')
        self.assertNotEqual(backup_status(self.root)['state'], 'recent')

    def test_malformed_marker(self):
        record_backup(self.archive, True)
        self.marker.write_bytes(self.archive.name.encode() + b' bad')
        self.assertNotEqual(backup_status(self.root)['state'], 'recent')

    def test_matching_marker(self):
        record_backup(self.archive, True)
        self.mark()
        status = backup_status(self.root)
        self.assertEqual(status['state'], 'recent')
        self.assertTrue(status['offsite'])
        self.assertEqual(len(status['sha256']), 64)
        self.assertNotIn(str(self.root), str(status))

    def test_stale_marker(self):
        record_backup(self.archive, False)
        self.mark()
        import time
        with patch('operations.time.time', return_value=time.time() + 27 * 3600):
            self.assertEqual(backup_status(self.root)['state'], 'stale')

    def test_changed_archive(self):
        record_backup(self.archive, True)
        self.mark()
        self.archive.write_bytes(b'changed archive')
        self.assertEqual(backup_status(self.root)['state'], 'changed')

    def test_deleted_archive(self):
        record_backup(self.archive, True)
        self.mark()
        self.archive.unlink()
        self.assertEqual(backup_status(self.root)['state'], 'missing')
