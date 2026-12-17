"""Opt-in V2 handoff and catalogue. Separate from all transaction records."""
import hashlib
import json
import os
import re
import secrets
from urllib.parse import parse_qs

MAX_ITEMS = 100
CATALOGUE_TTL = 7 * 86400


def enabled(app, name):
    return not app.postgres_runtime.configured() and os.environ.get('TALLY_V2_' + name.upper()) == '1'


def migrate(c):
    c.execute('''CREATE TABLE IF NOT EXISTS v2_handoffs (
        shop TEXT NOT NULL REFERENCES shops(user) ON DELETE CASCADE,
        order_id TEXT NOT NULL, assignee TEXT NOT NULL, state TEXT NOT NULL CHECK(state IN ('open','done')),
        due_at INTEGER NOT NULL, revision INTEGER NOT NULL CHECK(revision>0), updated INTEGER NOT NULL,
        PRIMARY KEY(shop,order_id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS v2_handoff_events (
        shop TEXT NOT NULL, order_id TEXT NOT NULL, revision INTEGER NOT NULL, actor TEXT NOT NULL,
        assignee TEXT NOT NULL, state TEXT NOT NULL, due_at INTEGER NOT NULL, at INTEGER NOT NULL,
        PRIMARY KEY(shop,order_id,revision), FOREIGN KEY(shop,order_id) REFERENCES v2_handoffs(shop,order_id) ON DELETE CASCADE)''')
    c.execute('''CREATE INDEX IF NOT EXISTS v2_handoff_updated ON v2_handoffs(shop, state, updated)''')
    c.execute('''CREATE TABLE IF NOT EXISTS v2_catalogues (
        shop TEXT PRIMARY KEY REFERENCES shops(user) ON DELETE CASCADE,
        revision INTEGER NOT NULL CHECK(revision>0), token_hash TEXT UNIQUE, expires INTEGER NOT NULL,
        snapshot TEXT NOT NULL)''')


def document(row):
    return json.loads(row['document'])['data']


def permitted(app, row, env, owner_only=False):
    if not row or not app.access_guards.shop_accessible(row) or not row['email_verified']:
        return False
    if not app.managed(json.loads(row['document'])):
        return False
    role, actor = env.get('tally.role'), env.get('tally.actor')
    return (role == 'owner' and actor == row['user'] and not env.get('tally.staff')) or (
        not owner_only and role == 'editor' and bool(actor) and env.get('tally.staff') is True)


def people(c, row):
    result = [{'id': row['user'], 'name': document(row).get('ownerName') or '店主'}]
    result.extend({'id': s['user'], 'name': s['display_name']} for s in c.execute('''
        SELECT a.login AS user, COALESCE(p.display_name,a.login) AS display_name
        FROM staff_accounts a LEFT JOIN staff_profiles p ON p.login=a.login
        WHERE a.shop=? AND a.role='editor' AND a.paused=0 ORDER BY a.login''', (row['user'],)))
    return result


def task(c, shop, order_id):
    return c.execute('SELECT * FROM v2_handoffs WHERE shop=? AND order_id=?', (shop, order_id)).fetchone()


def task_view(row, eligible):
    if not row:
        return None
    return dict(order_id=row['order_id'], assignee=row['assignee'] if row['assignee'] in eligible else '',
                state=row['state'], due_at=row['due_at'], revision=row['revision'], updated=row['updated'])


def handoff(app, c, env, body, row, send):
    def reject(status, message):
        c.rollback()
        return send(status, {'error': message})
    if not enabled(app, 'handoff'):
        return reject('404 Not Found', '未開放工作交接')
    if not permitted(app, row, env):
        return reject('403 Forbidden', '沒有工作交接權限')
    shop, actor = row['user'], env['tally.actor']
    if env['REQUEST_METHOD'] == 'GET':
        members = people(c, row)
        eligible = {p['id'] for p in members}
        target = parse_qs(env.get('QUERY_STRING', '')).get('order', [])
        if target:
            order_id = target[0]
            if len(target) != 1 or not any(o['id'] == order_id for o in document(row)['orders']):
                return reject('404 Not Found', '找不到訂單')
            history = [dict(x) for x in c.execute('''SELECT revision,actor,assignee,state,due_at,at FROM v2_handoff_events
                WHERE shop=? AND order_id=? ORDER BY revision DESC LIMIT 50''', (shop, order_id))]
            return send('200 OK', {'task': task_view(task(c, shop, order_id), eligible), 'people': members, 'history': history})
        rows = c.execute("SELECT * FROM v2_handoffs WHERE shop=? ORDER BY state='done',updated DESC,order_id LIMIT 501", (shop,)).fetchall()
        return send('200 OK', {'tasks': [task_view(x, eligible) for x in rows[:500]], 'people': members, 'truncated': len(rows)>500})
    if env['REQUEST_METHOD'] != 'PUT':
        return reject('405 Method Not Allowed', 'method')
    if set(body) != {'order_id','assignee','state','due_at','revision'} or not isinstance(body['order_id'], str) or not 1<=len(body['order_id'])<=100 or not isinstance(body['assignee'], str) or len(body['assignee'])>100 or body['state'] not in ('open','done') or type(body['due_at']) is not int or not 0<=body['due_at']<=(app.now()+365*86400)*1000 or type(body['revision']) is not int or body['revision']<0:
        return reject('400 Bad Request', '請核對交接資料及到期時間')
    c.execute('BEGIN IMMEDIATE')
    current, _ = app.auth(c, env)
    if not permitted(app, current, env) or current['user'] != shop or env['tally.actor'] != actor:
        return reject('403 Forbidden', '身份或權限已變更')
    if not app.entitlement(current, c)['active']:
        return reject('402 Payment Required', '方案已到期，暫不可修改工作')
    order_id, assignee, state, due_at = (body[k] for k in ('order_id','assignee','state','due_at'))
    if not any(o['id'] == order_id for o in document(current)['orders']):
        return reject('404 Not Found', '找不到訂單')
    eligible = {p['id'] for p in people(c, current)}
    if assignee and assignee not in eligible:
        return reject('409 Conflict', '員工權限已變更，請重新選擇')
    old = task(c, shop, order_id)
    revision = old['revision'] if old else 0
    if body['revision'] != revision:
        return reject('409 Conflict', '工作已由其他裝置更新，請重新開啟')
    effective = old['assignee'] if old and old['assignee'] in eligible else ''
    if env['tally.role'] == 'editor':
        if effective not in ('',actor) or (not effective and assignee != actor) or (state == 'done' and effective != actor):
            return reject('403 Forbidden', '請由負責人或店主處理交接')
    if state == 'done' and (not old or assignee != effective):
        return reject('409 Conflict', '請先儲存負責人，再標記完成')
    if old and (assignee,state,due_at)==(old['assignee'],old['state'],old['due_at']):
        c.commit()
        return send('200 OK', {'task': task_view(old, eligible)})
    revision += 1
    at = app.now()
    c.execute('''INSERT INTO v2_handoffs VALUES(?,?,?,?,?,?,?) ON CONFLICT(shop,order_id) DO UPDATE SET
        assignee=excluded.assignee,state=excluded.state,due_at=excluded.due_at,revision=excluded.revision,updated=excluded.updated''',
        (shop,order_id,assignee,state,due_at,revision,at))
    c.execute('INSERT INTO v2_handoff_events VALUES(?,?,?,?,?,?,?,?)', (shop,order_id,revision,actor,assignee,state,due_at,at))
    result = task_view(task(c, shop, order_id), eligible)
    c.commit()
    return send('200 OK', {'task': result})


def projection(item):
    return {k: item.get(k,'') for k in ('id','name','color','size')} | {'price':item['price']}


def catalogue_selection(data, ids, show_shop):
    if type(ids) is not list or not 1<=len(ids)<=MAX_ITEMS or any(not isinstance(x,str) or not 1<=len(x)<=100 for x in ids) or len(set(ids))!=len(ids) or type(show_shop) is not bool:
        raise ValueError('請選擇 1 至 100 款不同貨品')
    active = {i['id']:i for i in data['items'] if not i.get('archived')}
    if any(i not in active for i in ids):
        raise ValueError('貨品已更新或下架，請重新選擇')
    return {'title': data['name'] if show_shop else '貨品目錄', 'show_shop_name':show_shop, 'items':[projection(active[i]) for i in ids]}


def public_projection(snapshot, data):
    active = {i['id']:i for i in data['items'] if not i.get('archived')}
    items = [{k:i[k] for k in ('name','color','size','price')} for i in snapshot['items'] if i['id'] in active and projection(active[i['id']])==i]
    title = snapshot['title'] if snapshot['show_shop_name'] and data['name']==snapshot['title'] else '貨品目錄'
    return {'title': title, 'items':items}


def prune_catalogue(c, shop, data):
    """Within the shop write transaction, permanently withdraw changed rows."""
    row = catalogue_row(c, shop)
    if not row or not row['token_hash']:
        return
    snapshot = json.loads(row['snapshot'])
    active = {i['id']:i for i in data['items'] if not i.get('archived')}
    kept = [i for i in snapshot['items'] if i['id'] in active and projection(active[i['id']])==i]
    show = snapshot['show_shop_name'] and snapshot['title']==data['name']
    if kept==snapshot['items'] and show==snapshot['show_shop_name']:
        return
    next_snapshot = {'items':kept,'show_shop_name':show,'title':snapshot['title'] if show else '貨品目錄'}
    c.execute('UPDATE v2_catalogues SET revision=revision+1,token_hash=?,expires=?,snapshot=? WHERE shop=?',
              (row['token_hash'] if kept else None,row['expires'] if kept else 0,json.dumps(next_snapshot,ensure_ascii=False),shop))


def catalogue_row(c, shop):
    return c.execute('SELECT * FROM v2_catalogues WHERE shop=?',(shop,)).fetchone()


def catalogue_status(row, now):
    snapshot = json.loads(row['snapshot']) if row else {'items':[], 'show_shop_name':False}
    return {'revision':row['revision'] if row else 0, 'published':bool(row and row['token_hash'] and row['expires']>now),
            'expires':row['expires'] if row and row['token_hash'] else 0, 'ids':[x['id'] for x in snapshot['items']], 'show_shop_name':snapshot['show_shop_name']}


def selection_hash(snapshot):
    return hashlib.sha256(json.dumps(snapshot,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def catalogue(app, c, env, body, row, send):
    def reject(status, message):
        c.rollback()
        return send(status, {'error': message})
    if not enabled(app, 'catalogue'):
        return reject('404 Not Found', '未開放貨品目錄')
    if not permitted(app, row, env, owner_only=True):
        return reject('403 Forbidden', '只有店主可管理公開目錄')
    shop = row['user']
    if env['REQUEST_METHOD']=='GET':
        return send('200 OK',catalogue_status(catalogue_row(c,shop),app.now()))
    if env['REQUEST_METHOD']!='POST':
        return reject('405 Method Not Allowed','method')
    action = body.get('action')
    common = {'action','revision'}
    expected = common if action=='revoke' else common|{'ids','show_shop_name','shop_revision'} if action=='preview' else common|{'ids','show_shop_name','shop_revision','preview_hash','confirm'} if action=='publish' else set()
    if not expected or set(body)!=expected or type(body['revision']) is not int or body['revision']<0:
        return reject('400 Bad Request','目錄資料格式不符')
    if action!='revoke' and (type(body['shop_revision']) is not int or body['shop_revision']<1):
        return reject('400 Bad Request','貨品資料版本不符')
    if action!='preview':
        c.execute('BEGIN IMMEDIATE')
        current,_ = app.auth(c,env)
        if not permitted(app,current,env,owner_only=True) or current['user']!=shop:
            return reject('403 Forbidden','身份或權限已變更')
        row=current
    previous=catalogue_row(c,shop)
    revision=previous['revision'] if previous else 0
    if body['revision']!=revision or (action!='revoke' and body['shop_revision']!=row['revision']):
        return reject('409 Conflict','目錄或貨品已更新，請重新預覽')
    if action=='revoke':
        if previous and previous['token_hash']:
            c.execute("UPDATE v2_catalogues SET revision=revision+1,token_hash=NULL,expires=0,snapshot=? WHERE shop=?", (json.dumps({'items':[],'show_shop_name':False}),shop))
            app.audit(c,'catalogue.revoke',shop)
        result=catalogue_status(catalogue_row(c,shop),app.now())
        c.commit()
        return send('200 OK',result)
    data=document(row)
    try:
        snapshot=catalogue_selection(data,body['ids'],body['show_shop_name'])
    except ValueError as ex:
        return reject('400 Bad Request',str(ex))
    digest=selection_hash(snapshot)
    if action=='preview':
        return send('200 OK',{'preview':public_projection(snapshot,data),'preview_hash':digest,'revision':revision,'shop_revision':row['revision'],'ttl_days':CATALOGUE_TTL//86400})
    if body['confirm'] is not True or body['preview_hash']!=digest:
        return reject('409 Conflict','請核對及確認最新預覽')
    if not app.entitlement(row,c)['active']:
        return reject('402 Payment Required','方案已到期，暫不可發布目錄')
    token=secrets.token_hex(32)
    expires=app.now()+CATALOGUE_TTL
    c.execute('''INSERT INTO v2_catalogues VALUES(?,?,?,?,?) ON CONFLICT(shop) DO UPDATE SET
        revision=excluded.revision,token_hash=excluded.token_hash,expires=excluded.expires,snapshot=excluded.snapshot''',
        (shop,revision+1,app.digest(token),expires,json.dumps(snapshot,ensure_ascii=False)))
    app.audit(c,'catalogue.publish',shop,'items='+str(len(snapshot['items'])))
    c.commit()
    return send('200 OK',{'token':token,'expires':expires,'revision':revision+1})


def public_catalogue(app,c,env,body,send):
    def missing():
        return send('404 Not Found',{'error':'目錄未公開、已撤回或已過期'})
    if not enabled(app,'catalogue') or env['REQUEST_METHOD']!='POST':
        return missing()
    if not app.rate(c,'public-catalogue:'+app.client_ip(env),90):
        return send('429 Too Many Requests',{'error':'請稍後再試'})
    token=body.get('token')
    if set(body)!={'token'} or not isinstance(token,str) or not re.fullmatch(r'[a-f0-9]{64}',token):
        return missing()
    row=c.execute('''SELECT s.document,s.email_verified,s.status,p.snapshot FROM v2_catalogues p JOIN shops s ON s.user=p.shop
        WHERE p.token_hash=? AND p.expires>? AND s.status<>'deletion_scheduled' ''',(app.digest(token),app.now())).fetchone()
    if not row or not row['email_verified'] or not app.managed(json.loads(row['document'])):
        return missing()
    return send('200 OK',public_projection(json.loads(row['snapshot']),document(row)))
