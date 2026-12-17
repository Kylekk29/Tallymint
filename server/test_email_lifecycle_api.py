"""WSGI regressions for correcting and changing the login mailbox."""
import os
import re
import unittest
from unittest.mock import patch

import test_app

app = test_app.app


class EmailLifecycleApiTests(unittest.TestCase):
    setUp = test_app.ApiTests.setUp
    tearDown = test_app.ApiTests.tearDown
    call = test_app.ApiTests.call

    password = "CorrectHorseBattery1!"

    def signup(self, user, email, mail):
        doc = {"format":"Tallymint-2","user":user,"data":{"v":1,"id":"A"*16,"name":user,
            "serial":0,"items":[],"orders":[],"money":[],"methods":[],"pre":[],"moves":[]}}
        result = self.call("/api/register","POST",dict(user=user,password=self.password,email=email,file=doc))
        self.assertEqual(result["status"].split()[0],"201",result)
        return result["headers"]["Set-Cookie"].split(";")[0], self.token(mail,"verify"),doc

    def token(self, mail, kind):
        return re.search(kind+r"=([A-Za-z0-9_-]+)",mail.call_args.args[2]).group(1)

    def change(self, cookie, email, password=None):
        return self.call("/api/auth/email/change/request","POST",
            dict(email=email,password=password or self.password,code=""),cookie)

    def confirm(self, token):
        return self.call("/api/auth/verify/confirm","POST",dict(token=token))

    def test_typo_correction_does_not_bypass_trial_claim(self):
        with patch.dict(os.environ,{"TALLY_ACCOUNT_V2":"1","TALLY_OPEN_SIGNUP":"1"}),patch.object(app,"mail_ready",return_value=True),patch.object(app,"send_email") as mail:
            first,token,_=self.signup("trial-first","shopname@gmail.com",mail)
            self.assertEqual(self.confirm(token)["status"].split()[0],"200")
            ck,old,doc=self.signup("trial-second","typo@example.test",mail)
            self.assertEqual(self.change(ck,"shop.name+alias@gmail.com","wrong-password")["status"].split()[0],"403")
            self.assertEqual(self.change(ck,"shop.name+alias@gmail.com")["status"].split()[0],"200")
            new=self.token(mail,"verify")
            self.assertEqual(self.call("/api/shop",cookie=ck)["status"].split()[0],"403")
            self.assertEqual(self.confirm(old)["status"].split()[0],"400")
            result=self.confirm(new)
            self.assertEqual(result["status"].split()[0],"200",result)
            self.assertTrue(result["json"]["trial_used"])
            self.assertEqual(self.confirm(new)["status"].split()[0],"400")
            self.assertFalse(self.call("/api/entitlement",cookie=ck)["json"]["active"])
            self.assertEqual(self.call("/api/shop",cookie=ck)["json"]["file"],doc)

    def test_verified_change_invalidates_old_reset_and_notifies_old_mailbox(self):
        with patch.dict(os.environ,{"TALLY_ACCOUNT_V2":"1","TALLY_OPEN_SIGNUP":"1"}),patch.object(app,"mail_ready",return_value=True),patch.object(app,"send_email") as mail:
            ck,old,doc=self.signup("change-shop","old@example.test",mail)
            self.assertEqual(self.confirm(old)["status"].split()[0],"200")
            before=self.call("/api/entitlement",cookie=ck)["json"]["until"]
            request=self.call("/api/auth/password/reset/request","POST",dict(email="old@example.test"))
            code=re.search(r"驗證碼：([0-9]{8})",mail.call_args.args[2]).group(1)
            verified=self.call("/api/auth/password/reset/verify","POST",dict(challenge=request["json"]["challenge"],code=code))
            self.assertEqual(verified["status"].split()[0],"200")
            reset=verified["json"]["token"]
            self.assertEqual(self.change(ck,"new@example.test")["status"].split()[0],"200")
            token=self.token(mail,"verify")
            self.assertEqual(self.call("/api/auth/session",cookie=ck)["json"]["account_email"],"old@example.test")
            self.assertEqual(self.confirm(token)["status"].split()[0],"200")
            self.assertEqual(mail.call_args.args[0],"old@example.test")
            self.assertEqual(self.call("/api/auth/password/reset/confirm","POST",dict(token=reset,new_password="OtherPassword123!"))["status"].split()[0],"400")
            self.assertEqual(self.call("/api/auth/session",cookie=ck)["json"]["account_email"],"new@example.test")
            self.assertEqual(self.call("/api/entitlement",cookie=ck)["json"]["until"],before)
            self.assertEqual(self.call("/api/shop",cookie=ck)["json"]["file"],doc)

    def test_password_change_revokes_pending_email_change(self):
        with patch.dict(os.environ,{"TALLY_ACCOUNT_V2":"1","TALLY_OPEN_SIGNUP":"1"}),patch.object(app,"mail_ready",return_value=True),patch.object(app,"send_email") as mail:
            ck,old,_=self.signup("rotate-shop","rotate@example.test",mail)
            self.assertEqual(self.confirm(old)["status"].split()[0],"200")
            self.assertEqual(self.change(ck,"pending@example.test")["status"].split()[0],"200")
            pending=self.token(mail,"verify")
            self.assertEqual(self.call("/api/auth/password/change","POST",dict(current_password=self.password,new_password="NewPassword12345!"),ck)["status"].split()[0],"200")
            self.assertEqual(self.confirm(pending)["status"].split()[0],"400")
            self.assertEqual(self.call("/api/auth/session",cookie=ck)["json"]["account_email"],"rotate@example.test")


if __name__=="__main__":
    unittest.main()
