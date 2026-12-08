"""Independent byte-level checks used by the release verification tools."""
from __future__ import annotations

import base64
import csv
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import stat
import tomllib
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE_SUFFIXES = {'.py', '.sql', '.js', '.css', '.html'}


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def manifest(root=ROOT, include_tools=False):
    folders = ('certigrade', 'experiments', 'tests') + (('tools',) if include_tools else ())
    result = {p.relative_to(root).as_posix(): sha256(p.read_bytes())
              for folder in folders for p in sorted((root / folder).rglob('*'))
              if p.is_file() and p.suffix in SOURCE_SUFFIXES}
    if include_tools:
        extra = list(root.glob('requirements*.txt')) + list((root / 'experiments').glob('requirements*.txt')) + list((root / 'tools').glob('*.mjs'))
        extra += [root / 'pyproject.toml', root / 'docs/use_cases.json']
        extra += [p for p in (root / 'examples').rglob('*') if p.is_file()]
        for p in sorted(extra):
            if p.is_file():
                result[p.relative_to(root).as_posix()] = sha256(p.read_bytes())
    return result


def manifest_hash(value):
    return sha256(json.dumps(value, sort_keys=True).encode())


def archive_members(archive, max_bytes=250_000_000, max_members=5000):
    """Reject aliases/traversal/special files before extraction on any platform."""
    infos = archive.infolist()
    if len(infos) > max_members or sum(i.file_size for i in infos) > max_bytes:
        raise ValueError('Archive exceeds release verification bounds')
    names, folded = set(), set()
    files = {}
    for item in infos:
        name = item.filename
        parts = name.rstrip('/').split('/')
        reserved = {'con', 'prn', 'aux', 'nul', *(f'com{i}' for i in range(1, 10)), *(f'lpt{i}' for i in range(1, 10))}
        if (not name or '\\' in name or ':' in name or name.startswith('/')
                or any(p in {'', '.', '..'} or p.endswith((' ', '.')) for p in parts)
                or any(p.split('.')[0].casefold() in reserved for p in parts)
                or any(ord(c) < 32 or ord(c) == 127 for c in name)
                or PurePosixPath(name).is_absolute()):
            raise ValueError('Unsafe archive member: ' + repr(name))
        alias = name.rstrip('/').casefold()
        if name in names or alias in folded:
            raise ValueError('Duplicate or case-aliased archive member: ' + name)
        names.add(name); folded.add(alias)
        mode = (item.external_attr >> 16) & 0xFFFF
        kind = stat.S_IFMT(mode)
        if kind not in (0, stat.S_IFREG, stat.S_IFDIR) or stat.S_ISLNK(mode):
            raise ValueError('Non-regular archive member: ' + name)
        if item.flag_bits & 1:
            raise ValueError('Encrypted release member: ' + name)
        if not item.is_dir():
            files[name] = item
    return files


def wheel_record(archive):
    files = archive_members(archive)
    records = [name for name in files if name.endswith('.dist-info/RECORD')]
    if len(records) != 1:
        raise ValueError('Wheel must contain exactly one RECORD')
    record = records[0]
    observed = {}
    for row in csv.reader(io.StringIO(archive.read(record).decode('utf-8'))):
        if len(row) != 3 or row[0] in observed:
            raise ValueError('Invalid or duplicate wheel RECORD row')
        observed[row[0]] = row[1:]
    if set(observed) != set(files):
        raise ValueError('Wheel RECORD membership mismatch')
    for name, (encoded, size) in observed.items():
        if name == record:
            if encoded or size:
                raise ValueError('RECORD self-entry must have empty hash and size')
            continue
        content = archive.read(name)
        actual = 'sha256=' + base64.urlsafe_b64encode(hashlib.sha256(content).digest()).decode().rstrip('=')
        if encoded != actual or size != str(len(content)):
            raise ValueError('Wheel RECORD digest/size mismatch: ' + name)
    return {'record': record, 'files': len(files), 'all_hashes_verified': True}


def wheel_source(archive, root=ROOT):
    """Compare all wheel package bytes, and require every executable source asset."""
    files = archive_members(archive)
    packaged = {name for name in files if name.startswith(('certigrade/', 'experiments/'))}
    required = {name for name in manifest(root) if name.startswith(('certigrade/', 'experiments/'))}
    if not required <= packaged:
        raise ValueError('Wheel omits executable source assets: ' + ', '.join(sorted(required - packaged)))
    hashes = {}
    for name in sorted(packaged):
        path = root / name
        if not path.is_file() or path.is_symlink() or archive.read(name) != path.read_bytes():
            raise ValueError('Wheel bytes differ from source: ' + name)
        hashes[name] = sha256(path.read_bytes())
    metadata = [name for name in files if name.endswith('.dist-info/METADATA')]
    if len(metadata) != 1:
        raise ValueError('Wheel must contain exactly one METADATA')
    from email.parser import BytesParser
    meta = BytesParser().parsebytes(archive.read(metadata[0]))
    project = tomllib.loads((root / 'pyproject.toml').read_text(encoding='utf-8'))['project']
    import re
    normalize = lambda name: re.sub(r'[-_.]+', '-', str(name)).lower()
    if normalize(meta['Name']) != normalize(project['name']) or meta['Version'] != project['version']:
        raise ValueError('Wheel distribution/version differs from project metadata')
    return {'files': len(hashes), 'manifest_sha256': manifest_hash(hashes),
            'version': project['version'], 'all_source_bytes_match': True}


def source_inventory(root=ROOT):
    """Expected distributable files, independent of the ZIP's own manifest."""
    result = set()
    for path in root.rglob('*'):
        relative = path.relative_to(root)
        if any(part in {'__pycache__', '.venv', 'venv', '.git', 'node_modules', 'build'}
               or part.endswith('.egg-info') for part in relative.parts):
            continue
        if path.is_symlink():
            raise ValueError('Source deliverable contains symlink: ' + str(relative))
        if not path.is_file() or path.suffix in {'.pyc', '.pyo'} or path.name == 'MANIFEST_SHA256.json':
            continue
        if path.suffix.lower() in {'.db', '.sqlite', '.sqlite3', '.pem', '.key'} or 'credentials' in path.name.lower():
            raise ValueError('Source deliverable contains private runtime data: ' + str(relative))
        result.add(relative.as_posix())
    return result


def source_archive(path, root=ROOT):
    """Independently read an exported source ZIP; do not execute its code."""
    with zipfile.ZipFile(path) as archive:
        files = archive_members(archive)
        manifest_name = 'certigrade/MANIFEST_SHA256.json'
        if manifest_name not in files:
            raise ValueError('Source archive manifest is missing')
        recorded = json.loads(archive.read(manifest_name))
        if not isinstance(recorded, dict) or not recorded:
            raise ValueError('Source archive manifest is invalid')
        if set(recorded) != source_inventory(root):
            raise ValueError('Source archive omits or adds current deliverable files')
        expected = {'certigrade/' + name for name in recorded} | {manifest_name}
        if expected != set(files):
            raise ValueError('Source ZIP membership differs from manifest')
        for name, expected_hash in recorded.items():
            content = archive.read('certigrade/' + name)
            if sha256(content) != expected_hash:
                raise ValueError('Source ZIP content hash mismatch: ' + name)
            source = root / name
            if not source.is_file() or source.is_symlink() or source.read_bytes() != content:
                raise ValueError('Source ZIP differs from current deliverable: ' + name)
        return {'archive': Path(path).name, 'sha256': sha256(Path(path).read_bytes()),
                'manifest_files': len(recorded), 'all_member_hashes_verified': True,
                'all_archived_bytes_match_current_source': True}
