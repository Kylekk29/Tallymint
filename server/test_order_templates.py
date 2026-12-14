"""Check optional shop-document templates through the normal revision API."""
import os
import unittest
import uuid
from unittest.mock import patch

import test_staff

app = test_staff.app


class OrderTemplateTests(unittest.TestCase):
    call = test_staff.StaffTests.call
    register = test_staff.StaffTests.register
    success = test_staff.StaffTests.success
    create = test_staff.StaffTests.create
    login = test_staff.StaffTests.login
    owner_password = test_staff.StaffTests.owner_password
    password = test_staff.StaffTests.password

    def setUp(self):
        test_staff.StaffTests.setUp(self)

    def test_feature_gate_owner_validation_and_revision(self):
        self.enterContext(patch.dict(os.environ, TALLY_CUSTOM_ORDER_MESSAGES="0"))
        current = self.success(self.call("/api/shop", cookie=self.owner))
        data = current["file"]["data"]
        self.assertNotIn("orderMessageTemplates", data)
        change = dict(file=current["file"], revision=current["revision"], operation_id=str(uuid.uuid4()))
        template = {"payment": "你好 {{customer}}\n請核對 {{order}} 共 {{total}}。"}
        data["orderMessageTemplates"] = template

        def update(cookie=self.owner):
            return self.call("/api/shop", "PUT", change, cookie)

        self.assertFalse(self.call("/api/signup/options")["json"]["custom_order_messages"])
        self.assertEqual(update()["status"], "403 Forbidden")

        with patch.dict(os.environ, TALLY_CUSTOM_ORDER_MESSAGES="1"):
            self.assertTrue(self.call("/api/signup/options")["json"]["custom_order_messages"])
            for invalid in ({"unsupported": "hello"}, {"payment": "{{address}}"},
                            {"payment": "{{order}"}, {"payment": "bad\x00text"},
                            {"payment": "A"*1201}, {"payment": 42}):
                with self.subTest(template=invalid):
                    data["orderMessageTemplates"] = invalid
                    self.assertEqual(update()["status"], "400 Bad Request")
            data["orderMessageTemplates"] = template
            self.success(self.create(role="editor"))
            editor = self.login()["headers"]["Set-Cookie"].split(";")[0]
            self.assertEqual(update(editor)["status"], "403 Forbidden")
            saved = self.success(update())
            self.assertEqual(saved["revision"], current["revision"] + 1)
            self.assertTrue(self.success(update())["duplicate"])
            change["operation_id"] = str(uuid.uuid4())
            self.assertEqual(update()["status"], "409 Conflict")

        stored = self.success(self.call("/api/shop", cookie=self.owner))
        self.assertEqual(stored["file"]["data"]["orderMessageTemplates"], template)
        self.assertEqual(stored["revision"], saved["revision"])
        with app.db() as connection:
            entries = connection.execute("SELECT detail FROM admin_audit WHERE action=? AND target=?",
                                         ("order_templates.update", "kylestore")).fetchall()
        self.assertEqual([entry["detail"] for entry in entries], [""])
