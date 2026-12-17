#!/usr/bin/env python3
"""Verify or restore an encrypted backup. Stop all writers before restoring."""
import argparse,os,tarfile,tempfile,shutil,sqlite3,json
from contextlib import closing
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
if __package__:
 from . import deletion_journal
 from .backup import AAD,MAGIC,atomic_write,backup_key,image_mime,image_references,verify_archive
else:
 import deletion_journal
 from backup import AAD,MAGIC,atomic_write,backup_key,image_mime,image_references,verify_archive
def copy_database(source, target):
 with closing(sqlite3.connect(source,timeout=20)) as src, closing(sqlite3.connect(target,timeout=20)) as dst:
  src.backup(dst)


def recover_local(data, db):
 stage=data/".restore-local"
 manifest=stage/"rollback.json"
 if not manifest.is_file():
  return False
 state=json.loads(manifest.read_text())
 if state["db"]!=str(db.resolve()):
  raise ValueError("Interrupted restore belongs to a different database path")
 for name in ("images","billing_proofs"):
  live=data/name
  previous=stage/("previous-"+name)
  if previous.exists():
   if live.exists():shutil.rmtree(live)
   previous.rename(live)
  elif not state[name] and live.exists():
   shutil.rmtree(live)
 if state["had_db"]:
  copy_database(stage/"previous.sqlite3",db)
 else:
  for suffix in ("-wal","-shm","-journal",""):
   Path(str(db)+suffix).unlink(missing_ok=True)
 manifest.unlink()
 shutil.rmtree(stage)
 return True


def activate_local(data, db, restored, images, proofs):
 db.parent.mkdir(parents=True,exist_ok=True)
 data.mkdir(parents=True,exist_ok=True)
 stage=data/".restore-local"
 stage.mkdir(mode=0o700)
 manifest=stage/"rollback.json"
 try:
  state={"db":str(db.resolve()),"had_db":db.exists()}
  for name,source in (("images",images),("billing_proofs",proofs)):
   state[name]=(data/name).exists()
   if source.is_dir():shutil.copytree(source,stage/("pending-"+name))
  if state["had_db"]:copy_database(db,stage/"previous.sqlite3")
  atomic_write(manifest,json.dumps(state).encode())
  for name in ("images","billing_proofs"):
   live=data/name
   if live.exists():live.rename(stage/("previous-"+name))
   pending=stage/("pending-"+name)
   if pending.exists():pending.rename(live)
  copy_database(restored,db)
 except BaseException:
  if manifest.exists():recover_local(data,db)
  else:shutil.rmtree(stage)
  raise
 manifest.unlink()
 shutil.rmtree(stage)


def main():
 if "TALLY_POSTGRES_DSN" in os.environ or os.environ.get("TALLY_POSTGRES_EXPERIMENTAL")=="1":raise RuntimeError("SQLite restore is disabled in PostgreSQL mode")
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument("archive",type=Path,nargs="?")
 parser.add_argument("--recover-local",action="store_true",help="roll back an interrupted restore before restarting writers")
 parser.add_argument("--verify-only",action="store_true",help="check the archive without writing to the target database or image stores")
 args=parser.parse_args()
 data=Path(os.environ.get("TALLY_DATA","/data"));db=Path(os.environ.get("TALLY_DB","/data/tallymint.sqlite3"))
 if args.recover_local:
  if args.archive or args.verify_only:parser.error("--recover-local must be used alone")
  if not recover_local(data,db):raise SystemExit("No pending restore to roll back")
  print("Previous database and local attachment stores restored.")
  return
 if not args.archive:parser.error("archive is required")
 if not args.verify_only and (data/".restore-local").exists():
  raise SystemExit("Restore staging already exists. Inspect it before retrying or run --recover-local if rollback.json exists.")
 key=backup_key();raw=args.archive.read_bytes()
 if not raw.startswith(MAGIC) or len(raw)<36:raise SystemExit("Invalid backup file")
 archive=AESGCM(key).decrypt(raw[8:20],raw[20:],AAD)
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
   if db.is_file():
    with closing(sqlite3.connect(db.resolve().as_uri()+"?mode=ro",uri=True)) as existing:
     if existing.execute("SELECT 1 FROM sqlite_master WHERE name='account_deletions' AND type='table'").fetchone():
      for user,requested in existing.execute("SELECT user,requested FROM account_deletions"):
       deletion_journal.record(data,user,requested)
   deletion_journal.check_restore(data,check)
   if "shop_write_intents" in tables:check.execute("DELETE FROM shop_write_intents")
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
   if "v2_catalogues" in tables:check.execute("DELETE FROM v2_catalogues")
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
  # Keep all app and backup writers stopped until activation or rollback finishes.
  activate_local(data,db,restored,images,proofs)
 print("Restore completed. All sessions and verification links were invalidated. Restart the Tallymint app and verify the shop.")
if __name__=="__main__":main()
