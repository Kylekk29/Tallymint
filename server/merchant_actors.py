"""Server-owned merchant attribution. Never infer actors for historical rows."""
import secrets

KEY = "merchantActorV1"
COLLECTIONS = ("orders", "money", "moves")


def display_name(value):
    if not isinstance(value, str):
        raise ValueError("invalid display name")
    value = value.strip()
    if not 1 <= len(value) <= 80 or not value.isprintable():
        raise ValueError("invalid display name")
    return value


def migrate_profiles(c):
    c.execute("""CREATE TABLE IF NOT EXISTS staff_profiles(
        login TEXT PRIMARY KEY REFERENCES staff_accounts(login) ON DELETE CASCADE,
        id TEXT UNIQUE NOT NULL, display_name TEXT NOT NULL)""")
    for row in c.execute("SELECT login FROM staff_accounts WHERE login NOT IN (SELECT login FROM staff_profiles)").fetchall():
        create_profile(c, row[0], row[0])


def create_profile(c, login, name):
    c.execute("INSERT INTO staff_profiles(login,id,display_name) VALUES(?,?,?)",
              (login, secrets.token_hex(16), display_name(name)))


def snapshot(c, env, shop, previous, postgres=False):
    login = env.get("tally.actor") or shop
    if env.get("tally.staff"):
        row = c.execute("SELECT p.id,p.display_name FROM staff_profiles p JOIN staff_accounts a ON a.login=p.login WHERE a.login=? AND a.shop=? AND a.paused=0", (login, shop)).fetchone()
        if not row:
            raise ValueError("staff identity unavailable")
        return {"id": "staff:" + row[0], "name": display_name(row[1])}
    if postgres:
        key = "shop:" + previous["id"]
    else:
        row = c.execute("SELECT id FROM identities WHERE login=?", (login,)).fetchone()
        if not row:
            raise ValueError("account identity unavailable")
        key = "account:" + row[0]
    name = previous.get("ownerName") if login == shop else login
    try:
        name = display_name(name)
    except ValueError:
        name = display_name(login)
    return {"id": key, "name": name}


def strip_untrusted(data):
    for collection in COLLECTIONS:
        for row in data.get(collection, []):
            if isinstance(row, dict):
                row.pop(KEY, None)


def prepare(previous, data):
    """Restore omitted historical metadata for old clients; reject forged changes."""
    added = {"orders": [], "money": [], "moves": []}

    def check(row, old, collection):
        if old is not None and KEY in old:
            if KEY in row and row[KEY] != old[KEY]:
                raise ValueError("historical actor changed")
            row[KEY] = old[KEY]
        elif KEY in row:
            raise ValueError("client supplied actor")
        if old is None:
            added[collection].append(row)

    for collection in ("orders", "money"):
        old = {row["id"]: row for row in previous[collection]}
        for row in data[collection]:
            check(row, old.get(row["id"]), collection)
    offset = len(data["moves"]) - len(previous["moves"])
    if offset < 0:
        raise ValueError("historical movements removed")
    for index, row in enumerate(data["moves"]):
        check(row, previous["moves"][index-offset] if index >= offset else None, "moves")
    return added


def stamp(added, actor):
    """Call only after the unchanged transaction validator accepts the write."""
    if not any(added.values()):
        return None
    for rows in added.values():
        for row in rows:
            row[KEY] = dict(actor)
    return {"actor": actor, "orders": [r["id"] for r in added["orders"]],
            "money": [r["id"] for r in added["money"]], "moves": len(added["moves"])}
