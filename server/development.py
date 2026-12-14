#!/usr/bin/env python3
"""Local HTTPS and private Codespaces development runtime. Not production."""
import os
import base64
import argparse
import ipaddress
import ssl
from contextlib import ExitStack
from datetime import datetime, timedelta, timezone
import re
import secrets
import sys
import tempfile
from pathlib import Path
from socketserver import ThreadingMixIn
from wsgiref.simple_server import WSGIServer, make_server


class DevelopmentServer(ThreadingMixIn, WSGIServer):
    """An idle browser connection must not block requests from another tab."""
    daemon_threads = True

    def finish_request(self, request, client_address):
        if isinstance(request, ssl.SSLSocket):
            try:
                request.do_handshake()
            except (ssl.SSLError, ConnectionError, TimeoutError):
                # A browser may reject the self-signed preview certificate.
                return
        super().finish_request(request, client_address)

    def get_request(self):
        client, address = super().get_request()
        client.settimeout(30)
        return client, address


ROOT = Path(__file__).resolve().parents[1]

def development_origin(env, port=8000):
    name = env.get("CODESPACE_NAME", "")
    domain = env.get("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN", "")
    if not name and not domain and env.get("CODESPACES") != "true":
        return f"https://localhost:{port}"
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name):
        raise ValueError("Open a GitHub Codespace first (CODESPACE_NAME is missing or invalid).")
    if not re.fullmatch(r"[a-z0-9]+(?:[.-][a-z0-9]+)+", domain):
        raise ValueError("GitHub Codespaces forwarding domain is missing or invalid.")
    return f"https://{name}-{port}.{domain}"

def codespaces_application(application, origin, port=8000):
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

def local_tls(folder):
    """Generate a short-lived, self-signed loopback-only TLS certificate."""
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID
    key = ec.generate_private_key(ec.SECP256R1())
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "localhost")])
    now = datetime.now(timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(subject).issuer_name(subject)
            .public_key(key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now - timedelta(minutes=5))
            .not_valid_after(now + timedelta(days=2))
            .add_extension(x509.SubjectAlternativeName([
                x509.DNSName("localhost"), x509.IPAddress(ipaddress.ip_address("127.0.0.1"))
            ]), critical=False)
            .sign(key, hashes.SHA256()))
    cert_file, key_file = Path(folder)/"localhost.pem", Path(folder)/"localhost-key.pem"
    cert_file.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    key_file.write_bytes(key.private_bytes(serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(cert_file, key_file)
    return context

def run_development_server(argv=None, *, build_assets=None):
    parser = argparse.ArgumentParser(description="Start Tallymint locally or in a private Codespace")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--temporary", action="store_true", help="Delete test records when the process stops")
    parser.add_argument("--asgi", action="store_true", help="Opt-in FastAPI/Uvicorn migration runtime (local only)")
    parser.add_argument("--reset-admin-password", action="store_true", help="Offline reset of persistent local administrator password (stop the server first)")
    args = parser.parse_args(argv)
    if not 1024 <= args.port <= 65535:
        parser.error("port must be between 1024 and 65535")
    try:
        origin = development_origin(os.environ, args.port)
    except ValueError as exc:
        raise SystemExit(str(exc))
    if args.asgi:
        if not origin.startswith("https://localhost:"):
            parser.error("--asgi is for local migration testing only")
        try:
            import uvicorn
            import fastapi
            import a2wsgi
        except ImportError:
            parser.error("Install optional dependencies: python -m pip install -r server/requirements-asgi.txt")
    # Parse and validate the command before generating assets. Password recovery
    # does not need the browser bundles, and --help exits in argparse.
    if build_assets is not None and not args.reset_admin_password:
        build_assets()
    # Isolate development from all production credentials and settings.
    for key in list(os.environ):
        if key.startswith(("TALLY_", "STRIPE_")):
            del os.environ[key]
    local = origin.startswith("https://localhost:")
    with ExitStack() as stack:
        scratch = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="tallymint-dev-")))
        disposable = args.temporary or not local
        if args.reset_admin_password and disposable:
            parser.error("Password recovery requires the persistent local database")
        data = scratch if disposable else ROOT/".tallymint-local"
        data.mkdir(parents=True, exist_ok=True)
        key_path = data/"mfa.key"
        if not key_path.exists():
            with key_path.open("xb") as stream:
                stream.write(secrets.token_bytes(32))
        os.environ["TALLY_MFA_KEY"] = base64.b64encode(key_path.read_bytes()).decode()
        password = secrets.token_urlsafe(24)
        os.environ.update(TALLY_ORIGIN=origin, TALLY_DB=str(data/"tallymint.sqlite3"),
                          TALLY_DATA=str(data), TALLY_ACCOUNT_V2="1",
                          TALLY_REQUIRE_EMAIL_VERIFICATION="1",
                          TALLY_ADMIN_TOKEN=password, TALLY_ENABLE_STRIPE="0")
        sys.path.insert(0, str(ROOT))
        from server import app
        app.PREVIEW_MAIL = True
        app.mail_ready = lambda: True
        app.send_email = lambda to, subject, body: print(
            "\n[TEST MAIL — NOT DELIVERED]\n" + subject + "\n" + body, flush=True)
        app.init()
        if args.reset_admin_password:
            import getpass
            with app.db() as conn:
                if app.admin_identity.enabled(conn):
                    print("Offline recovery removes all named administrators, invitations and their MFA settings.")
                    if input("Type RESET to continue: ") != "RESET":
                        raise SystemExit("Recovery cancelled.")
            new = getpass.getpass("New admin password (12–200 characters): ")
            if new != getpass.getpass("Confirm password: "):
                raise SystemExit("Passwords do not match.")
            try:
                app.reset_admin_password(new)
            except ValueError as exc:
                raise SystemExit(str(exc))
            print("Administrator password updated. Start normally with python main.py.")
            return
        with app.db() as conn:
            configured = bool(app.admin_credential(conn))
        application = app.application if local else codespaces_application(app.application, origin, args.port)
        context = local_tls(scratch) if local else None
        print("\nLocal HTTPS development — use this loopback URL only." if local else "\nPrivate Codespaces development — keep the forwarded port Private.", flush=True)
        if local:
            print("TLS certificate:", scratch/"localhost.pem", flush=True)
            print("Your browser may warn about the temporary self-signed certificate.", flush=True)
        print("Open exactly:", origin, flush=True)
        print("Admin:", origin + "/admin", flush=True)
        if configured:
            print("Administrator password: previously configured; not printed. Recovery: stop server, python main.py --reset-admin-password", flush=True)
        else:
            print("Temporary admin password:", password, flush=True)
            print("Set your permanent password in Admin > Security after login.", flush=True)
        print("Use fictional data. Test emails appear here.", flush=True)
        print("Database:", data/"tallymint.sqlite3", flush=True)
        print("Database resets on exit." if disposable else "Local records survive restart.", flush=True)
        if args.asgi:
            from server.asgi import create_asgi
            print("Tallymint ready.", flush=True)
            # Disable proxy header trust on loopback. Keep TLS and simulated
            # email/SQLite from the same isolated development configuration.
            uvicorn.run(create_asgi(application), host="127.0.0.1", port=args.port,
                        ssl_certfile=str(scratch/"localhost.pem"),
                        ssl_keyfile=str(scratch/"localhost-key.pem"),
                        proxy_headers=False, access_log=False)
            return
        with make_server("127.0.0.1", args.port, application, server_class=DevelopmentServer) as server:
            if context:
                server.socket = context.wrap_socket(server.socket, server_side=True, do_handshake_on_connect=False)
            print("Tallymint ready.", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass

if __name__ == "__main__":
    run_development_server()
