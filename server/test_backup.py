import base64,os,sqlite3,tempfile,tarfile,unittest
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
class BackupTests(unittest.TestCase):
 def test_backup_is_authenticated_and_contains_db_and_images(self):
  with tempfile.TemporaryDirectory() as tmp:
   os.environ["TALLY_DB"]=str(Path(tmp)/"db.sqlite3");os.environ["TALLY_DATA"]=tmp;os.environ["TALLY_BACKUP_KEY"]=base64.b64encode(b"k"*32).decode();os.environ.pop("TALLY_BACKUP_S3_BUCKET",None)
   c=sqlite3.connect(os.environ["TALLY_DB"]);c.execute("create table sample(v text)");c.execute("insert into sample values('ok')");c.commit();c.close()
   image=Path(tmp)/"images"/"shop"/"sample.jpg";image.parent.mkdir(parents=True);image.write_bytes(b"image")
   import backup
   backup.DB=Path(os.environ["TALLY_DB"]);backup.DATA=Path(tmp);backup.main()
   files=list((Path(tmp)/"backups").glob("*.enc"));self.assertEqual(len(files),1)
   raw=files[0].read_bytes();self.assertTrue(raw.startswith(b"TALLYBK1"))
   archive=AESGCM(b"k"*32).decrypt(raw[8:20],raw[20:],b"TallymintBackupV1")
   with tempfile.TemporaryDirectory() as extract:
    p=Path(extract)/"a.tar.gz";p.write_bytes(archive)
    with tarfile.open(p,"r:gz") as t:
     self.assertIn("tallymint.sqlite3",t.getnames());self.assertIn("images/shop/sample.jpg",t.getnames())
if __name__=="__main__":unittest.main()
