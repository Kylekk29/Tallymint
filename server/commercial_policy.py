"""Versioned commercial policy (trial, standard price) stored in the database.

Existing shops keep their stored `until`. Only new public signups use the
active policy's trial_days. Any unapproved commercial term stays marked as
unapproved in the policy payload instead of being presented as final.
"""

import hashlib
import json

DEFAULT_POLICY = {
    "trial_days": 14,
    "legacy_trial_days": 60,
    "standard_price_minor": 6800,
    "currency": "HKD",
    "pricing_approved": False,
    "trial_activation": "email_verification",
    "activation_deadline_days": None,
    "read_only_after_expiry": True,
    "retention_days": 30,
    "read_only_grace_days": 30,
    "month_definition": "pending_approval",
    "allow_cross_plan_redeem": False,
    "plan_prices": {"starter": 6800},
    "billing_period_days": 30,
    "billing_quote_ttl_seconds": 900,
    "payment_instructions": "",
}
DEFAULT_VERSION = "2026-12-15.1"
DDL = """
CREATE TABLE IF NOT EXISTS commercial_policy_versions(
 version TEXT PRIMARY KEY,
 created INTEGER NOT NULL,
 activated_by TEXT NOT NULL,
 policy TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS commercial_policy_state(
 id INTEGER PRIMARY KEY CHECK(id=1),
 version TEXT NOT NULL REFERENCES commercial_policy_versions(version),
 updated INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS trial_records(
 user TEXT PRIMARY KEY REFERENCES shops(user) ON DELETE CASCADE,
 started INTEGER NOT NULL,
 until INTEGER NOT NULL,
 policy_version TEXT NOT NULL,
 source TEXT NOT NULL,
 created INTEGER NOT NULL
);
"""


def _validate(policy):
    if not isinstance(policy, dict):
        raise ValueError("invalid policy")
    trial = policy.get("trial_days")
    if type(trial) is not int or not 1 <= trial <= 365:
        raise ValueError("invalid trial days")
    price = policy.get("standard_price_minor")
    if type(price) is not int or not 0 <= price <= 10_000_000:
        raise ValueError("invalid price")
    if policy.get("currency") != "HKD":
        raise ValueError("invalid currency")
    for key in (
        "pricing_approved",
        "read_only_after_expiry",
        "allow_cross_plan_redeem",
    ):
        if type(policy.get(key)) is not bool:
            raise ValueError("invalid flag")
    plans = policy.get("plan_prices")
    if not isinstance(plans, dict) or any(
        k not in ("starter", "pro", "business")
        or type(v) is not int
        or not 0 <= v <= 10_000_000
        for k, v in plans.items()
    ):
        raise ValueError("invalid plan prices")
    period = policy.get("billing_period_days", 30)
    if type(period) is not int or not 1 <= period <= 3660:
        raise ValueError("invalid billing period")
    ttl = policy.get("billing_quote_ttl_seconds", 900)
    if type(ttl) is not int or not 60 <= ttl <= 86400:
        raise ValueError("invalid quote ttl")
    instructions = policy.get("payment_instructions", "")
    if not isinstance(instructions, str) or len(instructions) > 500 or any(ord(ch) < 32 and ch not in "\n" for ch in instructions):
        raise ValueError("invalid payment instructions")
    return policy


def migrate(c):
    for statement in DDL.split(";"):
        if statement.strip():
            c.execute(statement)
    existing = c.execute(
        "SELECT version FROM commercial_policy_versions WHERE version=?",
        (DEFAULT_VERSION,),
    ).fetchone()
    if not existing:
        c.execute(
            "INSERT INTO commercial_policy_versions(version,created,activated_by,policy) VALUES(?,?,?,?)",
            (
                DEFAULT_VERSION,
                0,
                "system-seed",
                json.dumps(DEFAULT_POLICY, sort_keys=True),
            ),
        )
    if not c.execute("SELECT 1 FROM commercial_policy_state WHERE id=1").fetchone():
        c.execute(
            "INSERT INTO commercial_policy_state(id,version,updated) VALUES(1,?,?)",
            (DEFAULT_VERSION, 0),
        )


def record_trial(c, user, started, until, version, source):
    c.execute(
        """INSERT INTO trial_records(user,started,until,policy_version,source,created)
        VALUES(?,?,?,?,?,?) ON CONFLICT(user) DO UPDATE SET until=excluded.until,
        policy_version=excluded.policy_version,source=excluded.source""",
        (user, started, until, version, source, started),
    )


def trial_record(c, user):
    row = c.execute(
        "SELECT user,started,until,policy_version,source FROM trial_records WHERE user=?",
        (user,),
    ).fetchone()
    return dict(row) if row else None


def active(c):
    try:
        row = c.execute("""SELECT v.version,v.policy FROM commercial_policy_state s
            JOIN commercial_policy_versions v ON v.version=s.version WHERE s.id=1""").fetchone()
        if row:
            policy = _validate(json.loads(row["policy"]))
            return {**policy, "version": row["version"]}
    except Exception:
        pass
    return {**DEFAULT_POLICY, "version": DEFAULT_VERSION}


def activate(c, version, policy, actor, now):
    version = str(version or "").strip()
    if not version or len(version) > 40 or any(ord(ch) < 32 for ch in version):
        raise ValueError("invalid policy version")
    _validate(policy)
    if c.execute(
        "SELECT 1 FROM commercial_policy_versions WHERE version=?", (version,)
    ).fetchone():
        raise ValueError("duplicate policy version")
    c.execute(
        "INSERT INTO commercial_policy_versions(version,created,activated_by,policy) VALUES(?,?,?,?)",
        (version, now, str(actor)[:80], json.dumps(policy, sort_keys=True)),
    )
    c.execute(
        "INSERT INTO commercial_policy_state(id,version,updated) VALUES(1,?,?) ON CONFLICT(id) DO UPDATE SET version=excluded.version,updated=excluded.updated",
        (version, now),
    )
    return version


def public(c):
    policy = active(c)
    return {
        "trial_days": policy["trial_days"],
        "legacy_trial_days": policy["legacy_trial_days"],
        "standard_price_minor": policy["standard_price_minor"],
        "currency": policy["currency"],
        "pricing_approved": policy["pricing_approved"],
        "trial_activation": policy["trial_activation"],
        "activation_deadline_days": policy["activation_deadline_days"],
        "read_only_after_expiry": policy["read_only_after_expiry"],
        "retention_days": policy["retention_days"],
        "month_definition": policy["month_definition"],
        "plan_prices": policy["plan_prices"],
        "billing_period_days": policy.get("billing_period_days", 30),
        "billing_quote_ttl_seconds": policy.get("billing_quote_ttl_seconds", 900),
        "payment_instructions": policy.get("payment_instructions", ""),
        "version": policy["version"],
    }


def price_for(policy, plan):
    prices = policy.get("plan_prices", {})
    if plan not in prices:
        raise ValueError("plan not priced")
    return prices[plan]


def fingerprint(policy):
    return hashlib.sha256(json.dumps(policy, sort_keys=True).encode()).hexdigest()
