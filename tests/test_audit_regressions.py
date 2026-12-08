"""Independent regression cases discovered by the v1.3 completeness audit."""
import sqlite3
import tempfile
import unittest
from pathlib import Path

from certigrade.service import Service
from certigrade.__main__ import check_database, backup_database


class SchemaAttestationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / 'source.sqlite3'
        Service(self.path).initialize()

    def tearDown(self):
        self.temp.cleanup()

    def mutate(self, *statements):
        with sqlite3.connect(self.path) as db:
            for statement in statements:
                db.execute(statement)

    def test_removed_review_immutability_trigger_is_not_a_valid_snapshot(self):
        self.mutate('DROP TRIGGER reviews_no_update')
        with self.assertRaises(ValueError):
            check_database(self.path)

    def test_same_name_noop_trigger_cannot_impersonate_schema_guard(self):
        self.mutate('DROP TRIGGER reviews_no_update',
                    'CREATE TRIGGER reviews_no_update BEFORE UPDATE ON reviews BEGIN SELECT 1; END')
        with self.assertRaises(ValueError):
            check_database(self.path)

    def test_missing_worker_unique_index_is_not_a_valid_snapshot(self):
        self.mutate('DROP INDEX one_live_job')
        with self.assertRaises(ValueError):
            check_database(self.path)

    def test_incomplete_guards_cannot_be_backed_up_as_verified_database(self):
        self.mutate('DROP TRIGGER audit_no_delete')
        destination = Path(self.temp.name) / 'rejected-backup.sqlite3'
        with self.assertRaises(ValueError):
            backup_database(self.path, destination)
        self.assertFalse(destination.exists())


if __name__ == '__main__':
    unittest.main()
