import unittest
import tempfile
import ssl
from preview import preview_origin, preview_application, local_tls

class PreviewTests(unittest.TestCase):
    def test_codespaces_origin(self):
        self.assertEqual(preview_origin({"CODESPACE_NAME":"test-123","GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN":"app.github.dev"}), "https://test-123-8000.app.github.dev")
    def test_missing_or_invalid_environment(self):
        for env in ({"CODESPACES":"true"}, {"CODESPACE_NAME":"test","GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN":"https://evil.example/"}, {"CODESPACE_NAME":"test/other","GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN":"app.github.dev"}):
            with self.assertRaises(ValueError):
                preview_origin(env)

    def test_proxy_origin_rewrite_only_for_same_origin_json(self):
        origin = "https://example-8000.app.github.dev"
        def capture(environ, start):
            return environ.get("HTTP_ORIGIN")
        wrapped = preview_application(capture, origin)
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
        self.assertEqual(preview_origin({}), "https://localhost:8000")
        self.assertEqual(preview_origin({}, 8443), "https://localhost:8443")
        with tempfile.TemporaryDirectory() as tmp:
            context = local_tls(tmp)
            self.assertEqual(context.minimum_version, ssl.TLSVersion.TLSv1_2)
