"""Exercise account upgrades and workspace boundaries against disposable SQLite."""
import base64
import threading
import os
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

import admin_identity
import test_app  # Configure the disposable test origin before loading the WSGI app.
import app
import migrate_postgres
import workspaces

class WorkspaceTests(unittest.TestCase):
    call = test_app.ApiTests.call
    password = "WorkspaceExample123!"
    scope = {"HTTP_X_TALLY_WORKSPACE":"studio"}

    def setUp(self):
        test_app.ApiTests.setUp(self)
        self.addCleanup(self.tmp.cleanup)
        env = patch.dict(os.environ,TALLY_ACCOUNT_V2="1",TALLY_MFA_KEY=base64.b64encode(os.urandom(32)).decode())
        env.start()
        self.addCleanup(env.stop)
        self.cookies = {}
        for user in ("studio","worker"):
            data = dict(v=1,id="A"*16,name=user,items=[],orders=[],moves=[],money=[],methods=[],pre=[],serial=0)
            doc = dict(format="Tallymint-2",user=user,data=data)
            with patch.object(app,"mail_ready",return_value=True),patch.object(app,"send_email"):
                result = self.call("/api/register","POST",dict(user=user,email=user+"@example.org",password=self.password,file=doc))
            self.assertEqual(result["status"],"201 Created")
            self.cookies[user] = result["headers"]["Set-Cookie"].split(";")[0]
        with app.db() as c:
            c.execute("UPDATE shops SET email_verified=1")

    def member(self,role):
        return self.call("/api/workspaces","POST",dict(user="worker",role=role,password=self.password),self.cookies["studio"])

    def mfa(self,action,code="",password=None,cookie=None,headers=None):
        return self.call("/api/auth/mfa","POST",dict(action=action,password=self.password if password is None else password,code=code),
                         cookie or self.cookies["studio"],headers)

    def login(self,password=None,code="",user="studio"):
        return self.call("/api/login","POST",dict(user=user,password=self.password if password is None else password,code=code))

    def enable_factor(self):
        started=self.mfa("start")
        self.assertEqual(started["status"],"200 OK")
        seed=base64.b32decode(started["json"]["secret"])
        step=app.now()//30
        active=self.mfa("confirm",admin_identity.totp(seed,step))
        self.assertEqual(active["status"],"200 OK")
        self.assertEqual(len(active["json"]["codes"]),8)
        return seed,step,active["json"]["codes"],started["json"]["secret"]

    def test_roles_revocation_and_isolation(self):
        staff = self.cookies["worker"]
        def read():
            return self.call("/api/shop",cookie=staff,headers=self.scope)
        self.assertNotEqual(read()["status"],"200 OK")
        self.assertEqual(self.member("viewer")["status"],"200 OK")
        doc = read()["json"]["file"]
        self.assertEqual(doc["user"],"studio")
        self.assertTrue(doc["data"]["viewerInventory"])
        self.assertNotIn("account_email", self.call("/api/auth/session",cookie=staff,headers=self.scope)["json"])
        self.assertEqual(self.call("/api/auth/session",cookie=self.cookies["studio"])["json"]["account_email"],"studio@example.org")
        self.assertEqual(doc["data"]["orders"],[])
        self.assertEqual(self.call("/api/shop",cookie=staff)["json"]["file"]["user"],"worker")
        def write():
            return self.call("/api/shop","PUT",dict(file=doc,revision=1,operation_id=str(uuid.uuid4())),staff,self.scope)
        self.assertNotEqual(write()["status"],"200 OK")
        self.assertEqual(self.member("editor")["status"],"200 OK")
        doc = read()["json"]["file"]
        self.assertNotIn("viewerInventory",doc["data"])
        self.assertNotIn("account_email", self.call("/api/auth/session",cookie=staff,headers=self.scope)["json"])
        self.assertNotEqual(self.call("/api/auth/password/change","POST",dict(current_password=self.password,new_password="DifferentPassword123!"),staff,self.scope)["status"],"200 OK")
        doc["data"]["name"]="replacement"
        self.assertEqual(write()["status"],"403 Forbidden")
        doc["data"]["name"]="studio"
        self.assertEqual(write()["status"],"200 OK")
        self.assertNotEqual(self.call("/api/auth/sessions",cookie=staff,headers=self.scope)["status"],"200 OK")
        self.assertNotEqual(self.call("/api/account/delete","POST",dict(password=self.password),staff,self.scope)["status"],"200 OK")
        self.assertEqual(self.member("remove")["status"],"200 OK")
        self.assertNotEqual(read()["status"],"200 OK")
        self.assertEqual(self.call("/api/shop",cookie=self.cookies["studio"])["json"]["revision"],2)

    def test_deleted_workspace_denies_existing_members(self):
        self.assertEqual(self.member("editor")["status"], "200 OK")
        member = self.cookies["worker"]
        snapshot = self.call("/api/shop", cookie=member, headers=self.scope)["json"]
        self.assertEqual(snapshot["file"]["user"], "studio")
        self.assertEqual(self.call("/api/account/delete", "POST", dict(password=self.password),
                                   self.cookies["studio"])["status"], "200 OK")
        for method, path, body in (("GET", "/api/shop", None),
                                   ("PUT", "/api/shop", dict(file=snapshot["file"], revision=snapshot["revision"], operation_id=str(uuid.uuid4()))),
                                   ("POST", "/api/shop/reconcile", dict(operation_id=str(uuid.uuid4()), abandon=True))):
            result = self.call(path, method, body, member, self.scope)
            self.assertTrue(result["status"].startswith("4"), result["status"])
            self.assertNotIn("file", result["json"])
        self.assertEqual(self.call("/api/shop", cookie=member)["json"]["file"]["user"], "worker")
        with app.db() as c:
            self.assertEqual(c.execute("SELECT revision FROM shops WHERE user='studio'").fetchone()[0], snapshot["revision"])

    def test_image_permission_and_missing_reference(self):
        cookie = self.cookies["worker"]
        self.member("editor")
        raw = b"\x89PNG\r\n\x1a\nexample"
        image = self.call("/api/images","POST",{"data":"data:image/png;base64,"+base64.b64encode(raw).decode()},cookie,self.scope)
        self.assertEqual(image["status"],"201 Created")
        url = image["json"]["url"]
        self.assertEqual(self.call(url,cookie=cookie)["body"],raw)
        doc = self.call("/api/shop",cookie=cookie,headers=self.scope)["json"]["file"]
        doc["data"]["items"].append(dict(id="sku",sku="A",name="Bag",size="M",color="Black",cost=10,price=20,stock=1,low=0,img="/api/images/studio/"+"0"*64))
        body = dict(file=doc,revision=1,operation_id=str(uuid.uuid4()))
        self.assertEqual(self.call("/api/shop","PUT",body,cookie,self.scope)["status"],"400 Bad Request")
        doc["data"]["items"][0]["img"] = url
        self.assertEqual(self.call("/api/shop","PUT",body,cookie,self.scope)["status"],"200 OK")
        self.member("remove")
        self.assertEqual(self.call(url,cookie=cookie)["status"],"404 Not Found")

    def test_mfa_replay_recovery_and_session_revocation(self):
        def login(code=""):
            return self.call("/api/login","POST",dict(user="studio",password=self.password,code=code))
        def change(action,code=""):
            return self.call("/api/auth/mfa","POST",dict(action=action,password=self.password,code=code),self.cookies["studio"])
        old = login()["headers"]["Set-Cookie"].split(";")[0]
        secret = base64.b32decode(change("start")["json"]["secret"])
        step = app.now()//30
        code = admin_identity.totp(secret,step)
        codes = change("confirm",code)["json"]["codes"]
        self.assertEqual(self.call("/api/shop",cookie=old)["status"],"401 Unauthorized")
        app.init()
        self.assertEqual(login()["status"],"401 Unauthorized")
        self.assertEqual(login(code)["status"],"401 Unauthorized")
        self.assertEqual(login(admin_identity.totp(secret,step+1))["status"],"200 OK")
        self.assertEqual(login(codes[0])["status"],"200 OK")
        self.assertEqual(login(codes[0])["status"],"401 Unauthorized")
        rotated = change("rotate_recovery",codes[1])
        self.assertEqual(rotated["status"],"200 OK")
        fresh = rotated["json"]["codes"]
        self.assertEqual(len(set(fresh)),8)
        self.assertEqual(login(codes[2])["status"],"401 Unauthorized")
        self.assertEqual(change("disable",fresh[0])["status"],"200 OK")
        self.assertEqual(login()["status"],"200 OK")

    def test_login_mfa_is_conditional_private_and_rate_limited(self):
        base=app.now()
        with patch.object(app,"now",return_value=base):
            self.assertIs(self.login()["json"]["mfa_required"],False)
            wrong=self.login(password="WrongWorkspace123!")
            self.assertEqual(wrong["status"],"401 Unauthorized")
            self.assertNotIn("mfa_required",wrong["json"])
            seed,step,codes,_=self.enable_factor()
            no_factor=self.login()
            self.assertEqual(no_factor["status"],"401 Unauthorized")
            self.assertIs(no_factor["json"]["mfa_required"],True)
            self.assertNotIn("secret",no_factor["json"])
            wrong_with_code=self.login(password="WrongWorkspace123!",code=codes[0])
            self.assertEqual(wrong_with_code["status"],"401 Unauthorized")
            self.assertNotIn("mfa_required",wrong_with_code["json"])
            # The code accepted during enrolment cannot be replayed at login.
            self.assertEqual(self.login(code=admin_identity.totp(seed,step))["status"],"401 Unauthorized")
            self.assertEqual(self.login(code=admin_identity.totp(seed,step+1))["status"],"200 OK")
            by_recovery=self.login(code=codes[0])
            self.assertEqual(by_recovery["status"],"200 OK")
            self.assertEqual(self.login(code=codes[0])["status"],"401 Unauthorized")
            # Two calls above used the per-account security bucket (limit 10).
            for _ in range(8):
                self.assertEqual(self.mfa("unsupported")["status"],"403 Forbidden")
            self.assertEqual(self.mfa("unsupported")["status"],"429 Too Many Requests")

    def test_authenticator_rotation_switches_only_after_new_factor(self):
        base=app.now()
        with patch.object(app,"now",return_value=base):
            old_seed,step,old_codes,_=self.enable_factor()
            with app.db() as c:
                old_secret=bytes(c.execute("SELECT secret FROM factors WHERE login='studio'").fetchone()[0])
            bad_start=self.mfa("rotate_start",code="not-a-factor")
            self.assertEqual(bad_start["status"],"403 Forbidden")
            self.assertNotIn("secret",bad_start["json"])
            with app.db() as c:
                self.assertIsNone(c.execute("SELECT 1 FROM pending_factors WHERE login='studio'").fetchone())
                self.assertEqual(bytes(c.execute("SELECT secret FROM factors WHERE login='studio'").fetchone()[0]),old_secret)
            started=self.mfa("rotate_start",code=old_codes[0])
            self.assertEqual(started["status"],"200 OK")
            self.assertEqual(started["headers"]["Cache-Control"],"no-store")
            self.assertEqual(started["json"]["expires_in"],300)
            new_b32=started["json"]["secret"]
            new_seed=base64.b32decode(new_b32)
            token=self.cookies["studio"].split("=",1)[1]
            with app.db() as c:
                pending=c.execute("SELECT secret,session,expires,purpose FROM pending_factors WHERE login='studio'").fetchone()
                self.assertEqual(pending["purpose"],"rotate")
                self.assertEqual(pending["session"],app.digest(token))
                self.assertEqual(pending["expires"],base+300)
                self.assertNotEqual(bytes(pending["secret"]),new_seed)
                self.assertNotIn(new_b32.encode(),bytes(pending["secret"]))
                audit_text="\n".join(" ".join(str(x) for x in row) for row in c.execute("SELECT action,target,detail FROM admin_audit"))
                self.assertNotIn(new_b32,audit_text)
                self.assertNotIn(new_b32,str([tuple(row) for row in c.execute("SELECT * FROM admin_audit")]))
            failed=self.mfa("rotate_confirm",code="not-a-code")
            self.assertEqual(failed["status"],"403 Forbidden")
            with app.db() as c:
                self.assertEqual(bytes(c.execute("SELECT secret FROM factors WHERE login='studio'").fetchone()[0]),old_secret)
                self.assertEqual(c.execute("SELECT purpose FROM pending_factors WHERE login='studio'").fetchone()[0],"rotate")
            # The old factor stays usable after a failed new-factor confirmation.
            self.assertEqual(self.login(code=old_codes[1])["status"],"200 OK")
            new_step=base//30
            switched=self.mfa("rotate_confirm",code=admin_identity.totp(new_seed,new_step))
            self.assertEqual(switched["status"],"200 OK")
            fresh=switched["json"]["codes"]
            self.assertEqual(len(fresh),8)
            self.assertEqual(len(set(fresh)),8)
            with app.db() as c:
                current=bytes(c.execute("SELECT secret FROM factors WHERE login='studio'").fetchone()[0])
                self.assertNotEqual(current,old_secret)
                self.assertIsNone(c.execute("SELECT 1 FROM pending_factors WHERE login='studio'").fetchone())
            # The old TOTP secret is retired, including a code that would still be in its time window.
            self.assertEqual(self.login(code=admin_identity.totp(old_seed,new_step+1))["status"],"401 Unauthorized")
            self.assertEqual(self.login(code=admin_identity.totp(new_seed,new_step+1))["status"],"200 OK")
            self.assertEqual(self.login(code=fresh[0])["status"],"200 OK")
            self.assertEqual(self.login(code=fresh[0])["status"],"401 Unauthorized")
            self.assertEqual(self.login(code=old_codes[2])["status"],"401 Unauthorized")
            replay=self.mfa("rotate_confirm",code=admin_identity.totp(new_seed,new_step+2))
            self.assertEqual(replay["status"],"403 Forbidden")

    def test_rotation_cancel_expiry_and_failure_keep_old_factor(self):
        base=app.now()
        with patch.object(app,"now",return_value=base):
            old_seed,step,old_codes,_=self.enable_factor()
            with app.db() as c:
                original=bytes(c.execute("SELECT secret FROM factors WHERE login='studio'").fetchone()[0])
            started=self.mfa("rotate_start",code=old_codes[0])
            self.assertEqual(started["status"],"200 OK")
            cancelled=self.mfa("rotate_cancel")
            self.assertEqual(cancelled["status"],"200 OK")
            with app.db() as c:
                self.assertIsNone(c.execute("SELECT 1 FROM pending_factors WHERE login='studio'").fetchone())
                self.assertEqual(bytes(c.execute("SELECT secret FROM factors WHERE login='studio'").fetchone()[0]),original)
            self.assertEqual(self.login(code=admin_identity.totp(old_seed,step+1))["status"],"200 OK")

            later=base+301
            with patch.object(app,"now",return_value=later):
                started=self.mfa("rotate_start",code=old_codes[1])
                self.assertEqual(started["status"],"200 OK")
                expired_seed=base64.b32decode(started["json"]["secret"])
                later_with_expired_pending=later+301
                with patch.object(app,"now",return_value=later_with_expired_pending):
                    expired_step=later_with_expired_pending//30
                    expired=self.mfa("rotate_confirm",code=admin_identity.totp(expired_seed,expired_step))
                    self.assertEqual(expired["status"],"403 Forbidden")
                    with app.db() as c:
                        self.assertEqual(bytes(c.execute("SELECT secret FROM factors WHERE login='studio'").fetchone()[0]),original)
                    old_login=self.login(code=admin_identity.totp(old_seed,expired_step))
                    self.assertEqual(old_login["status"],"200 OK")
                    fresh_cookie=old_login["headers"]["Set-Cookie"].split(";")[0]

                    started=self.mfa("rotate_start",code=old_codes[2],cookie=fresh_cookie)
                    self.assertEqual(started["status"],"200 OK")
                    self.assertEqual(self.mfa("rotate_confirm",code="not-a-code",cookie=fresh_cookie)["status"],"403 Forbidden")
                    with app.db() as c:
                        self.assertEqual(bytes(c.execute("SELECT secret FROM factors WHERE login='studio'").fetchone()[0]),original)
                    self.assertEqual(self.login(code=old_codes[3])["status"],"200 OK")

    def test_rotation_recent_reauth_csrf_roles_and_tenant_scope(self):
        base=app.now()
        with patch.object(app,"now",return_value=base):
            seed,step,codes,_=self.enable_factor()
            with app.db() as c:
                original=bytes(c.execute("SELECT secret FROM factors WHERE login='studio'").fetchone()[0])
                c.execute("UPDATE sessions SET created=? WHERE user='studio'",(base-601,))
                c.commit()
            stale=self.mfa("rotate_start",code=codes[0])
            self.assertEqual(stale["status"],"403 Forbidden")
            self.assertIn("重新登入",stale["json"]["error"])
            with app.db() as c:
                self.assertIsNone(c.execute("SELECT 1 FROM pending_factors WHERE login='studio'").fetchone())
            fresh_login=self.login(code=codes[0])
            self.assertEqual(fresh_login["status"],"200 OK")
            fresh=fresh_login["headers"]["Set-Cookie"].split(";")[0]
            csrf=self.mfa("rotate_start",code=codes[1],cookie=fresh,headers={"HTTP_ORIGIN":"https://evil.example"})
            self.assertEqual(csrf["status"],"403 Forbidden")
            self.assertNotIn("secret",csrf["json"])
            wrong_password=self.mfa("rotate_start",password="WrongWorkspace123!",code=codes[1],cookie=fresh)
            self.assertEqual(wrong_password["status"],"403 Forbidden")
            self.assertNotIn("secret",wrong_password["json"])
            cross=self.call("/api/auth/mfa","POST",dict(action="rotate_start",password=self.password,code=codes[1]),
                            self.cookies["worker"],{"HTTP_X_TALLY_WORKSPACE":"studio"})
            self.assertIn(cross["status"],("401 Unauthorized","403 Forbidden"))
            self.assertNotIn("secret",cross["json"])
            self.assertEqual(self.call("/api/staff","POST",dict(action="create",username="helper",role="editor",new_password="StaffPassword123!"),
                                       fresh,self.scope)["status"],"201 Created")
            staff_login=self.call("/api/login","POST",dict(user="studio_helper",password="StaffPassword123!"))
            self.assertEqual(staff_login["status"],"200 OK")
            self.assertIs(staff_login["json"]["staff"],True)
            staff_cookie=staff_login["headers"]["Set-Cookie"].split(";")[0]
            staff_read=self.call("/api/auth/mfa",cookie=staff_cookie,headers=self.scope)
            self.assertIn(staff_read["status"],("401 Unauthorized","403 Forbidden"))
            staff_write=self.mfa("rotate_start",code=codes[1],cookie=staff_cookie,headers=self.scope)
            self.assertIn(staff_write["status"],("401 Unauthorized","403 Forbidden"))
            with app.db() as c:
                self.assertIsNone(c.execute("SELECT 1 FROM pending_factors WHERE login='studio'").fetchone())
                self.assertEqual(bytes(c.execute("SELECT secret FROM factors WHERE login='studio'").fetchone()[0]),original)

    def test_rotation_confirm_is_atomic_under_concurrency(self):
        base=app.now()
        with patch.object(app,"now",return_value=base):
            old_seed,step,old_codes,_=self.enable_factor()
            started=self.mfa("rotate_start",code=old_codes[0])
            self.assertEqual(started["status"],"200 OK")
            new_seed=base64.b32decode(started["json"]["secret"])
            code=admin_identity.totp(new_seed,base//30)
            barrier=threading.Barrier(2)
            def confirm_rotation():
                barrier.wait(timeout=10)
                return self.call("/api/auth/mfa","POST",dict(action="rotate_confirm",password=self.password,code=code),self.cookies["studio"])
            with ThreadPoolExecutor(max_workers=2) as pool:
                results=list(pool.map(lambda _: confirm_rotation(),range(2)))
            self.assertEqual([r["status"] for r in results].count("200 OK"),1)
            self.assertEqual([r["status"] for r in results].count("403 Forbidden"),1)
            with app.db() as c:
                self.assertIsNone(c.execute("SELECT 1 FROM pending_factors WHERE login='studio'").fetchone())
                current=bytes(c.execute("SELECT secret FROM factors WHERE login='studio'").fetchone()[0])
                self.assertTrue(current)
            # Exactly the winner's new factor is active; the old one cannot log in.
            self.assertEqual(self.login(code=admin_identity.totp(old_seed,base//30+1))["status"],"401 Unauthorized")
            self.assertEqual(self.login(code=admin_identity.totp(new_seed,base//30+1))["status"],"200 OK")

    def test_pending_factor_schema_upgrade_preserves_enrolment(self):
        with app.db() as c:
            c.execute("DROP TABLE pending_factors")
            c.execute("""CREATE TABLE pending_factors(login TEXT PRIMARY KEY REFERENCES identities(login) ON DELETE CASCADE,
                         secret BLOB NOT NULL, session TEXT NOT NULL, expires INTEGER NOT NULL)""")
            c.execute("INSERT INTO pending_factors VALUES(?,?,?,?)",("studio",b"sealed-sentinel","s"*64,app.now()+300))
            c.commit()
            workspaces.migrate(c)
            c.commit()
            row=c.execute("SELECT secret,session,expires,purpose FROM pending_factors WHERE login='studio'").fetchone()
            self.assertEqual(bytes(row[0]),b"sealed-sentinel")
            self.assertEqual(row[3],"enrol")

    def test_password_reset_requires_enabled_mfa_and_preserves_shop(self):
        import re
        ck=self.cookies["studio"]
        before=self.call("/api/shop",cookie=ck)["json"]["file"]
        def factor(action,code=""):
            return self.call("/api/auth/mfa","POST",dict(action=action,password=self.password,code=code),ck)
        seed=base64.b32decode(factor("start")["json"]["secret"])
        enabled=factor("confirm",admin_identity.totp(seed,app.now()//30))
        self.assertEqual(enabled["status"],"200 OK")
        recovery=enabled["json"]["codes"]
        with patch.object(app,"mail_ready",return_value=True),patch.object(app,"send_email") as mail:
            issued=self.call("/api/auth/password/reset/request","POST",dict(email="studio@example.org"))
            self.assertEqual(issued["status"],"200 OK")
            code=re.search(r"驗證碼：([0-9]{8})",mail.call_args.args[2]).group(1)
        verified=self.call("/api/auth/password/reset/verify","POST",dict(challenge=issued["json"]["challenge"],code=code))
        self.assertEqual(verified["status"],"200 OK")
        self.assertTrue(verified["json"]["mfa_required"])
        token=verified["json"]["token"]
        new="ChangedWorkspace123!"
        def reset(proof):
            return self.call("/api/auth/password/reset/confirm","POST",dict(token=proof,new_password=new))
        self.assertEqual(reset(token)["status"],"400 Bad Request")
        self.assertEqual(self.call("/api/auth/password/reset/mfa","POST",dict(token=token,code="wrong"))["status"],"403 Forbidden")
        passed=self.call("/api/auth/password/reset/mfa","POST",dict(token=token,code=recovery[0]))
        self.assertEqual(passed["status"],"200 OK")
        self.assertEqual(reset(passed["json"]["token"])["status"],"200 OK")
        self.assertEqual(reset(passed["json"]["token"])["status"],"400 Bad Request")
        self.assertEqual(self.call("/api/shop",cookie=ck)["status"],"401 Unauthorized")
        def login(password,code=""):
            return self.call("/api/login","POST",dict(user="studio",password=password,code=code))
        self.assertEqual(login(self.password,recovery[1])["status"],"401 Unauthorized")
        self.assertEqual(login(new)["status"],"401 Unauthorized")
        self.assertEqual(login(new,recovery[0])["status"],"401 Unauthorized")
        result=login(new,recovery[1])
        self.assertEqual(result["status"],"200 OK")
        self.assertEqual(result["json"]["file"],before)

    def test_migration_rollback_restart_and_account_reuse(self):
        with app.db() as c:
            baseline = [tuple(r) for r in c.execute("SELECT * FROM shops ORDER BY user")]
            c.execute("DELETE FROM workspaces")
            c.execute("DELETE FROM identities")
        original = workspaces.provision
        def interrupt(c,user):
            original(c,user)
            raise RuntimeError("simulated interruption")
        with patch.object(workspaces,"provision",interrupt),self.assertRaises(RuntimeError):
            app.init()
        with app.db() as c:
            self.assertEqual(c.execute("SELECT count(*) FROM identities").fetchone()[0],0)
        app.init()
        self.member("editor")
        with app.db() as c:
            identifiers = [tuple(r) for r in c.execute("SELECT * FROM memberships ORDER BY identity_id,workspace_id")]
            self.assertEqual(len(identifiers),3)
        app.init()
        with app.db() as c:
            self.assertEqual(baseline,[tuple(r) for r in c.execute("SELECT * FROM shops ORDER BY user")])
            self.assertEqual(identifiers,[tuple(r) for r in c.execute("SELECT * FROM memberships ORDER BY identity_id,workspace_id")])
            c.execute("DELETE FROM sessions WHERE user='worker'")
            c.execute("DELETE FROM shops WHERE user='worker'")
            self.assertEqual(c.execute("SELECT count(*) FROM memberships").fetchone()[0],1)
            self.assertFalse(c.execute("PRAGMA foreign_key_check").fetchall())
        with self.assertRaisesRegex(ValueError,"cannot preserve"),migrate_postgres.source_snapshot(app.DB):
            pass
