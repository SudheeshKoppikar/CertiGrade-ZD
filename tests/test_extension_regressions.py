"""Independent v1/v2 migration evidence using the frozen, released v2 schema.

The fixture is deliberately not derived from the current schema: otherwise a
migration test can silently cease to exercise its claimed starting version.
"""
import json
from pathlib import Path
import re
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from certigrade.service import AppError, Service
from certigrade.__main__ import check_database, backup_database
from certigrade.demo import PACKAGE

SCHEMA_V3 = Path(__file__).with_name('fixtures').joinpath('schema_v3.sql').read_text()
SCHEMA_V2 = Path(__file__).with_name('fixtures').joinpath('schema_v2.sql').read_text()


def legacy_database(path, version):
    schema = SCHEMA_V3 if version == '3' else SCHEMA_V2
    if version == '1':
        schema = schema.split('-- Additive integrity guards')[0]
        schema = schema.replace("VALUES('schema_version','2')", "VALUES('schema_version','1')")
        schema = re.sub(r'CREATE UNIQUE INDEX IF NOT EXISTS one_current_candidate.*?;\n', '', schema)
        schema = re.sub(r'CREATE TABLE IF NOT EXISTS response_replacements\(.*?;\n', '', schema, flags=re.S)
        schema = schema.replace(' UNIQUE(submitted_by,idempotency_key));', ' UNIQUE(package_id,candidate_code),UNIQUE(submitted_by,idempotency_key));')
    with sqlite3.connect(path) as db:
        db.executescript(schema)
        for i, role in enumerate(('owner', 'operator', 'reviewer', 'reviewer', 'moderator', 'release', 'auditor'), 1):
            db.execute('INSERT INTO users(id,username,password_hash,role,created_at) VALUES(?,?,?,?,?)', (i, f'legacy{i}', 'NOT_A_LOGIN_CREDENTIAL', role, '2026-09-18'))
        db.execute("INSERT INTO courses VALUES(1,'LEGACY','Frozen release migration exercise','2026-09-18')")
        db.executemany('INSERT INTO course_members VALUES(1,?)', [(i,) for i in range(1, 8)])
    svc = Service(path)
    users = {i: {'id': i} for i in range(1, 8)}
    # Direct core handlers avoid dependencies on newer extension tables while
    # producing historically valid released records with the normal validators.
    # Construct historical rows without invoking later-version workflow tables.
    with patch('certigrade.assurance.seal_review'), patch('certigrade.workflow.guard'), patch('certigrade.workflow.guard_package'), patch.object(Service, '_record_package_review'), patch.object(Service, '_guard_blind_participant'), patch('certigrade.integrations._notify'), svc._tx() as db:
        actors = {i: svc._user(db, user) for i, user in users.items()}
        pid = svc._action_package_save(db, actors[1], dict(PACKAGE, course_id=1))['id']
        svc._action_package_approve(db, actors[5], {'package_id': pid})
        rid = svc._action_submit(db, actors[2], {'package_id': pid, 'candidate_code': 'OLD001', 'answer': 'A stack is last in first out.', 'source_type': 'typed', 'idempotency_key': 'legacy-valid-submission'})['id']
        for i in (3, 4):
            svc._action_review(db, actors[i], {'response_id': rid, 'mark': 7, 'reason': 'Frozen pre-upgrade review', 'feedback': 'Retain this historical feedback.', 'criterion_marks': [{'id': 'C1', 'mark': 2}, {'id': 'C2', 'mark': 3}, {'id': 'C3', 'mark': 2}]})
        svc._action_adjudicate(db, actors[5], {'response_id': rid, 'mark': 7, 'reason': 'Frozen pre-upgrade moderation', 'feedback': 'Historical release.'})
        svc._action_release(db, actors[6], {'response_id': rid})
    return svc, rid


def snapshot(path):
    with sqlite3.connect(path) as db:
        return {table: db.execute(f'SELECT * FROM {table} ORDER BY 1').fetchall()
                for table in ('packages', 'responses', 'reviews', 'decisions', 'audit')}


class FrozenSchemaMigrationTests(unittest.TestCase):
    def test_real_v1_v2_and_v3_upgrade_preserve_released_rows_and_audit(self):
        for version in ('1', '2', '3'):
            with self.subTest(version=version), tempfile.TemporaryDirectory() as td:
                path = Path(td) / 'before.db'
                svc, rid = legacy_database(path, version)
                before = snapshot(path)
                backup = Path(td) / 'frozen-backup.db'
                backup_database(path, backup)
                svc.initialize()
                svc.initialize()
                checked = check_database(path)
                self.assertEqual(checked['schema_version'], '5')
                self.assertEqual(snapshot(path), before)
                self.assertEqual(snapshot(backup), before)
                self.assertEqual(check_database(backup)['schema_version'], version)
                with sqlite3.connect(path) as db:
                    self.assertEqual(db.execute('SELECT final_mark,status FROM responses WHERE id=?', (rid,)).fetchone(), (7.0, 'released'))
                    self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(), [])
                # A rollback target is a separate copy retaining its old version.
                restored = Path(td) / 'rollback.db'
                backup_database(backup, restored)
                self.assertEqual(check_database(restored)['schema_version'], version)
                self.assertEqual(snapshot(restored), before)

    def test_v2_upgrade_failure_rolls_back_new_tables_and_keeps_history(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / 'bad-foreign-key.db'
            svc, _ = legacy_database(path, '2')
            before = snapshot(path)
            with sqlite3.connect(path) as db:
                db.execute("INSERT INTO sessions VALUES('invalid-session',9999,'csrf',9999999999)")
                old_tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            with self.assertRaises(AppError):
                svc.initialize()
            with sqlite3.connect(path) as db:
                self.assertEqual(db.execute("SELECT value FROM metadata WHERE key='schema_version'").fetchone()[0], '2')
                self.assertEqual({r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}, old_tables)
                db.execute("DELETE FROM sessions WHERE token_hash='invalid-session'")
            self.assertEqual(snapshot(path), before)
            svc.initialize()
            self.assertEqual(check_database(path)['schema_version'], '5')

    def test_unknown_version_is_never_relabelled(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / 'unknown.db'
            svc, _ = legacy_database(path, '2')
            before = snapshot(path)
            with sqlite3.connect(path) as db:
                db.execute("UPDATE metadata SET value='999' WHERE key='schema_version'")
            with self.assertRaises(AppError):
                svc.initialize()
            self.assertEqual(snapshot(path), before)
            with sqlite3.connect(path) as db:
                self.assertEqual(db.execute("SELECT value FROM metadata WHERE key='schema_version'").fetchone()[0], '999')


if __name__ == '__main__':
    unittest.main()
