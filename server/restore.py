#!/usr/bin/env python3
"""Verify or restore an encrypted backup. Stop all writers before restoring."""
import argparse,os,tarfile,tempfile,shutil,sqlite3,secrets
from contextlib import closing
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
if __package__:
 from .backup import AAD,MAGIC,backup_key,image_mime,image_references,verify_archive
else:
 from backup import AAD,MAGIC,backup_key,image_mime,image_references,verify_archive
def main():
 if "TALLY_POSTGRES_DSN" in os.environ or os.environ.get("TALLY_POSTGRES_EXPERIMENTAL")=="1":raise RuntimeError("SQLite restore is disabled in PostgreSQL mode")
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument("archive",type=Path)
 parser.add_argument("--verify-only",action="store_true",help="check the archive without writing to the target database or image stores")
 args=parser.parse_args()
 key=backup_key();raw=args.archive.read_bytes()
 if not raw.startswith(MAGIC) or len(raw)<36:raise SystemExit("Invalid backup file")
 archive=AESGCM(key).decrypt(raw[8:20],raw[20:],AAD)
 data=Path(os.environ.get("TALLY_DATA","/data"));db=Path(os.environ.get("TALLY_DB","/data/tallymint.sqlite3"))
 with tempfile.TemporaryDirectory() as tmp:
  p=Path(tmp)/"backup.tar.gz";p.write_bytes(archive);out=Path(tmp)/"extract";out.mkdir()
  with tarfile.open(p,"r:gz") as t:
   archived=verify_archive(t)
   t.extractall(out,filter="data")
  restored=out/"tallymint.sqlite3"
  if not restored.is_file():raise SystemExit("Database missing in backup")
  # Validate and sanitize the extracted database before changing live data.
  remote=out/"s3-images"
  bucket=os.environ.get("TALLY_S3_BUCKET","")
  if remote.is_dir() and not bucket:raise SystemExit("Backup contains cloud images; set TALLY_S3_BUCKET before verifying or restoring")
  with closing(sqlite3.connect(restored)) as check, check:
   tables={row[0] for row in check.execute("SELECT name FROM sqlite_master WHERE type='table'")}
   if not tables or check.execute("PRAGMA integrity_check").fetchall()!=[("ok",)]:raise SystemExit("Backup database is missing its schema or failed integrity check")
   if not image_references(check,bool(bucket))<=archived:raise ValueError("Missing managed image in backup")
   if "billing_proofs" in tables:
    import hashlib
    for row in check.execute("SELECT request_id,shop_id,sha256,size FROM billing_proofs"):
     proof=out/"billing-proofs"/row[1]/(row[0]+".bin")
     if not proof.is_file() or proof.stat().st_size!=row[3] or hashlib.sha256(proof.read_bytes()).hexdigest()!=row[2]:
      raise ValueError("Missing or corrupt billing proof in backup")
   if args.verify_only:
    print("Backup verified. The target database and image stores were not changed.")
    return
   if "staff_sessions" in tables:check.execute("DELETE FROM staff_sessions")
   if "staff_accounts" in tables:check.execute("UPDATE staff_accounts SET paused=1")
   if "sessions" in tables:check.execute("DELETE FROM sessions")
   if "admin_links" in tables:check.execute("DELETE FROM admin_links")
   if "admin_accounts" in tables:check.execute("DELETE FROM admin_accounts")
   if "pending_factors" in tables:check.execute("DELETE FROM pending_factors")
   if "recovery_codes" in tables:check.execute("DELETE FROM recovery_codes")
   if "admin_sessions" in tables:check.execute("DELETE FROM admin_sessions")
   if "admin_credentials" in tables:check.execute("DELETE FROM admin_credentials")
   if "email_tokens" in tables:check.execute("DELETE FROM email_tokens")
   # Never reinstate opt-ins withdrawn after the snapshot.
   if "email_preferences" in tables:check.execute("DELETE FROM email_preferences")
  images=out/"images";live=data/"images"
  proofs=out/"billing-proofs";live_proofs=data/"billing_proofs"
  if live_proofs.is_symlink() or live_proofs.resolve() in db.resolve().parents or (live_proofs.exists() and not live_proofs.is_dir()):raise ValueError("Unsafe live billing proof directory")
  if live.is_symlink() or live.resolve() in db.resolve().parents or (live.exists() and not live.is_dir()):raise ValueError("Unsafe live image directory")
  if remote.is_dir():
   import boto3
   client=boto3.client("s3",endpoint_url=os.environ.get("TALLY_S3_ENDPOINT") or None,region_name=os.environ.get("TALLY_S3_REGION","auto"),aws_access_key_id=os.environ.get("TALLY_S3_ACCESS_KEY"),aws_secret_access_key=os.environ.get("TALLY_S3_SECRET_KEY"))
   for file in remote.rglob("*"):
    if not file.is_file():continue
    raw=file.read_bytes();mime=image_mime(raw)
    client.put_object(Bucket=bucket,Key=file.relative_to(remote).as_posix(),Body=raw,ContentType=mime,CacheControl="private, max-age=86400, immutable")
  # Use SQLite's backup API instead of replacing a file underneath stale WAL sidecars.
  # App and backup writer must remain stopped throughout recovery.
  db.parent.mkdir(parents=True,exist_ok=True)
  data.mkdir(parents=True,exist_ok=True)
  with tempfile.TemporaryDirectory(dir=data) as staging:
   pending=Path(staging)/"new";old=data/(".previous-images-"+secrets.token_hex(12))
   if images.is_dir():shutil.copytree(images,pending)
   if live.exists():live.rename(old)
   try:
    if pending.exists():pending.rename(live)
    with closing(sqlite3.connect(restored)) as source,closing(sqlite3.connect(db,timeout=20)) as target:
     source.backup(target)
   except BaseException:
    if live.exists():live.rename(pending)
    if old.exists():old.rename(live)
    raise
   if old.exists():shutil.rmtree(old)
  with tempfile.TemporaryDirectory(dir=data) as staging:
   pending=Path(staging)/"proofs";old=data/(".previous-billing-proofs-"+secrets.token_hex(12))
   if proofs.is_dir():shutil.copytree(proofs,pending)
   if live_proofs.exists():live_proofs.rename(old)
   try:
    if pending.exists():pending.rename(live_proofs)
   except BaseException:
    if live_proofs.exists():live_proofs.rename(pending)
    if old.exists():old.rename(live_proofs)
    raise
   if old.exists():shutil.rmtree(old)
 print("Restore completed. All sessions and verification links were invalidated. Restart the Tallymint app and verify the shop.")
if __name__=="__main__":main()
