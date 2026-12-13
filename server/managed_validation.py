"""Bounded integrity checks for server-managed shop snapshots.

Keep the legacy encrypted format separate. Reject malformed data before
committing it; validation never changes merchant records.
"""
import re
from datetime import date

STATES={"hold","paid","sent","expired","cancelled","refunded"}
IDENT=re.compile(r"^[A-Za-z0-9_-]{1,80}$")
BAD_KEYS={"__proto__","constructor","prototype"}
MAX_MONEY=99_999_999_999
MAX_TIMESTAMP=253402300799999

def text(v,n,empty=False):
    return isinstance(v,str) and len(v)<=n and (empty or bool(v.strip())) and not any(ord(c)<32 for c in v)

def integer(v,lo,hi):
    return type(v) is int and lo<=v<=hi

def ident(v):
    return isinstance(v,str) and bool(IDENT.fullmatch(v))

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

def validate(d,user):
    if not safe_tree(d):return False
    if type(d.get("v")) is not int or d["v"]!=1:return False
    if not integer(d.get("serial"),0,9_007_199_254_740_991):return False
    if not text(d.get("name"),80):return False
    if "ownerName" in d and not text(d["ownerName"],80,True):return False
    if "contactEmail" in d and not text(d["contactEmail"],254,True):return False
    items={};skus=set();variants=set()
    for i in d["items"]:
        key=i.get("id");sku=i.get("sku")
        if not ident(key) or key in items or not text(sku,40) or sku in skus:return False
        if not all(text(i.get(k),n) for k,n in (("name",60),("color",40),("size",30))):return False
        variant=(i["name"],i["color"],i["size"])
        if variant in variants:return False
        if not integer(i.get("price"),1,MAX_MONEY) or not integer(i.get("cost"),0,MAX_MONEY):return False
        if not integer(i.get("stock"),0,999999) or not integer(i.get("low"),0,999999):return False
        if any(k in i and not integer(i[k],lo,hi) for k,lo,hi in (("inbound",0,999999),("leadDays",1,180),("bufferDays",0,90),("createdAt",0,MAX_TIMESTAMP))):return False
        image=i.get("img","")
        if not isinstance(image,str):return False
        if image and not (re.fullmatch(r"/api/images/"+re.escape(user)+r"/[a-f0-9]{64}",image) or (len(image)<=17_000_000 and re.fullmatch(r"data:image/(jpeg|png|webp);base64,[A-Za-z0-9+/=]+",image))):return False
        if "art" in i and (not isinstance(i["art"],list) or len(i["art"])!=3 or i["art"][0] not in ("tee","bag","cap","mug","pack","scarf") or not all(isinstance(c,str) and re.fullmatch(r"#[a-fA-F0-9]{6}",c) for c in i["art"][1:])):return False
        items[key]=i;skus.add(sku);variants.add(variant)
    orders={};numbers=set();held={}
    if d["serial"]<len(d["orders"]):return False
    for o in d["orders"]:
        key=o.get("id");number=o.get("number",key);state=o.get("state")
        if not ident(key) or key in orders or not text(number,80) or number in numbers or not isinstance(state,str) or state not in STATES:return False
        if not all(text(o.get(k),n,k=="tracking") for k,n in (("customer",80),("ship",80),("method",120),("tracking",80))):return False
        if not integer(o.get("at"),0,MAX_TIMESTAMP) or not integer(o.get("until"),0,MAX_TIMESTAMP) or not integer(o.get("fee"),0,MAX_MONEY) or not integer(o.get("total"),1,MAX_MONEY):return False
        lines=o.get("lines")
        if not isinstance(lines,list) or not lines:return False
        total=o["fee"];seen=set()
        for l in lines:
            if not isinstance(l,dict):return False
            item=l.get("id")
            if not ident(item) or item in seen:return False
            if not all(text(l.get(k),n) for k,n in (("sku",40),("name",60),("color",40),("size",30))):return False
            if not integer(l.get("qty"),1,9999) or not integer(l.get("price"),1,MAX_MONEY) or not integer(l.get("cost"),0,MAX_MONEY):return False
            total+=l["qty"]*l["price"];seen.add(item)
            if state in ("hold","paid"):
                if item not in items:return False
                held[item]=held.get(item,0)+l["qty"]
        if total!=o["total"]:return False
        address=o.get("address")
        if address is not None and (not isinstance(address,dict) or not all(text(address.get(k),n) for k,n in (("name",80),("tel",24),("where",240)))):return False
        if "portal" in o:
            p=o["portal"]
            if not isinstance(p,dict) or not isinstance(p.get("token"),str) or not re.fullmatch(r"[a-f0-9]{64}",p["token"]) or not integer(p.get("expires"),0,MAX_TIMESTAMP):return False
        orders[key]=o;numbers.add(number)
    if any(q>items[key]["stock"] for key,q in held.items()):return False
    method_ids=set()
    for m in d["methods"]:
        if not ident(m.get("id")) or m["id"] in method_ids or not all(text(m.get(k),n) for k,n in (("label",36),("type",80),("holder",80),("ref",200))):return False
        method_ids.add(m["id"])
    money_ids=set()
    for m in d["money"]:
        if not ident(m.get("id")) or m["id"] in money_ids or not integer(m.get("amount"),-MAX_MONEY,MAX_MONEY) or not m["amount"]:return False
        if not text(m.get("note"),240) or not text(m.get("method"),120) or not isinstance(m.get("date"),str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}",m["date"]):return False
        try:date.fromisoformat(m["date"])
        except ValueError:return False
        if m.get("order") is not None and (not ident(m["order"]) or m["order"] not in orders):return False
        money_ids.add(m["id"])
    for p in d["pre"]:
        if not ident(p.get("id")) or not ident(p.get("item")) or p["item"] not in items or not integer(p.get("qty"),1,9999) or not text(p.get("customer"),80):return False
    for m in d["moves"]:
        if not integer(m.get("at"),0,MAX_TIMESTAMP) or not integer(m.get("delta"),-999999,999999) or not integer(m.get("after"),0,999999) or not text(m.get("sku"),40) or not text(m.get("reason"),240):return False
    return True
