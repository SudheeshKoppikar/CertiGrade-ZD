"""Package source, guides and recorded evidence; independently verify all bytes.

Run after the final tests, wheel build and document render. The destination must
be outside the project so a previous ZIP cannot recursively include itself.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED = {'__pycache__', '.venv', 'venv', '.git', 'node_modules', 'build'}


def package(output):
    output = output.resolve()
    if output.is_relative_to(ROOT):
        raise ValueError('Write the ZIP outside the project directory')
    files = []
    for path in sorted(ROOT.rglob('*')):
        relative = path.relative_to(ROOT)
        if any(p in EXCLUDED or p.endswith('.egg-info') for p in relative.parts):
            continue
        if path.is_symlink():
            raise ValueError('Release must not contain symbolic links: ' + str(relative))
        if not path.is_file() or path.suffix in {'.pyc', '.pyo'}:
            continue
        if path.name == 'MANIFEST_SHA256.json':
            continue
        if path.suffix in {'.db', '.sqlite', '.sqlite3', '.pem', '.key'} or 'credentials' in path.name.lower():
            raise ValueError('Do not ship a database, credential file or private key: ' + str(relative))
        files.append(path)
    manifest = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    manifest_path = ROOT / 'MANIFEST_SHA256.json'
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix('.zip.tmp')
    with zipfile.ZipFile(temporary, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in [*files, manifest_path]:
            archive.write(path, 'certigrade/' + path.relative_to(ROOT).as_posix())
    with zipfile.ZipFile(temporary) as archive:
        if archive.testzip() is not None:
            raise ValueError('ZIP integrity check failed')
        expected = {'certigrade/' + p for p in manifest} | {'certigrade/MANIFEST_SHA256.json'}
        if len(archive.namelist()) != len(expected) or set(archive.namelist()) != expected:
            raise ValueError('ZIP membership does not match the manifest')
        saved = json.loads(archive.read('certigrade/MANIFEST_SHA256.json'))
        if saved != manifest:
            raise ValueError('Archived manifest differs')
        for name, digest in saved.items():
            if hashlib.sha256(archive.read('certigrade/' + name)).hexdigest() != digest:
                raise ValueError('Archived bytes differ: ' + name)
    temporary.replace(output)
    result = {'filename': output.name, 'bytes': output.stat().st_size,
              'sha256': hashlib.sha256(output.read_bytes()).hexdigest(),
              'manifest_files': len(manifest), 'zip_members': len(manifest) + 1,
              'all_member_hashes_verified': True,
              'scope': 'Archive membership, decompression integrity and exact file hashes; not institutional acceptance.'}
    output.with_suffix('.verification.json').write_text(json.dumps(result, indent=2) + '\n')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT.parent / 'release' / 'CertiGrade_ZD_Implementation_Package.zip')
    print(json.dumps(package(parser.parse_args().output), indent=2))
