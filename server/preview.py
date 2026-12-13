#!/usr/bin/env python3
"""Disposable private Codespaces preview. Never use for production."""
import os
import re
import secrets
import sys
import tempfile
from pathlib import Path
from wsgiref.simple_server import make_server

ROOT = Path(__file__).resolve().parents[1]

def preview_origin(env, port=8000):
    name = env.get("CODESPACE_NAME", "")
    domain = env.get("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN", "")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name):
        raise ValueError("Open a GitHub Codespace first (CODESPACE_NAME is missing or invalid).")
    if not re.fullmatch(r"[a-z0-9]+(?:[.-][a-z0-9]+)+", domain):
        raise ValueError("GitHub Codespaces forwarding domain is missing or invalid.")
    return f"https://{name}-{port}.{domain}"

def preview_application(application, origin, port=8000):
    """Normalize only the known Codespaces tunnel rewrite in private preview.
    Fetch Metadata is browser-controlled: cross-origin forms and fetches cannot
    assert same-origin. The production WSGI application is not changed.
    """
    local_origins = {f"http://localhost:{port}", f"http://127.0.0.1:{port}"}
    def wrapped(environ, start_response):
        if (environ.get("HTTP_ORIGIN") in local_origins
                and environ.get("HTTP_SEC_FETCH_SITE") == "same-origin"
                and environ.get("CONTENT_TYPE", "").split(";")[0] == "application/json"):
            environ = dict(environ, HTTP_ORIGIN=origin)
        elif (environ.get("REQUEST_METHOD") in ("POST", "PUT")
                and environ.get("HTTP_ORIGIN") != origin):
            print("[Preview] Rejected origin; check Codespaces forwarded port and same-origin request.", flush=True)
        return application(environ, start_response)
    return wrapped

def main():
    try:
        origin = preview_origin(os.environ)
    except ValueError as exc:
        raise SystemExit(str(exc))
    # Discard production settings: use only a fresh SQLite database,
    # synthetic mail capture and a new randomly generated admin secret.
    for key in list(os.environ):
        if key.startswith(("TALLY_", "STRIPE_")):
            del os.environ[key]
    with tempfile.TemporaryDirectory(prefix="tallymint-preview-") as tmp:
        password = secrets.token_urlsafe(24)
        os.environ.update(TALLY_ORIGIN=origin, TALLY_DB=str(Path(tmp)/"preview.sqlite3"),
                          TALLY_DATA=tmp, TALLY_ACCOUNT_V2="1",
                          TALLY_REQUIRE_EMAIL_VERIFICATION="1",
                          TALLY_ADMIN_TOKEN=password, TALLY_ENABLE_STRIPE="0")
        sys.path.insert(0, str(ROOT))
        from server import app
        app.mail_ready = lambda: True
        app.send_email = lambda to, subject, body: print(
            "\n[TEST MAIL — NOT DELIVERED]\n" + subject + "\n" + body, flush=True)
        app.init()
        print("\nPrivate preview only — keep Codespaces port 8000 Private.", flush=True)
        print("Open exactly:", origin, flush=True)
        print("Admin:", origin + "/admin", flush=True)
        print("Temporary admin password:", password, flush=True)
        print("Use fictional data. Email links appear here. Database resets on exit.", flush=True)
        with make_server("127.0.0.1", 8000, preview_application(app.application, origin)) as server:
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass

if __name__ == "__main__":
    main()
