"""Loopback-only synthetic pilot. Never proxy this process to a public address."""
import base64
import os
from pathlib import Path
import secrets
from wsgiref.simple_server import make_server, WSGIRequestHandler

HOST = "localhost:8765"


class QuietHandler(WSGIRequestHandler):
    def log_request(self, *args):
        pass  # Avoid recording URLs with verification tokens.


def main():
    for key in list(os.environ):
        if key.startswith(("TALLY_", "STRIPE_")):
            del os.environ[key]
    data = Path(__file__).resolve().parents[1] / ".local-pilot"
    data.mkdir(mode=0o700, exist_ok=True)

    def secret(name):
        path = data / name
        if not path.exists():
            with path.open("x", encoding="ascii") as f:
                f.write(base64.b64encode(secrets.token_bytes(32)).decode())
        return path.read_text(encoding="ascii").strip()

    os.environ.update(TALLY_DATA=str(data), TALLY_DB=str(data / "pilot.sqlite3"),
                      TALLY_ORIGIN="http://" + HOST, TALLY_OPEN_SIGNUP="1",
                      TALLY_REQUIRE_EMAIL_VERIFICATION="0", TALLY_ENABLE_STRIPE="0",
                      TALLY_ADMIN_TOKEN=secret("admin-token.txt"), TALLY_MFA_KEY=secret("mfa.key"))
    import app

    def serve(env, start):
        if env.get("HTTP_HOST") != HOST or env.get("REMOTE_ADDR") != "127.0.0.1":
            return app.response(start, "403 Forbidden", {"error": "Local test only"})
        env.pop("HTTP_X_REAL_IP", None)
        return app.application(env, start)

    with make_server("127.0.0.1", 8765, serve, handler_class=QuietHandler) as server:
        app.init()
        print("Synthetic pilot only: http://" + HOST, flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
