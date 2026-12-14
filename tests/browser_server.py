"""Loopback-only HTTPS test server. Never use for deployment."""
import base64,os,sys,ssl,json
from pathlib import Path
from wsgiref.simple_server import make_server
root=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"server"))
os.environ.update(TALLY_MFA_KEY=base64.b64encode(os.urandom(32)).decode(),TALLY_ORIGIN="https://localhost:8765",TALLY_DB=str(root/"test.sqlite3"),TALLY_DATA=str(root),TALLY_ACCOUNT_V2="1",TALLY_REQUIRE_EMAIL_VERIFICATION="1",TALLY_ADMIN_TOKEN="browser-test-admin")
import app
from development import DevelopmentServer
app.mail_ready=lambda:True
def capture(to,subject,body):
    with (root/"mail.jsonl").open("a",encoding="utf-8") as f:
        f.write(json.dumps(dict(to=to,subject=subject,body=body))+"\n")
app.send_email=capture
app.init()
if os.environ.get("TALLY_TEST_ASGI")=="1":
    import uvicorn
    from asgi import create_asgi
    uvicorn.run(create_asgi(app.application),host="127.0.0.1",port=8765,
                ssl_certfile=str(root/"cert.pem"),ssl_keyfile=str(root/"key.pem"),
                proxy_headers=False,access_log=False)
    raise SystemExit(0)
with make_server("127.0.0.1",8765,app.application,server_class=DevelopmentServer) as server:
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(root/"cert.pem",root/"key.pem")
    server.socket=ctx.wrap_socket(server.socket,server_side=True,do_handshake_on_connect=False)
    server.serve_forever()
