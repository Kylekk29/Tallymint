#!/usr/bin/env python3
"""Consistent SQLite + local-image archive; optionally copy it to private S3 storage."""
import os,sqlite3,time,tarfile,tempfile
from pathlib import Path
DB=Path(os.environ.get("TALLY_DB","/data/tallymint.sqlite3"));DATA=Path(os.environ.get("TALLY_DATA","/data"))
def main():
 stamp=time.strftime("%Y%m%d-%H%M%S");folder=DATA/"backups";folder.mkdir(parents=True,exist_ok=True);target=folder/f"tallymint-{stamp}.tar.gz"
 with tempfile.TemporaryDirectory() as tmp:
  snapshot=Path(tmp)/"tallymint.sqlite3";src=sqlite3.connect(DB);dst=sqlite3.connect(snapshot)
  try:src.backup(dst)
  finally:dst.close();src.close()
  with tarfile.open(target,"w:gz") as archive:
   archive.add(snapshot,arcname="tallymint.sqlite3")
   images=DATA/"images"
   if images.is_dir():archive.add(images,arcname="images")
 bucket=os.environ.get("TALLY_BACKUP_S3_BUCKET","")
 if bucket:
  import boto3
  s3=boto3.client("s3",endpoint_url=os.environ.get("TALLY_S3_ENDPOINT") or None,region_name=os.environ.get("TALLY_S3_REGION","auto"),aws_access_key_id=os.environ.get("TALLY_S3_ACCESS_KEY"),aws_secret_access_key=os.environ.get("TALLY_S3_SECRET_KEY"))
  extra={};sse=os.environ.get("TALLY_BACKUP_SSE","")
  if sse:extra["ServerSideEncryption"]=sse
  with target.open("rb") as stream:s3.put_object(Bucket=bucket,Key="daily/"+target.name,Body=stream,ContentType="application/gzip",**extra)
 cutoff=time.time()-14*86400
 for old in folder.glob("tallymint-*.tar.gz"):
  if old.stat().st_mtime<cutoff:old.unlink()
 print(str(target))
if __name__=="__main__":main()
