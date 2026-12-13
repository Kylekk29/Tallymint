#!/usr/bin/env python3
"""Restore a Tallymint encrypted backup. Stop the app container before running."""
import os,sys,tarfile,tempfile,base64,shutil
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
MAGIC=b"TALLYBK1";AAD=b"TallymintBackupV1"
def main():
 if len(sys.argv)!=2:raise SystemExit("usage: python server/restore.py /data/backups/file.tar.gz.enc")
 key=base64.b64decode(os.environ["TALLY_BACKUP_KEY"],validate=True)
 if len(key)!=32:raise SystemExit("TALLY_BACKUP_KEY must be 32 bytes")
 src=Path(sys.argv[1]);raw=src.read_bytes()
 if not raw.startswith(MAGIC) or len(raw)<36:raise SystemExit("Invalid backup file")
 archive=AESGCM(key).decrypt(raw[8:20],raw[20:],AAD)
 data=Path(os.environ.get("TALLY_DATA","/data"));db=Path(os.environ.get("TALLY_DB","/data/tallymint.sqlite3"))
 with tempfile.TemporaryDirectory() as tmp:
  p=Path(tmp)/"backup.tar.gz";p.write_bytes(archive);out=Path(tmp)/"extract";out.mkdir()
  with tarfile.open(p,"r:gz") as t:
   for member in t.getmembers():
    dest=(out/member.name).resolve()
    if out.resolve() not in dest.parents and dest!=out.resolve():raise SystemExit("Unsafe archive path")
   t.extractall(out,filter="data")
  restored=out/"tallymint.sqlite3"
  if not restored.is_file():raise SystemExit("Database missing in backup")
  db.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(restored,db)
  images=out/"images"
  if images.is_dir():
   target=data/"images"
   if target.exists():shutil.rmtree(target)
   shutil.copytree(images,target)
 print("Restore completed. Restart the Tallymint app and verify the shop.")
if __name__=="__main__":main()
