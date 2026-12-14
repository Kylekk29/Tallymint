import sqlite3, unittest
from server import partner_promos as p

class PartnerPromosTests(unittest.TestCase):
    def setUp(self):
        self.c=sqlite3.connect(":memory:")
        self.c.execute("PRAGMA foreign_keys=ON")
        self.c.execute("CREATE TABLE shops(user TEXT PRIMARY KEY,email_verified INTEGER,plan TEXT,status TEXT,until INTEGER)")
        self.c.executemany("INSERT INTO shops VALUES(?,?,?,?,?)",[(u,1,"starter","active",999) for u in ("one","two")])
        p.migrate(self.c)
        p.migrate(self.c)
        p.create(self.c,dict(code="PARTNER",campaign="Test",source="IG",starts=10,expires=100,quota=1))
    def test_quota_and_conversion(self):
        p.claim(self.c,"one","partner",10)
        with self.assertRaises(ValueError):p.claim(self.c,"two","PARTNER",10)
        p.verify(self.c,"one",12,True)
        p.verify(self.c,"one",13,True)
        p.confirm_paid(self.c,"one",14)
        with self.assertRaises(ValueError):p.confirm_paid(self.c,"one",15)
        self.assertEqual(self.c.execute("SELECT used,verified,trials,paid FROM partner_campaigns").fetchone(),(1,1,1,1))
        self.c.execute("DELETE FROM shops WHERE user='one'")
        self.assertEqual(self.c.execute("SELECT COUNT(*) FROM partner_attribution").fetchone()[0],0)
        with self.assertRaises(ValueError):p.claim(self.c,"two","PARTNER",20)
    def test_limits(self):
        for t in (9,100):
            with self.assertRaises(ValueError):p.claim(self.c,"one","PARTNER",t)
        p.set_enabled(self.c,"PARTNER",False)
        with self.assertRaises(ValueError):p.claim(self.c,"one","PARTNER",10)
        with self.assertRaises(ValueError):p.confirm_paid(self.c,"one",10)
