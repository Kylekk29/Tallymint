import os
import unittest
import tempfile
import ssl
from pathlib import Path
from argparse import Namespace
from development import development_origin, codespaces_application, local_tls, lan_origin, proxy_origin, development_settings, development_smtp_settings, backup_local_database, default_proxy_settings, apply_development_settings, run_development_server
from unittest.mock import Mock, patch
from contextlib import redirect_stdout
from io import StringIO

class DevelopmentTests(unittest.TestCase):
    def test_development_launcher_rejects_production_before_build(self):
        build_assets = Mock()
        with patch.dict(os.environ, {"TALLY_PRODUCTION": "1"}):
            with self.assertRaises(SystemExit):
                run_development_server([], build_assets=build_assets)
        build_assets.assert_not_called()

    def test_codespaces_origin(self):
        self.assertEqual(development_origin({"CODESPACE_NAME":"test-123","GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN":"app.github.dev"}), "https://test-123-8000.app.github.dev")
    def test_missing_or_invalid_environment(self):
        for env in ({"CODESPACES":"true"}, {"CODESPACE_NAME":"test","GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN":"https://evil.example/"}, {"CODESPACE_NAME":"test/other","GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN":"app.github.dev"}):
            with self.assertRaises(ValueError):
                development_origin(env)

    def test_proxy_origin_rewrite_only_for_same_origin_json(self):
        origin = "https://example-8000.app.github.dev"
        def capture(environ, start):
            return environ.get("HTTP_ORIGIN")
        wrapped = codespaces_application(capture, origin)
        for local in ("http://localhost:8000", "http://127.0.0.1:8000"):
            e = {"HTTP_ORIGIN":local,"HTTP_SEC_FETCH_SITE":"same-origin","CONTENT_TYPE":"application/json","REQUEST_METHOD":"POST"}
            self.assertEqual(wrapped(e,None),origin)
            self.assertEqual(e["HTTP_ORIGIN"],local)
            for site in ("cross-site","same-site","none",""):
                self.assertEqual(wrapped(dict(e,HTTP_SEC_FETCH_SITE=site),None),local)
            self.assertEqual(wrapped(dict(e,CONTENT_TYPE="application/x-www-form-urlencoded"),None),local)
            self.assertEqual(wrapped(dict(e,HTTP_ORIGIN="https://other.example"),None),"https://other.example")
        self.assertEqual(wrapped({"HTTP_ORIGIN":origin},None),origin)
        self.assertIsNone(wrapped({},None))

    def test_local_origin_and_certificate(self):
        self.assertEqual(development_origin({}), "https://localhost:8000")
        self.assertEqual(development_origin({}, 8443), "https://localhost:8443")
        with tempfile.TemporaryDirectory() as tmp:
            context = local_tls(tmp)
            self.assertEqual(context.minimum_version, ssl.TLSVersion.TLSv1_2)

    def test_lan_origin_and_certificate(self):
        from pathlib import Path
        from cryptography import x509
        import ipaddress
        self.assertEqual(lan_origin("192.168.1.20", 8000), "https://192.168.1.20:8000")
        for address in ("0.0.0.0", "127.0.0.1", "8.8.8.8", "169.254.1.2", "example.com"):  # nosec B104 — invalid LAN address test, no socket bind
            with self.assertRaises(ValueError):
                lan_origin(address, 8000)
        with tempfile.TemporaryDirectory() as tmp:
            local_tls(tmp, "192.168.1.20")
            cert = x509.load_pem_x509_certificate((Path(tmp)/"localhost.pem").read_bytes())
            names = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
            self.assertIn(ipaddress.ip_address("192.168.1.20"), names.get_values_for_type(x509.IPAddress))

    def test_dotenv_launcher_settings_and_precedence(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/".env"
            path.write_text('TALLY_DEV_HOST=0.0.0.0\nTALLY_DEV_PORT=8000 # test\nTALLY_DEV_HTTP=1\nTALLY_DEV_ORIGIN="https://test.example.com"\nTALLY_ADMIN_TOKEN=ignored\n', encoding="utf-8")  # nosec B104 — fixture only
            config = development_settings(path, {"TALLY_DEV_PORT": "8443"})
            self.assertNotIn("TALLY_ADMIN_TOKEN", config)
            args = apply_development_settings(Namespace(host=None,port=None,http=None,origin=None), config)
            self.assertEqual((args.host,args.port,args.http,args.origin),("0.0.0.0",8443,True,"https://test.example.com"))  # nosec B104 — assertion only
            args = apply_development_settings(Namespace(host="127.0.0.1",port=9000,http=False,origin=None), config)
            self.assertEqual((args.host,args.port,args.http,args.origin),("127.0.0.1",9000,False,None))
            self.assertEqual(development_settings(Path(tmp)/"missing", {}), {})
            with self.assertRaises(ValueError):
                apply_development_settings(Namespace(host=None,port=None,http=None,origin=None), {"TALLY_DEV_HTTP":"yes"})

    def test_dotenv_smtp_settings_are_limited_to_explicit_mail_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / ".env"
            path.write_text(
                'TALLY_SMTP_HOST=smtp.example.test\nTALLY_SMTP_FROM="Tallymint <mail@example.test>"\n'
                'TALLY_SMTP_USER=fixture-user\nTALLY_SMTP_PASSWORD=fixture-pass\n'
                'TALLY_ADMIN_TOKEN=must-not-be-imported\n',
                encoding="utf-8",
            )
            values = development_smtp_settings(path)
        self.assertEqual(values["TALLY_SMTP_HOST"], "smtp.example.test")
        self.assertEqual(values["TALLY_SMTP_FROM"], "Tallymint <mail@example.test>")
        self.assertEqual(values["TALLY_SMTP_USER"], "fixture-user")
        self.assertNotIn("TALLY_ADMIN_TOKEN", values)

    def test_local_database_backup_uses_timestamp_folder_and_keeps_a_valid_snapshot(self):
        import sqlite3
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp) / "db"
            data.mkdir()
            source = sqlite3.connect(data / "tallymint.sqlite3")
            source.execute("CREATE TABLE sample(value TEXT)")
            source.execute("INSERT INTO sample VALUES('kept')")
            source.commit()
            source.close()
            first = backup_local_database(data)
            second = backup_local_database(data)
            self.assertIsNotNone(first)
            self.assertIsNotNone(second)
            self.assertNotEqual(first.parent, second.parent)
            self.assertRegex(first.parent.name, r"^\d{8}-\d{6}(?:-\d+)?$")
            self.assertEqual(first.parent.parent, data / "backups")
            snap = sqlite3.connect(first)
            try:
                self.assertEqual(snap.execute("SELECT value FROM sample").fetchall(), [("kept",)])
                self.assertEqual(snap.execute("PRAGMA integrity_check").fetchall(), [("ok",)])
            finally:
                snap.close()

    def test_default_proxy_and_explicit_mode_precedence(self):
        def resolve(settings=None, env=None, **overrides):
            values = dict(host=None, port=None, http=None, origin=None,
                          plain_http=False, lan_ip=None, reset_admin_password=False)
            values.update(overrides)
            args = Namespace(**values)
            return apply_development_settings(args, default_proxy_settings(args, settings or {}, env or {}))

        default = resolve()
        self.assertEqual((default.host, default.port, default.http, default.origin),
                         ("127.0.0.1", 8000, True, "https://tallymint.shop"))
        custom = resolve({"TALLY_DEV_ORIGIN": "https://test.example.com", "TALLY_DEV_PORT": "9000"})
        self.assertEqual((custom.port, custom.http, custom.origin), (9000, True, "https://test.example.com"))
        self.assertFalse(resolve(http=False).http)
        self.assertFalse(resolve({"TALLY_DEV_HTTP": "0"}).http)
        self.assertFalse(resolve(env={"CODESPACES": "true"}).http)
        self.assertIsNone(resolve(http=True).origin)
        self.assertFalse(resolve(origin="https://test.example.com").http)
        configured = {"TALLY_DEV_HTTP": "1", "TALLY_DEV_ORIGIN": "https://test.example.com"}
        direct = resolve(configured, plain_http=True)
        self.assertFalse(direct.http)
        self.assertIsNone(direct.origin)
        self.assertFalse(resolve(configured, lan_ip="192.168.1.20").http)
        self.assertFalse(resolve(configured, reset_admin_password=True).http)
        for flag in (True, False):
            with self.assertRaises(ValueError):
                resolve(plain_http=True, http=flag)
        with self.assertRaises(ValueError):
            resolve({"TALLY_DEV_HTTP": "invalid"})

    def test_proxy_origin_validation(self):
        self.assertEqual(proxy_origin("https://test.example.com"), "https://test.example.com")
        self.assertEqual(proxy_origin("https://test.example.com:8443"), "https://test.example.com:8443")
        for value in (None, "http://test.example.com", "https://test.example.com/",
                      "https://test.example.com:443", "https://test.example.com:99999",
                      "https://test.example.com/path", "https://test.example.com?x=1",
                      "https://user@test.example.com", "https://Test.example.com"):
            with self.assertRaises(ValueError):
                proxy_origin(value)

    def test_invalid_http_options_do_not_build(self):
        builder = Mock()
        for args in (["--http"], ["--origin", "https://test.example.com"],
                     ["--http", "--origin", "http://test.example.com"],
                     ["--http", "--origin", "https://test.example.com", "--reset-admin-password"]):
            with self.assertRaises(SystemExit) as exc:
                run_development_server(args, build_assets=builder)
            self.assertEqual(exc.exception.code, 2)
        for args in (["--plain-http", "--origin", "https://test.example.com"],
                     ["--plain-http", "--http", "--origin", "https://test.example.com"],
                     ["--plain-http", "--reset-admin-password"],
                     ["--plain-http", "--lan-ip", "192.168.1.20"]):
            with self.assertRaises(SystemExit) as exc:
                run_development_server(args, build_assets=builder)
            self.assertEqual(exc.exception.code, 2, args)
        builder.assert_not_called()

    def test_help_and_invalid_port_do_not_build(self):
        builder = Mock()
        for args, code in ((["--help"], 0), (["--port", "1"], 2), (["--lan-ip", "192.168.1.20"], 2), (["--host", "0.0.0.0", "--lan-ip", "8.8.8.8"], 2)):  # nosec B104 — invalid public IP argument test
            with redirect_stdout(StringIO()), self.assertRaises(SystemExit) as exc:
                run_development_server(args, build_assets=builder)
            self.assertEqual(exc.exception.code, code)
        builder.assert_not_called()

    def test_legacy_import_aliases(self):
        import preview
        self.assertIs(preview.main, run_development_server)
        self.assertIs(preview.preview_origin, development_origin)
        self.assertIs(preview.preview_application, codespaces_application)
