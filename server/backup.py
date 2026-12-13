#!/usr/bin/env python3
"""Create a consistent SQLite online backup. Store output off-server and encrypt it."""
import os,sqlite3,sys,time
src=os.environ.get("TALLY_DB","/data/tallymint.sqlite3")
dst=sys.argv[1] if len(sys.argv)>1 else f"/data/backups/tallymint-{time.strftime('%Y%m%d-%H%M%S')}.sqlite3"
os.makedirs(os.path.dirname(dst),exist_ok=True);a=sqlite3.connect(src);b=sqlite3.connect(dst)
try:a.backup(b)
finally:b.close();a.close()
print(dst)
