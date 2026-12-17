"""Exercise the production reset route with disposable SQLite and mocked dependencies."""
import json
import re
import sqlite3
import unittest
from types import SimpleNamespace

import email_lifecycle
import password_reset as reset


class ResetRouteTests(unittest.TestCase):
    def setUp(self):
        self.c = sqlite3.connect(':memory:', isolation_level=None)
        self.c.row_factory = sqlite3.Row
        self.addCleanup(self.c.close)
        self.c.executescript('''CREATE TABLE shops(user TEXT PRIMARY KEY, email TEXT, email_verified INTEGER, status TEXT, document TEXT, salt TEXT, pw TEXT);
            CREATE TABLE email_tokens(hash TEXT PRIMARY KEY,user TEXT,kind TEXT,expires INTEGER);
            CREATE TABLE factors(login TEXT PRIMARY KEY);
            CREATE TABLE sessions(user TEXT);
            INSERT INTO shops VALUES('shop','owner@example.test',1,'active','{"format":"Tallymint-2","data":{"orders":[1]}}','old','old');
            INSERT INTO sessions VALUES('shop'),('other');''')
        self.mail = []
        self.at = 100
        self.counts = {}
        self.app = SimpleNamespace(
            client_ip=lambda e: 'test-ip', EMAIL=re.compile(r'[^\s@]+@[^\s@]+'),
            rate=self.rate, mail_ready=lambda: True, now=lambda: self.at,
            email_accounts=lambda c, email: c.execute('SELECT * FROM shops WHERE email=?', (email,)).fetchall(),
            deliver_email_link=self.deliver, json=json, managed=lambda d: d['format']=='Tallymint-2',
            access_guards=SimpleNamespace(shop_accessible=lambda r: r is not None and r['status']!='deletion_scheduled'),
            postgres_runtime=SimpleNamespace(configured=lambda: False),
            workspaces=SimpleNamespace(second_factor=lambda a,c,u,code: code=='valid-factor'),
            derive=lambda pw,salt: 'changed', email_lifecycle=email_lifecycle,
            audit=lambda *args: None, cookie=lambda: ('Set-Cookie','cleared'))

    def rate(self, c, key, limit):
        self.counts[key] = self.counts.get(key, 0)+1
        return self.counts[key] <= limit

    def deliver(self, c, kind, secret, previous, to, subject, body, html_body=None):
        self.mail.append(body)
        return True

    def call(self, action, **p):
        return reset.route(self.app,self.c,{'PATH_INFO':'/api/auth/password/reset/'+action,'REQUEST_METHOD':'POST'},p,
                           lambda status,data,headers=(): (int(status.split()[0]),data))

    def request(self, email='owner@example.test'):
        status, data=self.call('request',email=email)
        self.assertEqual(status,200)
        return data['challenge']

    def code(self):
        return re.search(r'驗證碼：([0-9]{8})',self.mail[-1]).group(1)

    def test_no_mfa_and_success_consumes_proof_and_preserves_document(self):
        ch=self.request()
        status, data=self.call('verify',challenge=ch,code=self.code())
        self.assertEqual(status,200)
        self.assertIs(data['mfa_required'],False)
        proof=data['token']
        self.assertEqual(self.call('confirm',token=proof,new_password='new-password')[0],200)
        self.assertEqual(self.call('confirm',token=proof,new_password='new-password')[0],400)
        self.assertEqual([r[0] for r in self.c.execute('SELECT user FROM sessions')],['other'])
        row=self.c.execute('SELECT * FROM shops').fetchone()
        self.assertEqual(row['pw'],'changed')
        self.assertEqual(json.loads(row['document'])['data']['orders'],[1])

    def test_mfa_cannot_be_skipped(self):
        self.c.execute("INSERT INTO factors VALUES('shop')")
        ch=self.request()
        status,data=self.call('verify',challenge=ch,code=self.code())
        self.assertEqual(status,200)
        self.assertIs(data['mfa_required'],True)
        proof=data['token']
        self.assertEqual(self.call('confirm',token=proof,new_password='new-password')[0],400)
        self.assertEqual(self.call('mfa',token=proof,code='wrong')[0],403)
        status,data=self.call('mfa',token=proof,code='valid-factor')
        self.assertEqual(status,200)
        self.assertEqual(self.call('mfa',token=proof,code='valid-factor')[0],400)
        self.assertEqual(self.call('confirm',token=data['token'],new_password='new-password')[0],200)

    def test_wrong_code_limited(self):
        ch=self.request()
        wrong='00000000' if self.code()!='00000000' else '00000001'
        for _ in range(5):
            self.assertEqual(self.call('verify',challenge=ch,code=wrong)[0],400)
        self.assertEqual(self.call('verify',challenge=ch,code=self.code())[0],429)

    def test_unknown_email_same_response_shape(self):
        status,data=self.call('request',email='missing@example.test')
        self.assertEqual(status,200)
        self.assertEqual(set(data),{'ok','challenge','expires_in'})
        self.assertEqual(self.mail,[])
        self.assertEqual(self.call('verify',challenge=data['challenge'],code='00000000')[0],400)

    def test_expiry_and_revocation(self):
        ch=self.request()
        self.at+=600
        self.assertEqual(self.call('verify',challenge=ch,code=self.code())[0],400)
        ch=self.request()
        status,data=self.call('verify',challenge=ch,code=self.code())
        self.assertEqual(status,200)
        email_lifecycle.revoke_password_links(self.c,'shop')
        self.assertEqual(self.call('confirm',token=data['token'],new_password='new-password')[0],400)

    def test_deleted_account_rejected(self):
        ch=self.request()
        status,data=self.call('verify',challenge=ch,code=self.code())
        self.assertEqual(status,200)
        self.c.execute("UPDATE shops SET status='deletion_scheduled'")
        self.assertEqual(self.call('confirm',token=data['token'],new_password='new-password')[0],400)


if __name__=='__main__':
    unittest.main()
