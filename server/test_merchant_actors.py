import copy
import sqlite3
import unittest

import merchant_actors as actors


class MerchantActorTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("CREATE TABLE staff_accounts(login TEXT PRIMARY KEY,shop TEXT,paused INTEGER)")
        self.db.execute("CREATE TABLE identities(id TEXT PRIMARY KEY,login TEXT)")
        self.db.execute("INSERT INTO staff_accounts VALUES('shop_alex','shop',0)")
        self.db.execute("INSERT INTO identities VALUES('owner-id','shop')")
        actors.migrate_profiles(self.db)
        self.previous = {"id":"SHOPID","ownerName":"店主阿琪","orders":[{"id":"old"}],"money":[],"moves":[{"sku":"OLD"}]}
        self.env = {"tally.actor":"shop_alex","tally.staff":True}

    def tearDown(self):
        self.db.close()

    def test_migration_is_idempotent(self):
        first=actors.snapshot(self.db,self.env,"shop",self.previous)
        actors.migrate_profiles(self.db)
        self.assertEqual(first,actors.snapshot(self.db,self.env,"shop",self.previous))

    def test_rename_and_recreate(self):
        first=actors.snapshot(self.db,self.env,"shop",self.previous)
        self.db.execute("UPDATE staff_profiles SET display_name='阿明' WHERE login='shop_alex'")
        renamed=actors.snapshot(self.db,self.env,"shop",self.previous)
        self.assertEqual(first['id'],renamed['id']);self.assertEqual(renamed['name'],'阿明')
        self.db.execute("DELETE FROM staff_accounts WHERE login='shop_alex'")
        self.db.execute("INSERT INTO staff_accounts VALUES('shop_alex','shop',0)")
        actors.create_profile(self.db,'shop_alex','阿明')
        self.assertNotEqual(first['id'],actors.snapshot(self.db,self.env,"shop",self.previous)['id'])

    def test_cross_shop_and_paused(self):
        with self.assertRaises(ValueError):actors.snapshot(self.db,self.env,'another',self.previous)
        self.db.execute("UPDATE staff_accounts SET paused=1")
        with self.assertRaises(ValueError):actors.snapshot(self.db,self.env,'shop',self.previous)

    def test_owner_and_postgres(self):
        self.assertEqual(actors.snapshot(self.db,{},'shop',self.previous),{'id':'account:owner-id','name':'店主阿琪'})
        self.assertEqual(actors.snapshot(self.db,{},'shop',self.previous,True),{'id':'shop:SHOPID','name':'店主阿琪'})

    def test_new_order_cash_and_movement(self):
        data=copy.deepcopy(self.previous)
        data['orders'].insert(0,{'id':'new','total':100})
        data['money'].append({'id':'receipt','amount':100})
        data['moves'].insert(0,{'sku':'NEW'})
        snap=actors.snapshot(self.db,self.env,'shop',self.previous)
        delta=actors.stamp(actors.prepare(self.previous,data),snap)
        self.assertEqual(delta,{'actor':snap,'orders':['new'],'money':['receipt'],'moves':1})
        self.assertEqual(data['orders'][0][actors.KEY],snap)
        self.assertEqual(data['money'][0][actors.KEY],snap)
        self.assertEqual(data['moves'][0][actors.KEY],snap)
        self.assertNotIn(actors.KEY,data['orders'][1]);self.assertNotIn(actors.KEY,data['moves'][1])

    def test_forgery_rejected(self):
        for collection,row in [('orders',{'id':'new'}),('money',{'id':'new'}),('moves',{'sku':'NEW'})]:
            data=copy.deepcopy(self.previous);data[collection].insert(0,{**row,actors.KEY:{'id':'fake','name':'fake'}})
            with self.assertRaises(ValueError):actors.prepare(self.previous,data)

    def test_legacy_client_cannot_erase_or_change(self):
        self.previous['orders'][0][actors.KEY]={'id':'original','name':'舊姓名'}
        data=copy.deepcopy(self.previous);del data['orders'][0][actors.KEY]
        self.assertIsNone(actors.stamp(actors.prepare(self.previous,data),{'id':'new','name':'新姓名'}))
        self.assertEqual(data,self.previous)
        data['orders'][0][actors.KEY]={'id':'fake','name':'fake'}
        with self.assertRaises(ValueError):actors.prepare(self.previous,data)

    def test_legacy_import_strip_and_names(self):
        data=copy.deepcopy(self.previous);data['orders'][0][actors.KEY]={'id':'fake'}
        actors.strip_untrusted(data);self.assertEqual(data,self.previous)
        self.assertEqual(actors.display_name(' 阿明 '),'阿明')
        for bad in [None,'','x\nY','x'*81]:
            with self.assertRaises(ValueError):actors.display_name(bad)


if __name__ == '__main__':
    unittest.main()
