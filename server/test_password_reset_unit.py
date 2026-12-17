import sqlite3
import unittest
from unittest.mock import patch

import password_reset as reset


class ResetTests(unittest.TestCase):
    def setUp(self):
        self.c = sqlite3.connect(':memory:')
        self.addCleanup(self.c.close)
        self.c.execute('CREATE TABLE email_tokens(hash TEXT PRIMARY KEY,user TEXT,kind TEXT,expires INTEGER)')
        self.challenge = reset.token()

    def issue(self):
        return reset.issue(self.c, 'shop', 100, self.challenge)

    def test_leading_zero(self):
        with patch.object(reset.secrets, 'randbelow', return_value=42):
            code, secret, _ = self.issue()
        self.assertEqual(code, '00000042')
        self.assertEqual(reset.lookup(self.c, secret, 'reset:email', 100)[0], 'shop')
        self.assertNotEqual(self.c.execute('SELECT hash FROM email_tokens').fetchone()[0], secret)

    def test_wrong_challenge_and_code(self):
        code, secret, _ = self.issue()
        wrong = '00000000' if code != '00000000' else '00000001'
        self.assertIsNone(reset.lookup(self.c, reset.email_secret(self.challenge, wrong), 'reset:email', 101))
        self.assertIsNone(reset.lookup(self.c, reset.email_secret(reset.token(), code), 'reset:email', 101))

    def test_expiry(self):
        _, secret, _ = self.issue()
        self.assertIsNotNone(reset.lookup(self.c, secret, 'reset:email', 699))
        self.assertIsNone(reset.lookup(self.c, secret, 'reset:email', 700))

    def test_mfa_stage_and_replay(self):
        _, secret, _ = self.issue()
        proof = reset.advance(self.c, secret, 'reset:email', 'shop', 'reset:mfa', 101)
        self.assertIsNone(reset.lookup(self.c, proof, 'reset:ready', 102))
        self.assertIsNone(reset.lookup(self.c, secret, 'reset:email', 102))
        ready = reset.advance(self.c, proof, 'reset:mfa', 'shop', 'reset:ready', 102)
        self.assertIsNone(reset.lookup(self.c, proof, 'reset:mfa', 103))
        self.assertEqual(reset.lookup(self.c, ready, 'reset:ready', 103)[0], 'shop')
        self.assertIsNone(reset.lookup(self.c, ready, 'reset:ready', 402))
        with self.assertRaises(ValueError):
            reset.advance(self.c, proof, 'reset:mfa', 'shop', 'reset:ready', 103)

    def test_new_request_retires_previous_proofs(self):
        _, secret, _ = self.issue()
        proof = reset.advance(self.c, secret, 'reset:email', 'shop', 'reset:ready', 101)
        self.c.execute('INSERT INTO email_tokens VALUES(?,?,?,?)', ('old', 'shop', 'reset', 800))
        _, new, old = reset.issue(self.c, 'shop', 102, reset.token())
        self.assertEqual(old, [])
        self.assertIsNone(self.c.execute("SELECT 1 FROM email_tokens WHERE hash='old'").fetchone())
        self.assertIsNone(reset.lookup(self.c, proof, 'reset:ready', 103))
        self.assertIsNotNone(reset.lookup(self.c, new, 'reset:email', 103))

    def test_invalid_inputs_and_legacy_tokens(self):
        for code in ('123', '１２３４５６７８', 12345678, None, '12345678\n'):
            self.assertFalse(reset.valid_code(code))
        self.assertFalse(reset.valid_token('short'))
        self.c.execute('INSERT INTO email_tokens VALUES(?,?,?,?)', (reset.digest(self.challenge), 'shop', 'reset', 800))
        self.assertIsNone(reset.lookup(self.c, self.challenge, 'reset:ready', 102))


if __name__ == '__main__':
    unittest.main()
