"""Bounded integrity checks for server-managed shop snapshots.

Keep the legacy encrypted format separate. Reject malformed data before
committing it; validation never changes merchant records.
"""
import re
from collections import defaultdict
from datetime import date, datetime, timezone
try:
    from . import order_pricing, payment_ledger, customer_records, preorder_batches
except ImportError:
    import order_pricing
    import payment_ledger
    import customer_records
    import preorder_batches

STATES={"hold","unpaid","paid","sent","expired","cancelled","refunded"}
IDENT=re.compile(r"^[A-Za-z0-9_-]{1,80}$")
BAD_KEYS={"__proto__","constructor","prototype"}
MAX_MONEY=99_999_999_999
MAX_TIMESTAMP=253402300799999
MESSAGE_TYPES={"hold","hold_expiry","hold_released","order","payment","receipt","pickup","collected","dispatch","tracking","cancelled","refunded","deposit","balance","partial_refund","preorder","arrival","preorder_wait"}
MESSAGE_FIELDS={"shop","order","items","customer","total","deadline","payment_method","tracking","received","refunded","due","allocated","expected","batch"}
MESSAGE_VARIABLE=re.compile(r"\{\{([a-z_]+)\}\}")
BUILT_IN_SALES_CHANNELS={
    "instagram":"Instagram","whatsapp":"WhatsApp","market":"市集","facebook":"Facebook",
    "webstore":"自家網店","retail":"實體店","other":"其他",
}

def text(v,n,empty=False):
    return isinstance(v,str) and len(v)<=n and (empty or bool(v.strip())) and not any(ord(c)<32 for c in v)

def integer(v,lo,hi):
    return type(v) is int and lo<=v<=hi

def ident(v):
    return isinstance(v,str) and bool(IDENT.fullmatch(v))

ADDRESS_FIELDS=("name","tel","where")
ADDRESS_REASONS=("客人要求更改","修正輸入錯誤")


def valid_address_changes(rows):
    if not isinstance(rows,list) or len(rows)>100:return False
    previous=0
    for row in rows:
        if not isinstance(row,dict) or not {"at","reason","fields"}<=set(row)<= {"at","reason","fields","actor"} or ("actor" in row and not text(row["actor"],128)):return False
        if not integer(row["at"],previous,MAX_TIMESTAMP) or row["reason"] not in ADDRESS_REASONS:return False
        fields=row["fields"]
        if not isinstance(fields,list) or not fields or fields!=[k for k in ADDRESS_FIELDS if k in fields]:return False
        previous=row["at"]
    return True


AMENDMENT_REASONS=("客人要求更改","修正輸入錯誤","貨品缺貨","部分取消")
LINE_FIELDS=("id","qty","sku","name","color","size","price","cost","costKnown","specs")


def line_snapshot(line):
    return {k:line[k] for k in LINE_FIELDS if k in line}


HOLD_REASONS = ("客人要求", "等待確認交收", "店舖安排")


def valid_internal_history(rows):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 100:
        return False
    last = 0
    for entry in rows:
        if not isinstance(entry, dict) or set(entry) != {"at", "actor", "note", "tags"}:
            return False
        tags = entry["tags"]
        if (not integer(entry["at"], last, MAX_TIMESTAMP) or not text(entry["actor"], 128)
                or not text(entry["note"], 300, True) or not isinstance(tags, list) or len(tags) > 10
                or any(not text(t, 24) or t.strip() != t or "," in t or "，" in t for t in tags)
                or len({t.lower() for t in tags}) != len(tags)):
            return False
        last = entry["at"]
    return True


def valid_extensions(order):
    rows = order.get("holdExtensions")
    if not isinstance(rows, list) or not 1 <= len(rows) <= 50:
        return False
    previous, last = None, 0
    for entry in rows:
        if not isinstance(entry, dict) or not {"at","before","until","reason"} <= set(entry) <= {"at","before","until","reason","actor"} or ("actor" in entry and not text(entry["actor"],128)):
            return False
        if (entry["reason"] not in HOLD_REASONS
                or not integer(entry["before"], order["at"] + 1, MAX_TIMESTAMP)
                or not integer(entry["at"], last, entry["before"] - 1)
                or not integer(entry["until"], entry["before"] + 1, order["at"] + 720 * 3600000)
                or (previous is not None and previous != entry["before"])):
            return False
        previous, last = entry["until"], entry["at"]
    return previous == order["until"]


def valid_item_changes(rows):
    if not isinstance(rows,list) or len(rows)>50:return False
    previous=0
    for row in rows:
        if not isinstance(row,dict) or not {"at","reason","lines","fee","total"}<=set(row)<= {"at","reason","lines","fee","total","actor"} or ("actor" in row and not text(row["actor"],128)):return False
        if not integer(row["at"],previous,MAX_TIMESTAMP) or row["reason"] not in AMENDMENT_REASONS:return False
        if not integer(row["fee"],0,MAX_MONEY) or not integer(row["total"],1,MAX_MONEY):return False
        if not isinstance(row["lines"],list) or not 1<=len(row["lines"])<=100:return False
        seen=set();total=row["fee"]
        for line in row["lines"]:
            if not isinstance(line,dict) or set(line)-set(LINE_FIELDS):return False
            key=line.get("id")
            if not ident(key) or key in seen or not text(line.get("sku"),40) or variant_key(line) is None:return False
            if "costKnown" in line and (line["costKnown"] is not True or line.get("cost")!=0):return False
            if not integer(line.get("qty"),1,9999) or not integer(line.get("price"),1,MAX_MONEY) or not integer(line.get("cost"),0,MAX_MONEY):return False
            seen.add(key);total+=line["qty"]*line["price"]
        if total!=row["total"]:return False
        previous=row["at"]
    return True


def _channel_name(name):
    return text(name,40) and name==name.strip() and not re.search(r"[\x7f-\x9f]",name)

def _custom_channel_ids(channels):
    if not isinstance(channels,list) or len(channels)>50:return None
    ids=set();active_names={name.casefold() for name in BUILT_IN_SALES_CHANNELS.values()}
    for channel in channels:
        if not isinstance(channel,dict) or set(channel)!={"id","name","archived"}:return None
        key,name,archived=channel["id"],channel["name"],channel["archived"]
        if not ident(key) or key.lower() in BUILT_IN_SALES_CHANNELS or key in ids:return None
        if not _channel_name(name) or type(archived) is not bool:return None
        if not archived:
            if name.casefold() in active_names:return None
            active_names.add(name.casefold())
        ids.add(key)
    return ids

def sales_channels_changed(previous,data):
    if data.get("salesChannels",[])!=previous.get("salesChannels",[]):return True
    def snapshots(doc):
        return {order["id"]:order["salesChannel"] for order in doc["orders"] if "salesChannel" in order}
    return snapshots(previous)!=snapshots(data)

def safe_tree(value):
    stack=[(value,0)]
    count=0
    while stack:
        node,depth=stack.pop()
        count+=1
        if count>2_000_000 or depth>24:return False
        if isinstance(node,dict):
            if any(k in BAD_KEYS or len(k)>128 for k in node):return False
            stack.extend((v,depth+1) for v in node.values())
        elif isinstance(node,list):
            stack.extend((v,depth+1) for v in node)
    return True

def variant_key(row):
    """Validate the displayed variant and return its order-independent identity."""
    name=row.get("name")
    if not text(name,60):return None
    if "specs" not in row:
        if not text(row.get("color"),40) or not text(row.get("size"),30):return None
        return name,frozenset((("顏色",row["color"]),("尺碼",row["size"])))
    specs=row["specs"]
    if not isinstance(specs,list) or len(specs)>6:return None
    pairs={};display=[]
    for pair in specs:
        if not isinstance(pair,dict) or set(pair)!={"label","value"}:return None
        label,value=pair["label"],pair["value"]
        if not text(label,16) or not text(value,40):return None
        if label!=label.strip() or value!=value.strip() or re.search(r"[\x7f-\x9f]",label+value):return None
        key=label.lower()
        if key in pairs:return None
        pairs[key]=value
        display.append(label+"："+value)
    # Three pairs of 16 + 1 + 40 characters plus two separators fit in 180.
    if row.get("color")!=" · ".join(display[:3]) or row.get("size")!=" · ".join(display[3:]):return None
    return name,frozenset(pairs.items())


def valid_catalog_groups(data, previous=None):
    groups=data.get("catalogGroups",[])
    if not isinstance(groups,list) or len(groups)>500:return False
    by_id={}
    names=set()
    for g in groups:
        if not isinstance(g,dict) or set(g)!={"id","name","type","archived","contact"}:return False
        if (not ident(g["id"]) or g["id"] in by_id or g["type"] not in ("tag","category","supplier")
                or type(g["archived"]) is not bool or not text(g["name"],60) or g["name"].strip()!=g["name"]
                or not text(g["contact"],120,True) or (g["type"]!="supplier" and g["contact"])):return False
        key=(g["type"],g["name"].casefold())
        if not g["archived"]:
            if key in names:return False
            names.add(key)
        by_id[g["id"]]=g
    if previous is not None:
        for old in previous.get("catalogGroups",[]):
            g=by_id.get(old["id"])
            if not g or g["type"]!=old["type"] or (old["archived"] and old!=g):return False
    prior={i["id"]:i.get("groupIds",[]) for i in previous["items"]} if previous else {}
    for item in data["items"]:
        keys=item.get("groupIds",[])
        if not isinstance(keys,list) or len(keys)>22 or any(not ident(k) or k not in by_id for k in keys):return False
        if len(keys)!=len(set(keys)):return False
        for kind in ("supplier","category"):
            if sum(by_id[k]["type"]==kind for k in keys)>1:return False
        if previous is not None and any(by_id[k]["archived"] and k not in prior.get(item["id"],[]) for k in keys):return False
    return True


def validate(d,user):
    if not safe_tree(d):return False
    if type(d.get("v")) is not int or d["v"]!=1:return False
    if not integer(d.get("serial"),0,9_007_199_254_740_991):return False
    if not text(d.get("name"),80):return False
    if "ownerName" in d and not text(d["ownerName"],80,True):return False
    if "contactEmail" in d and not text(d["contactEmail"],254,True):return False
    customers=customer_records.records(d)
    if customers is None:return False
    custom_channel_ids=_custom_channel_ids(d.get("salesChannels",[]))
    if custom_channel_ids is None:return False
    if "orderMessageTemplates" in d:
        templates=d["orderMessageTemplates"]
        if not isinstance(templates,dict) or not templates.keys()<=MESSAGE_TYPES:return False
        for template in templates.values():
            if not isinstance(template,str) or not template.strip() or len(template)>1200 or re.search(r"[\x00-\x09\x0b-\x1f\x7f]",template):return False
            if any(field not in MESSAGE_FIELDS for field in MESSAGE_VARIABLE.findall(template)):return False
            if re.search(r"[{}]",MESSAGE_VARIABLE.sub("",template)):return False
    items={};skus=set();variants=set()
    for i in d["items"]:
        key=i.get("id");sku=i.get("sku")
        if not ident(key) or key in items or not text(sku,40) or sku in skus:return False
        if "archived" in i and type(i["archived"]) is not bool:return False
        variant=variant_key(i)
        if variant is None or variant in variants:return False
        if "costKnown" in i and (i["costKnown"] is not True or i.get("cost")!=0):return False
        if not integer(i.get("price"),1,MAX_MONEY) or not integer(i.get("cost"),0,MAX_MONEY):return False
        if not integer(i.get("stock"),0,999999) or not integer(i.get("low"),0,999999):return False
        if any(k in i and not integer(i[k],lo,hi) for k,lo,hi in (("inbound",0,999999),("leadDays",1,180),("bufferDays",0,90),("createdAt",0,MAX_TIMESTAMP))):return False
        image=i.get("img","")
        if not isinstance(image,str):return False
        if image and not (re.fullmatch(r"/api/images/"+re.escape(user)+r"/[a-f0-9]{64}",image) or (len(image)<=17_000_000 and re.fullmatch(r"data:image/(jpeg|png|webp);base64,[A-Za-z0-9+/=]+",image))):return False
        extra=i.get("extraImages",[])
        if not isinstance(extra,list) or len(extra)>5 or (extra and not image):return False
        if any(not isinstance(url,str) or not re.fullmatch(r"/api/images/"+re.escape(user)+r"/[a-f0-9]{64}",url) for url in extra):return False
        if len(set([image,*extra]))!=len(extra)+1:return False
        if "art" in i and (not isinstance(i["art"],list) or len(i["art"])!=3 or i["art"][0] not in ("tee","bag","cap","mug","pack","scarf") or not all(isinstance(c,str) and re.fullmatch(r"#[a-fA-F0-9]{6}",c) for c in i["art"][1:])):return False
        if "barcode" in i and (not isinstance(i['barcode'],str) or (i['barcode'] and not re.fullmatch(r"[A-Z0-9._-]{1,64}",i['barcode']))):return False
        if "customCode" in i and (not isinstance(i['customCode'],str) or len(i['customCode'])>40 or i['customCode']!=i['customCode'].strip() or re.search(r"[\x00-\x1f\x7f]",i['customCode'])):return False
        history=i.get("skuHistory",[])
        if not isinstance(history,list) or any(not text(code,40) for code in history):return False
        if len({code.upper() for code in history})!=len(history):return False
        items[key]=i;skus.add(sku);variants.add(variant)
    codes=set()
    for item in items.values():
        history=item.get('skuHistory',[])
        for code in [item['sku'],item.get('barcode',''),*history]:
            if not code:continue
            code=code.upper()
            if code in codes:return False
            codes.add(code)
    batches=preorder_batches.records(d,items)
    if batches is None:return False
    orders={};numbers=set();held={}
    if d["serial"]<len(d["orders"]):return False
    for o in d["orders"]:
        key=o.get("id");number=o.get("number",key);state=o.get("state")
        if not ident(key) or key in orders or not text(number,80) or number in numbers or not isinstance(state,str) or state not in STATES:return False
        if "customerId" in o and (not ident(o["customerId"]) or o["customerId"] not in customers or o["customer"]=="已刪除"):return False
        if "salesChannel" in o:
            channel=o["salesChannel"]
            if not isinstance(channel,dict) or set(channel)!={"id","name"}:return False
            channel_id,channel_name=channel["id"],channel["name"]
            if not ident(channel_id) or not _channel_name(channel_name):return False
            if channel_id not in custom_channel_ids and BUILT_IN_SALES_CHANNELS.get(channel_id)!=channel_name:return False
        if not all(text(o.get(k),n,k=="tracking") for k,n in (("customer",80),("ship",80),("method",120),("tracking",80))):return False
        if not integer(o.get("at"),0,MAX_TIMESTAMP) or not integer(o.get("until"),0,MAX_TIMESTAMP) or not integer(o.get("fee"),0,MAX_MONEY) or not integer(o.get("total"),1,MAX_MONEY):return False
        kind=o.get("kind")
        if "kind" in o and kind not in ("direct","reservation","preorder"):return False
        if kind in ("direct","preorder") and (o["until"]!=0 or state in ("hold","expired")):return False
        if kind=="reservation" and o["until"]<=o["at"]:return False
        lines=o.get("lines")
        if not isinstance(lines,list) or not lines:return False
        total=o["fee"];seen=set()
        for l in lines:
            if not isinstance(l,dict):return False
            item=l.get("id")
            if not ident(item) or item in seen:return False
            if not text(l.get("sku"),40) or variant_key(l) is None:return False
            if "costKnown" in l and (l["costKnown"] is not True or l.get("cost")!=0):return False
            if not integer(l.get("qty"),1,9999) or not integer(l.get("price"),1,MAX_MONEY) or not integer(l.get("cost"),0,MAX_MONEY):return False
            total+=l["qty"]*l["price"];seen.add(item)
            if state in ("hold","unpaid","paid"):
                if item not in items:return False
                if kind=="preorder" and not integer(o.get("preorderAllocated"),0,l["qty"]):return False
                held[item]=held.get(item,0)+(o["preorderAllocated"] if kind=="preorder" else l["qty"])
        if "pricing" in o:
            if not order_pricing.valid_pricing_snapshot(o):return False
        elif total!=o["total"]:return False
        address=o.get("address")
        if address is not None and (not isinstance(address,dict) or not all(text(address.get(k),n) for k,n in (("name",80),("tel",24),("where",240)))):return False
        if "addressChanges" in o and not valid_address_changes(o["addressChanges"]):return False
        if "internalHistory" in o and (o["customer"] == "已刪除" or not valid_internal_history(o["internalHistory"])):return False
        if "holdExtensions" in o and not valid_extensions(o):return False
        if "itemChanges" in o and not valid_item_changes(o["itemChanges"]):return False
        if "portal" in o:
            p=o["portal"]
            if not isinstance(p,dict) or not isinstance(p.get("token"),str) or not re.fullmatch(r"[a-f0-9]{64}",p["token"]) or not integer(p.get("expires"),0,MAX_TIMESTAMP):return False
        orders[key]=o;numbers.add(number)
    quantities=preorder_batches.quantities(d,batches)
    if quantities is None:return False
    for item,qty in quantities[2].items():held[item]=held.get(item,0)+qty
    if any(q>items[key]["stock"] for key,q in held.items()):return False
    method_ids=set()
    for m in d["methods"]:
        if not ident(m.get("id")) or m["id"] in method_ids or not all(text(m.get(k),n) for k,n in (("label",36),("type",80),("holder",80),("ref",200))):return False
        method_ids.add(m["id"])
    money_ids=set();payment_rows=defaultdict(list)
    for m in d["money"]:
        if "expenseCategory" in m and (m.get("order") is not None or not integer(m.get("amount"),-MAX_MONEY,-1)
                or not text(m["expenseCategory"],40)):return False
        if not ident(m.get("id")) or m["id"] in money_ids or not integer(m.get("amount"),-MAX_MONEY,MAX_MONEY) or not m["amount"]:return False
        if not text(m.get("note"),240) or not text(m.get("method"),120) or not isinstance(m.get("date"),str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}",m["date"]):return False
        try:date.fromisoformat(m["date"])
        except ValueError:return False
        if m.get("order") is not None and (not ident(m["order"]) or m["order"] not in orders):return False
        money_ids.add(m["id"])
        order=orders.get(m.get("order"))
        if "paymentEvent" in m or "reference" in m and order and order.get("paymentVersion")==1:
            if not order or order.get("paymentVersion")!=1 or not payment_ledger.valid_event(m):return False
        if order and "paymentVersion" in order:payment_rows[order["id"]].append(m)
    for order in orders.values():
        if "paymentVersion" in order:
            if type(order["paymentVersion"]) is not int or order["paymentVersion"]!=1 or not payment_ledger.valid_history(order,payment_rows[order["id"]]):return False
    pre_ids=set()
    for p in d["pre"]:
        if not ident(p.get("id")) or p["id"] in pre_ids or not ident(p.get("item")) or p["item"] not in items or not integer(p.get("qty"),1,9999) or not text(p.get("customer"),80):return False
        pre_ids.add(p["id"])
    receipts=d.get("importReceipts",[])
    if not isinstance(receipts,list) or len(receipts)>500:return False
    seen=set()
    for receipt in receipts:
        if not isinstance(receipt,dict) or set(receipt)!={"id","actor","digest","at","confirmed"}:return False
        if (not ident(receipt["id"]) or receipt["id"] in seen or not text(receipt["actor"],128)
                or not integer(receipt["at"],0,MAX_TIMESTAMP) or type(receipt["confirmed"]) is not bool
                or not text(receipt["digest"],64) or not re.fullmatch("[a-f0-9]{64}",receipt["digest"])):return False
        seen.add(receipt["id"])
    if not valid_catalog_groups(d):return False
    if "stockCount" in d and not valid_count(d["stockCount"],items):return False
    for m in d["moves"]:
        if not integer(m.get("at"),0,MAX_TIMESTAMP) or not integer(m.get("delta"),-999999,999999) or not integer(m.get("after"),0,999999) or not text(m.get("sku"),40) or not text(m.get("reason"),240):return False
    return True


def public_orders(data, now_ms):
    """Project only shareable fields. Erasing contact details also revokes tracking."""
    rows=[];payments=defaultdict(list)
    batches={b['id']:b for b in data.get('preorderBatches',[])}
    for cash in data["money"]:
        if cash.get("order"):payments[cash["order"]].append(cash)
    for o in data["orders"]:
        if not o.get("portal") or o["portal"]["expires"]<=now_ms or o["customer"]=="已刪除":continue
        lines=[{k:line[k] for k in ("name","color","size","qty","price")} for line in o["lines"]]
        row=dict(token=o["portal"]["token"], expires=o["portal"]["expires"]//1000,
                 order=o.get("number", o["id"]), shop=data["name"], state=o["state"],
                 until=(o["until"]+999)//1000, ship=o["ship"], total=o["total"],
                 tracking=o["tracking"] if o["state"]=="sent" else "", lines=lines)
        if "pricing" in o:
            row["fee"]=o["fee"]
            for line,priced in zip(lines,o["pricing"]["lines"]):
                line.update(price=priced["unitPrice"],originalPrice=priced["originalPrice"],
                            discount=priced["discount"],net=priced["net"])
        if o.get("paymentVersion")==1:row["payment"]=payment_ledger.summary(o,payments[o["id"]])
        if o.get("kind")=="preorder":
            batch=batches[o["preorderBatchId"]]
            row["preorder"]={"allocated":o["preorderAllocated"],"expected":batch["expectedAt"]//1000}
        rows.append(row)
    return rows


NEXT_STATES = {"hold":{"unpaid","paid","expired","cancelled"}, "unpaid":{"paid","cancelled"}, "paid":{"sent","refunded"}, "sent":{"refunded"}}
VARIANT = ("sku","name","color","size","specs")


def _amend_order(old, order, items, prior_items, now_ms, has_cash):
    old_history=old.get("itemChanges",[])
    history=order.get("itemChanges",[])
    if (not valid_item_changes(history) or len(history)!=len(old_history)+1 or history[:-1]!=old_history
            or old["state"] not in ("hold","unpaid") or old["state"]!=order["state"]
            or (old["state"]=="hold" and old["until"]<=now_ms) or old["customer"]=="已刪除"
            or old.get("kind")=="preorder" or "pricing" in old or "paymentVersion" in old
            or has_cash or not 1<=len(order["lines"])<=100):
        return False
    mutable=("lines","fee","total","itemChanges")
    if {k:v for k,v in old.items() if k not in mutable}!={k:v for k,v in order.items() if k not in mutable}:return False
    entry=history[-1]
    if (abs(entry["at"]-now_ms)>300000 or entry["lines"]!=[line_snapshot(l) for l in old["lines"]]
            or entry["fee"]!=old["fee"] or entry["total"]!=old["total"]):
        return False
    if old["lines"]==order["lines"] and old["fee"]==order["fee"]:return False
    old_lines={line["id"]:line for line in old["lines"]}
    if entry["reason"]=="部分取消":
        if (order["fee"]!=old["fee"] or order["total"]>=old["total"]
                or any(l["id"] not in old_lines or l["qty"]>old_lines[l["id"]]["qty"] for l in order["lines"])):
            return False
    for line in order["lines"]:
        key=line["id"];item=items.get(key);prior_item=prior_items.get(key);prior=old_lines.get(key)
        if not item or not prior_item:return False
        if item.get("archived") or prior_item.get("archived"):
            if not prior or line["qty"]>prior["qty"]:return False
        if prior:
            if {k:v for k,v in line.items() if k!="qty"}!={k:v for k,v in prior.items() if k!="qty"}:return False
        else:
            if line!=line_snapshot(dict(prior_item,qty=line["qty"])):return False
            if any(item.get(k)!=prior_item.get(k) for k in (*VARIANT,"price","cost","costKnown")):return False
    return order["total"]==order["fee"]+sum(line["qty"]*line["price"] for line in order["lines"])


def _order_change(old, order, items, active_channels, now_ms, *, prior_items=None, has_cash=False, actor=None):
    state=order["state"]
    if old is None:
        if "holdExtensions" in order or "internalHistory" in order:return False
        channel=order.get("salesChannel")
        if channel and active_channels.get(channel["id"])!=channel["name"]:return False
        direct=order.get("kind") in ("direct","preorder")
        # The checkout UI caps holds at 720 hours. Preserve historical holds
        # and short API reservations, but reject future-dated/overlong new holds.
        if not direct and (order["at"]>now_ms+300000 or order["until"]-order["at"]>720*3600000):
            return False
        allowed=(state in ("unpaid","paid") or (state=="sent" and order["ship"]=="自取")) if direct else (
            state=="hold" and order["until"]>order["at"] and order["until"]>now_ms)
        # New legacy orders, like priced orders, must not bypass the locked
        # catalogue by changing an existing SKU in the same revision. Keep
        # opening imports of previously unknown items compatible.
        if prior_items is not None:
            for line in order["lines"]:
                prior=prior_items.get(line["id"])
                if prior is not None and (prior.get("archived",False) or any(
                        prior.get(field)!=line.get(field) for field in (*VARIANT,"price","cost","costKnown"))):
                    return False
        return (allowed and not order["tracking"] and not order.get("addressChanges") and not order.get("itemChanges")
                and all(line["id"] in items and not items[line["id"]].get("archived",False) and all(items[line["id"]].get(field)==line.get(field) for field in (*VARIANT,"price","cost","costKnown"))
                        for line in order["lines"]))
    before=old["state"]
    if state!=before and state not in NEXT_STATES.get(before,()):
        if (before,state)!=("paid","unpaid") or old.get("paymentVersion")!=1:return False
    if before=="hold" and state in ("unpaid","paid") and old["until"]<=now_ms:return False
    if before=="hold" and state=="expired" and old["until"]>now_ms:return False
    if old.get("internalHistory") != order.get("internalHistory"):
        rows = order.get("internalHistory")
        if order["customer"] == "已刪除":
            if rows is not None or state != before or state in ("hold", "unpaid", "paid"):
                return False
        else:
            if (old["customer"] == "已刪除" or not valid_internal_history(rows)
                    or rows[:-1] != old.get("internalHistory", []) or rows[-1]["actor"] != actor
                    or abs(rows[-1]["at"] - now_ms) > 300000):
                return False
            return order == dict(old, internalHistory=rows)
    if old.get("holdExtensions") != order.get("holdExtensions"):
        if (before != "hold" or state != "hold" or old["until"] <= now_ms or has_cash
                or old["customer"] == "已刪除" or not valid_extensions(order)):
            return False
        rows = order["holdExtensions"]
        return (rows[:-1] == old.get("holdExtensions", [])
                and rows[-1]["before"] == old["until"]
                and abs(rows[-1]["at"] - now_ms) <= 300000
                and order == dict(old, until=rows[-1]["until"], holdExtensions=rows))
    if old.get("itemChanges",[])!=order.get("itemChanges",[]):
        return _amend_order(old,order,items,prior_items if prior_items is not None else items,now_ms,has_cash)
    for key in ("number","at","until","fee","total","lines","ship","kind","salesChannel","pricing","preorderBatchId"):
        if old.get(key)!=order.get(key):return False
    if before not in ("hold","unpaid") and any(old.get(k)!=order.get(k) for k in ("method","methodId")):return False
    old_changes=old.get("addressChanges",[])
    changes=order.get("addressChanges",[])
    if not valid_address_changes(changes):return False
    if changes!=old_changes:
        # A correction is its own revision. Preserve all commercial fields and
        # do not retain obsolete personal data inside the audit trail.
        if (before not in ("hold","unpaid","paid") or state!=before
                or old["ship"]=="自取" or old["customer"]=="已刪除"
                or (before=="hold" and old["until"]<=now_ms)
                or len(changes)!=len(old_changes)+1 or changes[:-1]!=old_changes):
            return False
        if {k:v for k,v in old.items() if k not in ("address","addressChanges")}!={k:v for k,v in order.items() if k not in ("address","addressChanges")}:return False
        address=order.get("address")
        prior=old.get("address") or {}
        if (not isinstance(address,dict) or set(address)!=set(ADDRESS_FIELDS)
                or not all(text(address[k],n) and address[k]==address[k].strip() for k,n in (("name",80),("tel",24),("where",240)))
                or not re.fullmatch(r"\+?[0-9() -]{8,24}",address["tel"])
                or len(re.sub(r"[^0-9]","",address["tel"]))<8):
            return False
        entry=changes[-1]
        return (abs(entry["at"]-now_ms)<=300000
                and entry["fields"]==[k for k in ADDRESS_FIELDS if address[k]!=prior.get(k)])
    if order["customer"]=="已刪除" and state not in ("hold","unpaid","paid"):
        return not order.get("address") and not order["tracking"] and not order.get("portal")
    if old["customer"]!=order["customer"] or old.get("address")!=order.get("address"):return False
    if before=="paid" and state=="sent":
        return bool(order["tracking"])==(order["ship"]!="自取")
    return old["tracking"]==order["tracking"]


def _cash_changes(previous, data, old_orders, orders, now_ms, payments_enabled=False, reversal_actor=None):
    # Merging on two devices can reorder rows. IDs and their contents are immutable.
    existing={m["id"]:m for m in previous["money"]}
    balance=defaultdict(int)
    linked_history=set()
    prior_refunds=set();prior_rows=defaultdict(list)
    for row in previous["money"]:
        if row.get("order") is not None:
            key=row["order"]
            balance[key]+=row["amount"];prior_rows[key].append(row)
            linked_history.add(key)
            if row["amount"]<0:prior_refunds.add(key)
    added=defaultdict(list);new_rows=defaultdict(list)
    today=datetime.fromtimestamp(now_ms//1000+8*3600,timezone.utc).date().isoformat()
    for row in data["money"]:
        prior=existing.pop(row["id"],None)
        if prior is not None:
            if prior!=row:return False
            continue
        if row.get("paymentEvent")=="reversal":
            if (not reversal_actor or row.get("actor")!=reversal_actor or row["date"]!=today
                    or not integer(row.get("at"),now_ms-300000,now_ms+300000)
                    or data["items"]!=previous["items"] or data["moves"]!=previous["moves"]):return False
        if row["date"]>today:return False
        if "at" in row and not integer(row["at"],0,now_ms+300000):return False
        if row.get("methodId") is not None and not ident(row["methodId"]):return False
        if row.get("order") is not None:
            order=orders[row["order"]]
            if order.get("paymentVersion")==1:
                if not payment_ledger.valid_event(row):return False
                if row.get("methodId") is not None and not any(m["id"]==row["methodId"] and m["type"]+" · "+m["label"]==row["method"] for m in data["methods"]):return False
                new_rows[row["order"]].append(row)
            else:
                if "paymentEvent" in row or row["method"]!=order["method"] or row.get("methodId")!=order.get("methodId"):return False
                added[row["order"]].append(row["amount"])
    if existing:return False
    # Historical discrepancies stay visible and do not block unrelated writes.
    # A new full refund must reconcile against the existing linked cash balance.
    for key,order in orders.items():
        old=old_orders.get(key)
        if old and "paymentVersion" in old and order.get("paymentVersion")!=1:return False
        if order.get("paymentVersion")==1:
            if not payment_ledger.valid_change(old,order,prior_rows[key],new_rows[key],payments_enabled):return False
            # Disable automatic combined refund/restock for event-based orders.
            if old["state"]=="sent" and order["state"]=="refunded" and data["moves"]!=previous["moves"]:return False
            continue
        before=old_orders.get(key,{}).get("state")
        expected=[]
        if before!=order["state"]:
            if before=="paid" and order["state"]=="sent":
                # A paid label alone is not proof of a reconciled receipt.
                if balance[key]!=order["total"] or key in prior_refunds:return False
            if order["state"]=="paid" or (before is None and order["state"]=="sent"):
                # The current lifecycle supports a single full payment only.
                # Do not add a second receipt to ambiguous legacy cash history,
                # even if earlier receipts and refunds happen to net to zero.
                if key in linked_history:return False
                expected=[order["total"]]
            if order["state"]=="refunded":
                # Until partial refunds are implemented, a prior linked debit
                # makes a new full refund ambiguous even at the expected net.
                if balance[key]!=order["total"] or key in prior_refunds:return False
                expected=[-order["total"]]
        if added.get(key,[])!=expected:return False
    return True


def _return_remaining(previous, order, item):
    """Fail closed when older data does not prove exactly one delivery."""
    line=next((line for line in order["lines"] if line["id"]==item),None)
    if not line:return None
    deliveries=[m for m in previous["moves"] if m.get("itemId")==item and m["reason"]=="交付 "+(order.get("number") or order["id"])]
    if len(deliveries)!=1 or deliveries[0]["sku"]!=line["sku"] or deliveries[0]["delta"]!=-line["qty"]:return None
    returned=[m for m in previous["moves"] if m.get("itemId")==item and m["reason"]=="退貨 "+order["id"]]
    if any(m["sku"]!=line["sku"] or m["delta"]<=0 for m in returned):return None
    remaining=line["qty"]-sum(m["delta"] for m in returned)
    return remaining if remaining>=0 else None


def _batch_dispatch_stock_changes(previous,data,old_orders,orders,items,old_items,dispatched,offset):
    # A batch is exclusively a delivery revision. Replay each movement, in
    # chronological order, including repeated SKUs across distinct orders.
    if not 2<=len(dispatched)<=100 or old_orders.keys()!=orders.keys() or old_items.keys()!=items.keys():
        return False
    mutable=("orders","items","moves")
    if {k:v for k,v in previous.items() if k not in mutable}!={k:v for k,v in data.items() if k not in mutable}:
        return False
    required={}
    for key,old in old_orders.items():
        order=orders[key]
        if key not in dispatched:
            if order!=old:return False
            continue
        if {k:v for k,v in order.items() if k not in ("state","tracking")}!={k:v for k,v in old.items() if k not in ("state","tracking")}:
            return False
        for line in old["lines"]:
            item=line["id"];event=(item,"交付 "+(old.get("number") or key))
            if event in required or item not in old_items:return False
            required[event]=(-line["qty"],line["sku"])
    if offset!=len(required):return False
    balances={k:v["stock"] for k,v in old_items.items()}
    for move in reversed(data["moves"][:offset]):
        item=move.get("itemId")
        event=(item,move["reason"])
        if required.pop(event,None)!=(move["delta"],move["sku"]) or item not in balances:return False
        balances[item]+=move["delta"]
        if balances[item]<0 or move["after"]!=balances[item]:return False
    if required:return False
    return all(item["stock"]==balances[key] and
               {k:v for k,v in item.items() if k!="stock"}=={k:v for k,v in old_items[key].items() if k!="stock"}
               for key,item in items.items())


def valid_count(draft, items, *, fresh=False):
    if not isinstance(draft,dict) or set(draft)!={"id","reason","rows"}:
        return False
    rows=draft["rows"]
    if (not ident(draft["id"]) or len(draft["id"])!=16 or not text(draft["reason"],56)
            or not isinstance(rows,list) or not 1<=len(rows)<=100):
        return False
    seen=set()
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"id","before","after","sku"}:
            return False
        key=row["id"]
        if (not ident(key) or key not in items or key in seen or not text(row["sku"],40)
                or not integer(row["before"],0,999999) or not integer(row["after"],0,999999)):
            return False
        if fresh and (items[key]["stock"]!=row["before"] or items[key]["sku"]!=row["sku"]):
            return False
        seen.add(key)
    return True


def valid_stock_batch(previous,data,actor,now_ms):
    count=len(data["moves"])-len(previous["moves"])
    added=data["moves"][:max(0,count)]
    if not any("batch" in m for m in added):
        return True
    batch=added[0].get("batch")
    if not ident(batch) or len(batch)!=16 or any(m.get("batch")==batch for m in previous["moves"]):
        return False
    reason=added[0]["reason"]
    receive=reason.startswith("盤點調整：到貨 "+batch+" ")
    if not receive and not reason.startswith("盤點調整：盤點 "+batch+" "):
        return False
    old={i["id"]:i for i in previous["items"]}
    for m in added:
        item=old.get(m["itemId"]) if ident(m.get("itemId")) else None
        if (not item or m.get("batch")!=batch or m["reason"]!=reason or not text(actor,128)
                or m.get("actor")!=actor or not integer(m.get("before"),0,999999)
                or m["before"]!=item["stock"] or m["sku"]!=item["sku"]
                or m["after"]!=m["before"]+m["delta"] or abs(m["at"]-now_ms)>300000
                or (receive and m["delta"]<=0)):
            return False
    return count<=100


STOCK_ADJUSTMENT_CATEGORIES=("盤點調整","補貨","盤點","損壞","遺失","退貨","其他")


def valid_stock_adjustment_reason(reason):
    if not isinstance(reason,str):return False
    for category in STOCK_ADJUSTMENT_CATEGORIES:
        if reason==category:return True
        prefix=category+"："
        if reason.startswith(prefix):
            detail=reason[len(prefix):]
            return bool(detail) and detail==detail.strip() and len(detail)<=80 and all(not (ord(c)<32 or 127<=ord(c)<=159) for c in detail)
    return False

def _stock_changes(previous, data, old_orders, orders, items):
    old_items={i["id"]:i for i in previous["items"]}
    if not old_items.keys()<=items.keys():return False
    offset=len(data["moves"])-len(previous["moves"])
    if offset<0 or data["moves"][offset:]!=previous["moves"]:return False
    dispatched={key for key,old in old_orders.items() if old["state"]=="paid" and orders[key]["state"]=="sent"}
    if len(dispatched)>1:
        return _batch_dispatch_stock_changes(previous,data,old_orders,orders,items,old_items,dispatched,offset)
    events={}
    for move in data["moves"][:offset]:
        key=move.get("itemId")
        if not ident(key) or key not in items or key in events or items[key]["sku"]!=move["sku"]:return False
        events[key]=(move["delta"],move["reason"])
        if move["after"]!=items[key]["stock"]:return False

    required=preorder_batches.arrivals(previous,data)
    if required is None:return False
    for key,old in old_orders.items():
        state=orders[key]["state"]
        dispatch=old["state"]=="paid" and state=="sent"
        returned=old["state"]=="sent" and state=="refunded" and any(
            line["id"] in events for line in old["lines"])
        for line in old["lines"]:
            item=line["id"]
            if item in old_items:
                fields=("sku","color","size","specs") if old["state"] in ("hold","unpaid","paid") else ()
                if any(items[item].get(k)!=old_items[item].get(k) for k in fields):return False
            if dispatch or returned:
                if item in required or item not in old_items:return False
                if returned and _return_remaining(previous,old,item)!=line["qty"]:return False
                required[item]=(-line["qty"],"交付 "+old.get("number",key)) if dispatch else (line["qty"],"退貨 "+key)

    # New paid-and-collected sales must have one stock movement per line and
    # a matching income row. Structural validation also protects all other
    # pending allocations against the resulting physical stock.
    for key,order in orders.items():
        if key in old_orders or order["state"]!="sent":continue
        for line in order["lines"]:
            item=line["id"]
            if item in required or item not in old_items:return False
            required[item]=(-line["qty"],"交付 "+order.get("number",key))

    # Refund is a financial event; later receipt of sellable goods is a
    # separate, order-linked stock event. Cap cumulative returns under the
    # same locked previous revision. Unshipped or unverifiable orders fail.
    for item,(delta,reason) in events.items():
        if item in required or not reason.startswith("退貨 "):continue
        order=old_orders.get(reason[3:])
        if not order or order["state"]!="refunded" or orders[order["id"]]["state"]!="refunded" or item not in old_items:return False
        # Match the client policy: all lines need a proven delivery history.
        if any(_return_remaining(previous,order,line["id"]) is None for line in order["lines"]):return False
        remaining=_return_remaining(previous,order,item)
        if remaining is None or not 1<=delta<=remaining:return False
        required[item]=(delta,reason)

    for key,item in items.items():
        prior=old_items.get(key)
        delta=item["stock"]-(prior["stock"] if prior else 0)
        if key in required:
            if events.get(key)!=required[key] or delta!=required[key][0]:return False
        elif prior:
            if delta:
                event=events.get(key)
                if not event or event[0]!=delta or not valid_stock_adjustment_reason(event[1]):return False
            elif events.get(key) is not None:return False
        elif events.get(key)!=(delta,"初始庫存"):
            # Older clients can submit their opening inventory without a movement log.
            if old_items or previous["moves"] or key in events:return False
    return True


def valid_portal_bindings(previous, data):
    """Keep tokens in the locked snapshot bound to their original order ID."""
    owners=defaultdict(set)
    for order in previous["orders"]:
        if order.get("portal"):
            owners[order["portal"]["token"]].add(order["id"])
    current=defaultdict(set)
    for order in data["orders"]:
        if order.get("portal"):
            current[order["portal"]["token"]].add(order["id"])
    for token,ids in current.items():
        if token in owners and not ids<=owners[token]:return False
        if len(ids)>1 and not ids<=owners.get(token,set()):return False
    return True


def valid_transition(previous, data, now_ms, *, pricing_enabled=False, payments_enabled=False, customers_enabled=False, preorders_enabled=False, actor=None, owner=False):
    """Check a structurally validated snapshot against the locked prior revision."""
    old_orders={o["id"]:o for o in previous["orders"]}
    orders={o["id"]:o for o in data["orders"]}
    items={i["id"]:i for i in data["items"]}
    if not old_orders.keys()<=orders.keys() or not valid_catalog_groups(data,previous):return False
    if "stockCount" in data and data["stockCount"]!=previous.get("stockCount"):
        if not valid_count(data["stockCount"],items,fresh=True) or data["items"]!=previous["items"]:return False
    prior=previous.get("importReceipts",[])
    receipts=data.get("importReceipts",[])
    if prior!=receipts:
        if not receipts or receipts[:-1]!=prior[-499:]:return False
        entry=receipts[-1]
        if (entry["actor"]!=actor or abs(entry["at"]-now_ms)>300000
                or any(r["id"]==entry["id"] for r in prior)
                or (not entry["confirmed"] and any(r["digest"]==entry["digest"] for r in prior))):return False
    if not valid_stock_batch(previous,data,actor,now_ms):return False
    if not valid_portal_bindings(previous,data):return False
    if not customer_records.valid_change(previous,data,now_ms,customers_enabled):return False
    if not preorder_batches.valid_change(previous,data,now_ms,preorders_enabled):return False
    if data["serial"]-previous["serial"]<len(orders)-len(old_orders):return False
    # Priced orders must use the locked prior catalogue, not a simultaneous
    # catalogue edit submitted by the client. Existing snapshots are immutable.
    prior_items={i["id"]:i for i in previous["items"]}
    if any(key in items and items[key].get("sku")!=old.get("sku") for key,old in prior_items.items()):return False
    for key,order in orders.items():
        if key in old_orders or "pricing" not in order:continue
        if not pricing_enabled:return False
        if any(line["id"] not in prior_items or any(prior_items[line["id"]].get(field)!=line.get(field)
               for field in (*VARIANT,"price","cost","costKnown")) for line in order["lines"]):return False
    active_channels={**BUILT_IN_SALES_CHANNELS,**{
        row["id"]:row["name"] for row in data.get("salesChannels",[]) if not row["archived"]
    }}
    cash_order_ids={m["order"] for m in (*previous["money"],*data["money"]) if m.get("order")}
    return (all(_order_change(old_orders.get(key),order,items,active_channels,now_ms,prior_items=prior_items,has_cash=key in cash_order_ids,actor=actor) for key,order in orders.items())
            and _cash_changes(previous,data,old_orders,orders,now_ms,payments_enabled,actor if owner else None)
            and _stock_changes(previous,data,old_orders,orders,items))
