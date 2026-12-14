#!/usr/bin/env python3
"""Canonical local development command: python main.py."""
from build_frontend import build_frontend
from server.development import run_development_server


def main():
    run_development_server(build_assets=build_frontend)


if __name__ == "__main__":
    main()
