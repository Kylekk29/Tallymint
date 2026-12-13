"""Import-time configuration shared by the Tallymint backend modules."""

import os
import re
from pathlib import Path

DB = os.environ.get("TALLY_DB", "data/tallymint.sqlite3")
DATA = Path(os.environ.get("TALLY_DATA", "data"))
WEB = Path(__file__).resolve().parent.parent / "web"
ORIGIN = os.environ.get("TALLY_ORIGIN", "").rstrip("/")
USER = re.compile(r"^[a-z0-9_.-]{3,40}$")
EMAIL = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,255}\.[^@\s]{2,}$")
HASH = re.compile(r"^[a-f0-9]{64}$")
COOKIE = "__Host-tallymint"
PLANS = ("starter", "pro", "business")
DOCUMENT_LIMITS = {
    "free": 4 * 1024 * 1024,
    "trial": 4 * 1024 * 1024,
    "starter": 16 * 1024 * 1024,
    "pro": 32 * 1024 * 1024,
    "business": 90 * 1024 * 1024,
}
