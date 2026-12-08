"""Repeating verification retains immutable benchmark evidence behind its alias."""
import json
from pathlib import Path
import tempfile
import unittest

from tools.run_release_verification import publish_benchmark_snapshot
from tools.release_evidence import sha256


class BenchmarkDeliveryTests(unittest.TestCase):
    def test_repeated_snapshots_preserve_old_and_new_exact_bytes_and_hashes(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);history=root/'benchmark_history';history.mkdir()
            latest=root/'v14_benchmark_demo.json';old=b'{"earlier": 1}\n';latest.write_bytes(old)
            first=history/'demo_first.json';one=b'{"run": "first"}\n';first.write_bytes(one)
            second=history/'demo_second.json';two=b'{"run": "second"}\n';second.write_bytes(two)
            first_hashes=publish_benchmark_snapshot(root,first)
            self.assertEqual(latest.read_bytes(),one)
            second_hashes=publish_benchmark_snapshot(root,second)
            self.assertEqual(latest.read_bytes(),two)
            self.assertEqual(first.read_bytes(),one);self.assertEqual(second.read_bytes(),two)
            self.assertEqual((history/('previous_'+sha256(old)+'.json')).read_bytes(),old)
            self.assertEqual((history/('previous_'+sha256(one)+'.json')).read_bytes(),one)
            for mapping in (first_hashes,second_hashes):
                for name,digest in mapping.items():
                    if name!='v14_benchmark_demo.json':self.assertEqual(sha256((root/name).read_bytes()),digest)
            self.assertEqual(second_hashes['v14_benchmark_demo.json'],sha256(two))
            self.assertFalse(list(root.glob('*.tmp')))

    def test_corrupt_existing_archive_stops_before_latest_snapshot_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);history=root/'benchmark_history';history.mkdir()
            latest=root/'v14_benchmark_demo.json';old=b'{"old": 1}\n';latest.write_bytes(old)
            (history/('previous_'+sha256(old)+'.json')).write_bytes(b'corrupted history')
            new=history/'demo_new.json';new.write_text(json.dumps({'new':1}))
            with self.assertRaisesRegex(ValueError,'hash/name mismatch'):publish_benchmark_snapshot(root,new)
            self.assertEqual(latest.read_bytes(),old)
            self.assertEqual(json.loads(new.read_text()),{'new':1})
