#!/usr/bin/env python3
"""Daily authenticated archive of the SQLite database and local product images."""
import os,sqlite3,time,tarfile,tempfile,base64,secrets,sys,hashlib,json,re,hmac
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

def safe_parts(name):
 parts=name.split("/")
 if any(not re.fullmatch(r"[A-Za-z0-9_.-]{1,255}",s) or s.endswith(".") or re.fullmatch(r"CON|PRN|AUX|NUL|COM[0-9]|LPT[0-9]",s.split(".")[0],re.I) for s in parts):
  raise ValueError("Unsafe image archive path")
 return parts

def image_key(name):
 parts=safe_parts(name)
 if len(parts)!=4 or parts[0]!="shops" or parts[2]!="images":
  raise ValueError("Invalid cloud image key")
 return parts

def image_references(db,cloud):
 """The serving backend must contain every external managed image."""
 required=set()
 if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='shops'").fetchone():return required
 for user,document in db.execute("SELECT user,document FROM shops"):
  shop=json.loads(document)
  if shop.get("format")!="Tallymint-2":continue
  for item in shop["data"]["items"]:
   for url in [item.get("img",""),*item.get("extraImages",[])]:
    if not url or url.startswith("data:image/"):continue
    prefix=f"/api/images/{user}/"
    if not url.startswith(prefix) or not re.fullmatch("[a-f0-9]{64}",url[len(prefix):]):
     raise ValueError("Invalid managed image reference")
    digest=url[len(prefix):]
    required.add(f"s3-images/shops/{user}/images/{digest}" if cloud else f"images/{user}/{digest}")
 return required

def image_mime(raw):
 if raw.startswith(b"\xff\xd8\xff"):return "image/jpeg"
 if raw.startswith(b"\x89PNG\r\n\x1a\n"):return "image/png"
 if raw.startswith(b"RIFF") and raw[8:12]==b"WEBP":return "image/webp"
 raise ValueError("Unsupported image in backup")

def verify_archive(archive):
 """Verify exact archived bytes, including those downloaded from S3, before use."""
 seen=set();images=set()
 for member in archive:
  name=member.name
  parts=safe_parts(name)
  if name.lower() in seen or not (member.isfile() or member.isdir()):raise ValueError("Unsafe backup member")
  seen.add(name.lower())
  if name=="tallymint.sqlite3" and member.isfile():continue
  if parts[0] not in ("images","s3-images","billing-proofs"):raise ValueError("Unexpected backup member")
  if member.isdir():continue
  if parts[0]=="billing-proofs":
   if len(parts)!=3 or not re.fullmatch(r"[a-z0-9_.-]{2,40}",parts[1]) or not re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\.bin",parts[2]):
    raise ValueError("Invalid billing proof path")
   if member.size>8_000_000:raise ValueError("Oversized billing proof")
   with archive.extractfile(member) as stream:raw=stream.read()
   if not raw:raise ValueError("Empty billing proof")
   image_mime(raw);images.add(name);continue
  cloud=parts[0]=="s3-images"
  if cloud:image_key(name.removeprefix("s3-images/"))
  elif len(parts)!=3:raise ValueError("Invalid local image path")
  # Older archives can also contain non-content-addressed images.
  hashed=re.fullmatch("[a-f0-9]{64}",parts[-1])
  if cloud or hashed:
   if member.size>12_000_000:raise ValueError("Oversized backup image")
   with archive.extractfile(member) as stream:raw=stream.read()
   if hashed and hashlib.sha256(raw).hexdigest()!=parts[-1]:raise ValueError("Backup image hash mismatch")
   image_mime(raw)
  images.add(name)
 return images

def atomic_write(target, *chunks):
 """Publish only complete files, with private permissions on Linux."""
 with tempfile.TemporaryDirectory(dir=target.parent) as stage:
  pending=Path(stage)/target.name
  with pending.open("xb") as stream:
   pending.chmod(0o600)
   for chunk in chunks:stream.write(chunk)
   stream.flush()
   os.fsync(stream.fileno())
  pending.replace(target)

def success_record(target,key):
 """Bind the health marker to this file, key and configured destination."""
 info=target.stat()
 metadata=[target.name,info.st_size,info.st_mtime_ns,os.environ.get("TALLY_BACKUP_S3_BUCKET",""),
           os.environ.get("TALLY_S3_ENDPOINT",""),os.environ.get("TALLY_S3_BUCKET","")]
 signature=hmac.digest(key,b"TallymintBackupHealthV1"+json.dumps(metadata).encode(),"sha256")
 return target.name.encode()+b" "+signature.hex().encode()

def check_health():
 # Constant-cost freshness check. A restore drill still needs to verify the full archive.
 folder=DATA/"backups"
 record=(folder/".last-success").read_bytes()
 name=record.partition(b" ")[0].decode("ascii")
 if not re.fullmatch(r"tallymint-\d{8}-\d{6}-[a-f0-9]{12}\.tar\.gz\.enc",name):
  raise RuntimeError("Invalid backup health record")
 target=folder/name
 if target.is_symlink() or not target.is_file() or not hmac.compare_digest(record,success_record(target,backup_key())):
  raise RuntimeError("Backup archive, key or destination changed")
 if not 0<=time.time()-target.stat().st_mtime<=26*3600:
  raise RuntimeError("Backup is stale or clock is incorrect")

def main():
 if __package__:
  from .operations import record_backup
 else:
  from operations import record_backup
 if "TALLY_POSTGRES_DSN" in os.environ or os.environ.get("TALLY_POSTGRES_EXPERIMENTAL")=="1":raise RuntimeError("SQLite backup is disabled in PostgreSQL mode; use an isolated test database only")
 key=backup_key();stamp=time.strftime("%Y%m%d-%H%M%S");folder=DATA/"backups";folder.mkdir(mode=0o700,parents=True,exist_ok=True);target=folder/f"tallymint-{stamp}-{secrets.token_hex(6)}.tar.gz.enc"
 with tempfile.TemporaryDirectory() as tmp:
  tmp=Path(tmp);snapshot=tmp/"tallymint.sqlite3";archive_path=tmp/"archive.tar.gz"
  if not DB.is_file():raise RuntimeError("Missing source database")
  src=sqlite3.connect(DB.resolve().as_uri()+"?mode=ro",uri=True);dst=sqlite3.connect(snapshot)
  try:
   src.backup(dst)
   # Authentication sessions and pending verification links are not business data.
   tables={r[0] for r in dst.execute("SELECT name FROM sqlite_master WHERE type='table'")}
   if not tables or dst.execute("PRAGMA integrity_check").fetchall()!=[("ok",)]:
    raise RuntimeError("Missing schema or invalid backup database")
   dst.execute("PRAGMA secure_delete=ON")
   if "staff_sessions" in tables:dst.execute("DELETE FROM staff_sessions")
   if "sessions" in tables:dst.execute("DELETE FROM sessions")
   if "admin_links" in tables:dst.execute("DELETE FROM admin_links")
   if "admin_accounts" in tables:dst.execute("DELETE FROM admin_accounts")
   if "pending_factors" in tables:dst.execute("DELETE FROM pending_factors")
   if "recovery_codes" in tables:dst.execute("DELETE FROM recovery_codes")
   if "admin_sessions" in tables:dst.execute("DELETE FROM admin_sessions")
   if "admin_credentials" in tables:dst.execute("DELETE FROM admin_credentials")
   if "email_tokens" in tables:dst.execute("DELETE FROM email_tokens")
   # Never reinstate opt-ins withdrawn after the snapshot.
   if "email_preferences" in tables:dst.execute("DELETE FROM email_preferences")
   # A backup must never restore previously public bearer links.
   if "v2_catalogues" in tables:dst.execute("DELETE FROM v2_catalogues")
   dst.commit()
   required=image_references(dst,bool(os.environ.get("TALLY_S3_BUCKET")))
   required_proofs={
    f"billing-proofs/{shop}/{rid}.bin":(size,sha256)
    for rid,shop,size,sha256 in dst.execute("SELECT request_id,shop_id,size,sha256 FROM billing_proofs")
   } if "billing_proofs" in tables else {}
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
     dest=s3_images.joinpath(*image_key(name))
     if dest.exists():raise ValueError("Duplicate cloud image path")
     dest.parent.mkdir(parents=True,exist_ok=True);client.download_file(image_bucket,name,str(dest))
    if not page.get("IsTruncated"):break
    token=page.get("NextContinuationToken")
    if not token:raise RuntimeError("Cloud image listing incomplete")
  with tarfile.open(archive_path,"w:gz") as archive:
   archive.add(snapshot,arcname="tallymint.sqlite3")
   images=DATA/"images"
   if images.is_dir():archive.add(images,arcname="images",filter=lambda m:None if m.name.split("/")[-1].startswith(".upload-") else m)
   proofs=DATA/"billing_proofs"
   for name in required_proofs:
    parts=safe_parts(name)
    proof=proofs.joinpath(*parts[1:])
    if proof.is_symlink() or not proof.is_file() or proofs.resolve() not in proof.resolve().parents:
     raise ValueError("Missing or unsafe billing proof in backup")
    archive.add(proof,arcname=name,recursive=False)
   if s3_images and any(s3_images.rglob("*")):archive.add(s3_images,arcname="s3-images")
  with tarfile.open(archive_path,"r:gz") as archive:
   archived=verify_archive(archive)
   if not required<=archived:raise ValueError("Missing managed image in backup")
   for name,(size,sha256) in required_proofs.items():
    with archive.extractfile(name) as member:proof=member.read()
    if len(proof)!=size or hashlib.sha256(proof).hexdigest()!=sha256:
     raise ValueError("Billing proof bytes differ from database snapshot")
  nonce=secrets.token_bytes(12);ciphertext=AESGCM(key).encrypt(nonce,archive_path.read_bytes(),AAD)
  atomic_write(target,MAGIC,nonce,ciphertext)
 bucket=os.environ.get("TALLY_BACKUP_S3_BUCKET","")
 if bucket:
  import boto3
  s3=boto3.client("s3",endpoint_url=os.environ.get("TALLY_S3_ENDPOINT") or None,region_name=os.environ.get("TALLY_S3_REGION","auto"),aws_access_key_id=os.environ.get("TALLY_S3_ACCESS_KEY"),aws_secret_access_key=os.environ.get("TALLY_S3_SECRET_KEY"))
  extra={};sse=os.environ.get("TALLY_BACKUP_SSE","")
  if sse:extra["ServerSideEncryption"]=sse
  with target.open("rb") as stream:s3.put_object(Bucket=bucket,Key="daily/"+target.name,Body=stream,ContentType="application/octet-stream",**extra)
  try:
   cutoff_remote=datetime.now(timezone.utc)-timedelta(days=30);token=None
   while True:
    args={"Bucket":bucket,"Prefix":"daily/"}
    if token:args["ContinuationToken"]=token
    page=s3.list_objects_v2(**args)
    expired=[{"Key":x["Key"]} for x in page.get("Contents",[]) if x.get("LastModified") and x["LastModified"]<cutoff_remote]
    if expired:s3.delete_objects(Bucket=bucket,Delete={"Objects":expired,"Quiet":True})
    if not page.get("IsTruncated"):break
    token=page.get("NextContinuationToken")
  except Exception as exc:print("WARNING: off-site backup retention cleanup failed; configure an S3 lifecycle policy: "+type(exc).__name__,file=sys.stderr)
 # Never prune the previous recovery points after a failed upload.
 cutoff=time.time()-30*86400
 for old in folder.glob("tallymint-*.tar.gz.enc"):
  if old.stat().st_mtime<cutoff:old.unlink()
 record_backup(target,bool(bucket))
 atomic_write(folder/".last-success",success_record(target,key))
 print(str(target))
if __name__=="__main__":
 if sys.argv[1:]==["--check"]:check_health()
 elif len(sys.argv)==1:main()
 else:raise SystemExit("usage: python server/backup.py [--check]")
