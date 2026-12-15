"""Isolated SQLite onboarding regression tests, without an HTTP server."""
import copy
from contextlib import closing
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import onboarding


class OnboardingUnitTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "onboarding.sqlite3"
        self.connection = sqlite3.connect(self.path)
        self.addCleanup(self.connection.close)
        self.connection.execute("PRAGMA foreign_keys=ON")
        self.connection.execute("CREATE TABLE shops(user TEXT PRIMARY KEY)")
        self.connection.executemany("INSERT INTO shops VALUES(?)", [("alpha",), ("beta",)])
        onboarding.migrate(self.connection)
        self.connection.commit()
        self.data = dict(ownerName="Fixture owner", items=[], orders=[])
        self.shop = dict(user="alpha", email_verified=1,
                         document=json.dumps(dict(format="Tallymint-2", data=self.data)))
        self.current = self.shop
        self.app = SimpleNamespace(postgres_runtime=SimpleNamespace(configured=lambda: False),
                                   managed=lambda document: document.get("format") == "Tallymint-2",
                                   auth=lambda connection, env: (self.current, None))

    def route(self, action="advance", revision=0, version=1, **env):
        return onboarding.route(self.app, self.connection,
                                dict({"REQUEST_METHOD": "PUT", "tally.role": "owner"}, **env),
                                dict(action=action, revision=revision, version=version),
                                self.shop, lambda status, data: (status, data))

    def test_restart_and_skip_survive_reopen_and_never_mutate_trade_data(self):
        original = copy.deepcopy(self.shop)
        self.assertEqual(self.route()[0], "200 OK")
        self.assertEqual(self.route("skip", 1)[1]["tutorial"], dict(step="products", state="skipped"))
        with closing(sqlite3.connect(self.path)) as second:
            self.assertEqual(onboarding.progress(second, "alpha"), (1, "skipped", 2))
            self.assertEqual(onboarding.progress(second, "beta"), (0, "active", 0))
        self.assertEqual(self.route("restart", 2)[1]["tutorial"], dict(step="profile", state="active"))
        self.assertEqual(self.shop, original)
        self.assertFalse(self.connection.in_transaction)

    def test_stale_device_conflict_and_noop_revision(self):
        self.assertEqual(self.route("restart")[1]["revision"], 0)
        self.assertEqual(self.route()[1]["revision"], 1)
        status, data = self.route("skip", 0)
        self.assertEqual(status, "409 Conflict")
        self.assertEqual(data["tutorial"], dict(step="products", state="active"))
        self.assertEqual(data["revision"], 1)
        self.assertFalse(self.connection.in_transaction)
        self.assertEqual(self.route("advance", 1, version=2)[0], "409 Conflict")
        self.assertEqual(onboarding.progress(self.connection, "alpha"), (1, "active", 1))

    def test_permissions_and_reauthentication_prevent_updates(self):
        self.assertEqual(self.route(**{"tally.role": "viewer"})[0], "403 Forbidden")
        self.assertEqual(self.route(**{"tally.role": "editor"})[0], "403 Forbidden")
        self.current = dict(self.shop, user="beta")
        self.assertEqual(self.route()[0], "401 Unauthorized")
        self.current = dict(self.shop, email_verified=0)
        self.assertEqual(self.route()[0], "401 Unauthorized")
        self.assertEqual(onboarding.progress(self.connection, "alpha"), (0, "active", 0))
        self.assertEqual(onboarding.progress(self.connection, "beta"), (0, "active", 0))
        self.assertFalse(self.connection.in_transaction)

    def test_reauthenticated_legacy_document_rejected_without_write(self):
        self.current = dict(self.shop, document=json.dumps({"format": "legacy"}))
        self.assertEqual(self.route()[0], "409 Conflict")
        self.assertEqual(onboarding.progress(self.connection, "alpha"), (0, "active", 0))
        self.assertFalse(self.connection.in_transaction)

    def test_invalid_actions_and_revisions_leave_no_rows(self):
        for action, revision, version in [("bogus", 0, 1), ([], 0, 1), ("advance", True, 1),
                                          ("advance", -1, 1), ("advance", 0, True)]:
            with self.subTest(action=action, revision=revision, version=version):
                self.assertEqual(self.route(action, revision, version)[0], "400 Bad Request")
        self.assertEqual(self.connection.execute("SELECT count(*) FROM onboarding_progress").fetchone()[0], 0)
        self.assertFalse(self.connection.in_transaction)

    def test_zero_stock_counts_as_product_but_unpaid_hold_is_not_first_order(self):
        self.data["items"] = [dict(stock=0)]
        self.data["orders"] = [dict(kind="reservation", state="hold")]
        before = copy.deepcopy(self.data)
        checklist = onboarding.snapshot(self.shop, self.data, (0, "active", 0))
        self.assertTrue(checklist["checklist"]["has_products"])
        self.assertFalse(checklist["checklist"]["first_order"])
        self.assertEqual(checklist["next_step"], "first_order")
        self.assertEqual(self.data, before)
        self.data["orders"][0]["state"] = "unpaid"
        self.assertIsNone(onboarding.snapshot(self.shop, self.data, (0, "active", 0))["next_step"])
        self.data["items"][0]["archived"] = True
        self.assertEqual(onboarding.snapshot(self.shop, self.data, (0, "active", 0))["next_step"], "has_products")
