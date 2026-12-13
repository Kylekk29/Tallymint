import base64
import io
import hashlib
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from cryptography.exceptions import InvalidTag
import psycopg
import postgres_backup as pg
import postgres_runtime


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {"TALLY_BACKUP_KEY": base64.b64encode(os.urandom(32)).decode(),
                                      "TALLY_BACKUP_S3_BUCKET": ""})
        env.start()
        self.addCleanup(env.stop)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_frame_order_and_wrong_key(self):
        stream = io.BytesIO()
        writer = pg.Frames(stream, True)
        writer.write(b"a")
        writer.write(b"b")
        raw = stream.getvalue()
        with self.assertRaises(InvalidTag):
            pg.Frames(io.BytesIO(raw[:24] + raw[57:]), False).read()
        os.environ["TALLY_BACKUP_KEY"] = base64.b64encode(os.urandom(32)).decode()
        with self.assertRaises(InvalidTag):
            pg.Frames(io.BytesIO(raw), False).read()

    @patch("postgres_backup.image_s3_client")
    @patch("postgres_backup.snapshot")
    def test_failed_upload_preserves_local_copy_and_old_backups(self, snapshot, client):
        os.environ["TALLY_BACKUP_S3_BUCKET"] = "mock"
        old = self.root / "pg-1234567890123456789-0123456789abcdef.enc"
        old.touch()
        os.utime(old, (1, 1))
        client.return_value.upload_file.side_effect = OSError
        with self.assertRaises(OSError):
            pg.backup(self.root)
        self.assertEqual(len(list(self.root.glob("*.enc"))), 2)
        client.return_value.upload_file.side_effect = None
        pg.backup(self.root)
        self.assertFalse(old.exists())
        self.assertEqual(len(list(self.root.glob("*.enc"))), 2)

    @unittest.skipUnless(os.environ.get("TALLY_TEST_POSTGRES_DSN"), "Disposable PostgreSQL required")
    def test_rollback_round_trip_and_no_overwrite(self):
        dsn = os.environ["TALLY_TEST_POSTGRES_DSN"]
        os.environ.update(TALLY_POSTGRES_DSN=dsn, TALLY_POSTGRES_EXPERIMENTAL="1",
                          TALLY_POSTGRES_SCHEMA="tallymint_runtime", TALLY_RESTORE_POSTGRES_DSN=dsn)
        with psycopg.connect(dsn) as c:
            self.assertEqual(c.info.dbname, "tally_ci")
            c.execute("DROP SCHEMA IF EXISTS tallymint_recovery CASCADE")
            c.execute("DROP SCHEMA IF EXISTS tallymint_runtime CASCADE")
        postgres_runtime.initialize()
        with psycopg.connect(dsn) as c:
            c.execute("SET LOCAL search_path TO tallymint_runtime")
            c.execute("""INSERT INTO shops("user",salt,pw,document,iv,until)
                         VALUES ('shop','salt','verifier','加密資料','iv',9000000000)""")
            c.execute("INSERT INTO sessions(hash,\"user\",expires) VALUES ('token','shop',99)")
            c.execute("INSERT INTO email_tokens VALUES ('link','shop','verify',99)")
            c.execute("INSERT INTO invites VALUES ('invite',99,99)")
            c.execute("INSERT INTO public_orders VALUES ('share','shop',99,'{}')")
            c.execute("""INSERT INTO license_codes VALUES ('used','shop','pro',1,99,1,2),
                         ('unused','shop','pro',1,99,1,NULL)""")
            c.execute("INSERT INTO cm_items VALUES ('shop','item',123,'sku','tea',3,1,900,200)")
            c.execute("INSERT INTO cm_orders VALUES ('shop','order',123,'item',NULL,1,200,900,900,100,0,0,'reserved',9000000000)")
            c.execute("INSERT INTO cm_payments VALUES ('shop','money',123,'order','payment',100,'cash','ref','fp')")
            c.execute("INSERT INTO recovery_tickets VALUES ('expired','shop',1,9999)")
            c.execute("INSERT INTO admin_audit VALUES (42,1,'grant','shop','保留')")
        os.environ["TALLY_S3_BUCKET"] = ""
        os.environ["TALLY_DATA"] = str(self.root)
        raw_image = b"\xff\xd8\xffdemo"
        name = hashlib.sha256(raw_image).hexdigest()
        image_folder = self.root/"images"/"shop"
        image_folder.mkdir(parents=True)
        (image_folder/name).write_bytes(raw_image)
        result = pg.backup(self.root)
        archive = self.root / result["archive"]
        raw = archive.read_bytes()
        self.assertNotIn(b"verifier", raw)
        archive.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
        with self.assertRaises(InvalidTag):
            pg.restore(archive)
        staged = archive.with_name(archive.name+".images")
        self.assertFalse(staged.exists())
        archive.write_bytes(raw)
        self.assertEqual(pg.restore(archive), result["rows"])
        self.assertEqual((staged/"shop"/name).read_bytes(),raw_image)
        with self.assertRaises(psycopg.errors.DuplicateSchema):
            pg.restore(archive)
        with psycopg.connect(dsn) as c:
            c.execute("SET LOCAL search_path TO tallymint_recovery")
            self.assertEqual(c.execute("SELECT document,until FROM shops").fetchone(), ("加密資料",9000000000))
            self.assertEqual(c.execute("SELECT amount FROM cm_payments WHERE order_id='order'").fetchone(),(100,))
            self.assertEqual(c.execute("SELECT count(*) FROM recovery_tickets").fetchone(),(0,))
            self.assertEqual(c.execute("SELECT count(*) FROM share_blocks").fetchone(),(1,))
            self.assertEqual(c.execute("SELECT hash FROM license_codes").fetchall(), [("used",)])
            self.assertEqual(c.execute("""SELECT (SELECT count(*) FROM sessions) +
                (SELECT count(*) FROM email_tokens) + (SELECT count(*) FROM invites) +
                (SELECT count(*) FROM public_orders)""").fetchone(), (0,))
            self.assertEqual(c.execute("SELECT count(*) FROM tallymint_runtime.sessions").fetchone(), (1,))
            self.assertEqual(c.execute("""INSERT INTO admin_audit(created,action,target,detail)
                VALUES (2,'a','b','c') RETURNING id""").fetchone(), (43,))
        with psycopg.connect(dsn) as c:
            c.execute("ALTER TABLE tallymint_runtime.shops ADD COLUMN future_data TEXT")
        with self.assertRaisesRegex(ValueError, "Schema drift"):
            pg.backup(self.root)
        self.assertEqual(list(self.root.glob("*.enc")), [archive])
