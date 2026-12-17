import hashlib
import json
import os
import sqlite3
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import experience_v2 as v


class ExperienceTests(unittest.TestCase):
    def setUp(self):
        self.flags=patch.dict(os.environ,TALLY_V2_HANDOFF='1',TALLY_V2_CATALOGUE='1')
        self.flags.start(); self.addCleanup(self.flags.stop)
        self.c=sqlite3.connect(':memory:',isolation_level=None);self.c.row_factory=sqlite3.Row
        self.addCleanup(self.c.close);self.c.execute('PRAGMA foreign_keys=ON')
        self.c.execute('CREATE TABLE shops(user TEXT PRIMARY KEY,document TEXT,email_verified INTEGER,status TEXT,revision INTEGER)')
        self.c.execute('CREATE TABLE staff_accounts(login TEXT PRIMARY KEY,shop TEXT,role TEXT,paused INTEGER)')
        self.c.execute('CREATE TABLE staff_profiles(login TEXT PRIMARY KEY,display_name TEXT)')
        self.now=1797480000;self.active=True;self.recheck=None;self.audit=[]
        self.data={'name':'Private Shop','ownerName':'Owner','items':[{'id':'a','name':'Bag','color':'Blue','size':'M','price':12800,'sku':'SECRET-SKU','cost':2000,'stock':7,'img':'PRIVATE-IMG'},{'id':'b','name':'Archive','price':1,'archived':True},{'id':'c','name':'Other','price':99}], 'orders':[{'id':'order','customer':'SECRET-CUSTOMER'}], 'money':[], 'serial':1}
        for shop in ['s1','s2']:
            self.c.execute('INSERT INTO shops VALUES(?,?,?,?,?)',(shop,json.dumps({'format':'Tallymint-2','data':self.data}),1,'active',1))
        self.c.executemany('INSERT INTO staff_accounts VALUES(?,?,?,?)',[('one','s1','editor',0),('two','s1','editor',0),('viewer','s1','viewer',0),('other','s2','editor',0)])
        self.c.execute('INSERT INTO staff_profiles VALUES(?,?)',('one','One'))
        v.migrate(self.c);v.migrate(self.c)
        self.app=SimpleNamespace(postgres_runtime=SimpleNamespace(configured=lambda:False),access_guards=SimpleNamespace(shop_accessible=lambda row:row is not None and row['status']!='deletion_scheduled'),managed=lambda d:d.get('format')=='Tallymint-2',auth=self.auth,entitlement=lambda row,c:{'active':self.active},now=lambda:self.now,audit=lambda c,*args:self.audit.append(args),digest=lambda t:hashlib.sha256(t.encode()).hexdigest(),rate=lambda *a:True,client_ip=lambda e:'fixture')
    def row(self,shop='s1'):return self.c.execute('SELECT * FROM shops WHERE user=?',(shop,)).fetchone()
    def auth(self,c,e):
        if self.recheck is not None:return self.recheck,None
        return self.row(e['fixture_shop']),None
    def env(self,shop='s1',actor=None,role='owner',method='GET',query=''):
        return {'fixture_shop':shop,'tally.actor':actor or shop,'tally.role':role,'tally.staff':role!='owner','REQUEST_METHOD':method,'QUERY_STRING':query}
    def call(self,route,body=None,shop='s1',actor=None,role='owner',method=None,query=''):
        return route(self.app,self.c,self.env(shop,actor,role,method or ('PUT' if route is v.handoff and body is not None else 'POST' if body is not None else 'GET'),query),body or {},self.row(shop),lambda s,b:(s,b))
    def hand(self,assignee='one',state='open',revision=0,actor=None,role='owner',shop='s1',order_id='order',due=0):
        return self.call(v.handoff,dict(order_id=order_id,assignee=assignee,state=state,due_at=due,revision=revision),shop,actor,role)
    def cat(self,action,revision=0,shop_revision=1,ids=None,show=False,**kw):
        body={'action':action,'revision':revision}
        if action!='revoke':body.update(ids=ids or ['a'],show_shop_name=show,shop_revision=shop_revision)
        if action=='publish':body.update(preview_hash=kw.pop('preview_hash',''),confirm=kw.pop('confirm',True))
        return self.call(v.catalogue,body,**kw)
    def publish(self,revision=0,shop_revision=1,ids=None,show=False):
        p=self.cat('preview',revision,shop_revision,ids,show);self.assertEqual(p[0],'200 OK')
        q=self.cat('publish',revision,shop_revision,ids,show,preview_hash=p[1]['preview_hash']);self.assertEqual(q[0],'200 OK');return q[1]
    def public(self,token):return v.public_catalogue(self.app,self.c,{'REQUEST_METHOD':'POST'},{'token':token},lambda s,b:(s,b))
    def update_doc(self,mutate):
        d=json.loads(self.row()['document']);mutate(d['data']);self.c.execute('UPDATE shops SET document=?,revision=revision+1 WHERE user=?',(json.dumps(d),'s1'))
    def test_handoff_lifecycle_history_no_trade_mutation(self):
        before=self.row()['document'];self.assertEqual(self.hand()[0],'200 OK')
        self.assertEqual(self.hand('two',revision=1,actor='one',role='editor')[0],'200 OK')
        self.assertEqual(self.hand('two','done',2,actor='two',role='editor')[0],'200 OK')
        row=self.call(v.handoff,query='order=order')[1];self.assertEqual(row['task']['state'],'done');self.assertEqual([e['actor'] for e in row['history']],['two','one','s1']);self.assertEqual(self.row()['document'],before)
    def test_handoff_stale_and_idempotent(self):
        self.hand();self.assertEqual(self.hand()[0],'409 Conflict');self.assertEqual(self.hand(revision=1)[1]['task']['revision'],1)
        self.assertEqual(len(self.call(v.handoff,query='order=order')[1]['history']),1)
    def test_handoff_roles_and_tenant(self):
        self.hand();self.assertEqual(self.hand('one',revision=1,role='viewer')[0],'403 Forbidden');self.assertEqual(self.hand('other',revision=1)[0],'409 Conflict')
        self.assertEqual(self.hand('two',revision=1,actor='two',role='editor')[0],'403 Forbidden');self.assertEqual(self.call(v.handoff,shop='s2')[1]['tasks'],[])
        self.assertEqual(self.hand('s1',order_id='missing')[0],'404 Not Found')
    def test_handoff_paused_assignment_and_reauth(self):
        self.hand();self.c.execute("UPDATE staff_accounts SET paused=1 WHERE login='one'");self.assertEqual(self.call(v.handoff)[1]['tasks'][0]['assignee'],'')
        self.assertEqual(self.hand('two',revision=1,actor='two',role='editor')[0],'200 OK')
        self.recheck=self.row('s2');self.assertEqual(self.hand('two',revision=2)[0],'403 Forbidden')
    def test_handoff_take_and_complete_requires_assignment(self):
        self.assertEqual(self.hand('two',actor='one',role='editor')[0],'403 Forbidden');self.assertEqual(self.hand('one','done',0)[0],'409 Conflict')
        self.assertEqual(self.hand('one',actor='one',role='editor')[0],'200 OK')
        self.assertEqual(self.hand('two','done',1,actor='one',role='editor')[0],'409 Conflict')
    def test_catalogue_projection_and_no_auto_publish(self):
        before=self.row()['document'];preview=self.cat('preview');self.assertEqual(preview[0],'200 OK');self.assertFalse(self.call(v.catalogue)[1]['published'])
        result=self.publish();p=self.public(result['token']);self.assertEqual(p,('200 OK',{'title':'貨品目錄','items':[{'name':'Bag','color':'Blue','size':'M','price':12800}]}));self.assertEqual(self.row()['document'],before)
        self.assertNotIn(result['token'],self.c.execute('SELECT token_hash FROM v2_catalogues').fetchone()[0]);self.assertNotIn('SECRET',json.dumps(p))
    def test_catalogue_revoke_rotate_expiry_and_other_shop(self):
        a=self.publish();b=self.publish(1);self.assertEqual(self.public(a['token'])[0],'404 Not Found');self.assertEqual(self.public(b['token'])[0],'200 OK')
        self.assertEqual(self.cat('revoke',2,shop='s2')[0],'409 Conflict');self.assertEqual(self.cat('revoke',2)[0],'200 OK');self.assertEqual(self.public(b['token'])[0],'404 Not Found')
        c=self.publish(3);self.now=c['expires'];self.assertEqual(self.public(c['token'])[0],'404 Not Found')
    def test_catalogue_no_exposure_after_edit_or_archive(self):
        a=self.publish(show=True);self.assertEqual(self.public(a['token'])[1]['title'],'Private Shop')
        self.update_doc(lambda d:(d.update(name='New Private Name'),d['items'][0].update(price=100)))
        self.assertEqual(self.public(a['token'])[1],{'title':'貨品目錄','items':[]});b=self.publish(1,2)
        self.update_doc(lambda d:d['items'][0].update(archived=True));self.assertEqual(self.public(b['token'])[1]['items'],[])
    def test_catalogue_permanent_withdraw_on_edit_and_reactivation(self):
        published=self.publish(ids=['a','c'],show=True)
        self.update_doc(lambda d:(d['items'][0].update(archived=True),d.update(name='Changed')))
        v.prune_catalogue(self.c,'s1',v.document(self.row()))
        self.update_doc(lambda d:(d['items'][0].update(archived=False),d.update(name='Private Shop')))
        v.prune_catalogue(self.c,'s1',v.document(self.row()))
        self.assertEqual(self.public(published['token'])[1],{'title':'貨品目錄','items':[{'name':'Other','color':'','size':'','price':99}]})
        self.assertEqual(self.call(v.catalogue)[1]['revision'],2)
        self.update_doc(lambda d:d['items'][2].update(price=100))
        v.prune_catalogue(self.c,'s1',v.document(self.row()))
        self.assertEqual(self.public(published['token'])[0],'404 Not Found')
    def test_catalogue_stale_confirmation_permission_and_deleted(self):
        p=self.cat('preview')[1];self.assertEqual(self.cat('publish',preview_hash=p['preview_hash'],confirm=False)[0],'409 Conflict')
        self.update_doc(lambda d:d['items'][0].update(price=50));self.assertEqual(self.cat('publish',preview_hash=p['preview_hash'])[0],'409 Conflict')
        self.assertEqual(self.cat('preview',shop_revision=2,ids=['b'])[0],'400 Bad Request');self.assertEqual(self.cat('preview',shop_revision=2,role='editor',actor='one')[0],'403 Forbidden')
        a=self.publish(0,2);self.c.execute("UPDATE shops SET status='deletion_scheduled' WHERE user='s1'");self.assertEqual(self.public(a['token'])[0],'404 Not Found')
    def test_flags_expired_access_and_revocation(self):
        a=self.publish();self.active=False;self.assertEqual(self.hand()[0],'402 Payment Required');self.assertEqual(self.cat('revoke',1)[0],'200 OK');self.assertEqual(self.public(a['token'])[0],'404 Not Found')
        with patch.dict(os.environ,TALLY_V2_HANDOFF='0',TALLY_V2_CATALOGUE='0'):
            self.assertEqual(self.call(v.handoff)[0],'404 Not Found');self.assertEqual(self.call(v.catalogue)[0],'404 Not Found');self.assertEqual(self.public(a['token'])[0],'404 Not Found')
    def test_invalid_input(self):
        self.assertEqual(self.hand(due=-1)[0],'400 Bad Request');self.assertEqual(self.cat('preview',ids=['a','a'])[0],'400 Bad Request');self.assertEqual(self.public('x')[0],'404 Not Found')

if __name__=='__main__':unittest.main()
