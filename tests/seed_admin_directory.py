"""Seed a disposable loopback test database for admin-directory browser checks."""
import json
import sqlite3
import sys
import time


def main(path):
    now = int(time.time())
    db = sqlite3.connect(path, timeout=20)
    shop = """INSERT INTO shops(user,salt,pw,document,iv,until,revision,email,email_verified,plan,status)
              VALUES(?,?,?,?,?,?,?,?,?,?,?)"""
    trial = """INSERT INTO trial_records(user,started,until,policy_version,source,created)
               VALUES(?,?,?,?,?,?)"""

    def insert(user, plan, status, until, verified, email, items, serial, shop_name, owner_name):
        data = {
            "v": 1, "id": "A" * 16, "name": shop_name, "ownerName": owner_name,
            "items": [{"id": "I%d" % i} for i in range(items)], "orders": [], "money": [],
            "methods": [], "pre": [], "moves": [], "serial": serial,
        }
        document = json.dumps({"format": "Tallymint-2", "user": user, "data": data}, ensure_ascii=False,
                              separators=(",", ":"))
        db.execute(shop, (user, "salt", "pw", document, "", until, 1, email, verified, plan, status))
        db.execute(trial, (user, now - 500, until, "test-policy", "public_signup", now - 500))

    try:
        db.execute("BEGIN IMMEDIATE")
        insert("alpha-over", "trial", "trialing", now + 2 * 86400, 1, "alpha-over@example.test", 99, 100,
               "Alpha Over", "超額店主")
        for i in range(1005):
            user = "fixture-%04d" % i
            plan = "trial" if i % 2 == 0 else "pro"
            until = now + ((i % 7 + 10) * 86400 if plan == "trial" else (i % 20 + 8) * 86400)
            insert(user, plan, "trialing" if plan == "trial" else "active", until,
                   0 if i % 17 == 0 else 1, "fixture-%d@example.test" % i, i % 12, i % 7,
                   "Fixture Shop %d" % i, "Fixture Owner %d" % i)
        insert("zz-far-shop", "trial", "trialing", now + 5 * 86400, 0, "far-account@example.test", 7, 11,
               "遠處商戶", "遠處店主")
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main(sys.argv[1])
