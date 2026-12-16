"""Exercise the actual revision/receipt write using independent SQLite connections."""
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
try:
    from . import shop_commit
except ImportError:
    import shop_commit


class ShopCommitTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"test.sqlite3"
        self.c = self.connect()
        self.addCleanup(self.c.close)
        self.c.executescript("""
          CREATE TABLE shops(user TEXT PRIMARY KEY,revision INTEGER,document TEXT,iv TEXT);
          CREATE TABLE operations(user TEXT,op_id TEXT,created INTEGER,committed_revision INTEGER,request_hash TEXT,PRIMARY KEY(user,op_id));
          INSERT INTO shops VALUES('a',1,'original',''),('b',1,'other','');
        """)

    def connect(self):
        return sqlite3.connect(self.path, isolation_level=None, timeout=10)

    def write(self, revision=1, op="op", user="a", doc="new", c=None):
        return shop_commit.write_revision(c or self.c, user, revision, doc, "", op, "fingerprint", 1800000000)

    def test_success_and_receipt(self):
        self.c.execute("BEGIN IMMEDIATE")
        self.assertTrue(self.write())
        self.c.commit()
        other = self.connect()
        try:
            self.assertEqual(other.execute("SELECT revision,document FROM shops WHERE user='a'").fetchone(), (2,"new"))
            self.assertEqual(other.execute("SELECT committed_revision,request_hash FROM operations WHERE user='a'").fetchone(), (2,"fingerprint"))
        finally:
            other.close()

    def test_stale_revision_creates_no_receipt(self):
        self.c.execute("BEGIN IMMEDIATE")
        self.assertFalse(self.write(revision=2))
        self.c.rollback()
        self.assertEqual(self.c.execute("SELECT count(*) FROM operations").fetchone()[0], 0)
        self.assertEqual(self.c.execute("SELECT revision,document FROM shops WHERE user='a'").fetchone(), (1,"original"))

    def test_missing_shop_creates_no_receipt(self):
        self.c.execute("BEGIN IMMEDIATE")
        self.assertFalse(self.write(user="missing"))
        self.c.rollback()
        self.assertEqual(self.c.execute("SELECT count(*) FROM operations").fetchone()[0], 0)

    def test_receipt_conflict_can_roll_back_revision(self):
        self.c.execute("INSERT INTO operations VALUES('a','op',1800000000,NULL,'abandoned')")
        self.c.execute("BEGIN IMMEDIATE")
        with self.assertRaises(sqlite3.IntegrityError):
            self.write()
        self.c.rollback()
        self.assertEqual(self.c.execute("SELECT revision,document FROM shops WHERE user='a'").fetchone(), (1,"original"))
        self.assertEqual(self.c.execute("SELECT request_hash FROM operations").fetchone()[0], "abandoned")

    def test_same_revision_two_connections(self):
        barrier = Barrier(2)
        def compete(i):
            conn = self.connect()
            try:
                barrier.wait(timeout=5)
                conn.execute("BEGIN IMMEDIATE")
                accepted = self.write(op=f"op-{i}", doc=f"order-{i}", c=conn)
                if accepted:
                    conn.commit()
                else:
                    conn.rollback()
                return accepted
            finally:
                conn.close()
        with ThreadPoolExecutor(max_workers=2) as executor:
            result = list(executor.map(compete, range(2)))
        self.assertEqual(result.count(True), 1)
        winner = result.index(True)
        self.assertEqual(self.c.execute("SELECT revision,document FROM shops WHERE user='a'").fetchone(), (2,f"order-{winner}"))
        self.assertEqual(self.c.execute("SELECT op_id,committed_revision FROM operations").fetchall(), [(f"op-{winner}",2)])
        self.assertEqual(self.c.execute("SELECT revision,document FROM shops WHERE user='b'").fetchone(), (1,"other"))

    def test_caller_can_roll_back_success_and_side_effects(self):
        self.c.execute("BEGIN IMMEDIATE")
        self.assertTrue(self.write())
        self.c.rollback()
        self.assertEqual(self.c.execute("SELECT revision,document FROM shops WHERE user='a'").fetchone(), (1,"original"))
        self.assertEqual(self.c.execute("SELECT count(*) FROM operations").fetchone()[0], 0)

    def test_receipt_cleanup_only_after_success(self):
        self.c.execute("INSERT INTO operations VALUES('b','old',1,1,'old')")
        self.c.execute("BEGIN IMMEDIATE")
        self.assertFalse(self.write(revision=2))
        self.c.rollback()
        self.assertEqual(self.c.execute("SELECT count(*) FROM operations").fetchone()[0], 1)
        self.c.execute("BEGIN IMMEDIATE")
        self.assertTrue(self.write())
        self.c.commit()
        self.assertEqual(self.c.execute("SELECT user,op_id FROM operations").fetchall(), [("a","op")])
