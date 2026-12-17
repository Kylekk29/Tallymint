import base64
import os
import secrets
import ssl
import unittest
from unittest.mock import patch

import app


class ProductionConfigTests(unittest.TestCase):
    def setUp(self):
        config = {
            "TALLY_PRODUCTION": "1",
            "TALLY_ADMIN_TOKEN": secrets.token_hex(32),
            "TALLY_MFA_KEY": base64.b64encode(secrets.token_bytes(32)).decode(),
            "TALLY_REQUIRE_EMAIL_VERIFICATION": "1",
            "TALLY_SMTP_HOST": "smtp.example.com",
            "TALLY_SMTP_FROM": "Tallymint <mail@example.com>",
        }
        env = patch.dict(os.environ, config, clear=True)
        origin = patch.object(app, "ORIGIN", "https://shop.example.com")
        env.start()
        origin.start()
        allowlist = patch.object(app, "ALLOWED_ORIGINS", app._allowed_origin_set())
        allowlist.start()
        self.addCleanup(allowlist.stop)
        self.addCleanup(env.stop)
        self.addCleanup(origin.stop)

    def test_web_config_and_offline_workers(self):
        app.validate_production_config()
        with patch.object(app, "ORIGIN", "https://shop.example.com:5555"):
            app.validate_production_config()
        for value in ("https://127.0.0.1", "https://localhost", "https://tallymint.shop",
                      "http://127.0.0.1:8000", "http://localhost:5555", "http://tallymint.shop"):
            with self.subTest(trusted_origin=value), patch.object(app, "ORIGIN", value):
                app.validate_production_config()
        with patch.dict(os.environ, {}, clear=True):
            app.validate_production_config()

    def test_unsafe_origin(self):
        for value in ("http://shop.example.com", "https://dev.localhost",
                      "http://localhost.evil.example", "https://user@shop.example.com",
                      "https://shop.example.com/api", "https://shop.example.com:65536",
                      "https://shop.example.com:443", "https://shop.example.com?key=x"):
            with self.subTest(value=value), patch.object(app, "ORIGIN", value):
                with self.assertRaisesRegex(ValueError, "TALLY_ORIGIN"):
                    app.validate_production_config()

    def test_extra_allowed_origins_are_validated(self):
        for value in ("https://tallymint.shop", "https://staging.example.com",
                      "http://localhost:5555", "http://127.0.0.1:8000",
                      "https://localhost:443", "http://tallymint.shop"):
            with self.subTest(value=value), patch.object(app,"ALLOWED_ORIGINS",frozenset({app.ORIGIN,value})):
                app.validate_production_config()
        for value in ("*","http://shop.example.com","https://dev.localhost","https://*.tallymint.shop","https://shop.example.com/path","https://shop.example.com:443","https://user@shop.example.com","http://localhost:65536","http://localhost.evil.example"):
            with self.subTest(value=value), patch.object(app,"ALLOWED_ORIGINS",frozenset({app.ORIGIN,value})):
                with self.assertRaisesRegex(ValueError,"TALLY_ALLOWED_ORIGINS"):
                    app.validate_production_config()
    def test_allowed_origin_env_adds_extra_exact_origins(self):
        with patch.dict(os.environ, {"TALLY_ALLOWED_ORIGINS":"https://staging.example.com"}):
            origins = app._allowed_origin_set()
        self.assertEqual(origins,{app.ORIGIN,"https://staging.example.com",*app.TRUSTED_ORIGINS})
    def test_reject_insecure_configuration_without_disclosing_values(self):
        for name, value in (
            ("TALLY_PRODUCTION", "yes"),
            ("TALLY_ADMIN_TOKEN", "replace-with-a-long-random-secret"),
            ("TALLY_ADMIN_TOKEN", "x" * 64),
            ("TALLY_MFA_KEY", "invalid!"),
            ("TALLY_MFA_KEY", base64.b64encode(b"short").decode()),
            ("TALLY_MFA_KEY", base64.b64encode(bytes.fromhex(os.environ["TALLY_ADMIN_TOKEN"])).decode()),
            ("TALLY_REQUIRE_EMAIL_VERIFICATION", "0"),
            ("TALLY_SMTP_HOST", ""),
            ("TALLY_SMTP_FROM", ""),
            ("TALLY_SMTP_REPLY_TO", "not-an-address"),
            ("TALLY_SMTP_PORT", "65536"),
            ("TALLY_SMTP_USER", "merchant@example.com"),
            ("TALLY_SMTP_STARTTLS", "0"),
        ):
            with self.subTest(name=name), patch.dict(os.environ, {name: value}):
                with self.assertRaises(ValueError) as error:
                    app.validate_production_config()
                if len(value) >= 8:
                    self.assertNotIn(value, str(error.exception))

    def test_smtp_checks_certificates_on_both_transports(self):
        for port, transport in (("465", "SMTP_SSL"), ("587", "SMTP")):
            with self.subTest(port=port), patch.dict(os.environ, TALLY_SMTP_PORT=port), \
                    patch.object(app.smtplib, transport) as client:
                app.validate_production_config()
                app.send_email("shop@example.com", "Verify", "Link")
                smtp = client.return_value.__enter__.return_value
                tls = client if port == "465" else smtp.starttls
                context = tls.call_args.kwargs["context"]
                self.assertTrue(context.check_hostname)
                self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
                smtp.send_message.assert_called_once()
                self.assertIsNone(smtp.send_message.call_args.args[0]["Reply-To"])

    def test_smtp_message_accepts_optional_reply_to(self):
        with patch.dict(os.environ, TALLY_SMTP_REPLY_TO="support@example.com",
                        TALLY_SMTP_USER="smtp-user", TALLY_SMTP_PASSWORD="app-test-password"), \
                patch.object(app.smtplib, "SMTP") as client:
            app.validate_production_config()
            app.send_email("shop@example.com", "Verify", "Link")
            smtp = client.return_value.__enter__.return_value
            smtp.login.assert_called_once_with("smtp-user", "app-test-password")
            msg = smtp.send_message.call_args.args[0]
            self.assertEqual(str(msg["Reply-To"]), "support@example.com")
            self.assertEqual(str(msg["To"]), "shop@example.com")

    def test_smtp_adds_html_alternative_when_supplied(self):
        with patch.dict(os.environ, TALLY_SMTP_PORT="587"), patch.object(app.smtplib, "SMTP") as client:
            app.validate_production_config()
            app.send_email("shop@example.com", "Verify", "Plain body", "<p>HTML body</p>")
            smtp = client.return_value.__enter__.return_value
            message = smtp.send_message.call_args.args[0]
            self.assertTrue(message.is_multipart())
            types = [part.get_content_type() for part in message.walk()]
            self.assertIn("text/plain", types)
            self.assertIn("text/html", types)
            html = next(part for part in message.walk() if part.get_content_type() == "text/html")
            self.assertIn("HTML body", html.get_content())
