import unittest
from preview import preview_origin

class PreviewTests(unittest.TestCase):
    def test_codespaces_origin(self):
        self.assertEqual(preview_origin({"CODESPACE_NAME":"test-123","GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN":"app.github.dev"}), "https://test-123-8000.app.github.dev")
    def test_missing_or_invalid_environment(self):
        for env in ({}, {"CODESPACE_NAME":"test","GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN":"https://evil.example/"}, {"CODESPACE_NAME":"test/other","GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN":"app.github.dev"}):
            with self.assertRaises(ValueError):
                preview_origin(env)
