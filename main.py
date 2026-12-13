#!/usr/bin/env python3
"""Cross-platform Tallymint development entry point."""
import os
import runpy
from pathlib import Path

def main():
    root = Path(__file__).resolve().parent
    os.chdir(root)
    runpy.run_path(str(root/"build.py"), run_name="__main__")
    from server.preview import main as serve
    serve()

if __name__ == "__main__":
    main()
