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
  remote=out/"s3-images"
  if remote.is_dir():
   bucket=os.environ.get("TALLY_S3_BUCKET","")
   if not bucket:raise SystemExit("Backup contains cloud images; set TALLY_S3_BUCKET and credentials before restore")
   import boto3
   client=boto3.client("s3",endpoint_url=os.environ.get("TALLY_S3_ENDPOINT") or None,region_name=os.environ.get("TALLY_S3_REGION","auto"),aws_access_key_id=os.environ.get("TALLY_S3_ACCESS_KEY"),aws_secret_access_key=os.environ.get("TALLY_S3_SECRET_KEY"))
   for file in remote.rglob("*"):
    if not file.is_file():continue
    raw=file.read_bytes();mime="image/jpeg" if raw.startswith(b"\\xff\\xd8\\xff") else "image/png" if raw.startswith(b"\\x89PNG\\r\\n\\x1a\\n") else "image/webp" if raw.startswith(b"RIFF") and raw[8:12]==b"WEBP" else None
    if not mime:raise SystemExit("Unsupported image in S3 backup: "+file.name)
    client.put_object(Bucket=bucket,Key=file.relative_to(remote).as_posix(),Body=raw,ContentType=mime,CacheControl="private, max-age=86400, immutable")
 print("Restore completed. Restart the Tallymint app and verify the shop.")
if __name__=="__main__":main()
