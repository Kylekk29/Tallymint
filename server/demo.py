"""Isolated, persistent public demo sessions.

The demo uses its own SQLite database under DATA/demo, never the merchant
database. Demo identities cannot authenticate against merchant APIs, send
mail, create billing records, publish tracking links or touch external effects.
"""

import hashlib
import json
import re
import secrets
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    from . import managed_validation
except ImportError:
    import managed_validation

SEED_VERSION = "demo-v1"
TTL_SECONDS = 24 * 3600
MAX_SESSIONS = 200
MAX_DATA_BYTES = 600_000
MAX_OPERATIONS = 500
MAX_ITEMS = 150
MAX_ORDERS = 400
COOKIE = "__Host-tallymint-demo"
STEPS = ("start", "search_last", "hold_last", "copy_reply", "direct_order", "completed")
DDL = """
CREATE TABLE IF NOT EXISTS demo_sessions(
 session_hash TEXT PRIMARY KEY,
 created INTEGER NOT NULL,
 last_activity INTEGER NOT NULL,
 expires INTEGER NOT NULL,
 seed_version TEXT NOT NULL,
 revision INTEGER NOT NULL DEFAULT 1,
 reset_count INTEGER NOT NULL DEFAULT 0,
 request_count INTEGER NOT NULL DEFAULT 0,
 shop_data TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS demo_operations(
 session_hash TEXT NOT NULL,
 operation_id TEXT NOT NULL,
 request_hash TEXT NOT NULL,
 committed_revision INTEGER NOT NULL,
 created INTEGER NOT NULL,
 PRIMARY KEY(session_hash, operation_id)
);
CREATE TABLE IF NOT EXISTS demo_events(
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 session_hash TEXT NOT NULL,
 step TEXT NOT NULL,
 created INTEGER NOT NULL,
 UNIQUE(session_hash, step)
);
CREATE INDEX IF NOT EXISTS demo_sessions_expiry ON demo_sessions(expires);
"""


class DemoError(ValueError):
    def __init__(self, code, status="400 Bad Request", data=None):
        super().__init__(code)
        self.code = code
        self.status = status
        self.data = data or {}


def db_path(data_root):
    return Path(data_root) / "demo" / "demo.sqlite3"


def migrate(data_root):
    path = db_path(data_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(path, timeout=20, isolation_level=None)
    try:
        c.execute("PRAGMA busy_timeout=20000")
        for statement in DDL.split(";"):
            if statement.strip():
                c.execute(statement)
    finally:
        c.close()


@contextmanager
def connect(data_root):
    migrate(data_root)
    c = sqlite3.connect(db_path(data_root), timeout=20, isolation_level=None)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA busy_timeout=20000")
    try:
        yield c
    finally:
        c.close()


def token_hash(token):
    return (
        hashlib.sha256(("tallymint-demo-v1:" + token).encode()).hexdigest()
        if isinstance(token, str) and 20 <= len(token) <= 200
        else ""
    )


def new_token():
    return secrets.token_urlsafe(32)


def cookie_name():
    import os
    return "tallymint-demo-dev" if os.environ.get("TALLY_DEV_INSECURE_HTTP") == "1" else COOKIE


def cookie(token="", age=0):
    import os
    insecure = os.environ.get("TALLY_DEV_INSECURE_HTTP") == "1"
    secure = "" if insecure else "; Secure"
    return (
        "Set-Cookie",
        f"{cookie_name()}={token}; Path=/; HttpOnly; SameSite=Strict; Max-Age={age}{secure}",
    )


def _day(ms, days_ago=0):
    dt = (
        datetime.fromtimestamp(ms / 1000, timezone.utc)
        + timedelta(hours=8)
        - timedelta(days=days_ago)
    )
    return dt.date().isoformat()


def _variant_item(
    idx,
    name,
    sku,
    color,
    size,
    price,
    cost,
    stock,
    low,
    art,
    archived=False,
    supplier="示範供應商",
):
    return {
        "id": f"ITM{idx:03d}",
        "sku": sku,
        "name": name,
        "color": color,
        "size": size,
        "price": price,
        "cost": cost,
        "stock": stock,
        "low": low,
        "img": "",
        "art": art,
        "supplier": supplier,
        **({"archived": True} if archived else {}),
    }


def _line(item, qty):
    return {
        k: item[k] for k in ("id", "sku", "name", "color", "size", "price", "cost")
    } | {"qty": qty}


def seed(now_ms):
    """Deterministic versioned fake shop data. No real customer or payment data."""
    names = [
        "日系斜孭袋",
        "純棉恤衫",
        "格仔托特袋",
        "復古冷帽",
        "輕便銀包",
        "帆布化妝袋",
        "旅行收納袋",
        "小花髮夾",
        "簡約耳環",
        "珍珠手鏈",
        "不鏽鋼水樽",
        "便攜餐具",
        "桌面收納盒",
        "毛絨掛飾",
        "手機掛繩",
        "迷你卡片套",
        "磨砂筆袋",
        "間條長袖衫",
        "百搭背心",
        "闊腳長褲",
        "針織外套",
        "工裝短褲",
        "輕便風褸",
        "休閒襪",
        "復古腰帶",
        "旅行頸枕",
        "手帳收納包",
        "便攜鏡",
        "木紋杯墊",
        "玻璃飲管杯",
        "摺疊購物袋",
        "日系漁夫帽",
        "香氛小袋",
        "環保便當袋",
        "撞色棒球外套",
        "棉麻圍裙",
        "刺繡布袋",
        "手工皂禮盒",
        "乾花小束",
        "陶瓷香薰座",
    ]
    colors = [
        ("奶白", "#c8b9a4", "#f4eee5"),
        ("炭灰", "#505563", "#e5e6eb"),
        ("霧綠", "#388373", "#dfefea"),
    ]
    arts = ["tee", "bag", "cap", "mug", "pack", "scarf"]
    items = []
    idx = 1
    for j, name in enumerate(names):
        for k, (color, c, bg) in enumerate(colors):
            items.append(
                _variant_item(
                    idx,
                    name,
                    f"DEMO-{j + 1:02d}-{k + 1}",
                    color,
                    "均碼",
                    (68 + (j % 9) * 20) * 100,
                    (25 + (j % 9) * 8) * 100,
                    30 + (j + k) % 20,
                    5,
                    [arts[j % 6], c, bg],
                )
            )
            idx += 1
    items.append(
        _variant_item(
            idx,
            "示範已下架商品",
            "DEMO-ARCHIVED-1",
            "停售",
            "均碼",
            8800,
            3000,
            0,
            1,
            ["mug", "#9a8f84", "#eee9e2"],
            archived=True,
        )
    )
    idx += 1
    last = _variant_item(
        idx,
        "示範限定帆布袋",
        "DEMO-LAST-1",
        "奶油",
        "均碼",
        12800,
        5000,
        1,
        1,
        ["bag", "#d1a26e", "#f9efdc"],
    )
    items.append(last)
    by_index = lambda j, k=0: items[j * 3 + k]

    def order(
        oid, number, state, kind, at, until, customer, ship, method, lines, **extra
    ):
        total = sum(line["qty"] * line["price"] for line in lines) + extra.get("fee", 0)
        row = {
            "id": oid,
            "number": number,
            "kind": kind,
            "state": state,
            "at": at,
            "until": until,
            "customer": customer,
            "ship": ship,
            "method": method,
            "tracking": extra.get("tracking", ""),
            "fee": extra.get("fee", 0),
            "total": total,
            "lines": lines,
            "address": extra.get("address"),
        }
        return row

    hour = 3600 * 1000
    day = 24 * hour
    address = {"name": "示範收件人", "tel": "00000000", "where": "示範地址（不可寄件）"}
    orders = [
        order(
            "ORD001",
            "TM-10001",
            "paid",
            "reservation",
            now_ms - 2 * hour,
            now_ms + 20 * hour,
            "@sample.01",
            "自取",
            "現金",
            [_line(by_index(0), 2)],
        ),
        order(
            "ORD002",
            "TM-10002",
            "hold",
            "reservation",
            now_ms - 30 * 60 * 1000,
            now_ms + 12 * hour,
            "@sample.02",
            "自取",
            "待確認",
            [_line(by_index(1), 1)],
        ),
        order(
            "ORD003",
            "TM-10003",
            "paid",
            "direct",
            now_ms - 3 * hour,
            0,
            "@demo.shipping",
            "順豐送貨",
            "FPS",
            [_line(by_index(1, 2), 1)],
            fee=3000,
            address=address,
        ),
        order(
            "ORD004",
            "TM-10004",
            "sent",
            "direct",
            now_ms - 2 * day,
            0,
            "@demo.customer01",
            "順豐送貨",
            "FPS",
            [_line(by_index(2), 1)],
            fee=3000,
            tracking="DEMO-SF-0001",
            address=address,
        ),
        order(
            "ORD005",
            "TM-10005",
            "refunded",
            "direct",
            now_ms - 4 * day,
            0,
            "@demo.customer02",
            "自取",
            "現金",
            [_line(by_index(3), 1)],
        ),
        order(
            "ORD006",
            "TM-10006",
            "unpaid",
            "direct",
            now_ms - hour,
            0,
            "@demo.customer03",
            "自取",
            "待確認",
            [_line(by_index(4), 1)],
        ),
        order(
            "ORD007",
            "TM-10007",
            "cancelled",
            "direct",
            now_ms - 3 * day,
            0,
            "@demo.customer04",
            "自取",
            "待確認",
            [_line(by_index(5), 1)],
        ),
        order(
            "ORD008",
            "TM-10008",
            "expired",
            "reservation",
            now_ms - 25 * hour,
            now_ms - hour,
            "@demo.customer05",
            "自取",
            "待確認",
            [_line(by_index(6), 1)],
        ),
    ]
    for n in range(9, 15):
        at = now_ms - (n + 2) * day
        item = by_index(n % 15, n % 3)
        orders.append(
            order(
                f"ORD{n:03d}",
                f"TM-{10000 + n}",
                "sent",
                "direct",
                at,
                0,
                "@demo.customer01" if n % 2 else "@demo.customer02",
                "自取",
                "現金",
                [_line(item, 1)],
            )
        )
    methods = [
        {
            "id": "MTH001",
            "type": "FPS",
            "label": "示範轉數快",
            "holder": "晴日選物（示範）",
            "ref": "DEMO-FPS",
        },
        {
            "id": "MTH002",
            "type": "銀行轉帳",
            "label": "示範銀行戶口",
            "holder": "晴日選物（示範）",
            "ref": "DEMO-BANK",
        },
        {
            "id": "MTH003",
            "type": "AlipayHK",
            "label": "示範錢包",
            "holder": "晴日選物（示範）",
            "ref": "DEMO-ALIPAY",
        },
    ]
    money = [
        {
            "id": "MON001",
            "order": "ORD001",
            "amount": orders[0]["total"],
            "method": "現金",
            "date": _day(now_ms),
            "note": "示範收款 · 自取",
        },
        {
            "id": "MON002",
            "order": "ORD003",
            "amount": orders[2]["total"],
            "method": "FPS",
            "date": _day(now_ms),
            "note": "示範收款 · 順豐",
        },
        {
            "id": "MON003",
            "order": "ORD004",
            "amount": orders[3]["total"],
            "method": "FPS",
            "date": _day(now_ms, 2),
            "note": "示範收款 · 已寄出",
        },
        {
            "id": "MON004",
            "order": "ORD005",
            "amount": orders[4]["total"],
            "method": "現金",
            "date": _day(now_ms, 4),
            "note": "示範收款",
        },
        {
            "id": "MON005",
            "order": "ORD005",
            "amount": -orders[4]["total"],
            "method": "現金",
            "date": _day(now_ms, 3),
            "note": "示範全額退款",
        },
    ]
    for n in range(9, 15):
        money.append(
            {
                "id": f"MON{n:03d}",
                "order": f"ORD{n:03d}",
                "amount": orders[n - 1]["total"],
                "method": "現金",
                "date": _day(now_ms, n + 2),
                "note": "示範歷史收款",
            }
        )
    data = {
        "v": 1,
        "id": "D0E0000000000001",
        "name": "晴日選物（示範店）",
        "lic": "",
        "items": items,
        "orders": orders,
        "money": money,
        "methods": methods,
        "pre": [],
        "moves": [],
        "serial": len(orders),
    }
    return data


def _session_row(c, session_hash):
    return c.execute(
        "SELECT * FROM demo_sessions WHERE session_hash=?", (session_hash,)
    ).fetchone()


def get_session(c, token, now):
    h = token_hash(token)
    if not h:
        return None
    return _session_row(c, h)


def cleanup(c, now):
    expired = c.execute(
        "SELECT session_hash FROM demo_sessions WHERE expires<=?", (now,)
    ).fetchall()
    for row in expired:
        c.execute(
            "DELETE FROM demo_operations WHERE session_hash=?", (row["session_hash"],)
        )
        c.execute(
            "DELETE FROM demo_events WHERE session_hash=?", (row["session_hash"],)
        )
        c.execute(
            "DELETE FROM demo_sessions WHERE session_hash=?", (row["session_hash"],)
        )
    return len(expired)


def create_session(c, token, now):
    h = token_hash(token)
    if not h:
        raise DemoError("invalid session", "400 Bad Request")
    c.execute("BEGIN IMMEDIATE")
    try:
        cleanup(c, now)
        count = c.execute(
            "SELECT COUNT(*) FROM demo_sessions WHERE expires>?", (now,)
        ).fetchone()[0]
        if count >= MAX_SESSIONS:
            raise DemoError("demo capacity reached", "503 Service Unavailable")
        data = seed(now * 1000)
        c.execute(
            """INSERT INTO demo_sessions(session_hash,created,last_activity,expires,seed_version,revision,reset_count,request_count,shop_data)
            VALUES(?,?,?,?,?,1,0,0,?)""",
            (
                h,
                now,
                now,
                now + TTL_SECONDS,
                SEED_VERSION,
                json.dumps(data, ensure_ascii=False, separators=(",", ":")),
            ),
        )
        c.commit()
        return {
            "data": data,
            "revision": 1,
            "seed_version": SEED_VERSION,
            "expires": now + TTL_SECONDS,
            "reset_count": 0,
            "events": [],
        }
    except BaseException:
        c.rollback()
        raise


def session_payload(c, row, now):
    events = [
        r["step"]
        for r in c.execute(
            "SELECT step FROM demo_events WHERE session_hash=? ORDER BY id",
            (row["session_hash"],),
        ).fetchall()
    ]
    return {
        "session": True,
        "data": json.loads(row["shop_data"]),
        "revision": row["revision"],
        "seed_version": row["seed_version"],
        "expires": row["expires"],
        "created": row["created"],
        "reset_count": row["reset_count"],
        "events": events,
        "ttl_seconds": TTL_SECONDS,
    }


def touch(c, session_hash, now):
    c.execute(
        "UPDATE demo_sessions SET last_activity=? WHERE session_hash=?",
        (now, session_hash),
    )


def _valid_data(data):
    if not isinstance(data, dict):
        raise DemoError("invalid data")
    if (
        len(data.get("items", [])) > MAX_ITEMS
        or len(data.get("orders", [])) > MAX_ORDERS
    ):
        raise DemoError("demo quota exceeded", "413 Content Too Large")
    if not managed_validation.validate(data, "demo"):
        raise DemoError("invalid demo shop data")
    raw = json.dumps(
        data, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode()
    if len(raw) > MAX_DATA_BYTES:
        raise DemoError("demo quota exceeded", "413 Content Too Large")
    return raw


def update_session(c, token, data, revision, operation_id, now):
    h = token_hash(token)
    if not h:
        raise DemoError("demo session expired", "404 Not Found")
    if not isinstance(operation_id, str) or not re.fullmatch(
        r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", operation_id
    ):
        raise DemoError("invalid operation")
    if type(revision) is not int or revision < 1:
        raise DemoError("invalid revision")
    raw = _valid_data(data)
    request_hash = hashlib.sha256(raw + b"|" + str(revision).encode()).hexdigest()
    c.execute("BEGIN IMMEDIATE")
    try:
        row = _session_row(c, h)
        if not row or row["expires"] <= now:
            if row:
                c.execute("DELETE FROM demo_sessions WHERE session_hash=?", (h,))
                c.execute("DELETE FROM demo_operations WHERE session_hash=?", (h,))
                c.execute("DELETE FROM demo_events WHERE session_hash=?", (h,))
            c.commit()
            raise DemoError("demo session expired", "404 Not Found")
        receipt = c.execute(
            "SELECT * FROM demo_operations WHERE session_hash=? AND operation_id=?",
            (h, operation_id),
        ).fetchone()
        if receipt:
            if receipt["request_hash"] != request_hash:
                raise DemoError("operation conflict", "409 Conflict")
            c.commit()
            return {"revision": receipt["committed_revision"], "duplicate": True}
        if row["request_count"] >= MAX_OPERATIONS:
            raise DemoError("demo quota exceeded", "429 Too Many Requests")
        if row["revision"] != revision:
            latest = session_payload(c, row, now)
            c.commit()
            raise DemoError(
                "demo revision conflict",
                "409 Conflict",
                {"revision": row["revision"], "data": latest["data"]},
            )
        new_revision = row["revision"] + 1
        c.execute(
            "UPDATE demo_sessions SET shop_data=?,revision=?,request_count=request_count+1,last_activity=? WHERE session_hash=?",
            (raw.decode("utf-8"), new_revision, now, h),
        )
        c.execute(
            "INSERT INTO demo_operations(session_hash,operation_id,request_hash,committed_revision,created) VALUES(?,?,?,?,?)",
            (h, operation_id, request_hash, new_revision, now),
        )
        c.execute(
            "DELETE FROM demo_operations WHERE session_hash=? AND created<?",
            (h, now - 7 * 86400),
        )
        c.commit()
        return {"revision": new_revision, "duplicate": False}
    except DemoError:
        if c.in_transaction:
            c.rollback()
        raise
    except BaseException:
        if c.in_transaction:
            c.rollback()
        raise


def reset_session(c, token, now):
    h = token_hash(token)
    if not h:
        raise DemoError("demo session expired", "404 Not Found")
    c.execute("BEGIN IMMEDIATE")
    try:
        row = _session_row(c, h)
        if not row or row["expires"] <= now:
            c.commit()
            raise DemoError("demo session expired", "404 Not Found")
        data = seed(now * 1000)
        revision = row["revision"] + 1
        c.execute(
            """UPDATE demo_sessions SET shop_data=?,revision=?,reset_count=reset_count+1,request_count=0,
            last_activity=?,expires=? WHERE session_hash=?""",
            (
                json.dumps(data, ensure_ascii=False, separators=(",", ":")),
                revision,
                now,
                now + TTL_SECONDS,
                h,
            ),
        )
        c.execute("DELETE FROM demo_operations WHERE session_hash=?", (h,))
        c.execute("DELETE FROM demo_events WHERE session_hash=?", (h,))
        c.commit()
        return {
            "revision": revision,
            "data": data,
            "seed_version": SEED_VERSION,
            "expires": now + TTL_SECONDS,
        }
    except DemoError:
        if c.in_transaction:
            c.rollback()
        raise
    except BaseException:
        if c.in_transaction:
            c.rollback()
        raise


def record_event(c, token, step, now):
    h = token_hash(token)
    if not h or step not in STEPS:
        raise DemoError("invalid event")
    c.execute("BEGIN IMMEDIATE")
    try:
        row = _session_row(c, h)
        if not row or row["expires"] <= now:
            c.commit()
            raise DemoError("demo session expired", "404 Not Found")
        inserted = c.execute(
            "INSERT OR IGNORE INTO demo_events(session_hash,step,created) VALUES(?,?,?)",
            (h, step, now),
        ).rowcount
        touch(c, h, now)
        c.commit()
        return {"recorded": bool(inserted)}
    except BaseException:
        if c.in_transaction:
            c.rollback()
        raise
