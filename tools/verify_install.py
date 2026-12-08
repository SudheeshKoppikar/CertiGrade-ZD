"""Verify wheel RECORD/source bytes, isolated imports and fresh SQLite setup.

Extraction uses the existing Python environment: this is neither an isolated
dependency installation nor evidence that the production HTTP server ran.
"""
import argparse
from datetime import datetime, timezone
import importlib.metadata
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

try:
    from .release_evidence import ROOT, sha256, wheel_record, wheel_source
except ImportError:
    from release_evidence import ROOT, sha256, wheel_record, wheel_source


def run(wheel):
    wheel = Path(wheel).resolve()
    with tempfile.TemporaryDirectory(prefix='certigrade-install-') as temp:
        root = Path(temp); target = root / 'site'; target.mkdir()
        with zipfile.ZipFile(wheel) as archive:
            record = wheel_record(archive)
            source = wheel_source(archive)
            archive.extractall(target)
        code = """
import sys,json
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import certigrade,experiments,experiments.run,experiments.workflow,experiments.predictors,certigrade.diagnostics,certigrade.replay
from certigrade.service import Service,EXTENSIONS,extension_modules
from certigrade.__main__ import check_database
assert certigrade.__version__==sys.argv[3]
target=Path(sys.argv[1]).resolve()
modules=[certigrade,experiments,experiments.run,experiments.workflow,experiments.predictors,certigrade.diagnostics,certigrade.replay,*extension_modules()]
for module in modules:
 assert Path(module.__file__).resolve().is_relative_to(target),module.__name__
package=Path(certigrade.__file__).parent
for name in ('schema.sql',*(n+'_schema.sql' for n in EXTENSIONS),'schema_history/v1.sql','schema_history/v2.sql','schema_history/v3.sql','schema_history/v4.sql','static/curriculum_ui.js','static/selective_ui.js','static/study_ui.js','static/assurance_ui.js','static/research_ui.js','static/index.html','static/app.js','static/extension_ui.js','static/v13_ui.js','static/style.css'):
 assert (package/name).is_file(),name
svc=Service(sys.argv[2]);svc.initialize()
schema=check_database(sys.argv[2])
assert schema['integrity']=='ok' and schema['audit_valid'] is True and not schema['foreign_key_errors'] and schema['schema_objects']['verified'] is True
print(json.dumps({'version':certigrade.__version__,'schema':schema,'modules':[m.__name__ for m in modules],'assets_present':True,'experiments_imported':True,'all_imports_from_extracted_wheel':True}))
"""
        result = subprocess.run([sys.executable, '-I', '-c', code, str(target), str(root / 'new.db'), source['version']],
                                cwd=root, capture_output=True, text=True, check=True, timeout=120)
        evidence = json.loads(result.stdout)
        deps = {}
        for name in ('reportlab', 'waitress', 'Pillow', 'cryptography'):
            try:
                deps[name] = importlib.metadata.version(name)
            except importlib.metadata.PackageNotFoundError:
                deps[name] = None
        evidence.update(wheel=wheel.name, wheel_sha256=sha256(wheel.read_bytes()), passed=True,
                        recorded_at=datetime.now(timezone.utc).isoformat(), record=record, source=source,
                        runtime_dependency_versions=deps,
                        scope='Wheel RECORD and exact source bytes, isolated imports from the extracted wheel, packaged static/SQL files and fresh database initialization; not a clean dependency-download or production-server test')
        return evidence


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('wheel', type=Path)
    parser.add_argument('--out', type=Path, default=Path('artifacts/install_verification.json'))
    args = parser.parse_args()
    result = run(args.wheel)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))
