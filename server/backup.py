#!/usr/bin/env python3
"""Daily authenticated archive of the SQLite database and local product images."""
import os,sqlite3,time,tarfile,tempfile,base64,secrets
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
DB=Path(os.environ.get("TALLY_DB","/data/tallymint.sqlite3"));DATA=Path(os.environ.get("TALLY_DATA","/data"))
MAGIC=b"TALLYBK1";AAD=b"TallymintBackupV1"
def backup_key():
 try:key=base64.b64decode(os.environ["TALLY_BACKUP_KEY"],validate=True)
 except Exception as e:raise RuntimeError("TALLY_BACKUP_KEY must be base64 for 32 random bytes") from e
 if len(key)!=32:raise RuntimeError("TALLY_BACKUP_KEY must decode to exactly 32 bytes")
 return key
def main():
 key=backup_key();stamp=time.strftime("%Y%m%d-%H%M%S");folder=DATA/"backups";folder.mkdir(parents=True,exist_ok=True);target=folder/f"tallymint-{stamp}.tar.gz.enc"
 with tempfile.TemporaryDirectory() as tmp:
  tmp=Path(tmp);snapshot=tmp/"tallymint.sqlite3";archive_path=tmp/"archive.tar.gz"
  src=sqlite3.connect(DB);dst=sqlite3.connect(snapshot)
  try:src.backup(dst)
  finally:dst.close();src.close()
  with tarfile.open(archive_path,"w:gz") as archive:
   archive.add(snapshot,arcname="tallymint.sqlite3")
   images=DATA/"images"
   if images.is_dir():archive.add(images,arcname="images")
  nonce=secrets.token_bytes(12);ciphertext=AESGCM(key).encrypt(nonce,archive_path.read_bytes(),AAD)
  target.write_bytes(MAGIC+nonce+ciphertext)
 bucket=os.environ.get("TALLY_BACKUP_S3_BUCKET","")
 if bucket:
  import boto3
  s3=boto3.client("s3",endpoint_url=os.environ.get("TALLY_S3_ENDPOINT") or None,region_name=os.environ.get("TALLY_S3_REGION","auto"),aws_access_key_id=os.environ.get("TALLY_S3_ACCESS_KEY"),aws_secret_access_key=os.environ.get("TALLY_S3_SECRET_KEY"))
  extra={};sse=os.environ.get("TALLY_BACKUP_SSE","")
  if sse:extra["ServerSideEncryption"]=sse
  with target.open("rb") as stream:s3.put_object(Bucket=bucket,Key="daily/"+target.name,Body=stream,ContentType="application/octet-stream",**extra)
 cutoff=time.time()-14*86400
 for old in folder.glob("tallymint-*.tar.gz.enc"):
  if old.stat().st_mtime<cutoff:old.unlink()
 print(str(target))
if __name__=="__main__":main()
