"""Shared server-side access guards for retained and active shop records."""


SHOP_NOT_DELETING = "status<>'deletion_scheduled'"

def shop_accessible(shop):
    return shop is not None and shop["status"] != "deletion_scheduled"


def same_shop_writer(current, previous, role):
    return (shop_accessible(current) and shop_accessible(previous)
            and current["user"] == previous["user"] and role in ("owner", "editor"))


def active_public_order(c, token_hash, at):
    # Retained account data is not publicly accessible during deletion retention.
    return c.execute("""SELECT p.user,p.body FROM public_orders p
                        JOIN shops s ON s.user=p.user
                        WHERE p.hash=? AND p.expires>? AND s.status<>'deletion_scheduled'""",
                     (token_hash, at)).fetchone()


def revoke_deleted_shop_access(c, user, *, staff_enabled):
    """Caller owns the deletion transaction; retain the business document."""
    c.execute("DELETE FROM sessions WHERE user=?", (user,))
    c.execute("DELETE FROM email_tokens WHERE user=?", (user,))
    c.execute("DELETE FROM public_orders WHERE user=?", (user,))
    if staff_enabled:
        c.execute("DELETE FROM staff_sessions WHERE login IN (SELECT login FROM staff_accounts WHERE shop=?)", (user,))
