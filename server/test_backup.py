import base64,os,sqlite3,tempfile,tarfile,unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
class BackupTests(unittest.TestCase):
 def setUp(self):
  self.env=patch.dict(os.environ);self.env.start();self.addCleanup(self.env.stop)
  os.environ.pop('TALLY_S3_BUCKET',None);os.environ.pop('TALLY_BACKUP_S3_BUCKET',None)
 def test_reject_unsafe_image_members(self):
  import backup
  for name in ("../escape","images/../escape","images/shop/foo:stream","images/shop/NUL","images/shop\\foo"):
   with self.subTest(name=name),self.assertRaises(ValueError):backup.verify_archive([tarfile.TarInfo(name)])
  for kind in (tarfile.SYMTYPE,tarfile.LNKTYPE):
   link=tarfile.TarInfo("images/demo/picture");link.type=kind;link.linkname="tallymint.sqlite3"
   with self.assertRaises(ValueError):backup.verify_archive([link])
 def test_managed_image_integrity_local_and_cloud(self):
  import backup,restore,hashlib,json,sys,types
  for cloud in (False,True):
   with self.subTest(cloud=cloud),tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp);db=root/"store.sqlite3";key=b"k"*32
    os.environ.update(TALLY_DB=str(db),TALLY_DATA=tmp,TALLY_BACKUP_KEY=base64.b64encode(key).decode(),TALLY_S3_BUCKET="private" if cloud else "")
    image=b"\xff\xd8\xffphoto";digest=hashlib.sha256(image).hexdigest()
    name=f"shops/demo/images/{digest}"
    doc=json.dumps(dict(format="Tallymint-2",data=dict(items=[dict(img=f"/api/images/demo/{digest}")])))
    with closing(sqlite3.connect(db)) as c,c:
     c.execute("CREATE TABLE shops(user TEXT,document TEXT)")
     c.execute("INSERT INTO shops VALUES('demo',?)",(doc,))
    objects={};uploads=[]
    class FakeS3:
     def list_objects_v2(self,**kw):return {"Contents":[{"Key":k} for k in objects]}
     def download_file(self,bucket,key,path):Path(path).write_bytes(objects[key])
     def put_object(self,**kw):uploads.append((kw["Key"],kw["Body"]))
    image_file=root/"images"/"demo"/digest
    image_file.parent.mkdir(parents=True)
    def put(raw):
     if cloud:objects[name]=raw
     else:image_file.write_bytes(raw)
    fake=types.SimpleNamespace(client=lambda *a,**kw:FakeS3())
    with patch.dict(sys.modules,{"boto3":fake}),patch.object(backup,"DB",db),patch.object(backup,"DATA",root):
     with self.assertRaisesRegex(ValueError,"Missing managed"):backup.main()
     put(image+b"modified")
     with self.assertRaisesRegex(ValueError,"hash mismatch"):backup.main()
     if cloud:
      objects["shops/../images/escape"]=image
      with self.assertRaisesRegex(ValueError,"Unsafe"):backup.main()
      del objects["shops/../images/escape"]
     self.assertEqual(list((root/"backups").glob("*.enc")),[])
     put(image);backup.main()
     enc=next((root/"backups").glob("*.enc"))
     with closing(sqlite3.connect(db)) as c,c:c.execute("DELETE FROM shops")
     image_file.write_bytes(b"existing")
     # Authenticated legacy archives may still contain damaged or missing files.
     for corrupt in (False,True):
      snapshot=root/"legacy.sqlite3"
      with closing(sqlite3.connect(snapshot)) as c,c:
       c.execute("CREATE TABLE IF NOT EXISTS shops(user TEXT,document TEXT)")
       c.execute("INSERT INTO shops VALUES('demo',?)",(doc,))
      archive=root/"old.tar.gz"
      with tarfile.open(archive,"w:gz") as t:
       t.add(snapshot,arcname="tallymint.sqlite3")
       if corrupt:t.add(image_file,arcname="s3-images/"+name if cloud else "images/demo/"+digest)
      nonce=os.urandom(12);legacy=root/"old.enc"
      legacy.write_bytes(backup.MAGIC+nonce+AESGCM(key).encrypt(nonce,archive.read_bytes(),backup.AAD))
      with patch("sys.argv",["restore.py",str(legacy)]),self.assertRaisesRegex(ValueError,"hash mismatch" if corrupt else "Missing managed"):restore.main()
      self.assertEqual(image_file.read_bytes(),b"existing")
      self.assertEqual(uploads,[])
      with closing(sqlite3.connect(db)) as c:self.assertEqual(c.execute("SELECT count(*) FROM shops").fetchone()[0],0)
     with patch("sys.argv",["restore.py",str(enc)]):restore.main()
     if cloud:self.assertEqual(uploads,[(name,image)])
     else:self.assertEqual(image_file.read_bytes(),image)
     with closing(sqlite3.connect(db)) as c:self.assertEqual(c.execute("SELECT document FROM shops").fetchone()[0],doc)
 def test_backup_is_authenticated_and_contains_db_and_images(self):
  with tempfile.TemporaryDirectory() as tmp:
   os.environ["TALLY_DB"]=str(Path(tmp)/"db.sqlite3");os.environ["TALLY_DATA"]=tmp;os.environ["TALLY_BACKUP_KEY"]=base64.b64encode(b"k"*32).decode();os.environ.pop("TALLY_BACKUP_S3_BUCKET",None)
   c=sqlite3.connect(os.environ["TALLY_DB"]);c.execute("create table sample(v text)");c.execute("insert into sample values('ok')");c.commit();c.close()
   image=Path(tmp)/"images"/"shop"/"sample.jpg";image.parent.mkdir(parents=True);image.write_bytes(b"image")
   import backup
   with patch.object(backup,"DB",Path(os.environ["TALLY_DB"])),patch.object(backup,"DATA",Path(tmp)):backup.main()
   files=list((Path(tmp)/"backups").glob("*.enc"));self.assertEqual(len(files),1)
   raw=files[0].read_bytes();self.assertTrue(raw.startswith(b"TALLYBK1"))
   archive=AESGCM(b"k"*32).decrypt(raw[8:20],raw[20:],b"TallymintBackupV1")
   with tempfile.TemporaryDirectory() as extract:
    p=Path(extract)/"a.tar.gz";p.write_bytes(archive)
    with tarfile.open(p,"r:gz") as t:
     self.assertIn("tallymint.sqlite3",t.getnames());self.assertIn("images/shop/sample.jpg",t.getnames())

 def test_backup_and_restore_do_not_resurrect_authentication_tokens(self):
  import io
  import backup,restore
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);db=root/"db.sqlite3";key=b"k"*32
   os.environ.update({"TALLY_DB":str(db),"TALLY_DATA":str(root),"TALLY_BACKUP_KEY":base64.b64encode(key).decode()})
   with closing(sqlite3.connect(db)) as c, c:
    c.executescript("CREATE TABLE sample(v TEXT); INSERT INTO sample VALUES('business'); CREATE TABLE email_preferences(marketing_email INTEGER); INSERT INTO email_preferences VALUES(1); CREATE TABLE staff_sessions(hash TEXT); INSERT INTO staff_sessions VALUES('staff-session'); CREATE TABLE sessions(hash TEXT); INSERT INTO sessions VALUES('old-session'); CREATE TABLE email_tokens(hash TEXT); INSERT INTO email_tokens VALUES('old-link'); CREATE TABLE admin_sessions(hash TEXT); INSERT INTO admin_sessions VALUES('old-admin-session'); CREATE TABLE admin_credentials(id INTEGER, salt TEXT, pw TEXT, changed INTEGER); INSERT INTO admin_credentials VALUES(1,'test-salt','test-hash',1);")
   with patch.object(backup,"DB",db),patch.object(backup,"DATA",root):backup.main()
   archive=next((root/"backups").glob("*.enc")).read_bytes()
   with tarfile.open(fileobj=io.BytesIO(AESGCM(key).decrypt(archive[8:20],archive[20:],b"TallymintBackupV1")),mode="r:gz") as t:
    snap=root/"snapshot.sqlite3";snap.write_bytes(t.extractfile("tallymint.sqlite3").read())
   with closing(sqlite3.connect(snap)) as c, c:
    self.assertEqual(c.execute("SELECT count(*) FROM sessions").fetchone()[0],0)
    self.assertEqual(c.execute("SELECT count(*) FROM staff_sessions").fetchone()[0],0)
    self.assertEqual(c.execute("SELECT count(*) FROM email_tokens").fetchone()[0],0)
    self.assertEqual(c.execute("SELECT count(*) FROM email_preferences").fetchone()[0],0)
    self.assertEqual(c.execute("SELECT count(*) FROM admin_sessions").fetchone()[0],0)
    self.assertEqual(c.execute("SELECT count(*) FROM admin_credentials").fetchone()[0],0)
    self.assertEqual(c.execute("SELECT v FROM sample").fetchone()[0],"business")
   # Emulate an older authenticated archive containing live credentials.
   legacy=root/"legacy.tar.gz"
   with tarfile.open(legacy,"w:gz") as t:t.add(db,arcname="tallymint.sqlite3")
   nonce=b"n"*12;enc=root/"legacy.enc";enc.write_bytes(b"TALLYBK1"+nonce+AESGCM(key).encrypt(nonce,legacy.read_bytes(),b"TallymintBackupV1"))
   with closing(sqlite3.connect(db)) as c, c:
    self.assertEqual(c.execute("SELECT count(*) FROM sessions").fetchone()[0],1)
    c.execute("UPDATE sample SET v='after-backup'")
   with patch("sys.argv",["restore.py",str(enc)]):restore.main()
   with closing(sqlite3.connect(db)) as c, c:
    self.assertEqual(c.execute("SELECT count(*) FROM sessions").fetchone()[0],0)
    self.assertEqual(c.execute("SELECT count(*) FROM staff_sessions").fetchone()[0],0)
    self.assertEqual(c.execute("SELECT count(*) FROM email_tokens").fetchone()[0],0)
    self.assertEqual(c.execute("SELECT count(*) FROM email_preferences").fetchone()[0],0)
    self.assertEqual(c.execute("SELECT count(*) FROM admin_sessions").fetchone()[0],0)
    self.assertEqual(c.execute("SELECT count(*) FROM admin_credentials").fetchone()[0],0)
    self.assertEqual(c.execute("SELECT v FROM sample").fetchone()[0],"business")

 def test_backup_includes_private_s3_images(self):
  import sys,types
  with tempfile.TemporaryDirectory() as tmp:
   os.environ["TALLY_DB"]=str(Path(tmp)/"db.sqlite3");os.environ["TALLY_DATA"]=tmp;os.environ["TALLY_BACKUP_KEY"]=base64.b64encode(b"z"*32).decode();os.environ["TALLY_S3_BUCKET"]="images-bucket";os.environ.pop("TALLY_BACKUP_S3_BUCKET",None)
   c=sqlite3.connect(os.environ["TALLY_DB"]);c.execute("create table sample(v text)");c.commit();c.close()
   class FakeS3:
    def list_objects_v2(self,**kw):return {"Contents":[{"Key":"shops/merchant/images/hash123"}],"IsTruncated":False}
    def download_file(self,bucket,key,path):Path(path).parent.mkdir(parents=True,exist_ok=True);Path(path).write_bytes(bytes([255,216,255])+b"photo")
   fake=types.SimpleNamespace(client=lambda *args,**kw:FakeS3())
   import backup
   with patch.dict(sys.modules,{"boto3":fake}),patch.object(backup,"DB",Path(os.environ["TALLY_DB"])),patch.object(backup,"DATA",Path(tmp)):backup.main()
   raw=list((Path(tmp)/"backups").glob("*.enc"))[0].read_bytes()
   archive=AESGCM(b"z"*32).decrypt(raw[8:20],raw[20:],b"TallymintBackupV1")
   with tempfile.TemporaryDirectory() as extract:
    p=Path(extract)/"a.tar.gz";p.write_bytes(archive)
    with tarfile.open(p,"r:gz") as t:self.assertIn("s3-images/shops/merchant/images/hash123",t.getnames())
   os.environ.pop("TALLY_S3_BUCKET",None)


 def test_restore_uploads_s3_images(self):
  import sys,types
  from unittest.mock import patch
  uploaded=[]
  class FakeS3:
   def put_object(self,**kw):uploaded.append(kw)
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);dbfile=root/"source.sqlite3";c=sqlite3.connect(dbfile);c.execute("create table sample(v text)");c.commit();c.close()
   images=root/"s3-images"/"shops"/"merchant"/"images";images.mkdir(parents=True);(images/"hash123").write_bytes(bytes([255,216,255])+b"photo")
   archive_path=root/"restore.tar.gz"
   with tarfile.open(archive_path,"w:gz") as t:t.add(dbfile,arcname="tallymint.sqlite3");t.add(root/"s3-images",arcname="s3-images")
   raw=archive_path.read_bytes();key=b"r"*32;nonce=b"n"*12;enc=AESGCM(key).encrypt(nonce,raw,b"TallymintBackupV1");backup_file=root/"backup.enc";backup_file.write_bytes(b"TALLYBK1"+nonce+enc)
   os.environ["TALLY_BACKUP_KEY"]=base64.b64encode(key).decode();os.environ["TALLY_S3_BUCKET"]="images-bucket";os.environ["TALLY_DB"]=str(root/"restored.sqlite3");os.environ["TALLY_DATA"]=str(root/"data")
   fake=types.SimpleNamespace(client=lambda *args,**kw:FakeS3())
   import restore
   with patch.dict(sys.modules,{"boto3":fake}),patch("sys.argv",["restore.py",str(backup_file)]):restore.main()
   self.assertEqual(len(uploaded),1);self.assertEqual(uploaded[0]["Key"],"shops/merchant/images/hash123");self.assertEqual(uploaded[0]["ContentType"],"image/jpeg")
   os.environ.pop("TALLY_S3_BUCKET",None)


 def test_remote_backup_bucket_prunes_archives_older_than_30_days(self):
  import sys,types
  from datetime import datetime,timezone,timedelta
  from unittest.mock import patch
  with tempfile.TemporaryDirectory() as tmp:
   os.environ["TALLY_DB"]=str(Path(tmp)/"db.sqlite3");os.environ["TALLY_DATA"]=tmp;os.environ["TALLY_BACKUP_KEY"]=base64.b64encode(b"q"*32).decode();os.environ["TALLY_BACKUP_S3_BUCKET"]="backup-bucket";os.environ.pop("TALLY_S3_BUCKET",None)
   c=sqlite3.connect(os.environ["TALLY_DB"]);c.execute("create table sample(v text)");c.commit();c.close()
   class FakeS3:
    deleted=[]
    def put_object(self,**kw):pass
    def list_objects_v2(self,**kw):return {"Contents":[{"Key":"daily/old.enc","LastModified":datetime.now(timezone.utc)-timedelta(days=31)},{"Key":"daily/recent.enc","LastModified":datetime.now(timezone.utc)-timedelta(days=29)},{"Key":"daily/new.enc","LastModified":datetime.now(timezone.utc)-timedelta(days=2)}],"IsTruncated":False}
    def delete_objects(self,**kw):self.deleted.extend(x["Key"] for x in kw["Delete"]["Objects"])
   fake=FakeS3();import backup
   backup.DB=Path(os.environ["TALLY_DB"]);backup.DATA=Path(tmp)
   with patch.dict(sys.modules,{"boto3":types.SimpleNamespace(client=lambda *a,**kw:fake)}):backup.main()
   self.assertEqual(fake.deleted,["daily/old.enc"])
   os.environ.pop("TALLY_BACKUP_S3_BUCKET",None)

if __name__=="__main__":unittest.main()
