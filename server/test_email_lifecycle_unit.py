import sqlite3
import unittest
from contextlib import closing

try:
    from . import email_lifecycle
except ImportError:
    import email_lifecycle


class EmailLifecycleUnitTests(unittest.TestCase):
    def setUp(self):
        self.c = sqlite3.connect(':memory:')
        self.addCleanup(self.c.close)
        self.c.row_factory = sqlite3.Row
        self.c.executescript('''CREATE TABLE shops(user TEXT PRIMARY KEY,email TEXT,email_verified INTEGER);
            CREATE TABLE email_tokens(hash TEXT PRIMARY KEY,user TEXT,kind TEXT,expires INTEGER);
            INSERT INTO shops VALUES('shop','old@example.test',0),('other','other@example.test',1);
            INSERT INTO email_tokens VALUES('v','shop','verify',1),('r','shop','reset',1),
                ('c','shop','email_change:new@example.test',1),('other','other','reset',1);''')

    def shop(self):
        return self.c.execute("SELECT * FROM shops WHERE user='shop'").fetchone()

    def tokens(self):
        return {r[0] for r in self.c.execute('SELECT hash FROM email_tokens')}

    def test_unverified_correction_checks_trial_against_new_address_and_revokes_links(self):
        def verify(c, user):
            self.assertEqual(user, 'shop')
            self.assertEqual(self.shop()['email'], 'new@example.test')
            self.assertFalse(self.shop()['email_verified'])
            return True
        self.assertTrue(email_lifecycle.complete_email_change(self.c, self.shop(), 'new@example.test', verify))
        self.assertEqual(self.shop()['email'], 'new@example.test')
        self.assertTrue(self.shop()['email_verified'])
        self.assertEqual(self.tokens(), {'other'})

    def test_verified_change_does_not_reissue_trial(self):
        self.c.execute("UPDATE shops SET email_verified=1 WHERE user='shop'")
        def forbidden(*args):
            self.fail('Existing verified shop must not claim another trial')
        self.assertFalse(email_lifecycle.complete_email_change(self.c, self.shop(), 'new@example.test', forbidden))
        self.assertEqual(self.tokens(), {'other'})

    def test_password_rotation_revokes_reset_and_pending_change_only(self):
        email_lifecycle.revoke_password_links(self.c, 'shop')
        self.assertEqual(self.tokens(), {'v', 'other'})

    def test_ordinary_verification_fences_pending_change(self):
        email_lifecycle.revoke_verification_links(self.c, 'shop')
        self.assertEqual(self.tokens(), {'r', 'other'})

    def test_failed_trial_transaction_rolls_back_address_and_tokens(self):
        def fail(*args):
            raise ValueError('trial check failed')
        with self.assertRaises(ValueError), self.c:
            email_lifecycle.complete_email_change(self.c, self.shop(), 'new@example.test', fail)
        self.assertEqual(self.shop()['email'], 'old@example.test')
        self.assertFalse(self.shop()['email_verified'])
        self.assertEqual(self.tokens(), {'v', 'r', 'c', 'other'})


if __name__ == '__main__':
    unittest.main()
