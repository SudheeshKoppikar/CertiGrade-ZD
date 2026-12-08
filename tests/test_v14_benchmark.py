"""Benchmark output must never disguise failed live requests as demo success."""
import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from tests.test_service import PACKAGE
from tools import v14_benchmark as b


class BenchmarkTests(unittest.TestCase):
    def test_demo_is_labeled_and_manifest_excludes_raw_answer(self):
        cases=[{'id':'a','answer':'Isolation and virtual memory.'}]
        result=b.benchmark(PACKAGE,cases,mode='demo',workers=2,repetitions=2,warmups=1)
        self.assertEqual(result['attempts'],2);self.assertEqual(result['successful_attempts'],2)
        self.assertTrue(result['synthetic']);self.assertFalse(result['academic_acceptance'])
        self.assertEqual(len(result['warmups']),1)
        self.assertNotIn('answer',result['results'][0]);self.assertEqual(len(result['results'][0]['answer_sha256']),64)
        self.assertLessEqual(result['all_attempt_latency_seconds']['p50'],result['all_attempt_latency_seconds']['p99'])

    def test_missing_live_model_recorded_as_failure_and_no_demo_fallback(self):
        cases=[{'id':'a','answer':'Isolation and virtual memory.'}]
        with patch.object(b,'OllamaProvider',side_effect=ConnectionError('local model service unavailable')):
            result=b.benchmark(PACKAGE,cases,mode='live',model='pinned',expected_digest='a'*64)
        self.assertFalse(result['synthetic']);self.assertEqual(result['failure_rate'],1);self.assertEqual(result['successful_attempts'],0)
        self.assertIsNone(result['successful_latency_seconds']['p95']);self.assertIn('ConnectionError',result['results'][0]['failure_type'])

    def test_live_digest_mismatch_cannot_run_judge(self):
        class WrongDigest:
            metadata={'model_digest':'b'*64}
        with patch.object(b,'OllamaProvider',return_value=WrongDigest()),patch.object(b,'evaluate') as evaluator:
            result=b.benchmark(PACKAGE,[{'id':'a','answer':'test'}],mode='live',model='pinned',expected_digest='a'*64)
        evaluator.assert_not_called();self.assertEqual(result['failure_rate'],1)

    def test_invalid_configuration_and_percentile_definition(self):
        self.assertEqual(b.percentile([0,10],.95),9.5);self.assertIsNone(b.percentile([],.5))
        cases=[{'id':'a','answer':'test'}]
        for args in ({'mode':'live'},{'workers':True},{'repetitions':0},{'warmups':-1},{'mode':'unrecognized'}):
            with self.subTest(args=args),self.assertRaises(ValueError):b.benchmark(PACKAGE,cases,**args)
        with self.assertRaises(ValueError):b.benchmark(PACKAGE,cases*2)

    def test_existing_output_refused_before_any_benchmark_or_input_read(self):
        with tempfile.TemporaryDirectory() as folder:
            output=Path(folder)/'retained.json';output.write_bytes(b'previous research evidence\n')
            args=['v14_benchmark.py','--package','absent-package.json','--cases','absent-cases.json','--mode','demo','--output',str(output)]
            errors=io.StringIO()
            with patch.object(b.sys,'argv',args),patch.object(b,'benchmark') as run,contextlib.redirect_stderr(errors):
                with self.assertRaises(SystemExit) as stopped:b.main()
            self.assertEqual(stopped.exception.code,2);run.assert_not_called()
            self.assertIn('choose a new filename',errors.getvalue())
            self.assertEqual(output.read_bytes(),b'previous research evidence\n')

    def test_exclusive_publication_preserves_writer_that_wins_race(self):
        with tempfile.TemporaryDirectory() as folder:
            output=Path(folder)/'race.json';original_link=os.link
            def competing_writer(source,destination):
                Path(destination).write_bytes(b'other complete result\n')
                return original_link(source,destination)
            with patch.object(b.os,'link',side_effect=competing_writer):
                with self.assertRaisesRegex(FileExistsError,'appeared during execution'):
                    b.write_result_exclusive(output,{'result':'new result'})
            self.assertEqual(output.read_bytes(),b'other complete result\n')
            self.assertEqual([p.name for p in Path(folder).iterdir()],['race.json'])

    def test_symlink_output_never_follows_or_changes_its_target(self):
        with tempfile.TemporaryDirectory() as folder:
            target=Path(folder)/'missing-target.json';output=Path(folder)/'linked.json'
            try:output.symlink_to(target)
            except (OSError,NotImplementedError) as exc:
                # An unsupported OS symlink creation is a test failure, not a
                # silent declaration that target-following was exercised.
                self.fail('Cannot exercise symlink protection on this host: '+str(exc))
            with self.assertRaisesRegex(FileExistsError,'already exists'):
                b.write_result_exclusive(output,{'result':'must not be written'})
            self.assertTrue(output.is_symlink());self.assertFalse(target.exists())

    def test_publication_failure_leaves_no_partial_result_or_temporary_file(self):
        with tempfile.TemporaryDirectory() as folder:
            output=Path(folder)/'failed.json'
            with patch.object(b.os,'link',side_effect=OSError('hard links unavailable')):
                with self.assertRaisesRegex(OSError,'supporting hard links'):
                    b.write_result_exclusive(output,{'result':'complete but unpublished'})
            self.assertEqual(list(Path(folder).iterdir()),[])
            with self.assertRaises(ValueError):b.write_result_exclusive(output,{'invalid':float('nan')})
            self.assertFalse(output.exists())

    def test_cli_retains_complete_failed_run_and_original_stdout_contract(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);package=root/'package.json';cases=root/'cases.json';output=root/'new'/'result.json'
            package.write_text(json.dumps(PACKAGE));cases.write_text('[{"id":"a","answer":"test"}]')
            result={'mode':'live','attempts':1,'successful_attempts':0,'failure_rate':1,'academic_acceptance':False,'details':'retained failure'}
            args=['v14_benchmark.py','--package',str(package),'--cases',str(cases),'--mode','live','--output',str(output)]
            stdout=io.StringIO()
            with patch.object(b.sys,'argv',args),patch.object(b,'benchmark',return_value=result),contextlib.redirect_stdout(stdout):
                self.assertEqual(b.main(),1)
            self.assertEqual(json.loads(output.read_text()),result)
            self.assertEqual(json.loads(stdout.getvalue()),{k:result[k] for k in ('mode','attempts','successful_attempts','failure_rate','academic_acceptance')})
            self.assertEqual([p.name for p in output.parent.iterdir()],['result.json'])
