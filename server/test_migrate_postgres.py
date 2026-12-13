import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
import psycopg
import app
from migrate_postgres import migrate, source_snapshot, checksum, sqlite_rows

class PostgresMigrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "source.sqlite3"
        with patch.object(app, "DB", str(self.path)):
            app.init()
        with closing(sqlite3.connect(self.path)) as c, c:
            c.execute("INSERT INTO shops(user,salt,pw,document,iv,until) VALUES(?,?,?,?,?,?)",
                      ("shop","salt","verifier",'{"blob":"encrypted"}',"iv",12345678900))
            c.execute("INSERT INTO sessions(hash,user,expires,session_id) VALUES(?,?,?,?)",
                      ("old-session","shop",12345678900,"public-id"))
            c.execute("INSERT INTO email_tokens VALUES(?,?,?,?)",("old-link","shop","verify",12345678900))
            c.execute("INSERT INTO operations(user,op_id,created,committed_revision,request_hash) VALUES(?,?,?,?,?)",
                      ("shop","op",123,2,"fingerprint"))
            c.execute("INSERT INTO admin_audit(id,created,action,target,detail) VALUES(?,?,?,?,?)",
                      (42,123,"event","shop","資料"))
            c.execute("INSERT INTO license_codes VALUES(?,?,?,?,?,?,?)",("code","shop","pro",30,999,1,2))
            c.execute("INSERT INTO public_orders VALUES(?,?,?,?)",("link","shop",999,'{"state":"paid"}'))
    def test_source_is_read_only_and_missing_file_is_not_created(self):
        with source_snapshot(self.path) as conn:
            with self.assertRaises(sqlite3.OperationalError):
                conn.execute("DELETE FROM shops")
        missing = self.path.with_name("missing.sqlite3")
        with self.assertRaises(FileNotFoundError):
            with source_snapshot(missing):
                pass
        self.assertFalse(missing.exists())
    def test_missing_columns_fail_instead_of_becoming_sqlite_literals(self):
        with closing(sqlite3.connect(self.path)) as c, c:
            c.execute("ALTER TABLE operations DROP COLUMN request_hash")
        with source_snapshot(self.path) as c:
            with self.assertRaisesRegex(ValueError, "Missing migration columns"):
                sqlite_rows(c, "operations", ("user","op_id","created","committed_revision","request_hash"), ("user","op_id"))
    def test_identity_tables_guard_fails_closed(self):
        for name, create, insert in (
            ("identities", "CREATE TABLE identities (id INTEGER)", "INSERT INTO identities VALUES (1)"),
            ("admin_accounts", "CREATE TABLE admin_accounts (id INTEGER)", "INSERT INTO admin_accounts VALUES (1)"),
            ("staff_accounts", "CREATE TABLE staff_accounts (id INTEGER)", "INSERT INTO staff_accounts VALUES (1)"),
        ):
            with self.subTest(table=name):
                path = Path(self.tmp.name) / (name + ".sqlite3")
                with closing(sqlite3.connect(path)) as conn, conn:
                    conn.execute(create)
                with source_snapshot(path):
                    pass
                with closing(sqlite3.connect(path)) as conn, conn:
                    conn.execute(insert)
                with self.assertRaisesRegex(ValueError, "cannot preserve SQLite identity"):
                    with source_snapshot(path):
                        self.fail("Migration guard allowed unsupported identity records")

    def test_checksum_is_ordered_and_delimited(self):
        self.assertNotEqual(checksum([("ab","c")]), checksum([("a","bc")]))
        self.assertNotEqual(checksum([(1,),(2,)]), checksum([(2,),(1,)]))
    @unittest.skipUnless(os.environ.get("TALLY_TEST_POSTGRES_DSN"), "Disposable PostgreSQL service required")
    def test_real_postgres_migration_and_existing_target_guard(self):
        dsn = os.environ["TALLY_TEST_POSTGRES_DSN"]
        report = migrate(self.path, dsn)
        self.assertEqual(report["shops"],1)
        self.assertEqual(report["operations"],1)
        self.assertEqual(report["license_codes"],1)
        self.assertEqual(report["public_orders"],1)
        self.assertEqual(report["sessions"],0)
        self.assertEqual(report["email_tokens"],0)
        with psycopg.connect(dsn) as c:
            self.assertEqual(c.execute("SELECT document,until FROM tallymint_stage.shops").fetchone(),
                             ('{"blob":"encrypted"}',12345678900))
            self.assertEqual(c.execute("SELECT detail FROM tallymint_stage.admin_audit").fetchone()[0],"資料")
            self.assertEqual(c.execute("INSERT INTO tallymint_stage.admin_audit(created,action,target,detail) VALUES(1,'test','shop','') RETURNING id").fetchone()[0],43)
        with self.assertRaises(psycopg.errors.DuplicateSchema):
            migrate(self.path,dsn)
        with closing(sqlite3.connect(self.path)) as c, c:
            self.assertEqual(c.execute("SELECT count(*) FROM sessions").fetchone()[0],1)
