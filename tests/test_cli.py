"""Recovery commands must not create, accept or overwrite invalid databases."""
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from certigrade.service import Service
from certigrade.__main__ import backup_database, check_database, main

class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        self.source=self.root/'source.sqlite3'
        self.service=Service(self.source); self.service.initialize()
        self.service.bootstrap_admin('admin','Synthetic-test-only!')
    def tearDown(self): self.temp.cleanup()
    def test_missing_check_does_not_create_database(self):
        path=self.root/'absent.sqlite3'
        with self.assertRaisesRegex(ValueError,'does not exist'): check_database(path)
        self.assertFalse(path.exists())
    def test_unrelated_sqlite_rejected(self):
        path=self.root/'other.sqlite3'
        with sqlite3.connect(path) as c:c.execute('CREATE TABLE unrelated(id INTEGER)')
        with self.assertRaisesRegex(ValueError,'required tables'): check_database(path)
        with self.assertRaisesRegex(ValueError,'required tables'): backup_database(path,self.root/'bad-copy.sqlite3')
        self.assertFalse((self.root/'bad-copy.sqlite3').exists())
    def test_backup_snapshot_valid_and_matches_audit_head(self):
        original=check_database(self.source)
        dest=self.root/'new folder'/'copy #1.sqlite3'
        backup_database(self.source,dest)
        self.assertEqual(check_database(dest),original)
    def test_existing_destination_untouched(self):
        dest=self.root/'existing.sqlite3'; dest.write_bytes(b'do not overwrite')
        with self.assertRaisesRegex(ValueError,'already exists'):backup_database(self.source,dest)
        self.assertEqual(dest.read_bytes(),b'do not overwrite')
    def test_same_path_refused(self):
        with self.assertRaisesRegex(ValueError,'must differ'):backup_database(self.source,self.source)
        self.assertTrue(check_database(self.source)['audit_valid'])
    def test_tampered_audit_refused_without_writing_backup(self):
        with sqlite3.connect(self.source) as c:
            triggers = c.execute("SELECT name,sql FROM sqlite_master WHERE type='trigger' AND tbl_name='audit'").fetchall()
            for row in triggers:
                c.execute('DROP TRIGGER "'+row[0].replace('"','""')+'"')
            c.execute("UPDATE audit SET timestamp='tampered-time'")
            for _, sql in triggers: c.execute(sql)
        dest=self.root/'tampered.sqlite3'
        with self.assertRaisesRegex(ValueError,'audit-chain'):backup_database(self.source,dest)
        self.assertFalse(dest.exists())
    def test_unsupported_schema_refused(self):
        with sqlite3.connect(self.source) as c:c.execute("UPDATE metadata SET value='999' WHERE key='schema_version'")
        with self.assertRaisesRegex(ValueError,'Unsupported'):check_database(self.source)
    def test_failed_backup_removes_only_its_new_output(self):
        dest=self.root/'failed.sqlite3'
        with patch('certigrade.__main__.time.monotonic',side_effect=[0,100]):
            with self.assertRaises(TimeoutError):backup_database(self.source,dest)
        self.assertFalse(dest.exists())
        self.assertTrue(check_database(self.source)['audit_valid'])
    def test_foreign_key_corruption_refused(self):
        with sqlite3.connect(self.source) as c:
            c.execute('PRAGMA foreign_keys=OFF')
            c.execute('INSERT INTO course_members VALUES(999,999)')
        with self.assertRaisesRegex(ValueError,'foreign-key'):check_database(self.source)
    def test_invalid_initial_password_does_not_leave_unusable_database(self):
        import io
        path=self.root/'new-init.sqlite3'
        for passwords in (['different1','different2'],['short','short']):
            with self.subTest(passwords=passwords), patch('sys.argv',['certigrade','--db',str(path),'init']), patch('certigrade.__main__.getpass.getpass',side_effect=passwords), patch('sys.stderr',new=io.StringIO()):
                with self.assertRaises(SystemExit) as error:main()
                self.assertEqual(error.exception.code,1)
                self.assertFalse(path.exists())
    def test_demo_credentials_collision_does_not_create_database(self):
        import io
        path=self.root/'new-demo.sqlite3';creds=self.root/'existing.json';creds.write_text('preserve')
        with patch('sys.argv',['certigrade','--db',str(path),'demo','--credentials',str(creds)]), patch('sys.stderr',new=io.StringIO()):
            with self.assertRaises(SystemExit):main()
        self.assertFalse(path.exists());self.assertEqual(creds.read_text(),'preserve')

    def test_offline_mfa_recovery_revokes_sessions_and_audits(self):
        import io
        login=self.service.login('admin','Synthetic-test-only!')
        with self.service.connect() as db:db.execute('INSERT INTO mfa_credentials(user_id,secret_ciphertext,enabled,expires_at,created_at) VALUES(?,?,1,0,?)',(login['user']['id'],'encrypted-test-seed','test'))
        with patch('sys.argv',['certigrade','--db',str(self.source),'mfa-reset','--username','admin','--reason','Verified recovery drill']),patch('sys.stdout',new=io.StringIO()):main()
        with self.service.connect() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM mfa_credentials').fetchone()[0],0)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM sessions').fetchone()[0],0)
            self.assertEqual(db.execute('SELECT action FROM audit ORDER BY seq DESC LIMIT 1').fetchone()[0],'mfa_offline_recovery')
        self.assertTrue(check_database(self.source)['audit_valid'])

    def test_schema4_check_rejects_missing_extension_tables(self):
        with sqlite3.connect(self.source) as db:db.execute('DROP TABLE mfa_credentials')
        with self.assertRaisesRegex(ValueError,'schema version 5'):check_database(self.source)

if __name__=='__main__':unittest.main()
