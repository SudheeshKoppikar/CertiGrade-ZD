"""Reopen every v1.3 report with independent readers on populated synthetic data.

Fixtures exercise the real local database/workflows. The governance engine is
explicitly a synthetic provenance test double; outbound transport is injected.
No live model, student records, ERP endpoint or mail recipient is contacted.
"""
from contextlib import contextmanager
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'tools')]
from verify_extensions import read_back
from certigrade.reports import export
from certigrade.__main__ import check_database


@contextmanager
def fixture(cls):
    cls.setUpClass()
    case=cls()
    try:
        case.setUp()
        try:yield case
        finally:case.tearDown()
    finally:cls.tearDownClass()


def run():
    from test_academic import AcademicTests
    from test_workflow import WorkflowTests
    from test_delivery import DeliveryTests
    from test_governance import GovernanceTests
    from certigrade import delivery
    checks=[];databases=[]
    def reports(case,actor,requests):
        for request in requests:
            report=case.svc.dispatch('report',case.users[actor],dict(request,course_id=case.cid))
            assert report['rows'],request
            for fmt in ('csv','xlsx','pdf','json'):
                row=read_back(report,fmt);row['kind']=request['kind'];checks.append(row)
            if request['kind']=='academic_outcomes':
                for fmt in ('csv','xlsx','pdf','json'):
                    data,_=export(report,fmt)
                    (ROOT/'artifacts/sample_reports'/('synthetic_academic_outcomes.'+fmt)).write_bytes(data)
        databases.append(check_database(case.svc.db_path))

    with fixture(AcademicTests) as t:
        t.complete();course=t.course();semester=t.semester(course)
        outcomes=t.plan('outcomes',t.outcomes_config());t.survey(outcomes)
        cumulative=t.plan('cumulative',t.cumulative_config([course],[semester]))
        reports(t,'analyst',[{'kind':'academic_outcomes','plan_id':outcomes},
                             {'kind':'academic_survey','plan_id':outcomes},
                             {'kind':'academic_cumulative','plan_id':cumulative}])
    with fixture(WorkflowTests) as t:
        rid=t.submit();t.assign(rid)
        t.action('workflow_conflict_declare','reviewer2',response_id=rid,reason='Synthetic fixture recusal')
        t.issue(rid=rid)
        reports(t,'auditor',[{'kind':k} for k in ('workflow_assignments','workflow_conflicts','workflow_issues')])
    with fixture(DeliveryTests) as t:
        t.released();batch=t.batch()
        job=t.svc.dispatch('delivery_queue',t.users['release'],{'channel':'erp','batch_id':batch['id'],'idempotency_key':'v13-harness-erp'})
        sent=delivery.worker_once(t.svc,t.accepted)
        assert sent['status']=='sent' and sent['id']==job['id']
        reports(t,'auditor',[{'kind':'delivery_outbox'},{'kind':'delivery_attempts'}])
    with fixture(GovernanceTests) as t:
        asset=t.asset();labels=t.labels(range(20,40),'monitoring')
        t.act('governance_monitor',asset_id=asset['id'],label_ids=labels)
        assigned=t.act('governance_quick_assign','moderator2',asset_id=asset['id'],response_id=t.rids[44],assigned_to=t.users['owner']['id'],reason='SYNTHETIC verification')
        t.act('governance_quick_check',assignment_id=assigned['id'],outcome='confirm',reason='SYNTHETIC check',evidence='SYNTHETIC approved rubric')
        reports(t,'analyst',[{'kind':k} for k in ('governance_assets','governance_labels','governance_monitoring','governance_quickchecks')])
    kinds=sorted({row['kind'] for row in checks})
    assert len(kinds)==12 and len(checks)==48
    result={'data_status':'SYNTHETIC SOFTWARE VERIFICATION ONLY','report_kinds':len(kinds),'kinds':kinds,
            'format_combinations':len(checks),'passed':len(checks),'failed':0,'every_report_populated':True,
            'database_checks':databases,'checks':checks,
            'scope':'Actual local report generation and independent CSV/JSON/openpyxl/pypdf read-back; synthetic model provenance and injected ERP transport, no real-model or external-delivery acceptance.'}
    path=ROOT/'artifacts/v13_verification.json';path.write_text(json.dumps(result,indent=2)+'\n')
    print(f'{len(checks)}/{len(checks)} v1.3 report-format checks passed. Evidence: {path}')


if __name__=='__main__':run()
