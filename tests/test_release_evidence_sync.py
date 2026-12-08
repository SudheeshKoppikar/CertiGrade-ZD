"""Release integrity checks reject plausible but stale or unsafe deliverables."""
import base64
import csv
import hashlib
import io
import json
from pathlib import Path
import stat
import tempfile
import unittest
import warnings
import zipfile

from tools.release_evidence import archive_members, sha256, source_archive, wheel_record, wheel_source


def wheel_bytes(contents, record_mutation=None):
    stream = io.BytesIO()
    record = 'certigrade_zd-1.4.0.dist-info/RECORD'
    rows = [[name, 'sha256=' + base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode().rstrip('='), str(len(data))]
            for name, data in contents.items()]
    rows.append([record, '', ''])
    if record_mutation:
        record_mutation(rows)
    text = io.StringIO(newline=''); csv.writer(text).writerows(rows)
    with zipfile.ZipFile(stream, 'w') as archive:
        for name, data in contents.items(): archive.writestr(name, data)
        archive.writestr(record, text.getvalue())
    stream.seek(0)
    return stream


class ReleaseEvidenceTests(unittest.TestCase):
    def source(self, root):
        (root / 'certigrade/static').mkdir(parents=True)
        (root / 'experiments').mkdir()
        (root / 'certigrade/__init__.py').write_text("__version__='1.4.0'\n")
        (root / 'certigrade/static/app.js').write_text('const release = 1;\n')
        (root / 'experiments/__init__.py').write_text('')
        (root / 'pyproject.toml').write_text('[project]\nname="certigrade-zd"\nversion="1.4.0"\n')
        return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob('*')
                if p.is_file() and p.suffix in {'.py', '.js'}} | {
                    'certigrade_zd-1.4.0.dist-info/METADATA': b'Name: certigrade-zd\nVersion: 1.4.0\n'}

    def test_valid_record_and_current_package_pass(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with zipfile.ZipFile(wheel_bytes(self.source(root))) as archive:
                self.assertTrue(wheel_record(archive)['all_hashes_verified'])
                self.assertTrue(wheel_source(archive, root)['all_source_bytes_match'])

    def test_wheel_omitted_gui_is_rejected_even_with_valid_record(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); contents = self.source(root)
            del contents['certigrade/static/app.js']
            with zipfile.ZipFile(wheel_bytes(contents)) as archive:
                wheel_record(archive)
                with self.assertRaisesRegex(ValueError, 'omits'): wheel_source(archive, root)

    def test_self_consistent_stale_wheel_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); contents = self.source(root)
            contents['certigrade/static/app.js'] = b'const release = 0;'
            with zipfile.ZipFile(wheel_bytes(contents)) as archive:
                wheel_record(archive)
                with self.assertRaisesRegex(ValueError, 'differ'): wheel_source(archive, root)

    def test_version_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); contents = self.source(root)
            contents['certigrade_zd-1.4.0.dist-info/METADATA'] = b'Name: certigrade-zd\nVersion: 1.3.0\n'
            with zipfile.ZipFile(wheel_bytes(contents)) as archive:
                with self.assertRaisesRegex(ValueError, 'version'): wheel_source(archive, root)

    def test_record_altered_hash_size_and_membership_are_rejected(self):
        for mutation in (lambda rows: rows[0].__setitem__(1, 'sha256=wrong'),
                         lambda rows: rows[0].__setitem__(2, '999'),
                         lambda rows: rows.pop(0), lambda rows: rows.append(rows[0])):
            with self.subTest(mutation=mutation), zipfile.ZipFile(wheel_bytes({'a.py': b'abc'}, mutation)) as archive:
                with self.assertRaises(ValueError): wheel_record(archive)

    def test_archive_cross_platform_unsafe_names_are_rejected(self):
        for name in ('../a', '/a', 'a/../b', 'a\\b', 'C:/b', 'CON.txt', 'a./b', 'a//b'):
            with self.subTest(name=name):
                stream = io.BytesIO()
                with zipfile.ZipFile(stream, 'w') as archive: archive.writestr(name, 'x')
                stream.seek(0)
                with zipfile.ZipFile(stream) as archive:
                    with self.assertRaises(ValueError): archive_members(archive)

    def test_archive_duplicates_aliases_and_symlinks_are_rejected(self):
        for names in (('a.py', 'a.py'), ('a.py', 'A.py')):
            stream = io.BytesIO()
            with warnings.catch_warnings():
                warnings.simplefilter('ignore', UserWarning)
                with zipfile.ZipFile(stream, 'w') as archive:
                    for name in names: archive.writestr(name, 'x')
            stream.seek(0)
            with zipfile.ZipFile(stream) as archive:
                with self.assertRaises(ValueError): archive_members(archive)
        stream = io.BytesIO(); link = zipfile.ZipInfo('link.py'); link.external_attr = (stat.S_IFLNK | 0o777) << 16
        with zipfile.ZipFile(stream, 'w') as archive: archive.writestr(link, '../outside')
        stream.seek(0)
        with zipfile.ZipFile(stream) as archive:
            with self.assertRaisesRegex(ValueError, 'Non-regular'): archive_members(archive)

    def test_archive_limits_are_enforced_before_extraction(self):
        with zipfile.ZipFile(wheel_bytes({'a.py': b'abc'})) as archive:
            with self.assertRaisesRegex(ValueError, 'bounds'): archive_members(archive, max_bytes=2)
            with self.assertRaisesRegex(ValueError, 'bounds'): archive_members(archive, max_members=1)

    def test_source_archive_requires_all_current_files_not_just_self_consistent_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / 'source'; root.mkdir(); (root / 'one.txt').write_text('one'); (root / 'two.txt').write_text('two')
            path = Path(directory) / 'source.zip'
            with zipfile.ZipFile(path, 'w') as archive:
                archive.writestr('certigrade/one.txt', 'one')
                archive.writestr('certigrade/MANIFEST_SHA256.json', json.dumps({'one.txt': sha256(b'one')}))
            with self.assertRaisesRegex(ValueError, 'omits'): source_archive(path, root)

    def test_source_archive_detects_changed_bytes_after_packaging(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / 'source'; root.mkdir(); (root / 'one.txt').write_text('one')
            path = Path(directory) / 'source.zip'
            with zipfile.ZipFile(path, 'w') as archive:
                archive.writestr('certigrade/one.txt', 'one')
                archive.writestr('certigrade/MANIFEST_SHA256.json', json.dumps({'one.txt': sha256(b'one')}))
            self.assertTrue(source_archive(path, root)['all_member_hashes_verified'])
            (root / 'one.txt').write_text('changed')
            with self.assertRaisesRegex(ValueError, 'differs'): source_archive(path, root)
