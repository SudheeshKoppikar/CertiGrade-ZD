"""Reproduce every v1.4 populated report in all four export formats.

Run from the extracted project root after requirements and test dependencies:
    python tools/verify_v14.py --output artifacts/v14_verification.json

Uses declared synthetic data, a real local B0 research execution and the actual
scheduled monitor/selective gate. No network, model endpoint or VCET records.
Independent JSON/CSV/openpyxl/pypdf readbacks use verify_extensions.read_back.
"""
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import argparse
import json
import platform
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from certigrade import assurance,curriculum,research,selective,study
from tools.verify_extensions import read_back
from tests import test_curriculum_v14 as curriculum_fixture
from tests import test_research_ops as research_fixture
from tests import test_intervention_integration as intervention_fixture
from tests import test_v14_assurance as assurance_fixture
from tests import test_v14_study as study_fixture


@contextmanager
def fixture(cls):
    cls.setUpClass()
    case=cls()
    try:
        case.setUp()
        try:yield case
        finally:
            try:case.tearDown()
            finally:case.doCleanups()
    finally:cls.tearDownClass()


def run():
    started=time.perf_counter();checks=[];exports=[];covered=set()
    def collect(case,kinds,actor='analyst'):
        for kind in kinds:
            assert kind not in covered,('Duplicate report coverage',kind)
            report=case.svc.dispatch('report',case.users[actor],{'kind':kind,'course_id':case.cid})
            assert report['rows'],('Expected populated report',kind)
            for fmt in ('json','csv','xlsx','pdf'):
                result=read_back(report,fmt);result['kind']=kind;exports.append(result)
            covered.add(kind)

    with fixture(curriculum_fixture.CurriculumTests) as case:
        sid=case.active_source()
        with case.svc.connect() as db:
            chunks=db.execute('SELECT count(*) FROM curriculum_chunks WHERE source_id=?',(sid,)).fetchone()[0]
            runs=db.execute('SELECT count(*) FROM curriculum_gold_runs WHERE source_id=?',(sid,)).fetchone()[0]
        assert chunks>0 and runs>0
        checks.append({'check':'Approved original source, immutable chunks and passed real BM25 gold retrieval gate','passed':True,'chunks':chunks,'runs':runs})
        collect(case,curriculum.REPORT_KINDS)

    with fixture(assurance_fixture.AssuranceTests) as case:
        case.test_correction_and_evidence_report_formats()
        collect(case,['assurance_corrections','assurance_evidence'])
        checks.append({'check':'Persisted blind correction and exact source/answer evidence links','passed':True})

    with fixture(assurance_fixture.MonitoringScheduleTests) as case:
        case.test_real_monitor_to_selective_feedback_and_stale_revocation()
        collect(case,['assurance_monitoring',*selective.REPORT_KINDS,'operations_metrics'])
        checks.append({'check':'Actual 20-label scheduled monitor, approved policy, system quick route, faculty verification, formative feedback, stale revocation and no-label suspension','passed':True,'monitoring_labels':20,'health_or_probability_mocks':False,'scheduling_clock_backdated_minutes':6,'official_release_created':False})

    with fixture(study_fixture.StudyV14Tests) as case:
        case.allocate()
        for index in range(3):
            who='subject'+str(index)
            for assignment in case.assignments(who):case.finish(who,assignment)
            case.action('study_feedback',who,protocol_id=case.pidstudy,items=[3]*9+[None],comments={'force_review':'Synthetic critical contradiction'},raw_dc_is_probability=False)
        collect(case,study.REPORT_KINDS)
        checks.append({'check':'All three counterbalanced study conditions completed by three isolated synthetic participants, including final judgments and questionnaire','passed':True,'participants':3,'assignments':9})

    with fixture(research_fixture.ResearchOperationsTests) as case:
        dataset=case.dataset();job=case.queue(dataset,bootstrap=100)
        outcome=research.worker_once(case.svc)
        assert outcome['status']=='done',outcome
        detail=case.act('research_run_detail','analyst',run_id=job['id'])
        result=detail['attempts'][0]['body']
        assert result['artifacts']['split_audit']['valid']
        assert result['predictions'] and set(row['method'] for row in result['predictions'])=={'B0'}
        collect(case,[k for k in research.REPORT_KINDS if k not in {'operations_metrics','intervention_pairs','intervention_summary'}])
        checks.append({'check':'Queued approved dataset executes actual B0 lexical research workflow, leakage audit and held-out metrics','passed':True,'run_id':job['id'],'injected_runner':False,'predictions':len(result['predictions']),'manifest_origin':result['manifest'].get('origin')})

    with fixture(intervention_fixture.InterventionIntegrationTests) as case:
        job,result=case.finish()
        pairs=result['artifacts']['intervention_pairs']
        assert pairs and result['manifest']['kind']=='paired_intervention_audit'
        assert result['artifacts']['split_audit']['valid']
        assert all(row['split']=='test' for row in result['predictions'])
        collect(case,['intervention_pairs','intervention_summary'])
        checks.append({'check':'Approved queued paired intervention audit executes the actual bounded engine for frozen held-out synthetic answers and both report projections',
                       'passed':True,'run_id':job['id'],'injected_runner':False,'pair_count':len(pairs),
                       'prediction_count':len(result['predictions']),'manifest_origin':result['manifest']['origin'],
                       'official_release_created':False})

    expected={kind for module in (curriculum,selective,study,assurance,research) for kind in module.REPORT_KINDS}
    assert covered==expected,{'missing':sorted(expected-covered),'unexpected':sorted(covered-expected)}
    assert len(exports)==4*len(expected) and all(entry['row_count']>0 and entry['read_back']=='passed' for entry in exports)
    return {'status':'passed','created_at':datetime.now(timezone.utc).isoformat(),'python':platform.python_version(),
            'elapsed_seconds':round(time.perf_counter()-started,3),'scope':'Synthetic functional integration and independent export readback; not live-model, browser or VCET acceptance.',
            'new_report_kinds':sorted(expected),'report_kind_count':len(expected),'export_count':len(exports),'checks':checks,'exports':exports}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',default='artifacts/v14_verification.json')
    args=parser.parse_args();result=run();destination=Path(args.output);destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_text(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({'status':result['status'],'report_kind_count':result['report_kind_count'],'export_count':result['export_count'],'output':str(destination),'elapsed_seconds':result['elapsed_seconds']}))


if __name__=='__main__':main()
