"""Concurrent SQLite intake and worker verification with synthetic fixture output."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse,json,platform,sqlite3,sys,tempfile,time
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from certigrade.service import Service
from certigrade.demo import PACKAGE
from certigrade.__main__ import check_database

def run(count=200,workers=8):
    with tempfile.TemporaryDirectory(prefix='cgzd-load-') as temp:
        path=Path(temp)/'load.db';svc=Service(path);svc.initialize()
        admin=svc.bootstrap_admin('admin','synthetic-load-password');users={}
        cid=svc.dispatch('course_create',admin,{'code':'LOAD','title':'Synthetic concurrency'})['id']
        for role in ('owner','operator','moderator','analyst'):
            uid=svc.dispatch('user_create',admin,{'username':role,'password':'synthetic-load-password','role':role})['id']
            users[role]={'id':uid,'username':role,'role':role};svc.dispatch('member_add',admin,{'course_id':cid,'user_id':uid})
        pid=svc.dispatch('package_save',users['owner'],{**PACKAGE,'course_id':cid})['id'];svc.dispatch('package_approve',users['moderator'],{'package_id':pid})
        def intake(i):
            local=Service(path);data={'package_id':pid,'candidate_code':f'LOAD{i:06d}','answer':'Stack push pop last in first out undo.','idempotency_key':f'load-{i}'}
            first=local.dispatch('submit',users['operator'],data);again=local.dispatch('submit',users['operator'],data)
            assert first['id']==again['id'] and again['duplicate']
            local.dispatch('enqueue',users['operator'],{'response_id':first['id']});return first['id']
        started=time.perf_counter()
        with ThreadPoolExecutor(max_workers=workers) as pool:ids=list(pool.map(intake,range(count)))
        intake_seconds=time.perf_counter()-started
        def fixture(package,answer):return {'analytic_mark':5,'fuzzy_mark':5,'route':'full_review','criteria':[],'calibrated_probability':None,'flags':['SYNTHETIC_LOAD_FIXTURE'],'manifest':{'provider':{'name':'SYNTHETIC_LOAD_FIXTURE'}}}
        def consume(_):
            local=Service(path);n=0
            while local.work_one(fixture).get('worked'):n+=1
            return n
        started=time.perf_counter()
        with ThreadPoolExecutor(max_workers=workers) as pool:claims=list(pool.map(consume,range(workers)))
        worker_seconds=time.perf_counter()-started
        started=time.perf_counter();state=svc.dispatch('state',users['analyst'],{'page_size':50});state_seconds=time.perf_counter()-started
        with svc.connect() as db:
            result=tuple(db.execute('SELECT COUNT(*),COUNT(DISTINCT response_id) FROM results').fetchone())
            statuses={r[0]:r[1] for r in db.execute('SELECT status,COUNT(*) FROM jobs GROUP BY status')}
            reviewed=db.execute("SELECT COUNT(*) FROM responses WHERE status='awaiting_review'").fetchone()[0]
        assert len(set(ids))==count and sum(claims)==count and result==(count,count) and statuses=={'done':count} and reviewed==count
        assert len(state['responses'])==min(count,50) and state['pagination']['total']==count
        return {'passed':True,'responses':count,'concurrent_workers':workers,'idempotent_retries':count,'unique_results':result[1],'jobs':statuses,'worker_claim_counts':claims,'intake_seconds':round(intake_seconds,4),'worker_seconds':round(worker_seconds,4),'page_50_seconds':round(state_seconds,4),'python':platform.python_version(),'sqlite':sqlite3.sqlite_version,'integrity':check_database(path),'scope':'Local synthetic concurrency and worker fencing; no live model, OCR load or VCET network capacity certification'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--responses',type=int,default=200);p.add_argument('--workers',type=int,default=8);p.add_argument('--out',type=Path,default=ROOT/'artifacts/load_verification.json');a=p.parse_args()
    if not 1<=a.responses<=10000 or not 1<=a.workers<=32:p.error('responses 1–10000; workers 1–32')
    result=run(a.responses,a.workers);a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
