"""One-use email codes and scoped reset proofs; caller owns transaction."""
import hashlib
import re
import secrets
try:
    from . import email_templates
except ImportError:
    import email_templates

EMAIL_TTL = 600
PROOF_TTL = 300


def token():
    return secrets.token_urlsafe(32)


def valid_token(value):
    return isinstance(value, str) and bool(re.fullmatch(r'[A-Za-z0-9_-]{43}', value))


def valid_code(value):
    return isinstance(value, str) and bool(re.fullmatch(r'[0-9]{8}', value))


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def email_secret(challenge, code):
    return 'reset-v2:' + challenge + ':' + code


def issue(c, user, now, challenge):
    code = f'{secrets.randbelow(100_000_000):08d}'
    secret = email_secret(challenge, code)
    c.execute('DELETE FROM email_tokens WHERE expires<=?', (now,))
    c.execute("DELETE FROM email_tokens WHERE user=? AND (kind='reset' OR kind LIKE 'reset:%')", (user,))
    c.execute('INSERT INTO email_tokens VALUES(?,?,?,?)', (digest(secret), user, 'reset:email', now + EMAIL_TTL))
    return code, secret, []


def lookup(c, secret, kind, now):
    return c.execute('SELECT user FROM email_tokens WHERE hash=? AND kind=? AND expires>?', (digest(secret), kind, now)).fetchone()


def advance(c, secret, kind, user, next_kind, now):
    if (kind, next_kind) not in (('reset:email', 'reset:mfa'), ('reset:email', 'reset:ready'), ('reset:mfa', 'reset:ready')):
        raise ValueError('Invalid reset transition')
    if c.execute('DELETE FROM email_tokens WHERE hash=? AND kind=? AND user=? AND expires>?', (digest(secret), kind, user, now)).rowcount != 1:
        raise ValueError('Expired or used reset proof')
    proof = token()
    c.execute('INSERT INTO email_tokens VALUES(?,?,?,?)', (digest(proof), user, next_kind, now + PROOF_TTL))
    return proof


def eligible(app, c, user):
    row = c.execute('SELECT * FROM shops WHERE user=?', (user,)).fetchone()
    return row if (app.access_guards.shop_accessible(row) and row['email_verified']
                   and app.managed(app.json.loads(row['document']))) else None


def has_mfa(app, c, user):
    # The experimental PostgreSQL backend does not support merchant MFA.
    return not app.postgres_runtime.configured() and bool(
        c.execute('SELECT 1 FROM factors WHERE login=?', (user,)).fetchone())


def route(app, c, e, p, send):
    """Reset-only proofs are not sessions and cannot authorize any shop API."""
    action = e['PATH_INFO'].rsplit('/', 1)[-1]
    if e['REQUEST_METHOD'] != 'POST':
        return send('405 Method Not Allowed', {'error': 'method'})
    if action not in ('request', 'verify', 'mfa', 'confirm'):
        return send('404 Not Found', {'error': 'not found'})
    ip = app.client_ip(e)
    invalid = {'error': '驗證碼或重設程序無效或已過期，請重新索取。'}
    limited = {'error': '嘗試次數過多，請稍後再試。'}
    if action == 'request':
        email = p.get('email')
        if not isinstance(email, str) or len(email) > 254 or not app.EMAIL.fullmatch(email.strip()):
            return send('400 Bad Request', {'error': '請輸入有效電郵'})
        email = email.strip().lower()
        if not app.rate(c, 'reset-ip:' + ip, 10) or not app.rate(c, 'reset-email:' + digest(email), 3):
            return send('429 Too Many Requests', limited)
        if not app.mail_ready():
            return send('503 Service Unavailable', {'error': '電郵服務暫時未能使用'})
        challenge = token()
        c.execute('BEGIN IMMEDIATE')
        rows = app.email_accounts(c, email)
        row = eligible(app, c, rows[0]['user']) if len(rows) == 1 else None
        issued = issue(c, row['user'], app.now(), challenge) if row else None
        c.commit()
        if issued:
            code, secret, previous = issued
            message = email_templates.password_reset(
                code, (app.json.loads(row['document']).get('data') or {}).get('ownerName', ''),
                getattr(app, 'ORIGIN', ''))
            app.deliver_email_link(c, 'reset-code', secret, previous, row['email'], message.subject,
                                   message.text, message.html)
        # Do not disclose whether an account exists, has MFA, or received mail.
        return send('200 OK', {'ok': True, 'challenge': challenge, 'expires_in': EMAIL_TTL})

    raw = p.get('challenge') if action == 'verify' else p.get('token')
    if not valid_token(raw):
        return send('400 Bad Request', invalid)
    if not app.rate(c, 'reset-stage-ip:' + ip, 30) or not app.rate(c, 'reset-stage:' + digest(raw), 5):
        return send('429 Too Many Requests', limited)
    if action == 'verify':
        code = p.get('code')
        if not valid_code(code):
            return send('400 Bad Request', invalid)
        secret, kind = email_secret(raw, code), 'reset:email'
    elif action == 'mfa':
        secret, kind = raw, 'reset:mfa'
    else:
        secret, kind = raw, 'reset:ready'
        new = p.get('new_password')
        if not isinstance(new, str) or not 10 <= len(new) <= 200:
            return send('400 Bad Request', {'error': '新密碼須為 10–200 個字元'})

    c.execute('BEGIN IMMEDIATE')
    found = lookup(c, secret, kind, app.now())
    row = eligible(app, c, found['user']) if found else None
    if not row:
        c.rollback()
        return send('400 Bad Request', invalid)
    user = row['user']
    if action == 'verify':
        mfa = has_mfa(app, c, user)
        proof = advance(c, secret, kind, user, 'reset:mfa' if mfa else 'reset:ready', app.now())
        c.commit()
        return send('200 OK', {'ok': True, 'token': proof, 'mfa_required': mfa, 'expires_in': PROOF_TTL})
    if action == 'mfa':
        # Changing MFA settings revokes all reset proofs; missing factor fails closed.
        if not has_mfa(app, c, user) or not app.workspaces.second_factor(app, c, user, p.get('code')):
            c.rollback()
            return send('403 Forbidden', {'error': '雙重認證碼或復原碼不正確，請重試。'})
        proof = advance(c, secret, kind, user, 'reset:ready', app.now())
        c.commit()
        return send('200 OK', {'ok': True, 'token': proof, 'expires_in': PROOF_TTL})
    salt = secrets.token_bytes(16)
    c.execute('UPDATE shops SET salt=?,pw=? WHERE user=?', (salt.hex(), app.derive(new, salt), user))
    app.email_lifecycle.revoke_password_links(c, user)
    c.execute('DELETE FROM sessions WHERE user=?', (user,))
    app.audit(c, 'password.reset', user)
    c.commit()
    return send('200 OK', {'ok': True}, [app.cookie()])
