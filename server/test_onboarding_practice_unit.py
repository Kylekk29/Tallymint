import json, sqlite3, unittest
from types import SimpleNamespace
import onboarding as o

class PracticeTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:'); self.db.execute('PRAGMA foreign_keys=ON')
        self.db.execute('CREATE TABLE shops(user TEXT PRIMARY KEY)')
        self.db.executemany('INSERT INTO shops VALUES(?)', [('a',), ('b',)])
        o.migrate(self.db); o.migrate(self.db); self.db.commit()
        self.data={'name':'Test Shop','ownerName':'','items':[{'id':'item'}],'orders':[], 'money':[], 'serial':0}
        self.shop={'user':'a','email_verified':1,'document':json.dumps({'data':self.data})}
        self.auth_shop=self.shop
        self.app=SimpleNamespace(postgres_runtime=SimpleNamespace(configured=lambda:False),managed=lambda doc:True, auth=lambda c,e:(self.auth_shop,None))
    def tearDown(self): self.db.close()
    def call(self, action=None,revision=0,role='owner',staff=False,shop=None):
        return o.route(self.app,self.db,{'REQUEST_METHOD':'PUT' if action else 'GET','tally.role':role,'tally.staff':staff}, {'version':1,'revision':revision,'action':action} if action else {},shop or self.shop,lambda s,b:(s,b))
    def test_practice_persists_and_no_trade_change(self):
        initial=self.call()[1]; self.assertEqual(initial['v2_checklist'],{'shop_name':True,'has_products':True,'practice':False})
        old=self.shop['document']; status, result=self.call('practice');self.assertEqual(status,'200 OK');self.assertTrue(result['v2_checklist']['practice']);self.assertEqual(result['revision'],1);self.assertFalse(result['checklist']['first_order']);self.assertEqual(old,self.shop['document']);self.assertEqual(self.call()[1],result);self.assertFalse(o.practice_done(self.db,'b'))
    def test_stale_and_duplicate(self):
        self.call('practice');self.assertTrue(self.call('practice')[0].startswith('409'));self.assertEqual(self.call('practice',1)[1]['revision'],1)
    def test_prerequisite(self):
        self.data['items']=[];self.shop['document']=json.dumps({'data':self.data});self.assertTrue(self.call('practice')[0].startswith('409'));self.assertFalse(o.practice_done(self.db,'a'))
    def test_auth_and_tenant(self):
        self.assertTrue(self.call('practice',role='viewer')[0].startswith('403'));self.assertTrue(self.call('practice',staff=True)[0].startswith('403'));self.auth_shop={**self.shop,'user':'b'};self.assertTrue(self.call('practice')[0].startswith('401'));self.auth_shop={**self.shop,'email_verified':0};self.assertTrue(self.call('practice')[0].startswith('401'));self.assertFalse(o.practice_done(self.db,'a'))
    def test_skip_resume_restart_do_not_forge_practice(self):
        for action in ('advance','skip','resume','restart'):
            rev=self.call()[1]['revision']; self.assertEqual(self.call(action,rev)[0],'200 OK')
        self.assertFalse(o.practice_done(self.db,'a'))

if __name__=='__main__': unittest.main()
