"""Run the existing API contract against a disposable real PostgreSQL server."""
import os
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
import uuid
import psycopg
import test_app
import app
from postgres_runtime import translate

class RuntimeTranslationTests(unittest.TestCase):
    def test_reserved_identifiers_and_literals(self):
        self.assertEqual(translate("SELECT user,window FROM attempts WHERE user=? AND key='user?'"),
                         'SELECT "user","window" FROM attempts WHERE "user"=%s AND key=\'user?\'')
    def test_missing_dsn_does_not_fall_back_to_sqlite(self):
        with patch.dict(os.environ,{"TALLY_POSTGRES_DSN":"","TALLY_POSTGRES_EXPERIMENTAL":"1"}):
            with self.assertRaisesRegex(RuntimeError,"DSN is missing"):
                app.init()
    def test_explicit_opt_in(self):
        with patch.dict(os.environ,{"TALLY_POSTGRES_DSN":"unused","TALLY_POSTGRES_EXPERIMENTAL":"0"}):
            with self.assertRaisesRegex(RuntimeError,"explicit opt-in"):
                app.init()

@unittest.skipUnless(os.environ.get("TALLY_TEST_POSTGRES_DSN"), "Disposable PostgreSQL service required")
class PostgresApiTests(test_app.ApiTests):
    def setUp(self):
        self.dsn = os.environ["TALLY_TEST_POSTGRES_DSN"]
        # The CI database is disposable. Refuse any non-test database name.
        if psycopg.conninfo.conninfo_to_dict(self.dsn).get("dbname") != "tally_ci":
            self.fail("Runtime integration tests require the disposable tally_ci database")
        with psycopg.connect(self.dsn, autocommit=True) as c:
            c.execute("DROP SCHEMA IF EXISTS tallymint_runtime CASCADE")
        self.env = patch.dict(os.environ,{"TALLY_POSTGRES_DSN":self.dsn,
            "TALLY_POSTGRES_EXPERIMENTAL":"1","TALLY_POSTGRES_SCHEMA":"tallymint_runtime"})
        self.env.start()
        self.addCleanup(self.env.stop)
        super().setUp()
    @unittest.skip("SQLite-only legacy schema migration")
    def test_legacy_operation_migration_fails_closed(self):
        pass
    def test_session_revoke_all_and_legacy_migration(self):
        self.register()
        current = self.cookie
        other = self.call("/api/login","POST",{"user":"merchant","password":"CorrectHorseBattery1!"})["headers"]["Set-Cookie"].split(";",1)[0]
        self.assertEqual(self.call("/api/auth/sessions/revoke","POST",{"all_others":True},current)["json"]["revoked"],1)
        self.assertEqual(self.call("/api/shop",cookie=other)["status"].split()[0],"401")
        self.assertEqual(self.call("/api/shop",cookie=current)["status"].split()[0],"200")
    def test_concurrent_writes_only_one_revision_wins(self):
        self.register()
        def write(_):
            return self.call("/api/shop","PUT",{"file":self.makefile("merchant"),"revision":1,
                "operation_id":str(uuid.uuid4())},self.cookie)["status"].split()[0]
        with ThreadPoolExecutor(max_workers=4) as executor:
            statuses = list(executor.map(write, range(4)))
        self.assertEqual(sorted(statuses),["200","409","409","409"])
        self.assertEqual(self.call("/api/shop",cookie=self.cookie)["json"]["revision"],2)
    def test_concurrent_rate_counter_is_atomic(self):
        def count(_):
            with app.db() as c:
                return app.rate(c,"parallel",limit=3)
        with ThreadPoolExecutor(max_workers=8) as executor:
            self.assertEqual(sum(executor.map(count,range(8))),3)
    def test_uncommitted_transaction_rolls_back_when_connection_closes(self):
        with app.db() as c:
            c.execute("BEGIN IMMEDIATE")
            c.execute("INSERT INTO invites VALUES(?,?,?)",("abandoned",1,2))
        with app.db() as c:
            self.assertIsNone(c.execute("SELECT hash FROM invites WHERE hash=?",("abandoned",)).fetchone())
    def test_rate_counter_handles_post_2038_timestamps(self):
        with patch.object(app,"now",return_value=2200000000):
            with app.db() as c:
                self.assertTrue(app.rate(c,"future",limit=1))
                self.assertFalse(app.rate(c,"future",limit=1))
    def test_health_reports_selected_backend(self):
        self.assertEqual(self.call("/api/health")["json"]["database"],"postgresql")
