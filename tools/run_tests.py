"""Run unittest and retain machine-readable results without inventing coverage."""
from pathlib import Path
import hashlib,io,json,platform,sqlite3,sys,time,unittest
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
def source_manifest():
    return {p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
            for folder in ('certigrade','experiments','tests') for p in sorted((ROOT/folder).rglob('*'))
            if p.is_file() and p.suffix in {'.py','.sql','.js','.css','.html'}}
started=time.perf_counter();started_at=datetime.now(timezone.utc).isoformat();before=source_manifest()
suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'))
def test_ids(tests):
    for test in tests:
        if isinstance(test,unittest.TestSuite): yield from test_ids(test)
        else: yield test.id()
counts={}
for name in test_ids(suite):
    module=name.split('.')[0];counts[module]=counts.get(module,0)+1
stream=io.StringIO()
result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
out=ROOT/'artifacts';out.mkdir(exist_ok=True)
(out/'unittest_output.txt').write_text(stream.getvalue())
after=source_manifest();unchanged=before==after
(out/'unittest_source_manifest.json').write_text(json.dumps(after,indent=2,sort_keys=True)+'\n')
summary={'python':platform.python_version(),'sqlite':sqlite3.sqlite_version,'platform':platform.platform(),'tests_run':result.testsRun,'tests_by_module':counts,'failures':len(result.failures),'errors':len(result.errors),'skipped':len(result.skipped),'seconds':round(time.perf_counter()-started,3),'successful':result.wasSuccessful() and unchanged,'started_at':started_at,'finished_at':datetime.now(timezone.utc).isoformat(),'source_unchanged_during_suite':unchanged,'source_sha256':hashlib.sha256(json.dumps(after,sort_keys=True).encode()).hexdigest(),'scope':'Automated development-environment tests; not campus or live-model validation'}
(out/'unittest_summary.json').write_text(json.dumps(summary,indent=2))
print(stream.getvalue());print(json.dumps(summary,indent=2))
sys.exit(0 if result.wasSuccessful() and unchanged else 1)
