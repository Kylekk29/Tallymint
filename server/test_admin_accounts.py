"""Operator merchant-account CLI: selection, confirmation, recovery and audit."""
import io
import json
import os
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import test_app
from test_app import app
import admin_accounts
import deletion_journal


class AdminAccountsCliTests(unittest.TestCase):
    call = test_app.ApiTests.call

    def setUp(self):
        test_app.ApiTests.setUp(self)
        self.addCleanup(self.tmp.cleanup)
        now = app.now()
        with app.db() as c:
            for user, shop_name, plan, status in (
                ("alpha", "Alpha Shop", "pro", "active"),
                ("beta", "Beta Shop", "trial", "trialing"),
            ):
                data = {"v": 1, "id": "A" * 16, "name": shop_name, "ownerName": "Owner " + user,
                        "serial": 0, "items": [], "orders": [], "money": [], "methods": [],
                        "pre": [], "moves": []}
                doc = json.dumps({"format": "Tallymint-2", "user": user, "data": data},
                                 ensure_ascii=False, separators=(",", ":"))
                c.execute("""INSERT INTO shops(user,salt,pw,document,iv,until,revision,email,
                             email_verified,plan,status) VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                          (user, "salt", "pw", doc, "", now + 30 * 86400, 1,
                           user + "@example.test", 1, plan, status))
            c.execute("""INSERT INTO sessions(hash,user,expires,session_id,created,device)
                         VALUES(?,?,?,?,?,?)""",
                      ("a" * 64, "alpha", now + 3600, "1" * 32, now, "test browser"))
            c.execute("INSERT INTO email_tokens VALUES(?,?,?,?)",
                      ("b" * 64, "alpha", "verify", now + 3600))
            c.commit()

    def test_schedule_is_atomic_audited_and_keeps_business_document(self):
        with app.db() as c:
            info = admin_accounts.schedule_deletion(app, c, "alpha", "operator-x", "test reason")
        self.assertEqual(info["previous_status"], "active")
        self.assertEqual(info["data_retention_days"], 90)
        self.assertEqual(info["backup_retention_days"], 30)
        with app.db() as c:
            shop = c.execute("SELECT status,document FROM shops WHERE user='alpha'").fetchone()
            self.assertEqual(shop["status"], "deletion_scheduled")
            self.assertIn("Alpha Shop", shop["document"])
            deletion = c.execute("SELECT * FROM account_deletions WHERE user='alpha'").fetchone()
            self.assertEqual(deletion["purge_after"], info["purge_after"])
            audit = c.execute("""SELECT detail FROM admin_audit WHERE action='shop.delete'
                                 AND target=?""", (app.digest("alpha")[:16],)).fetchone()
            self.assertIn("admin operator CLI deletion scheduled by operator-x", audit["detail"])
            self.assertIn("previous_status=active", audit["detail"])
            self.assertIn("test reason", audit["detail"])
            self.assertFalse(c.execute("SELECT 1 FROM sessions WHERE user='alpha'").fetchone())
            self.assertFalse(c.execute("SELECT 1 FROM email_tokens WHERE user='alpha'").fetchone())
        self.assertTrue(deletion_journal.contains(app.DATA, "alpha"))
        with self.assertRaisesRegex(admin_accounts.AccountDeletionError, "已經排程"):
            with app.db() as c:
                admin_accounts.schedule_deletion(app, c, "alpha", "operator-x", "")
        with self.assertRaisesRegex(admin_accounts.AccountDeletionError, "找不到"):
            with app.db() as c:
                admin_accounts.schedule_deletion(app, c, "missing", "operator-x", "")

    def test_interactive_select_confirm_delete_and_records(self):
        outputs = []
        inputs = ["3", "1", "WRONG", "3", "1", "DELETE alpha", "operator test reason", "0"]
        with patch.dict(os.environ, ADMIN_ACTOR="operator-x"), \
                patch("builtins.input", side_effect=inputs), redirect_stdout(io.StringIO()) as out:
            self.assertEqual(admin_accounts.main([]), 0)
        outputs.append(out.getvalue())
        self.assertIn("確認字串不符，已取消；未有改動。", out.getvalue())
        self.assertIn("已安排刪除： alpha", out.getvalue())
        with app.db() as c:
            self.assertEqual(c.execute("SELECT status FROM shops WHERE user='alpha'").fetchone()[0],
                             "deletion_scheduled")
            self.assertEqual(c.execute("SELECT status FROM shops WHERE user='beta'").fetchone()[0],
                             "trialing")
        records = admin_accounts.read_cli_records(20)
        self.assertEqual(records[-1]["event"], "merchant.deletion.scheduled")
        self.assertEqual(records[-1]["user"], "alpha")
        self.assertEqual(records[-1]["actor"], "operator-x")
        self.assertEqual(records[-1]["previous_status"], "active")
        with redirect_stdout(io.StringIO()) as listed:
            self.assertEqual(admin_accounts.main(["--list"]), 0)
        self.assertIn("alpha", listed.getvalue())
        self.assertIn("beta", listed.getvalue())
        self.assertIn("已排程刪除", listed.getvalue())
        self.assertNotIn("alpha@example.test", listed.getvalue())
        self.assertNotIn("pw", records[-1])

    def test_operator_cli_recovery_restores_status_and_removes_fences(self):
        with patch.dict(os.environ, ADMIN_ACTOR="operator-x"), \
                patch("builtins.input", side_effect=["3", "1", "DELETE alpha", "initial reason", "0"]), \
                redirect_stdout(io.StringIO()):
            self.assertEqual(admin_accounts.main([]), 0)
        self.assertTrue(deletion_journal.contains(app.DATA, "alpha"))
        with patch.dict(os.environ, ADMIN_ACTOR="operator-y"), \
                patch("builtins.input", side_effect=["4", "1", "wrong", "4", "1", "RECOVER alpha", "mistaken deletion", "0"]), \
                redirect_stdout(io.StringIO()) as out:
            self.assertEqual(admin_accounts.main([]), 0)
        self.assertIn("確認字串不符，已取消；未有改動。", out.getvalue())
        self.assertIn("已復原商戶： alpha", out.getvalue())
        with app.db() as c:
            self.assertEqual(c.execute("SELECT status FROM shops WHERE user='alpha'").fetchone()[0], "active")
            self.assertFalse(c.execute("SELECT 1 FROM account_deletions WHERE user='alpha'").fetchone())
            recovery = c.execute("""SELECT detail FROM admin_audit WHERE action='shop.delete.recover'
                                    AND target=?""", (app.digest("alpha")[:16],)).fetchone()
            self.assertIn("operator-y", recovery["detail"])
            self.assertIn("restored_status=active", recovery["detail"])
        self.assertFalse(deletion_journal.contains(app.DATA, "alpha"))
        records = admin_accounts.read_cli_records(20)
        self.assertEqual([item["event"] for item in records],
                         ["merchant.deletion.scheduled", "merchant.deletion.recovered"])
        checklist = io.StringIO()
        with redirect_stdout(checklist):
            admin_accounts.check_merchant("alpha")
        self.assertIn("刪除排程：未有", checklist.getvalue())
        self.assertIn("a***@e***.test", checklist.getvalue())
        self.assertNotIn("alpha@example.test", checklist.getvalue())

    def test_recovery_allows_merchant_requested_but_refuses_purge_deadline(self):
        now = app.now()
        target = app.digest("beta")[:16]
        with app.db() as c:
            c.execute("UPDATE shops SET status='deletion_scheduled' WHERE user='beta'")
            c.execute("INSERT INTO account_deletions VALUES(?,?,?,?)",
                      ("beta", now, now + 86400, now + 30 * 86400))
            c.execute("INSERT INTO account_deletions VALUES(?,?,?,?)",
                      ("alpha", now, now - 1, now + 30 * 86400))
            c.execute("UPDATE shops SET status='deletion_scheduled' WHERE user='alpha'")
            c.execute("""INSERT INTO admin_audit(created,action,target,detail) VALUES(?,?,?,?)""",
                      (now, "shop.delete", target, "merchant-requested account deletion scheduled; data retention 90 days"))
            c.commit()
        with app.db() as c:
            info = admin_accounts.recover_deletion(app, c, "beta", "operator-x", "owner override")
        self.assertEqual(info["previous_status"], "active")
        with app.db() as c:
            self.assertEqual(c.execute("SELECT status FROM shops WHERE user='beta'").fetchone()[0], "active")
            self.assertFalse(c.execute("SELECT 1 FROM account_deletions WHERE user='beta'").fetchone())
            recovery = c.execute("""SELECT detail FROM admin_audit WHERE action='shop.delete.recover'
                                    AND target=?""", (target,)).fetchone()
            self.assertIn("original_schedule=merchant-requested", recovery["detail"])
            self.assertIn("restored_status=active", recovery["detail"])
        with self.assertRaisesRegex(admin_accounts.AccountDeletionError, "保留期已到"):
            with app.db() as c:
                admin_accounts.recover_deletion(app, c, "alpha", "operator-x", "")
        self.assertFalse(admin_accounts.read_cli_records())

    def test_immediate_purge_bypasses_retention_and_removes_only_selected_shop(self):
        with app.db() as c:
            admin_accounts.schedule_deletion(app, c, "beta", "operator-z", "keep pending")
        for user in ("alpha", "beta"):
            (app.DATA / "images" / user).mkdir(parents=True, exist_ok=True)
            (app.DATA / "images" / user / "x.bin").write_bytes(b"image")
            (app.DATA / "billing_proofs" / user).mkdir(parents=True, exist_ok=True)
            (app.DATA / "billing_proofs" / user / "proof.bin").write_bytes(b"proof")
        inputs = ["5", "1", "wrong", "5", "1", "PURGE alpha", "immediate owner purge", "0"]
        with patch.dict(os.environ, ADMIN_ACTOR="operator-x"), \
                patch("builtins.input", side_effect=inputs), redirect_stdout(io.StringIO()) as out:
            self.assertEqual(admin_accounts.main([]), 0)
        self.assertIn("確認字串不符，已取消；未有改動。", out.getvalue())
        self.assertIn("已立即永久清除： alpha", out.getvalue())
        with app.db() as c:
            self.assertFalse(c.execute("SELECT 1 FROM shops WHERE user='alpha'").fetchone())
            self.assertEqual(c.execute("SELECT status FROM shops WHERE user='beta'").fetchone()[0],
                             "deletion_scheduled")
            self.assertTrue(c.execute("SELECT 1 FROM account_deletions WHERE user='beta'").fetchone())
            self.assertFalse(c.execute("SELECT 1 FROM account_deletions WHERE user='alpha'").fetchone())
            actions = [row[0] for row in c.execute(
                "SELECT action FROM admin_audit WHERE target=? ORDER BY id",
                (app.digest("alpha")[:16],))]
            self.assertIn("shop.delete.force_purge", actions)
            self.assertIn("shop.delete.purged", actions)
        self.assertFalse((app.DATA / "images" / "alpha").exists())
        self.assertFalse((app.DATA / "billing_proofs" / "alpha").exists())
        self.assertTrue((app.DATA / "images" / "beta").exists())
        self.assertTrue((app.DATA / "billing_proofs" / "beta").exists())
        self.assertTrue(deletion_journal.contains(app.DATA, "alpha"))
        records = admin_accounts.read_cli_records(20)
        self.assertEqual(records[-1]["event"], "merchant.deletion.purged")
        self.assertEqual(records[-1]["user"], "alpha")
        self.assertEqual(records[-1]["actor"], "operator-x")
        self.assertEqual(records[-1]["previous_status"], "active")
        self.assertEqual(records[-1]["reason"], "immediate owner purge")
        # Also purge an account that was already deletion_scheduled (the kkkk case).
        with patch.dict(os.environ, ADMIN_ACTOR="operator-y"), \
                patch("builtins.input", side_effect=["5", "1", "PURGE beta", "already scheduled purge", "0"]), \
                redirect_stdout(io.StringIO()) as out2:
            self.assertEqual(admin_accounts.main([]), 0)
        self.assertIn("已立即永久清除： beta", out2.getvalue())
        with app.db() as c:
            self.assertFalse(c.execute("SELECT 1 FROM shops WHERE user='beta'").fetchone())
            self.assertFalse(c.execute("SELECT 1 FROM account_deletions WHERE user='beta'").fetchone())
        self.assertFalse((app.DATA / "images" / "beta").exists())
        self.assertFalse((app.DATA / "billing_proofs" / "beta").exists())
        self.assertTrue(deletion_journal.contains(app.DATA, "beta"))
        self.assertEqual(admin_accounts.read_cli_records(20)[-1]["event"], "merchant.deletion.purged")


if __name__ == "__main__":
    unittest.main()
