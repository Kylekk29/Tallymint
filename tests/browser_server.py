"""Loopback-only HTTPS test server. Never use for deployment."""

import base64, os, sys, ssl, json
from pathlib import Path
from wsgiref.simple_server import make_server

root = Path(sys.argv[1]).resolve()
port = int(os.environ.get("TALLY_TEST_PORT", "8765"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "server"))
os.environ.update(
    TALLY_MFA_KEY=base64.b64encode(os.urandom(32)).decode(),
    TALLY_ORIGIN=f"https://localhost:{port}",
    TALLY_DB=str(root / "test.sqlite3"),
    TALLY_DATA=str(root),
    TALLY_ACCOUNT_V2=os.environ.get("TALLY_TEST_ACCOUNT_V2", "1"),
    TALLY_OPEN_SIGNUP=os.environ.get("TALLY_TEST_OPEN_SIGNUP", "1"),
    TALLY_REQUIRE_EMAIL_VERIFICATION=os.environ.get("TALLY_TEST_REQUIRE_EMAIL_VERIFICATION", "1"),
    TALLY_ACCOUNT_ACTION_LIMIT=os.environ.get("TALLY_TEST_ACCOUNT_ACTION_LIMIT", "10000"),
    TALLY_ADMIN_TOKEN="browser-test-admin",
)
os.environ["TALLY_CUSTOM_ORDER_MESSAGES"] = "1"
os.environ["TALLY_SALES_CHANNELS"] = "1"
os.environ["TALLY_ORDER_DISCOUNTS"] = "1"
# Explicit opt-in in this disposable HTTPS fixture, not production.
for flag in (
    "TALLY_ORDER_PAYMENTS",
    "TALLY_CUSTOMERS",
    "TALLY_PREORDERS",
    "TALLY_PARTNER_PROMOS",
):
    os.environ[flag] = "1" if ("--all-p2" in sys.argv[2:] or flag == "TALLY_CUSTOMERS" and os.environ.get("TALLY_TEST_CUSTOMERS") == "1") else "0"
import app
from development import DevelopmentServer

if os.environ.get("TALLY_TEST_REAL_SMTP") == "1":
    # Use the application's real smtplib transport against the test SMTP sink.
    pass
else:
    app.mail_ready = lambda: os.environ.get("TALLY_TEST_MAIL_READY", "1") == "1"

    def capture(to, subject, body, html_body=None):
        with (root / "mail.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(dict(to=to, subject=subject, body=body, html=html_body)) + "\n")

    app.send_email = capture
app.init()
with make_server(
    "127.0.0.1", port, app.application, server_class=DevelopmentServer
) as server:
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(root / "cert.pem", root / "key.pem")
    server.socket = ctx.wrap_socket(
        server.socket, server_side=True, do_handshake_on_connect=False
    )
    ready=os.environ.get('TALLY_TEST_READY','')
    if ready:
        Path(ready).write_text(json.dumps({'port':port,'pid':os.getpid()}),encoding='utf-8')
    server.serve_forever()
