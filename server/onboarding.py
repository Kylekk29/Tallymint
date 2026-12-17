"""Persist the owner tutorial and derive its checklist from shop records."""

import json


VERSION = 1
STEPS = ("profile", "products", "first_order")
ACTIONS = ("advance", "skip", "resume", "restart", "practice")


def migrate(connection):
    connection.execute("""CREATE TABLE IF NOT EXISTS onboarding_progress (
        shop TEXT NOT NULL REFERENCES shops(user) ON DELETE CASCADE,
        version INTEGER NOT NULL CHECK(version > 0),
        revision INTEGER NOT NULL CHECK(revision > 0),
        step INTEGER NOT NULL CHECK(step >= 0),
        state TEXT NOT NULL CHECK(state IN ('active', 'skipped', 'completed')),
        PRIMARY KEY (shop, version)
    )""")
    connection.execute("""CREATE TABLE IF NOT EXISTS onboarding_practice (
        shop TEXT NOT NULL REFERENCES shops(user) ON DELETE CASCADE,
        version INTEGER NOT NULL CHECK(version > 0),
        PRIMARY KEY (shop, version)
    )""")


def practice_done(connection, shop):
    return connection.execute(
        "SELECT 1 FROM onboarding_practice WHERE shop=? AND version=?", (shop, VERSION)
    ).fetchone() is not None


def progress(connection, shop):
    row = connection.execute(
        "SELECT step,state,revision FROM onboarding_progress WHERE shop=? AND version=?",
        (shop, VERSION),
    ).fetchone()
    return tuple(row) if row else (0, "active", 0)


def snapshot(shop, data, tutorial, practice=False):
    step, state, revision = tutorial
    checklist = {
        "email_verified": bool(shop["email_verified"]),
        "profile_complete": bool(data.get("ownerName", "").strip()),
        "has_products": any(not item.get("archived") for item in data["items"]),
        "first_order": any(
            order.get("kind") in ("direct", "preorder")
            or order["state"] in ("unpaid", "paid", "sent", "refunded")
            for order in data["orders"]
        ),
    }
    return {
        "version": VERSION,
        "revision": revision,
        "tutorial": {"step": STEPS[step] if state != "completed" else None, "state": state},
        "checklist": checklist,
        "next_step": next((item for item, done in checklist.items() if not done), None),
        "v2_checklist": {"shop_name": bool(data.get("name", "").strip()),
                         "has_products": checklist["has_products"], "practice": practice},
    }


def apply_action(connection, shop, current, action):
    step, state, revision = current
    practiced = False
    if action == "practice":
        cursor = connection.execute(
            "INSERT OR IGNORE INTO onboarding_practice(shop,version) VALUES(?,?)", (shop, VERSION))
        practiced = cursor.rowcount == 1
    elif action == "restart":
        step, state = 0, "active"
    elif action == "advance" and state == "active":
        step += 1
        if step == len(STEPS):
            state = "completed"
    elif action == "skip" and state == "active":
        state = "skipped"
    elif action == "resume" and state == "skipped":
        state = "active"

    if practiced or (step, state) != current[:2]:
        revision += 1
        connection.execute("""INSERT INTO onboarding_progress(shop,version,step,state,revision)
            VALUES(?,?,?,?,?) ON CONFLICT(shop,version) DO UPDATE SET
            step=excluded.step,state=excluded.state,revision=excluded.revision""",
            (shop, VERSION, step, state, revision),
        )
    return step, state, revision


def route(app, connection, env, body, shop, send):
    if app.postgres_runtime.configured():
        return send("404 Not Found", {"error": "not found"})
    if env.get("tally.role") != "owner" or env.get("tally.staff"):
        return send("403 Forbidden", {"error": "只有店主可管理開店進度"})
    document = json.loads(shop["document"])
    if not app.managed(document):
        return send("409 Conflict", {"error": "請先升級帳戶以使用開店指引"})

    method = env["REQUEST_METHOD"]
    if method == "GET":
        return send("200 OK", snapshot(shop, document["data"], progress(connection, shop["user"]), practice_done(connection, shop["user"])))
    if method != "PUT":
        return send("405 Method Not Allowed", {"error": "method"})
    if (set(body) != {"version", "revision", "action"}
            or type(body["version"]) is not int or type(body["revision"]) is not int
            or body["revision"] < 0 or body["action"] not in ACTIONS):
        return send("400 Bad Request", {"error": "開店進度格式不符"})

    connection.execute("BEGIN IMMEDIATE")
    current, _ = app.auth(connection, env)
    if (not current or current["user"] != shop["user"] or not current["email_verified"]
            or env.get("tally.role") != "owner" or env.get("tally.staff")):
        connection.rollback()
        return send("401 Unauthorized", {"error": "請重新登入"})
    document = json.loads(current["document"])
    if not app.managed(document):
        connection.rollback()
        return send("409 Conflict", {"error": "請先升級帳戶以使用開店指引"})
    data = document["data"]
    saved = progress(connection, current["user"])
    practiced = practice_done(connection, current["user"])
    if body["version"] != VERSION or body["revision"] != saved[2]:
        connection.rollback()
        return send("409 Conflict", {
            **snapshot(current, data, saved, practiced), "error": "開店進度已更新，請核對後再繼續",
        })
    if body["action"] == "practice" and not (data.get("name", "").strip() and any(not item.get("archived") for item in data["items"])):
        connection.rollback()
        return send("409 Conflict", {**snapshot(current, data, saved, practiced),
                                     "error": "請先完成店舖名稱及第一件貨品"})
    updated = apply_action(connection, current["user"], saved, body["action"])
    connection.commit()
    return send("200 OK", snapshot(current, data, updated, practice_done(connection, current["user"])))
