"""Synthetic SQLite coverage of deletion retention and locked write guards."""
import sqlite3
import unittest
try:
    from . import access_guards as guards
except ImportError:
    import access_guards as guards


class AccessGuardsTest(unittest.TestCase):
    def setUp(self):
        self.c = sqlite3.connect(":memory:", isolation_level=None)
        self.c.row_factory = sqlite3.Row
        self.c.executescript("""
          CREATE TABLE shops(user TEXT PRIMARY KEY,status TEXT,document TEXT);
          CREATE TABLE public_orders(hash TEXT PRIMARY KEY,user TEXT,expires INTEGER,body TEXT);
          CREATE TABLE sessions(user TEXT,hash TEXT);
          CREATE TABLE email_tokens(user TEXT,hash TEXT);
          CREATE TABLE staff_accounts(login TEXT,shop TEXT);
          CREATE TABLE staff_sessions(login TEXT,hash TEXT);
          INSERT INTO shops VALUES('a','active','retained-a'),('b','active','retained-b');
          INSERT INTO public_orders VALUES('link-a','a',100,'body-a'),('link-b','b',100,'body-b');
          INSERT INTO sessions VALUES('a','s-a'),('b','s-b');
          INSERT INTO email_tokens VALUES('a','e-a'),('b','e-b');
          INSERT INTO staff_accounts VALUES('staff-a','a'),('staff-b','b');
          INSERT INTO staff_sessions VALUES('staff-a','ss-a'),('staff-b','ss-b');
        """)
        self.addCleanup(self.c.close)

    def shop(self, user):
        return self.c.execute("SELECT * FROM shops WHERE user=?", (user,)).fetchone()

    def test_deleted_shop_denied(self):
        self.c.execute("UPDATE shops SET status='deletion_scheduled' WHERE user='a'")
        self.assertFalse(guards.shop_accessible(self.shop('a')))
        self.assertTrue(guards.shop_accessible(self.shop('b')))
        self.assertFalse(guards.shop_accessible(None))

    def test_expired_subscription_remains_readable(self):
        self.c.execute("UPDATE shops SET status='past_due' WHERE user='a'")
        self.assertTrue(guards.shop_accessible(self.shop('a')))

    def test_writer_requires_same_shop(self):
        self.assertFalse(guards.same_shop_writer(self.shop('b'), self.shop('a'), 'owner'))
        self.assertFalse(guards.same_shop_writer(None, self.shop('a'), 'owner'))

    def test_writer_requires_current_write_role(self):
        for role in ('viewer', None, 'unknown'):
            self.assertFalse(guards.same_shop_writer(self.shop('a'), self.shop('a'), role))
        for role in ('owner', 'editor'):
            self.assertTrue(guards.same_shop_writer(self.shop('a'), self.shop('a'), role))

    def test_writer_denied_after_deletion(self):
        before = self.shop('a')
        self.c.execute("UPDATE shops SET status='deletion_scheduled' WHERE user='a'")
        self.assertFalse(guards.same_shop_writer(self.shop('a'), before, 'editor'))

    def test_public_link_expiry(self):
        self.assertEqual(guards.active_public_order(self.c, 'link-a', 99)['body'], 'body-a')
        self.assertIsNone(guards.active_public_order(self.c, 'link-a', 100))
        self.assertIsNone(guards.active_public_order(self.c, 'unknown', 99))

    def test_retained_deleted_shop_link_denied(self):
        self.c.execute("UPDATE shops SET status='deletion_scheduled' WHERE user='a'")
        self.assertIsNone(guards.active_public_order(self.c, 'link-a', 99))
        self.assertEqual(guards.active_public_order(self.c, 'link-b', 99)['body'], 'body-b')
        self.assertEqual(self.c.execute("SELECT count(*) FROM public_orders").fetchone()[0], 2)

    def test_orphan_public_link_denied(self):
        self.c.execute("DELETE FROM shops WHERE user='a'")
        self.assertIsNone(guards.active_public_order(self.c, 'link-a', 99))

    def test_revoke_preserves_business_data_and_other_tenant(self):
        self.c.execute("BEGIN IMMEDIATE")
        guards.revoke_deleted_shop_access(self.c, 'a', staff_enabled=True)
        self.c.commit()
        for query, expected in (('SELECT user FROM sessions', 'b'), ('SELECT user FROM email_tokens', 'b'),
                                ('SELECT user FROM public_orders', 'b'), ('SELECT login FROM staff_sessions', 'staff-b')):
            self.assertEqual([row[0] for row in self.c.execute(query)], [expected])
        self.assertEqual(self.shop('a')['document'], 'retained-a')
        self.assertEqual(self.c.execute("SELECT count(*) FROM staff_accounts").fetchone()[0], 2)

    def test_revocation_rollback_is_atomic(self):
        self.c.execute("BEGIN IMMEDIATE")
        self.c.execute("UPDATE shops SET status='deletion_scheduled' WHERE user='a'")
        guards.revoke_deleted_shop_access(self.c, 'a', staff_enabled=True)
        self.c.rollback()
        self.assertTrue(guards.shop_accessible(self.shop('a')))
        for query in ('SELECT count(*) FROM sessions', 'SELECT count(*) FROM email_tokens',
                      'SELECT count(*) FROM public_orders', 'SELECT count(*) FROM staff_sessions'):
            self.assertEqual(self.c.execute(query).fetchone()[0], 2)

    def test_legacy_runtime_without_staff_tables(self):
        self.c.execute("DROP TABLE staff_sessions")
        self.c.execute("DROP TABLE staff_accounts")
        guards.revoke_deleted_shop_access(self.c, 'a', staff_enabled=False)
        self.assertEqual(self.c.execute("SELECT user FROM sessions").fetchone()[0], 'b')
        self.assertIsNone(guards.active_public_order(self.c, 'link-a', 99))


if __name__ == '__main__':
    unittest.main()
