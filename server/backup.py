#!/usr/bin/env python3
"""Daily authenticated archive of the SQLite database and local product images."""
import os,sqlite3,time,tarfile,tempfile,base64,secrets,sys
from datetime import datetime,timezone,timedelta
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
DB=Path(os.environ.get("TALLY_DB","/data/tallymint.sqlite3"));DATA=Path(os.environ.get("TALLY_DATA","/data"))
MAGIC=b"TALLYBK1";AAD=b"TallymintBackupV1"
def backup_key():
 try:key=base64.b64decode(os.environ["TALLY_BACKUP_KEY"],validate=True)
 except Exception as e:raise RuntimeError("TALLY_BACKUP_KEY must be base64 for 32 random bytes") from e
 if len(key)!=32:raise RuntimeError("TALLY_BACKUP_KEY must decode to exactly 32 bytes")
 return key
def image_s3_client():
 import boto3
 return boto3.client("s3",endpoint_url=os.environ.get("TALLY_S3_ENDPOINT") or None,region_name=os.environ.get("TALLY_S3_REGION","auto"),aws_access_key_id=os.environ.get("TALLY_S3_ACCESS_KEY"),aws_secret_access_key=os.environ.get("TALLY_S3_SECRET_KEY"))
def main():
 if "TALLY_POSTGRES_DSN" in os.environ or os.environ.get("TALLY_POSTGRES_EXPERIMENTAL")=="1":raise RuntimeError("SQLite backup is disabled in PostgreSQL mode; use an isolated test database only")
 key=backup_key();stamp=time.strftime("%Y%m%d-%H%M%S");folder=DATA/"backups";folder.mkdir(parents=True,exist_ok=True);target=folder/f"tallymint-{stamp}.tar.gz.enc"
 with tempfile.TemporaryDirectory() as tmp:
  tmp=Path(tmp);snapshot=tmp/"tallymint.sqlite3";archive_path=tmp/"archive.tar.gz"
  src=sqlite3.connect(DB);dst=sqlite3.connect(snapshot)
  try:
   src.backup(dst)
   # Authentication sessions and pending verification links are not business data.
   tables={r[0] for r in dst.execute("SELECT name FROM sqlite_master WHERE type='table'")}
   if "sessions" in tables:dst.execute("DELETE FROM sessions")
   if "admin_sessions" in tables:dst.execute("DELETE FROM admin_sessions")
   if "admin_credentials" in tables:dst.execute("DELETE FROM admin_credentials")
   if "email_tokens" in tables:dst.execute("DELETE FROM email_tokens")
   dst.commit()
  finally:dst.close();src.close()
  s3_images=None;image_bucket=os.environ.get("TALLY_S3_BUCKET","")
  if image_bucket:
   client=image_s3_client();s3_images=tmp/"s3-images";s3_images.mkdir();token=None
   while True:
    args={"Bucket":image_bucket,"Prefix":"shops/"}
    if token:args["ContinuationToken"]=token
    page=client.list_objects_v2(**args)
    for item in page.get("Contents",[]):
     name=item["Key"]
     if name.endswith("/") or not name.startswith("shops/"):continue
     dest=s3_images/name;dest.parent.mkdir(parents=True,exist_ok=True);client.download_file(image_bucket,name,str(dest))
    if not page.get("IsTruncated"):break
    token=page.get("NextContinuationToken")
  with tarfile.open(archive_path,"w:gz") as archive:
   archive.add(snapshot,arcname="tallymint.sqlite3")
   images=DATA/"images"
   if images.is_dir():archive.add(images,arcname="images")
   if s3_images and any(s3_images.rglob("*")):archive.add(s3_images,arcname="s3-images")
  nonce=secrets.token_bytes(12);ciphertext=AESGCM(key).encrypt(nonce,archive_path.read_bytes(),AAD)
  target.write_bytes(MAGIC+nonce+ciphertext)
 bucket=os.environ.get("TALLY_BACKUP_S3_BUCKET","")
 if bucket:
  import boto3
  s3=boto3.client("s3",endpoint_url=os.environ.get("TALLY_S3_ENDPOINT") or None,region_name=os.environ.get("TALLY_S3_REGION","auto"),aws_access_key_id=os.environ.get("TALLY_S3_ACCESS_KEY"),aws_secret_access_key=os.environ.get("TALLY_S3_SECRET_KEY"))
  extra={};sse=os.environ.get("TALLY_BACKUP_SSE","")
  if sse:extra["ServerSideEncryption"]=sse
  with target.open("rb") as stream:s3.put_object(Bucket=bucket,Key="daily/"+target.name,Body=stream,ContentType="application/octet-stream",**extra)
  try:
   cutoff_remote=datetime.now(timezone.utc)-timedelta(days=14);token=None
   while True:
    args={"Bucket":bucket,"Prefix":"daily/"}
    if token:args["ContinuationToken"]=token
    page=s3.list_objects_v2(**args)
    expired=[{"Key":x["Key"]} for x in page.get("Contents",[]) if x.get("LastModified") and x["LastModified"]<cutoff_remote]
    if expired:s3.delete_objects(Bucket=bucket,Delete={"Objects":expired,"Quiet":True})
    if not page.get("IsTruncated"):break
    token=page.get("NextContinuationToken")
  except Exception as exc:print("WARNING: off-site backup retention cleanup failed; configure an S3 lifecycle policy: "+str(exc),file=sys.stderr)
 cutoff=time.time()-14*86400
 for old in folder.glob("tallymint-*.tar.gz.enc"):
  if old.stat().st_mtime<cutoff:old.unlink()
 print(str(target))
if __name__=="__main__":main()
