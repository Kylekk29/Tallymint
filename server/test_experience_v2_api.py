"""Full WSGI regressions for the opt-in V2 extensions (run with server suite)."""
import os
import unittest
import uuid
from unittest.mock import patch
import test_onboarding

class ExperienceAPITests(unittest.TestCase):
    def setUp(self):
        flags=patch.dict(os.environ,TALLY_V2_HANDOFF='1',TALLY_V2_CATALOGUE='1')
        flags.start();self.addCleanup(flags.stop)
        self.fixture=test_onboarding.OnboardingTests()
        self.fixture.setUp();self.addCleanup(self.fixture.doCleanups)
        self.call=self.fixture.call
        self.owner,self.file=self.fixture.register('v2-pilot')
        self.file['data']['items']=[dict(id='Item',sku='PILOT-1',name='Bag',color='Blue',size='M',price=12800,cost=450,stock=2,low=0,img='')]
        self.save(1)
        at=test_onboarding.app.now()*1000
        self.file['data'].update(serial=1,orders=[dict(id='order',number='TM-00001',at=at,until=at+3600000,kind='reservation',state='hold',customer='Private customer',ship='自取',fee=0,total=12800,lines=[dict(id='Item',sku='PILOT-1',name='Bag',color='Blue',size='M',price=12800,cost=450,qty=1)],method='現金',tracking='')])
        self.save(2)
    def ok(self,response):
        self.assertTrue(response['status'].startswith('2'),response['json']);return response['json']
    def save(self,rev):
        return self.ok(self.call('/api/shop','PUT',dict(file=self.file,revision=rev,operation_id=str(uuid.uuid4())),self.owner))
    def staff(self,name,role):
        self.ok(self.call('/api/staff','POST',dict(action='create',username=name,role=role,new_password=test_onboarding.PASSWORD),self.owner))
        login=self.call('/api/login','POST',dict(user='v2-pilot_'+name,password=test_onboarding.PASSWORD))
        self.ok(login);return login['headers']['Set-Cookie'].split(';')[0]
    def test_handoff_real_auth_and_revocation(self):
        editor=self.staff('first','editor');other=self.staff('second','editor');viewer=self.staff('viewer','viewer')
        before=self.ok(self.call('/api/shop',cookie=self.owner))
        job=dict(order_id='order',assignee='v2-pilot_first',state='open',due_at=0,revision=0)
        self.ok(self.call('/api/handoff','PUT',job,self.owner))
        self.assertTrue(self.call('/api/handoff',cookie=viewer)['status'].startswith('4'))
        self.assertTrue(self.call('/api/handoff',cookie=editor,headers={'HTTP_X_TALLY_WORKSPACE':'another-shop'})['status'].startswith('4'))
        self.assertTrue(self.call('/api/handoff','PUT',dict(job,revision=1,assignee='v2-pilot_second'),other)['status'].startswith('4'))
        self.ok(self.call('/api/handoff','PUT',dict(job,revision=1,assignee='v2-pilot_second'),editor))
        self.ok(self.call('/api/handoff','PUT',dict(job,revision=2,assignee='v2-pilot_second',state='done'),other))
        self.ok(self.call('/api/staff','POST',dict(action='pause',user='v2-pilot_second'),self.owner))
        self.assertTrue(self.call('/api/handoff',cookie=other)['status'].startswith('4'))
        after=self.ok(self.call('/api/shop',cookie=self.owner));self.assertEqual(before['file'],after['file']);self.assertEqual(before['revision'],after['revision'])
    def test_catalogue_public_projection_and_revoke(self):
        before=self.ok(self.call('/api/shop',cookie=self.owner))
        request=dict(revision=0,shop_revision=before['revision'],ids=['Item'],show_shop_name=False)
        preview=self.ok(self.call('/api/catalogue','POST',dict(request,action='preview'),self.owner))
        self.assertFalse(self.ok(self.call('/api/catalogue',cookie=self.owner))['published'])
        body=dict(request,action='publish',preview_hash=preview['preview_hash'],confirm=True)
        self.assertTrue(self.call('/api/catalogue','POST',body,self.owner,headers={'HTTP_ORIGIN':'https://foreign.example'})['status'].startswith('403'))
        pub=self.ok(self.call('/api/catalogue','POST',body,self.owner))
        public=self.ok(self.call('/api/public/catalogue','POST',dict(token=pub['token'])))
        self.assertEqual(public,{'title':'貨品目錄','items':[{'name':'Bag','color':'Blue','size':'M','price':12800}]})
        self.assertEqual(self.call('/catalogue')['headers']['Cache-Control'],'no-store')
        self.ok(self.call('/api/catalogue','POST',dict(action='revoke',revision=pub['revision']),self.owner))
        self.assertTrue(self.call('/api/public/catalogue','POST',dict(token=pub['token']))['status'].startswith('404'))
        self.assertEqual(before['file'],self.ok(self.call('/api/shop',cookie=self.owner))['file'])
