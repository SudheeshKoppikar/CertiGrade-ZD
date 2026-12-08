"""End-to-end synthetic workflow, report and consistent backup verification.
Run from project root: python tools/verify_system.py
"""
from pathlib import Path
import hashlib
import json
import sys
import tempfile
import time
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from certigrade.service import Service
from certigrade.demo import seed_demo
from certigrade.engine import evaluate
from certigrade.reports import export
from certigrade.__main__ import backup_database


def run():
    started=time.perf_counter(); checks=[]
    with tempfile.TemporaryDirectory() as td:
        s=Service(str(Path(td)/'system.sqlite3'));s.initialize(); credentials=seed_demo(s)
        users={name:s.login(name,account['password'])['user'] for name,account in credentials['accounts'].items()}
        for _ in range(20):
            result=s.work_one(evaluate)
            if not result or isinstance(result,dict) and not result.get('worked',False):break
        state=s.dispatch('state',users['moderator'],{})
        if len(state['responses'])!=5:raise AssertionError('Five synthetic responses expected')
        checks.append({'check':'five queued jobs processed','statuses':[r['status'] for r in state['responses']]})
        rid=state['responses'][0]['id']
        for name,total in [('reviewer1',6),('reviewer2',8)]:
            data={'response_id':rid,'mark':total,'reason':'Independent synthetic marking exercise','feedback':'Check explanation of the LIFO principle.', 'criterion_marks':[{'id':'C1','mark':total*.3},{'id':'C2','mark':total*.4},{'id':'C3','mark':total*.3}]}
            s.dispatch('review',users[name],data)
        s.dispatch('adjudicate',users['moderator'],{'response_id':rid,'mark':7,'reason':'Resolved the two independent synthetic reviews.','feedback':'The definition is correct; explain operations more precisely.'})
        s.dispatch('release',users['release'],{'response_id':rid})
        report=s.dispatch('report',users['release'],{'kind':'marks','course_id':credentials['course_id']})
        if len(report['rows'])!=1:raise AssertionError('Exactly one released record expected')
        checks.append({'check':'two reviewers plus independent moderation and release','released_rows':1})
        replay=s.dispatch('replay',users['analyst'],{'response_id':rid})
        if not replay['attempts'][0]['replay_check'].get('matches'):raise AssertionError('Deterministic replay did not match')
        checks.append({'check':'deterministic numerical replay','matches':True})
        s.dispatch('appeal',users['operator'],{'response_id':rid,'reason':'Synthetic appeal exercise requesting reassessment.'})
        if s.dispatch('report',users['release'],{'kind':'marks'})['rows']:raise AssertionError('Appealed mark must await new release')
        for name in ('reviewer1','reviewer2'):
            s.dispatch('review',users[name],{'response_id':rid,'mark':8,'reason':'Fresh independent appeal review.','feedback':'Explanation reconsidered against the rubric.','criterion_marks':[{'id':'C1','mark':2.4},{'id':'C2','mark':3.2},{'id':'C3','mark':2.4}]})
        s.dispatch('resolve_appeal',users['moderator2'],{'response_id':rid,'mark':8,'reason':'New independent moderator resolved the appeal.','feedback':'Revised synthetic assessment feedback.'})
        s.dispatch('release',users['release'],{'response_id':rid})
        checks.append({'check':'appeal with fresh reviews, new moderator and rerelease','revised_mark':8})
        report=s.dispatch('report',users['release'],{'kind':'marks','course_id':credentials['course_id']})
        samples=ROOT/'artifacts'/'sample_reports'; samples.mkdir(parents=True,exist_ok=True)
        for fmt in ('csv','xlsx','pdf','json'):
            (samples/f'synthetic_released_marks.{fmt}').write_bytes(export(report,fmt)[0])
        outputs=[]
        report_actor={'marks':'release','provisional':'moderator','feedback':'release','moderation':'moderator','appeals':'operator','evidence':'owner','workload':'operator','audit':'auditor','package':'owner','research':'analyst','errors':'operator','summary':'release','criterion':'moderator','release_history':'release'}
        for kind,name in report_actor.items():
            report=s.dispatch('report',users[name],{'kind':kind,'course_id':credentials['course_id']})
            for fmt in ('csv','xlsx','pdf','json'):
                content,mime=export(report,fmt)
                if not content:raise AssertionError('Empty report file')
                outputs.append({'report':kind,'format':fmt,'bytes':len(content)})
        checks.append({'check':'report generation','exports':outputs})
        audit=s.dispatch('audit_verify',users['auditor'],{})
        if not audit['valid']:raise AssertionError('Audit verification failed')
        checks.append({'check':'audit verification','result':audit})
        destination=backup_database(s.db_path,str(Path(td)/'backup.sqlite3'))
        restored=Service(destination)
        after=restored.dispatch('report',users['release'],{'kind':'marks','course_id':credentials['course_id']})
        if after['rows']!=s.dispatch('report',users['release'],{'kind':'marks','course_id':credentials['course_id']})['rows']:raise AssertionError('Backup results differ')
        checks.append({'check':'consistent backup reopened with same released marks','passed':True})
    return {'data_status':'synthetic software exercise only','elapsed_seconds':round(time.perf_counter()-started,3),'checks':checks}

if __name__=='__main__':
    result=run();out=ROOT/'artifacts'/'system_verification.json';out.parent.mkdir(exist_ok=True);out.write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
