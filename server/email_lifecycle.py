"""Email changes must retire authentication links issued for the old address."""


def revoke_password_links(c, user):
    """Password rotation invalidates both password reset and pending email changes."""
    c.execute("DELETE FROM email_tokens WHERE user=? AND (kind='reset' OR kind LIKE 'reset:%' OR kind LIKE 'email_change:%')", (user,))


def revoke_verification_links(c, user):
    """An ordinary verification also fences any competing address correction."""
    c.execute("DELETE FROM email_tokens WHERE user=? AND (kind='verify' OR kind LIKE 'email_change:%')", (user,))


def complete_email_change(c, shop, new_email, verify_trial):
    """Caller validates token, identity and uniqueness under the writer lock.

    For first-time verification, the trial claim must see the corrected address.
    All changes are part of the caller's transaction; never commit here.
    """
    user = shop['user']
    c.execute('UPDATE shops SET email=? WHERE user=?', (new_email, user))
    repeated = verify_trial(c, user) if not shop['email_verified'] else False
    c.execute('UPDATE shops SET email_verified=1 WHERE user=?', (user,))
    c.execute('DELETE FROM email_tokens WHERE user=?', (user,))
    return repeated
