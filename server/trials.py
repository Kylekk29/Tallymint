"""Public managed trials on the single-node SQLite deployment."""

import hashlib
import hmac

TRIAL_DAYS = 60


def deadline(start, days=TRIAL_DAYS):
    return start + days * 86400


def mailbox(email):
    local, domain = email.lower().rsplit("@", 1)
    if domain in ("gmail.com", "googlemail.com"):
        local = local.split("+", 1)[0].replace(".", "")
        domain = "gmail.com"
    return local + "@" + domain


def migrate(c):
    c.execute("""CREATE TABLE IF NOT EXISTS pending_trials(
        user TEXT PRIMARY KEY REFERENCES shops(user) ON DELETE CASCADE)""")
    c.execute("""CREATE TABLE IF NOT EXISTS trial_claims(
        fingerprint TEXT PRIMARY KEY, expires INTEGER NOT NULL)""")
    c.execute("CREATE INDEX IF NOT EXISTS trial_expiry ON trial_claims(expires)")


def confirm(c, user, now, secret):
    """Run under the email verification writer lock, once per public signup."""
    if not c.execute("DELETE FROM pending_trials WHERE user=?", (user,)).rowcount:
        return False
    email = c.execute("SELECT email FROM shops WHERE user=?", (user,)).fetchone()[0]
    fingerprint = hmac.new(
        secret, b"tallymint-trial-v1:" + mailbox(email).encode(), hashlib.sha256
    ).hexdigest()
    c.execute("DELETE FROM trial_claims WHERE expires<=?", (now,))
    claimed = c.execute(
        "INSERT OR IGNORE INTO trial_claims VALUES(?,?)",
        (fingerprint, now + 365 * 86400),
    ).rowcount
    if claimed:
        return False
    # Keep paid subscriptions and manual grants made before verification.
    return bool(
        c.execute(
            """UPDATE shops SET until=?,status='expired'
        WHERE user=? AND plan='trial' AND status='trialing'""",
            (now, user),
        ).rowcount
    )
