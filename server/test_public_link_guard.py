"""P0 active bearer links must not change their order binding."""
import json
import unittest
from collections import defaultdict
try:
    from . import managed_validation as mv, app
except ImportError:
    import managed_validation as mv
    import app

class PublicLinkGuardTest(unittest.TestCase):
    def test_same_order_changes_allowed(self):
        existing=dict(user="shop-a",expires=100,body=json.dumps({"order":"A","state":"hold"}))
        self.assertFalse(app.public_link_conflict(existing,"shop-a",100,json.dumps({"order":"A","state":"paid"})))
        self.assertFalse(app.public_link_conflict(existing,"shop-a",99,json.dumps({"order":"A"})))
    def test_new_link_allowed(self):
        self.assertFalse(app.public_link_conflict(None,"shop-a",100,json.dumps({"order":"A"})))
    def test_other_shop_rejected(self):
        existing=dict(user="shop-a",expires=100,body='{"order":"A"}')
        self.assertTrue(app.public_link_conflict(existing,"shop-b",100,'{"order":"A"}'))
    def test_extension_rejected(self):
        existing=dict(user="shop-a",expires=100,body='{"order":"A"}')
        self.assertTrue(app.public_link_conflict(existing,"shop-a",101,'{"order":"A"}'))
    def test_different_order_rejected(self):
        existing=dict(user="shop-a",expires=100,body='{"order":"A"}')
        self.assertTrue(app.public_link_conflict(existing,"shop-a",100,'{"order":"B"}'))
    def test_corrupt_body_rejected(self):
        for body in ('null','[]','{}','broken'):
            self.assertTrue(app.public_link_conflict(dict(user="shop-a",expires=100,body=body),"shop-a",100,'{"order":"A"}'))
    def test_snapshot_reassignment_and_duplicates_rejected(self):
        a=dict(id="A",portal=dict(token="a"*64,expires=100)); b=dict(id="B",portal=dict(token="a"*64,expires=100))
        self.assertFalse(mv.valid_portal_bindings(dict(orders=[a]),dict(orders=[dict(id="A"),b])))
        self.assertFalse(mv.valid_portal_bindings(dict(orders=[a]),dict(orders=[a,b])))
    def test_legacy_duplicate_snapshot_can_be_repaired(self):
        a=dict(id="A",portal=dict(token="a"*64,expires=100)); b=dict(id="B",portal=dict(token="a"*64,expires=100))
        self.assertTrue(mv.valid_portal_bindings(dict(orders=[a,b]),dict(orders=[a,b])))
        self.assertTrue(mv.valid_portal_bindings(dict(orders=[a,b]),dict(orders=[a,dict(id="B")])))
        self.assertFalse(mv.valid_portal_bindings(dict(orders=[]),dict(orders=[a,b])))
    def test_snapshot_revoke_or_rotate(self):
        a=dict(id="A",portal=dict(token="a"*64,expires=100)); b=dict(id="A",portal=dict(token="b"*64,expires=100))
        for rows in ([a],[b],[dict(id="A")]):
            self.assertTrue(mv.valid_portal_bindings(dict(orders=[a]),dict(orders=rows)))
