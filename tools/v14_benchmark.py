#!/usr/bin/env python3
"""Reproducible hardware/model benchmark; every failed request remains in output.

python tools/v14_benchmark.py --package examples/package.json --cases cases.json --mode demo --output benchmark.json
Live mode requires --model and --expected-digest. It makes actual local Ollama
requests; absence of the pinned model is a measured failure, not a skipped pass.
Input cases: [{"id":"case-1","answer":"..."}]. Never use identifying student text.
"""
from __future__ import annotations
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import platform
try:
    import resource
except ImportError:  # Windows has no resource module.
    resource=None
import statistics
import sys
import tempfile
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from certigrade.engine import DemoProvider, OllamaProvider, canonical, evaluate, validate_package


def percentile(values,p):
    if not values:return None
    values=sorted(values);position=(len(values)-1)*p;low=int(position);high=min(low+1,len(values)-1)
    return values[low]+(position-low)*(values[high]-values[low])


def benchmark(package,cases,mode='demo',model=None,expected_digest=None,repetitions=1,workers=1,warmups=0):
    validate_package(package)
    if mode not in {'demo','live'}:raise ValueError('mode must be demo or live')
    if mode=='live' and (not model or not expected_digest):raise ValueError('Live mode requires a model and expected digest')
    if not isinstance(cases,list) or not 1<=len(cases)<=10000:raise ValueError('cases must contain 1..10000 records')
    if any(not isinstance(c,dict) or not isinstance(c.get('id'),str) or not c['id'] or not isinstance(c.get('answer'),str) for c in cases):raise ValueError('Each case requires textual id and answer')
    if len({c['id'] for c in cases})!=len(cases):raise ValueError('Case IDs must be unique')
    if any(isinstance(v,bool) or not isinstance(v,int) for v in (workers,repetitions,warmups)) or not 1<=workers<=16 or not 1<=repetitions<=100 or not 0<=warmups<=20:raise ValueError('Invalid worker, repetition or warmup count')
    def one(task):
        case,repetition,warmup=task;begin=time.perf_counter()
        item={'case_id':case['id'],'repetition':repetition,'warmup':warmup,'answer_sha256':hashlib.sha256(case['answer'].encode()).hexdigest(),'success':False}
        try:
            provider=DemoProvider() if mode=='demo' else OllamaProvider(model=model)
            if mode=='live' and provider.metadata.get('model_digest')!=expected_digest:raise ValueError('Installed model digest differs from the required digest')
            result=evaluate(package,case['answer'],provider=provider,seed=42+repetition)
            item.update(success=result.get('analytic_mark') is not None and result.get('fuzzy_mark') is not None and 'automated_scoring_stopped' not in result.get('flags',[]),
                        flags=result.get('flags',[]),manifest_sha256=hashlib.sha256(canonical(result.get('manifest',{})).encode()).hexdigest(),provider=provider.metadata,
                        judge_calls=getattr(provider,'calls',None),route=result.get('route'),result_sha256=hashlib.sha256(canonical(result).encode()).hexdigest())
            if not item['success']:item['failure']='Engine returned a stopped or unavailable score; inspect flags and replay locally'
        except Exception as exc:
            item.update(failure=str(exc),failure_type=type(exc).__name__)
        item['latency_seconds']=time.perf_counter()-begin
        return item
    warmup_results=[one((cases[i%len(cases)],i,True)) for i in range(warmups)]
    tasks=[(c,r,False) for r in range(repetitions) for c in cases]
    start=time.perf_counter()
    with ThreadPoolExecutor(max_workers=workers) as pool:results=list(pool.map(one,tasks))
    elapsed=time.perf_counter()-start;success=[r for r in results if r['success']];latencies=[r['latency_seconds'] for r in results];good=[r['latency_seconds'] for r in success]
    memory=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss if resource else None
    hardware={'platform':platform.platform(),'python':platform.python_version(),'processor':platform.processor(),'logical_cpus':os.cpu_count(),
              'process_peak_rss_bytes':(memory if sys.platform=='darwin' else memory*1024) if memory is not None else None,'gpu_measurement':None,'gpu_note':'GPU allocation/utilization is not measured by this portable runner'}
    try:hardware['physical_memory_bytes']=os.sysconf('SC_PAGE_SIZE')*os.sysconf('SC_PHYS_PAGES')
    except (AttributeError,ValueError,OSError):hardware['physical_memory_bytes']=None
    return {'schema':'certigrade-benchmark-v1','mode':mode,'academic_acceptance':False,'synthetic':mode=='demo',
            'scope':'Actual end-to-end engine requests including provider construction; HTTP GUI and database load are separate tests',
            'package_sha256':hashlib.sha256(canonical(package).encode()).hexdigest(),'case_manifest_sha256':hashlib.sha256(canonical([{'id':c['id'],'answer_sha256':hashlib.sha256(c['answer'].encode()).hexdigest()} for c in cases]).encode()).hexdigest(),
            'workers':workers,'repetitions':repetitions,'hardware':hardware,'elapsed_seconds':elapsed,'attempts':len(results),'successful_attempts':len(success),
            'failure_rate':(len(results)-len(success))/len(results),'attempts_per_second':len(results)/elapsed,'successful_requests_per_second':len(success)/elapsed,
            'all_attempt_latency_seconds':{'p50':percentile(latencies,.5),'p95':percentile(latencies,.95),'p99':percentile(latencies,.99)},
            'successful_latency_seconds':{'p50':percentile(good,.5),'p95':percentile(good,.95),'p99':percentile(good,.99)},
            'warmups':warmup_results,'results':results,'notes':['No inference of grading accuracy from latency.','Failed attempts remain in the denominator.','Peak RSS covers the client process, not the external model server.']}


def _new_output(path):
    """Reject existing names, including dangling symlinks, before model calls."""
    path=Path(path)
    try:path.lstat()
    except FileNotFoundError:return path
    raise FileExistsError('Benchmark output already exists; choose a new filename: '+str(path))


def write_result_exclusive(path,result):
    """Publish a complete result atomically without replacing existing evidence.

    mkstemp creates an O_EXCL temporary file in the destination directory.
    A hard link then publishes the flushed complete bytes only if the final
    name is absent. Unlike a check followed by rename/replace, this also
    rejects a competing writer or a symlink created after the initial check.
    Filesystems without hard-link support fail explicitly, without falling
    back to an overwriting publication method.
    """
    path=_new_output(path)
    content=json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False)+'\n'
    path.parent.mkdir(parents=True,exist_ok=True)
    descriptor,temporary=tempfile.mkstemp(prefix='.'+path.name+'.',suffix='.tmp',dir=path.parent)
    try:
        with os.fdopen(descriptor,'w',encoding='utf-8',newline='\n') as stream:
            stream.write(content);stream.flush();os.fsync(stream.fileno())
        try:os.link(temporary,path)
        except FileExistsError as exc:
            raise FileExistsError('Benchmark output appeared during execution; existing evidence was preserved: '+str(path)) from exc
        except OSError as exc:
            raise OSError('Cannot atomically publish benchmark output; use a local filesystem supporting hard links: '+str(path)) from exc
    finally:
        Path(temporary).unlink(missing_ok=True)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--package',required=True);p.add_argument('--cases',required=True);p.add_argument('--output',required=True);p.add_argument('--mode',choices=['demo','live'],required=True);p.add_argument('--model');p.add_argument('--expected-digest');p.add_argument('--repetitions',type=int,default=1);p.add_argument('--workers',type=int,default=1);p.add_argument('--warmups',type=int,default=0)
    args=p.parse_args()
    try:output=_new_output(args.output)
    except OSError as exc:p.error(str(exc))
    result=benchmark(json.loads(Path(args.package).read_text()),json.loads(Path(args.cases).read_text()),args.mode,args.model,args.expected_digest,args.repetitions,args.workers,args.warmups)
    try:write_result_exclusive(output,result)
    except OSError as exc:p.error(str(exc))
    print(json.dumps({k:result[k] for k in ('mode','attempts','successful_attempts','failure_rate','academic_acceptance')}))
    return 0 if result['successful_attempts']==result['attempts'] else 1
if __name__=='__main__':raise SystemExit(main())
