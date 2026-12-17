#!/usr/bin/env python3
"""Local HTTPS, private HTTP reverse-proxy and Codespaces development. Not production."""
import os
import base64
import argparse
import ipaddress
import ssl
from contextlib import ExitStack
from datetime import datetime, timedelta, timezone
import re
import secrets
import sqlite3
import sys
import tempfile
import time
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

def lan_origin(address, port):
    """Only explicitly selected RFC1918 IPv4 addresses may be LAN origins."""
    ip = ipaddress.IPv4Address(address)
    if not any(ip in ipaddress.IPv4Network(network) for network in
               ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")):
        raise ValueError("--lan-ip must be a private LAN IPv4 address")
    return f"https://{ip}:{port}"


def proxy_origin(value):
    """Validate an explicitly configured public HTTPS origin; never infer it from headers."""
    label = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
    match = re.fullmatch(rf"https://(?:{label}\.)+{label}(?::([1-9][0-9]{{0,4}}))?", value or "")
    if not match or (match[1] and (int(match[1]) > 65535 or match[1] == "443")):
        raise ValueError("--origin must be an exact lowercase HTTPS origin, e.g. https://test.example.com")
    return value


def local_tls(folder, lan_ip=None):
    """Generate a short-lived self-signed certificate for the selected development address."""
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID
    key = ec.generate_private_key(ec.SECP256R1())
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "localhost")])
    now = datetime.now(timezone.utc)
    names = [x509.DNSName("localhost"), x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]
    if lan_ip:
        names.append(x509.IPAddress(ipaddress.IPv4Address(lan_ip)))
    cert = (x509.CertificateBuilder().subject_name(subject).issuer_name(subject)
            .public_key(key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now - timedelta(minutes=5))
            .not_valid_after(now + timedelta(days=2))
            .add_extension(x509.SubjectAlternativeName(names), critical=False)
            .sign(key, hashes.SHA256()))
    cert_file, key_file = Path(folder)/"localhost.pem", Path(folder)/"localhost-key.pem"
    cert_file.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    key_file.write_bytes(key.private_bytes(serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(cert_file, key_file)
    return context

DEV_KEYS = ("TALLY_DEV_HOST", "TALLY_DEV_PORT", "TALLY_DEV_HTTP", "TALLY_DEV_ORIGIN")
SMTP_KEYS = ("TALLY_SMTP_HOST", "TALLY_SMTP_PORT", "TALLY_SMTP_STARTTLS",
             "TALLY_SMTP_USER", "TALLY_SMTP_PASSWORD", "TALLY_SMTP_FROM",
             "TALLY_SMTP_REPLY_TO", "TALLY_SUPPORT_EMAIL")


def development_settings(path, env):
    """Read only literal launcher settings; never import production secrets."""
    settings = {}
    if path.is_file():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            key, sep, value = line.strip().partition("=")
            key = key.strip()
            if not sep or key not in DEV_KEYS:
                continue
            value = value.strip()
            if value.startswith(("'", '"')):
                quote = value[0]
                end = value.find(quote, 1)
                if end < 0 or (value[end+1:].strip() and not value[end+1:].strip().startswith("#")):
                    raise ValueError(f"Invalid {key} in .env")
                value = value[1:end]
            else:
                value = value.split("#", 1)[0].strip()
            settings[key] = value
    settings.update({key: env[key] for key in DEV_KEYS if key in env})
    return settings


def development_smtp_settings(path):
    """Read only explicitly configured local SMTP keys from a root .env file.

    Local development stays in preview mode unless the project owner has put
    complete SMTP settings in the Git-ignored .env. No other production secret
    is imported by this helper.
    """
    values = {}
    if not path.is_file():
        return values
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        key, sep, value = raw.strip().partition("=")
        key = key.strip()
        if not sep or key not in SMTP_KEYS:
            continue
        value = value.strip()
        if value.startswith(("'", '"')):
            quote = value[0]
            end = value.find(quote, 1)
            value = value[1:end] if end >= 0 else value[1:]
        else:
            value = value.split("#", 1)[0].strip()
        values[key] = value
    return values


def backup_local_database(data):
    """Snapshot the persistent local SQLite DB into db/backups/<timestamp>/."""
    source = Path(data) / "tallymint.sqlite3"
    if not source.is_file():
        return None
    backups = Path(data) / "backups"
    backups.mkdir(mode=0o700, parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    folder = backups / stamp
    suffix = 1
    while folder.exists():
        folder = backups / f"{stamp}-{suffix}"
        suffix += 1
    folder.mkdir(mode=0o700, parents=False, exist_ok=False)
    target = folder / "tallymint.sqlite3"
    src = sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)
    dst = sqlite3.connect(target)
    try:
        src.backup(dst)
        if dst.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise RuntimeError("Local database backup integrity check failed")
    except Exception:
        dst.close()
        src.close()
        target.unlink(missing_ok=True)
        folder.rmdir()
        raise
    dst.close()
    src.close()
    return target


def default_proxy_settings(args, settings, env):
    """Default local startup to a private HTTP upstream; explicit modes win."""
    if args.plain_http and args.http is not None:
        raise ValueError("--plain-http cannot be combined with --http or --https")
    if args.http is None and (args.plain_http or args.lan_ip or args.reset_admin_password):
        args.http = False
    codespaces = (env.get("CODESPACES") == "true" or env.get("CODESPACE_NAME")
                  or env.get("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN"))
    settings = dict(settings)
    if (not codespaces and args.http is None and args.origin is None
            and "TALLY_DEV_HTTP" not in settings):
        settings["TALLY_DEV_HTTP"] = "1"
        settings.setdefault("TALLY_DEV_ORIGIN", "https://tallymint.shop")
    return settings


def apply_development_settings(args, settings):
    if args.port is None:
        args.port = int(settings.get("TALLY_DEV_PORT", "8000"))
    if args.host is None:
        args.host = settings.get("TALLY_DEV_HOST", "127.0.0.1")
    if args.host not in ("127.0.0.1", "0.0.0.0"):  # nosec B104 — validated explicit opt-in
        raise ValueError("TALLY_DEV_HOST must be 127.0.0.1 or 0.0.0.0")
    if args.http is None:
        flag = settings.get("TALLY_DEV_HTTP", "0")
        if flag not in ("0", "1"):
            raise ValueError("TALLY_DEV_HTTP must be 0 or 1")
        args.http = flag == "1"
    if args.origin is None and args.http:
        args.origin = settings.get("TALLY_DEV_ORIGIN")
    return args


def run_development_server(argv=None, *, build_assets=None):
    parser = argparse.ArgumentParser(description="Start Tallymint locally or in a private Codespace")
    parser.add_argument("--port", type=int, help="Override TALLY_DEV_PORT (default 8000)")
    parser.add_argument("--host", choices=("127.0.0.1", "0.0.0.0"),  # nosec B104 — explicit development-only opt-in
                        help="Listen on all IPv4 interfaces only when explicitly requested")
    transport = parser.add_mutually_exclusive_group()
    transport.add_argument("--http", dest="http", action="store_true", default=None, help="HTTP upstream for Nginx (default local startup without transport settings)")
    transport.add_argument("--https", dest="http", action="store_false", default=None, help="Override TALLY_DEV_HTTP with local HTTPS")
    parser.add_argument("--plain-http", action="store_true", help="Local/LAN development directly over HTTP (no TLS; dev-only cookies, fictional data)")
    parser.add_argument("--origin", help="Exact external HTTPS origin (required with --http)")
    parser.add_argument("--lan-ip", help="Private IPv4 address used by the phone/browser for HTTPS and exact Origin checks")
    parser.add_argument("--temporary", action="store_true", help="Delete test records when the process stops")
    parser.add_argument("--experience-v2", action="store_true", help="Enable experimental handoff and public catalogue in a disposable test store")
    parser.add_argument("--reset-admin-password", action="store_true", help="Offline reset of persistent local administrator password (stop the server first)")
    args = parser.parse_args(argv)
    if os.environ.get("TALLY_PRODUCTION", "0") != "0":
        parser.error("Development launcher cannot run with TALLY_PRODUCTION enabled")
    try:
        settings = {} if args.reset_admin_password else development_settings(ROOT/".env", os.environ)
        settings = default_proxy_settings(args, settings, os.environ)
        apply_development_settings(args, settings)
    except (OSError, UnicodeError, ValueError) as exc:
        parser.error(str(exc))
    if not 1024 <= args.port <= 65535:
        parser.error("port must be between 1024 and 65535")
    if args.plain_http:
        if args.http is True or args.origin is not None:
            parser.error("--plain-http cannot be combined with --http, --https or --origin")
        if args.reset_admin_password:
            parser.error("--plain-http cannot be combined with password recovery")
        if os.environ.get("CODESPACES") == "true" or os.environ.get("CODESPACE_NAME") or os.environ.get("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN"):
            parser.error("--plain-http is only for local development")
        origin = f"http://localhost:{args.port}"
        local = True
    else:
        try:
            origin = development_origin(os.environ, args.port)
        except ValueError as exc:
            raise SystemExit(str(exc))
        local = origin.startswith("https://localhost:")
    if args.http:
        if not local or args.lan_ip or args.reset_admin_password:
            parser.error("--http is for local reverse-proxy startup only; do not combine with --lan-ip or password recovery")
        try:
            origin = proxy_origin(args.origin)
        except ValueError as exc:
            parser.error(str(exc))
    elif args.origin is not None:
        parser.error("--origin requires --http")
    if args.lan_ip:
        if not local or args.host == "127.0.0.1" or args.reset_admin_password:
            parser.error("--lan-ip requires local --host 0.0.0.0 and normal startup")
        try:
            origin = lan_origin(args.lan_ip, args.port)
            if args.plain_http:
                origin = "http://" + origin.removeprefix("https://")
        except ValueError as exc:
            parser.error(str(exc))
    # Parse and validate the command before generating assets. Password recovery
    # does not need the browser bundles, and --help exits in argparse.
    if build_assets is not None and not args.reset_admin_password:
        build_assets()
    # Isolate development from all production credentials and settings.
    for key in list(os.environ):
        if key.startswith(("TALLY_", "STRIPE_")):
            del os.environ[key]
    with ExitStack() as stack:
        scratch = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="tallymint-dev-")))
        disposable = args.temporary or not local or args.experience_v2
        if args.reset_admin_password and disposable:
            parser.error("Password recovery requires the persistent local database")
        data = scratch / "db" if disposable else ROOT / "db"
        data.mkdir(parents=True, exist_ok=True)
        if not disposable:
            local_backup = backup_local_database(data)
            if local_backup is not None:
                print("Local database backup:", local_backup, flush=True)
        key_path = data/"mfa.key"
        if not key_path.exists():
            with key_path.open("xb") as stream:
                stream.write(secrets.token_bytes(32))
        os.environ["TALLY_MFA_KEY"] = base64.b64encode(key_path.read_bytes()).decode()
        password = secrets.token_urlsafe(24)
        os.environ.update(TALLY_ORIGIN=origin, TALLY_DB=str(data/"tallymint.sqlite3"),
                          TALLY_DATA=str(data), TALLY_ACCOUNT_V2="1",TALLY_OPEN_SIGNUP="1",
                          TALLY_REQUIRE_EMAIL_VERIFICATION="1", TALLY_CUSTOMERS="1",
                          TALLY_ADMIN_TOKEN=password, TALLY_ENABLE_STRIPE="0")
        smtp = development_smtp_settings(ROOT/".env")
        smtp_ready = bool(smtp.get("TALLY_SMTP_HOST") and smtp.get("TALLY_SMTP_FROM")
                          and (not smtp.get("TALLY_SMTP_USER") or smtp.get("TALLY_SMTP_PASSWORD")))
        if smtp_ready:
            os.environ.update(smtp)
        if args.experience_v2:
            os.environ.update(TALLY_V2_HANDOFF="1", TALLY_V2_CATALOGUE="1")
        if args.plain_http:
            os.environ["TALLY_DEV_INSECURE_HTTP"] = "1"
        sys.path.insert(0, str(ROOT))
        from server import app
        def local_email(to, subject, body, html_body=None):
            print("\n[LOCAL EMAIL PREVIEW — NOT SENT]\nTo: " + to + "\n" + subject + "\n" + body, flush=True)
        if smtp_ready:
            print("Email delivery: SMTP configured in .env (real account emails may be sent).", flush=True)
        else:
            app.mail_ready = lambda: True
            app.send_email = local_email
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
        context = local_tls(scratch, args.lan_ip) if local and not args.http and not args.plain_http else None
        if args.plain_http:
            print("\nWARNING: direct HTTP development mode: no TLS and development cookies are not Secure.", flush=True)
            print("Use a trusted local network and fictional data only. Production/Compose remain HTTPS with Secure cookies.", flush=True)
        if args.http:
            print(f"\nHTTP upstream: http://{args.host}:{args.port} — behind HTTPS Nginx only.", flush=True)
            print("Restrict upstream access to the trusted proxy. External HTTPS Origin and Secure cookies remain required.", flush=True)
        elif not args.plain_http:
            print("\nLocal HTTPS development — use the exact URL below." if local else "\nPrivate Codespaces development — keep the forwarded port Private.", flush=True)
        if args.host != "127.0.0.1":
            print("WARNING: listening on all IPv4 interfaces. Trusted test network only; never expose to the public Internet.", flush=True)
            if local and not args.lan_ip and not args.http:
                print("For phone access restart with --lan-ip YOUR_PRIVATE_IP; Origin remains localhost until then.", flush=True)
        if context:
            print("TLS certificate:", scratch/"localhost.pem", flush=True)
            print("Your browser may warn about the temporary self-signed certificate.", flush=True)
        print("Open exactly:", origin, flush=True)
        print("Admin:", origin + "/admin", flush=True)
        if configured:
            print("Administrator password: previously configured; not printed. Recovery: stop server, python main.py --reset-admin-password", flush=True)
        else:
            print("Temporary admin password:", password, flush=True)
            print("Set your permanent password in Admin > Security after login.", flush=True)
        print("Use fictional data. Local emails appear here.", flush=True)
        print("Database:", data/"tallymint.sqlite3", flush=True)
        print("Database resets on exit." if disposable else "Local records survive restart.", flush=True)
        with make_server(args.host, args.port, application, server_class=DevelopmentServer) as server:
            if context:
                server.socket = context.wrap_socket(server.socket, server_side=True, do_handshake_on_connect=False)
            print("Tallymint ready.", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass

if __name__ == "__main__":
    run_development_server()
