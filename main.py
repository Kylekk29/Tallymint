#!/usr/bin/env python3
"""Canonical local development command: python main.py."""
import os
import sys
from pathlib import Path

from build_frontend import build_frontend
from server.development import development_settings, run_development_server


def main():
    args = list(sys.argv[1:])
    explicit = {"--http", "--https", "--plain-http", "--origin", "--lan-ip",
                "--reset-admin-password", "--help", "-h"}
    has_mode = any(arg in explicit or arg.startswith(("--origin=", "--lan-ip=")) for arg in args)
    env_mode = (
        os.environ.get("TALLY_DEV_HTTP") in ("0", "1")
        or bool(os.environ.get("TALLY_DEV_ORIGIN"))
        or bool(os.environ.get("CODESPACES"))
        or bool(os.environ.get("CODESPACE_NAME"))
        or bool(os.environ.get("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN"))
    )
    try:
        file_settings = development_settings(Path(__file__).resolve().parent / ".env", os.environ)
    except (OSError, UnicodeError, ValueError):
        file_settings = {}
    file_mode = "TALLY_DEV_HTTP" in file_settings or "TALLY_DEV_ORIGIN" in file_settings
    # Local development is direct HTTP unless a transport, proxy, Codespaces
    # or .env preference is explicitly configured. Production TLS is
    # terminated by Nginx; this launcher never replaces that deployment.
    if not has_mode and not env_mode and not file_mode:
        args.insert(0, "--plain-http")
    run_development_server(args, build_assets=build_frontend)


if __name__ == "__main__":
    main()
