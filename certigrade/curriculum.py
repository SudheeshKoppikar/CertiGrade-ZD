"""Governed local curriculum ingestion, anchored chunks and explicit gold retrieval gates.

Source licenses are faculty declarations, never automatically inferred. All documents
remain course scoped. Only independently approved sources with a current passed gate
may be copied into a package; old package snapshots never silently change.
"""
from __future__ import annotations
import base64
import binascii
import datetime as dt
import hashlib
import io
import json
import math
import re
import tempfile
import zipfile
from pathlib import Path
import xml.etree.ElementTree as ET
from .service import AppError, _id, _json, _now, _text
from . import ingestion, retrieval

ACTIONS = {'curriculum_upload', 'curriculum_download', 'curriculum_source_approve', 'curriculum_source_status',
           'curriculum_gold_save', 'curriculum_gold_approve', 'curriculum_gold_run', 'curriculum_bind_preview', 'curriculum_package_activate', 'curriculum_package_gold_save', 'curriculum_package_gold_approve', 'curriculum_package_gold_run'}
READ_ACTIONS = {'curriculum_download', 'curriculum_bind_preview'}
LONG_ACTIONS = {'curriculum_upload', 'curriculum_gold_run', 'curriculum_package_gold_run'}
REPORT_ROLES = {'curriculum_register': {'owner','operator','reviewer','moderator','release','analyst','auditor'},
                'curriculum_retrieval_tests': {'owner','moderator','analyst','auditor'}}
REPORT_KINDS = tuple(REPORT_ROLES)
FACULTY = {'owner','reviewer','moderator','release'}
MAX_BYTES = 8 * 1024 * 1024
MAX_EXTRACTED = 200000


def _date(value, name, optional=False):
    if optional and value in (None, ''): return None
    try:
        if not isinstance(value,str) or dt.date.fromisoformat(value).isoformat()!=value: raise ValueError()
    except (ValueError,TypeError): raise AppError(name+' must be YYYY-MM-DD')
    return value


def _enum(value, choices, label):
    if not isinstance(value,str) or value not in choices: raise AppError('Invalid '+label)
    return value


def _source(svc,db,user,sid,content=False,live=False):
    row=db.execute('SELECT * FROM curriculum_sources WHERE id=?',(_id(sid,'source_id'),)).fetchone()
    if not row: raise AppError('Curriculum source not found',404)
    svc._course(db,user,row['course_id'],live)
    if content and row['access_class']=='faculty_restricted' and user['role'] not in FACULTY:
        raise AppError('This source restricts content to authorized faculty',403)
    return row


def _chunks(db,sid):
    return [dict(r) for r in db.execute('SELECT * FROM curriculum_chunks WHERE source_id=? ORDER BY ordinal',(sid,))]


def _check_source(row,chunks):
    if hashlib.sha256(row['original']).hexdigest()!=row['original_sha256']:
        raise AppError('Curriculum original checksum mismatch',409)
    if any(hashlib.sha256(c['text'].encode()).hexdigest()!=c['text_sha256'] or c['end_offset']-c['start_offset']!=len(c['text']) for c in chunks):
        raise AppError('Curriculum chunk checksum or anchor mismatch',409)
    if retrieval.digest([{k:c[k] for k in ('chunk_key','ordinal','anchor','start_offset','end_offset','text','text_sha256','tags_json')} for c in chunks])!=row['content_sha256']:
        raise AppError('Curriculum chunk manifest mismatch',409)


def _latest_gold(db,sid):
    return db.execute('SELECT g.*,a.approved_by FROM curriculum_gold_sets g LEFT JOIN curriculum_gold_approvals a ON a.gold_id=g.id WHERE g.source_id=? ORDER BY g.id DESC LIMIT 1',(sid,)).fetchone()


def _gate(db,source):
    gold=_latest_gold(db,source['id'])
    if not gold or not gold['approved_by']: return None
    if gold['source_sha256']!=source['content_sha256'] or retrieval.digest(json.loads(gold['config_json']))!=gold['config_sha256']:
        raise AppError('Gold relevance set integrity mismatch',409)
    run=db.execute('SELECT * FROM curriculum_gold_runs WHERE gold_id=? ORDER BY id DESC LIMIT 1',(gold['id'],)).fetchone()
    if not run or not run['passed']: return None
    result=json.loads(run['result_json'])
    if retrieval.digest(result)!=run['result_sha256'] or result.get('passed') is not True or result.get('gold_sha256')!=gold['config_sha256']:
        raise AppError('Retrieval gate run integrity mismatch',409)
    return run


def _status(db,source):
    approved=db.execute('SELECT * FROM curriculum_source_approvals WHERE source_id=?',(source['id'],)).fetchone()
    event=db.execute('SELECT * FROM curriculum_source_events WHERE source_id=? ORDER BY id DESC LIMIT 1',(source['id'],)).fetchone()
    status=event['action'] if event else 'approved' if approved else 'draft'
    if status=='active':
        gate=_gate(db,source)
        if not gate or gate['id']!=event['gold_run_id']: status='gate_pending'
    return status,approved,event


def _parse_document(raw,filename,ocr=False,language='eng'):
    """Bounded plain text/DOCX extraction and local Poppler PDF/OCR extraction."""
    suffix=Path(filename).suffix.lower()
    segments=[]; parser={'version':'curriculum-parser-1','ocr_used':False,'language':None}
    if suffix=='.txt':
        try: text=raw.decode('utf-8-sig')
        except UnicodeDecodeError as exc: raise AppError('Text files must use UTF-8') from exc
        if '\x00' in text: raise AppError('Text contains NUL characters')
        segments=[('text:1',text)]; fmt='txt'; parser['engine']='utf-8-text'
    elif suffix=='.docx':
        try:
            with zipfile.ZipFile(io.BytesIO(raw)) as archive:
                entries=archive.infolist()
                if len(entries)>1000 or sum(e.file_size for e in entries)>20_000_000 or any(e.flag_bits&1 for e in entries):
                    raise AppError('DOCX exceeds bounded archive size or is encrypted',413)
                if len({e.filename for e in entries})!=len(entries): raise AppError('DOCX has duplicate archive entries')
                xml=archive.read('word/document.xml')
                if len(xml)>5_000_000 or b'<!DOCTYPE' in xml or b'<!ENTITY' in xml: raise AppError('Unsafe or oversized DOCX XML',413)
                tree=ET.fromstring(xml); ns='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
                for i,paragraph in enumerate(tree.iter(ns+'p'),1):
                    text=''.join(n.text or '' for n in paragraph.iter(ns+'t'))
                    if text.strip(): segments.append((f'paragraph:{i}',text))
        except (zipfile.BadZipFile,KeyError,ET.ParseError,OSError) as exc: raise AppError('Invalid DOCX document',422) from exc
        fmt='docx'; parser['engine']='stdlib-docx-paragraphs';parser['scope']='Main document paragraphs and table text; images/headers/footnotes require separate reviewed source.'
    elif suffix=='.pdf':
        if not raw.startswith(b'%PDF-'): raise AppError('PDF extension does not match file bytes')
        with tempfile.TemporaryDirectory(prefix='certigrade-curriculum-') as tmp:
            root=Path(tmp); path=root/'source.pdf';path.write_bytes(raw)
            info=ingestion._run([ingestion._tool('pdfinfo'),str(path)],root,output_limit=65536).decode('utf-8','replace')
            match=re.search(r'^Pages:\s+(\d+)\s*$',info,re.M)
            if not match or not 1<=int(match[1])<=10: raise AppError('Split curriculum PDFs into 1–10 page source versions',413)
            if re.search(r'^Encrypted:\s+yes',info,re.M|re.I): raise AppError('Encrypted PDF sources are not accepted')
            extracted=ingestion._run([ingestion._tool('pdftotext'),'-layout','-enc','UTF-8',str(path),'-'],root,timeout=30,output_limit=800000).decode('utf-8')
            pages=extracted.split('\f')
            if pages and not pages[-1].strip(): pages.pop()
            if len(pages)!=int(match[1]): raise AppError('PDF text page count does not match original',422)
            missing=[i for i,text in enumerate(pages) if not text.strip()]
            if missing and not ocr: raise AppError('PDF contains pages without text; enable OCR and verify every extracted page',422)
            if missing:
                _,images=ingestion.render_document(raw)
                provenance=[]
                for i in missing:
                    result=ingestion._ocr([images[i]],language);pages[i]=result['text']
                    provenance.append({'page':i+1,'engine':result['engine'],'word_count':result['word_count'],'mean_confidence':result['mean_confidence'],
                                       **{k:v for k,v in result['pages'][0].items() if k not in {'tsv','page'}}})
                parser.update(ocr_used=True,language=language,ocr_pages=provenance)
            segments=[(f'page:{i+1}',text) for i,text in enumerate(pages)]
        fmt='pdf';parser['engine']='poppler-pdftotext'+('+tesseract' if parser['ocr_used'] else '')
    else: raise AppError('Curriculum files must be UTF-8 TXT, PDF or DOCX')
    if not segments or any(not text.strip() for _,text in segments): raise AppError('Every source segment must contain inspectable text',422)
    if sum(len(t) for _,t in segments)>MAX_EXTRACTED: raise AppError('Extracted source exceeds 200,000 characters; split into smaller sources',413)
    parser['anchors']=[anchor for anchor,_ in segments]
    return fmt,segments,parser


def chunk_segments(segments,tags=None,chunk_size=2000):
    rows=[];tags_json=_json(tags or {})
    for anchor,text in segments:
        position=0
        while position<len(text):
            end=min(position+chunk_size,len(text))
            if end<len(text):
                boundary=text.rfind(' ',position+chunk_size//2,end)
                if boundary>position: end=boundary+1
            part=text[position:end]
            if part.strip():
                ordinal=len(rows)+1
                rows.append({'chunk_key':f'C{ordinal:04d}','ordinal':ordinal,'anchor':anchor,'start_offset':position,'end_offset':end,
                             'text':part,'text_sha256':hashlib.sha256(part.encode()).hexdigest(),'tags_json':tags_json})
            position=end
    if not 1<=len(rows)<=100: raise AppError('A curriculum source must produce 1–100 chunks; split the document',413)
    return rows


def _upload_request(svc,db,user,data):
    svc._role(user,'owner');cid=svc._course(db,user,data.get('course_id'),True)
    if data.get('rights_confirmed') is not True: raise AppError('Confirm source reproduction and assessment-use authority')
    key=_text(data,'source_key',80)
    if not re.fullmatch('[A-Za-z0-9_.-]+',key): raise AppError('Source key uses letters, digits, underscore, dot or hyphen')
    filename=_text(data,'filename',200)
    if Path(filename).name!=filename or '\\' in filename or any(ord(c)<32 for c in filename): raise AppError('Source filename must not contain paths or control characters')
    start=_date(data.get('effective_from'),'effective_from');end=_date(data.get('effective_until'),'effective_until',True)
    if end and end<start: raise AppError('Effective end must not precede start')
    meta={'course_id':cid,'source_key':key,'title':_text(data,'title',200),'version_label':_text(data,'version_label',50),'filename':filename,
          'rights_basis':_enum(data.get('rights_basis'),{'institution_owned','permission','open_license','public_domain'},'rights basis'),
          'rights_reference':_text(data,'rights_reference',2000),'access_class':_enum(data.get('access_class','course'),{'course','faculty_restricted'},'access class'),
          'effective_from':start,'effective_until':end}
    tags=data.get('tags',{})
    if not isinstance(tags,dict) or set(tags)-{'module','co','concepts'}: raise AppError('Source tags permit module, co, concepts only')
    for name,values in tags.items():
        if not isinstance(values,list) or len(values)>40 or any(not isinstance(v,str) or not v.strip() or len(v)>100 for v in values):
            raise AppError('Each tag field must be an array of at most 40 short labels')
    value=data.get('content_base64')
    if not isinstance(value,str) or len(value)>((MAX_BYTES+2)//3)*4: raise AppError('Curriculum upload exceeds 8 MiB',413)
    try: raw=base64.b64decode(value,validate=True)
    except (ValueError,binascii.Error) as exc: raise AppError('Invalid base64 source bytes') from exc
    if not 1<=len(raw)<=MAX_BYTES: raise AppError('Curriculum upload must contain 1 byte to 8 MiB',413)
    if not isinstance(data.get('ocr_if_needed',False),bool): raise AppError('ocr_if_needed must be boolean')
    language=data.get('ocr_language','eng')
    if not isinstance(language,str) or not re.fullmatch(r'[a-z]{3}(?:\+[a-z]{3}){0,3}',language): raise AppError('Invalid installed OCR language code')
    old=db.execute('SELECT id,original_sha256 FROM curriculum_sources WHERE course_id=? AND source_key=? AND version_label=?',(cid,key,meta['version_label'])).fetchone()
    if old: raise AppError('Source version already exists; inspect it or use a new version label',409)
    return meta,raw,tags


def execute(svc,user,name,data):
    if name=='curriculum_package_gold_run': return _execute_package_gold(svc,user,data)
    if name=='curriculum_upload':
        with svc._tx(read_only=True) as db:
            actor=svc._user(db,user);meta,raw,tags=_upload_request(svc,db,actor,data)
        fmt,segments,parser=_parse_document(raw,meta['filename'],data.get('ocr_if_needed',False),data.get('ocr_language','eng'))
        chunks=chunk_segments(segments,tags);manifest=retrieval.digest(chunks)
        with svc._tx() as db:
            actor=svc._user(db,user);again,again_raw,again_tags=_upload_request(svc,db,actor,data)
            if again!=meta or again_raw!=raw or again_tags!=tags: raise AppError('Upload changed during parsing',409)
            fields=list(meta)+['format','original','original_sha256','parser_json','content_sha256','author_id','created_at']
            values=list(meta.values())+[fmt,raw,hashlib.sha256(raw).hexdigest(),_json(parser),manifest,actor['id'],_now()]
            sid=db.execute('INSERT INTO curriculum_sources('+','.join(fields)+') VALUES('+','.join('?' for _ in fields)+')',values).lastrowid
            for c in chunks: db.execute('INSERT INTO curriculum_chunks(source_id,chunk_key,ordinal,anchor,start_offset,end_offset,text,text_sha256,tags_json) VALUES(?,?,?,?,?,?,?,?,?)',(sid,*c.values()))
            svc._audit(db,actor['id'],name,sid,meta['course_id'],{'content_sha256':manifest,'chunks':len(chunks),'rights_basis':meta['rights_basis']})
            return {'id':sid,'status':'draft','chunks':len(chunks),'parser':parser}
    if name!='curriculum_gold_run': raise AppError('Unknown curriculum long action',404)
    with svc._tx(read_only=True) as db:
        actor=svc._user(db,user);svc._role(actor,'owner','moderator')
        source=_source(svc,db,actor,data.get('source_id'),True,True);chunks=_chunks(db,source['id']);_check_source(source,chunks)
        gold=_latest_gold(db,source['id'])
        if not gold or not gold['approved_by']: raise AppError('Latest gold relevance set needs independent approval',409)
        config=json.loads(gold['config_json']);gold_id=gold['id'];source_id=source['id'];source_hash=source['content_sha256']
    try:
        result=run_gold(source,chunks,config)
    except Exception as exc:
        result={'passed':False,'query_count':0,'k':config['retrieval'].get('top_k',5),'metrics':{'recall':None,'mrr':None,'ndcg':None},
                'queries':[],'retrieval_traces':[],'source_sha256':source_hash,'thresholds':config['thresholds'],
                'error':type(exc).__name__+': '+str(exc)[:1000],
                'interpretation':'Retrieval execution failed. No metric or successful validation is claimed.'}
    result['gold_sha256']=gold['config_sha256']
    with svc._tx() as db:
        actor=svc._user(db,user);svc._role(actor,'owner','moderator');current=_source(svc,db,actor,source_id,True,True)
        newest=_latest_gold(db,source_id)
        if not newest or newest['id']!=gold_id or not newest['approved_by'] or current['content_sha256']!=source_hash:
            raise AppError('Gold/source changed during retrieval; run the current approved version',409)
        rid=db.execute('INSERT INTO curriculum_gold_runs(gold_id,source_id,result_json,result_sha256,passed,actor_id,created_at) VALUES(?,?,?,?,?,?,?)',(gold_id,source_id,_json(result),retrieval.digest(result),int(result['passed']),actor['id'],_now())).lastrowid
        svc._audit(db,actor['id'],name,rid,current['course_id'],{'source_id':source_id,'gold_id':gold_id,'passed':result['passed']})
        return {'id':rid,**result}


def _gold_config(data,chunks):
    cfg=data.get('config')
    if not isinstance(cfg,dict) or set(cfg)!={'queries','retrieval','thresholds','judgments_complete'}: raise AppError('Gold config requires queries, retrieval, thresholds, judgments_complete')
    if cfg['judgments_complete'] is not True: raise AppError('Confirm relevance judgments cover the complete frozen chunk pool')
    queries=cfg['queries'];ids={c['chunk_key'] for c in chunks}
    if not isinstance(queries,list) or not 1<=len(queries)<=20: raise AppError('Provide 1–20 faculty gold queries')
    seen=set()
    for q in queries:
        if not isinstance(q,dict) or set(q)!={'id','query','relevance'}: raise AppError('Each query needs id, query and relevance')
        key=_text(q,'id',50);_text(q,'query',2000)
        if key in seen: raise AppError('Gold query IDs must be unique')
        seen.add(key);labels=q['relevance']
        if not isinstance(labels,dict) or set(labels)!=ids: raise AppError('Each gold query must label every frozen chunk, including zero-relevance chunks')
        if any(isinstance(v,bool) or not isinstance(v,int) or not 0<=v<=3 for v in labels.values()) or not any(labels.values()):
            raise AppError('Relevance grades are integers 0–3 with at least one relevant chunk per query')
    thresholds=cfg['thresholds']
    if not isinstance(thresholds,dict) or set(thresholds)!={'min_recall','min_mrr','min_ndcg','min_queries'}: raise AppError('Gold thresholds require min_recall,min_mrr,min_ndcg,min_queries')
    for key in ('min_recall','min_mrr','min_ndcg'):
        v=thresholds[key]
        if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not 0<v<=1: raise AppError('Gold metric thresholds must be positive in (0,1]')
    n=thresholds['min_queries']
    if isinstance(n,bool) or not isinstance(n,int) or not 1<=n<=20 or len(queries)<n: raise AppError('Gold set does not satisfy declared minimum queries')
    try: retrieval.validate_options({'retrieval':cfg['retrieval']})
    except (ValueError,TypeError) as exc: raise AppError(str(exc)) from exc
    return json.loads(_json(cfg))


def retrieval_metrics(ranking,relevance,k):
    if not isinstance(relevance,dict) or not relevance or not any(relevance.values()): raise ValueError('Gold labels with relevant judgments required')
    if len(set(ranking))!=len(ranking) or any(key not in relevance for key in ranking): raise ValueError('Ranking contains duplicate or unjudged chunk IDs')
    selected=ranking[:k];relevant={key for key,value in relevance.items() if value>0}
    recall=len(relevant&set(selected))/len(relevant)
    reciprocal=next((1/(i+1) for i,key in enumerate(selected) if relevance[key]>0),0.)
    dcg=sum((2**relevance[key]-1)/math.log2(i+2) for i,key in enumerate(selected))
    ideal=sum((2**grade-1)/math.log2(i+2) for i,grade in enumerate(sorted(relevance.values(),reverse=True)[:k]))
    return {'recall':recall,'mrr':reciprocal,'ndcg':dcg/ideal}


def run_gold(source,chunks,config,embedding_provider=None,reranker_provider=None,evidence_override=None):
    from . import engine
    rows=[];traces=[];k=config['retrieval'].get('top_k',5)
    for query in config['queries']:
        package={'question':query['query'],'exam_date':source['effective_from'],'criteria':[{'id':'gold','label':query['query'],'concepts':[]}],
                 'evidence':[{'id':c['chunk_key'],'text':c['text'],'title':source['title'],'effective_date':source['effective_from'],**({'effective_until':source['effective_until']} if source['effective_until'] else {})} for c in chunks],
                 'retrieval':config['retrieval']}
        if evidence_override is not None: package['evidence']=evidence_override
        # Compatible with the engine hook; candidate selection is identical to live retrieval.
        found=engine.retrieve(package,embedding_provider=embedding_provider,reranker_provider=reranker_provider)
        ranking=[r['id'] for r in found['criteria']['gold']['sources']]
        metrics=retrieval_metrics(ranking,query['relevance'],k)
        rows.append({'query_id':query['id'],'ranking':ranking,**metrics})
        traces.append(found)
    mean={key:sum(row[key] for row in rows)/len(rows) for key in ('recall','mrr','ndcg')}
    passed=len(rows)>=config['thresholds']['min_queries'] and all(all(row[key]>=config['thresholds']['min_'+key] for key in mean) for row in rows)
    return {'passed':passed,'query_count':len(rows),'k':k,'metrics':mean,'queries':rows,'retrieval_traces':traces,
            'source_sha256':source['content_sha256'],'thresholds':config['thresholds'],
            'interpretation':'Metrics use independently approved explicit judgments for every frozen chunk. All individual queries must meet each threshold. No unseen online query receives an invented nDCG.'}


def _latest_package_gold(db,pid):
    return db.execute('SELECT g.*,a.approved_by FROM curriculum_package_gold_sets g LEFT JOIN curriculum_package_gold_approvals a ON a.gold_id=g.id WHERE g.package_id=? ORDER BY g.id DESC LIMIT 1',(pid,)).fetchone()


def _package_gate(db,package):
    gold=_latest_package_gold(db,package['id'])
    if not gold or not gold['approved_by']: return None
    content=json.loads(package['data']) if isinstance(package['data'],str) else package['data']
    if gold['package_sha256']!=retrieval.digest(content) or gold['config_sha256']!=retrieval.digest(json.loads(gold['config_json'])):
        raise AppError('Combined-package gold input integrity mismatch',409)
    run=db.execute('SELECT * FROM curriculum_package_gold_runs WHERE gold_id=? ORDER BY id DESC LIMIT 1',(gold['id'],)).fetchone()
    if not run or not run['passed']: return None
    result=json.loads(run['result_json'])
    if retrieval.digest(result)!=run['result_sha256'] or result.get('passed') is not True or result.get('gold_sha256')!=gold['config_sha256'] or result.get('package_sha256')!=gold['package_sha256']:
        raise AppError('Combined-package gold run integrity mismatch',409)
    return run


def _package_gold_input(svc,db,user,pid):
    package=svc._package(db,user,pid,True);content=json.loads(package['data'])
    if package['status']!='approved' or not content.get('curriculum'): raise AppError('Use an independently approved curriculum-bound package',409)
    validate_package_sources(svc,db,user,content,package['course_id'])
    return package,content,[{'chunk_key':e['id'],'text':e['text']} for e in content['evidence']]


def _package_gold_action(svc,db,user,name,data):
    svc._role(user,'owner' if name=='curriculum_package_gold_save' else 'moderator')
    package,content,chunks=_package_gold_input(svc,db,user,data.get('package_id'))
    if name=='curriculum_package_gold_save':
        config=_gold_config(data,chunks)
        if _normalized_retrieval(config['retrieval'])!=_normalized_retrieval(content.get('retrieval',{})): raise AppError('Package gold must use exactly its approved retrieval configuration')
        gid=db.execute('INSERT INTO curriculum_package_gold_sets(package_id,version_label,config_json,config_sha256,package_sha256,author_id,created_at) VALUES(?,?,?,?,?,?,?)',(package['id'],_text(data,'version_label',50),_json(config),retrieval.digest(config),retrieval.digest(content),user['id'],_now())).lastrowid
    else:
        gold=_latest_package_gold(db,package['id'])
        if not gold or gold['id']!=_id(data.get('gold_id'),'gold_id'): raise AppError('Approve the latest package gold relevance set',409)
        if gold['approved_by'] or gold['author_id']==user['id']: raise AppError('Package gold needs a new independent approval',409)
        config=_gold_config({'config':json.loads(gold['config_json'])},chunks)
        if gold['package_sha256']!=retrieval.digest(content) or gold['config_sha256']!=retrieval.digest(config): raise AppError('Package gold integrity mismatch',409)
        gid=gold['id'];db.execute('INSERT INTO curriculum_package_gold_approvals VALUES(?,?,?,?)',(gid,user['id'],_text(data,'reason',2000),_now()))
    svc._audit(db,user['id'],name,gid,package['course_id'],{'package_id':package['id']})
    return {'id':gid,'package_id':package['id']}


def _execute_package_gold(svc,user,data):
    with svc._tx(read_only=True) as db:
        actor=svc._user(db,user);svc._role(actor,'owner','moderator');package,content,chunks=_package_gold_input(svc,db,actor,data.get('package_id'))
        gold=_latest_package_gold(db,package['id'])
        if not gold or not gold['approved_by']: raise AppError('Latest combined-package gold set needs independent approval',409)
        config=_gold_config({'config':json.loads(gold['config_json'])},chunks)
        package_hash=retrieval.digest(content)
        if gold['package_sha256']!=package_hash or gold['config_sha256']!=retrieval.digest(config): raise AppError('Package gold integrity mismatch',409)
        source={'effective_from':content['exam_date'],'effective_until':None,'title':content['title'],'content_sha256':package_hash}
    try:
        result=run_gold(source,chunks,config,evidence_override=content['evidence'])
    except Exception as exc:
        result={'passed':False,'query_count':0,'k':config['retrieval'].get('top_k',5),'metrics':{'recall':None,'mrr':None,'ndcg':None},'queries':[],'retrieval_traces':[],
                'error':type(exc).__name__+': '+str(exc)[:1000],'interpretation':'Combined-package retrieval failed. No metric is asserted.'}
    result.update(package_sha256=package_hash,gold_sha256=gold['config_sha256'],pool_ids=[c['chunk_key'] for c in chunks])
    with svc._tx() as db:
        actor=svc._user(db,user);svc._role(actor,'owner','moderator');current,current_content,_=_package_gold_input(svc,db,actor,package['id'])
        newest=_latest_package_gold(db,package['id'])
        if not newest or newest['id']!=gold['id'] or not newest['approved_by'] or retrieval.digest(current_content)!=package_hash: raise AppError('Package/gold changed during retrieval; rerun',409)
        rid=db.execute('INSERT INTO curriculum_package_gold_runs(gold_id,package_id,result_json,result_sha256,passed,actor_id,created_at) VALUES(?,?,?,?,?,?,?)',(gold['id'],package['id'],_json(result),retrieval.digest(result),int(result['passed']),actor['id'],_now())).lastrowid
        svc._audit(db,actor['id'],'curriculum_package_gold_run',rid,current['course_id'],{'package_id':package['id'],'gold_id':gold['id'],'passed':result['passed']})
        return {'id':rid,**result}


def action(svc,db,user,name,data):
    if name in LONG_ACTIONS: raise AppError('Curriculum parsing/model work must execute outside write transactions',503)
    if name in {'curriculum_package_gold_save','curriculum_package_gold_approve'}: return _package_gold_action(svc,db,user,name,data)
    if name=='curriculum_bind_preview':
        svc._role(user,'owner','moderator')
        cid=svc._course(db,user,data.get('course_id'))
        return prepare_bound_package(svc,db,user,{'exam_date':data.get('exam_date'),'curriculum':data.get('curriculum')},cid)
    if name=='curriculum_package_activate':
        svc._role(user,'moderator');package=svc._package(db,user,data.get('package_id'))
        svc._course(db,user,package['course_id'],True);content=json.loads(package['data']);binding=content.get('curriculum')
        if not binding: raise AppError('Only curriculum-bound packages use governed assessment activation')
        key=binding['assessment_key'];target=_enum(data.get('status','active'),{'active','retired'},'assessment activation status')
        prior=db.execute('SELECT * FROM curriculum_package_activations WHERE course_id=? AND assessment_key=? ORDER BY id DESC LIMIT 1',(package['course_id'],key)).fetchone()
        expected=data.get('expected_activation_id',0)
        if isinstance(expected,bool) or not isinstance(expected,int) or expected!=(prior['id'] if prior else 0): raise AppError('Assessment activation changed; refresh',409)
        if target=='active':
            if package['status']!='approved' or package['author_id']==user['id']: raise AppError('An independently approved package is required',409)
            validate_package_sources(svc,db,user,content,package['course_id'])
            package_gate=_package_gate(db,package)
            if not package_gate: raise AppError('Current independently approved combined-package gold retrieval gate must pass before activation',409)
        elif not prior or prior['package_id']!=package['id'] or prior['status']!='active': raise AppError('Only the current active package can be retired',409)
        aid=db.execute('INSERT INTO curriculum_package_activations(course_id,assessment_key,package_id,gold_run_id,status,reason,actor_id,created_at) VALUES(?,?,?,?,?,?,?,?)',(package['course_id'],key,package['id'],package_gate['id'] if target=='active' else None,target,_text(data,'reason',2000),user['id'],_now())).lastrowid
        svc._audit(db,user['id'],name,aid,package['course_id'],{'package_id':package['id'],'assessment_key':key,'status':target})
        return {'id':aid,'package_id':package['id'],'status':target}
    source=_source(svc,db,user,data.get('source_id'),name=='curriculum_download',name not in READ_ACTIONS)
    sid=source['id'];status,approval,event=_status(db,source)
    if name=='curriculum_download':
        chunks=_chunks(db,sid);_check_source(source,chunks)
        return {'filename':source['filename'],'content_base64':base64.b64encode(source['original']).decode(),
                'mime_type':{'txt':'text/plain; charset=utf-8','pdf':'application/pdf','docx':'application/vnd.openxmlformats-officedocument.wordprocessingml.document'}[source['format']],
                'sha256':source['original_sha256']}
    if name=='curriculum_source_approve':
        svc._role(user,'moderator')
        if source['author_id']==user['id']: raise AppError('Source approval must be independent',403)
        if approval: raise AppError('Source already approved',409)
        if data.get('original_and_chunks_checked') is not True or data.get('rights_checked') is not True: raise AppError('Confirm original/chunk accuracy and reproduction rights')
        _check_source(source,_chunks(db,sid));reason=_text(data,'reason',2000)
        db.execute('INSERT INTO curriculum_source_approvals VALUES(?,?,?,?)',(sid,user['id'],reason,_now()))
    elif name=='curriculum_gold_save':
        svc._role(user,'owner');chunks=_chunks(db,sid);_check_source(source,chunks);config=_gold_config(data,chunks)
        gid=db.execute('INSERT INTO curriculum_gold_sets(source_id,version_label,config_json,config_sha256,source_sha256,author_id,created_at) VALUES(?,?,?,?,?,?,?)',(sid,_text(data,'version_label',50),_json(config),retrieval.digest(config),source['content_sha256'],user['id'],_now())).lastrowid
        svc._audit(db,user['id'],name,gid,source['course_id'],{'source_id':sid,'queries':len(config['queries'])})
        return {'id':gid,'status':'draft'}
    elif name=='curriculum_gold_approve':
        svc._role(user,'moderator');gold=_latest_gold(db,sid)
        if not gold or gold['id']!=_id(data.get('gold_id'),'gold_id'): raise AppError('Approve the latest gold relevance set',409)
        if gold['author_id']==user['id']: raise AppError('Independent gold approval required',403)
        if gold['approved_by']: raise AppError('Gold relevance set already approved',409)
        _gold_config({'config':json.loads(gold['config_json'])},_chunks(db,sid))
        db.execute('INSERT INTO curriculum_gold_approvals VALUES(?,?,?,?)',(gold['id'],user['id'],_text(data,'reason',2000),_now()))
    elif name=='curriculum_source_status':
        svc._role(user,'owner','moderator');target=_enum(data.get('status'),{'active','suspended','retired'},'source lifecycle status')
        expected=_id(data.get('expected_event_id'),'expected_event_id') if data.get('expected_event_id') else 0
        if expected!=(event['id'] if event else 0): raise AppError('Source lifecycle changed; refresh',409)
        if status=='retired': raise AppError('Retired source is immutable; register a new version',409)
        gate=None
        if target=='active':
            if not approval: raise AppError('Source needs independent approval',409)
            gate=_gate(db,source)
            if not gate: raise AppError('Latest approved gold retrieval gate must pass before activation',409)
            for other in db.execute('SELECT * FROM curriculum_sources WHERE course_id=? AND source_key=? AND id!=?',(source['course_id'],source['source_key'],sid)):
                if _status(db,other)[0]=='active' and (source['effective_until'] is None or other['effective_from']<=source['effective_until']) and (other['effective_until'] is None or source['effective_from']<=other['effective_until']):
                    raise AppError('Another active version of this source has an overlapping effective interval',409)
        db.execute('INSERT INTO curriculum_source_events(source_id,action,gold_run_id,reason,actor_id,created_at) VALUES(?,?,?,?,?,?)',(sid,target,gate['id'] if gate else None,_text(data,'reason',2000),user['id'],_now()))
    else: raise AppError('Unknown curriculum action',404)
    svc._audit(db,user['id'],name,sid,source['course_id'],{'status':_status(db,source)[0]})
    return {'id':sid,'status':_status(db,source)[0]}


def _normalized_retrieval(config):
    try:
        cfg,_=retrieval.validate_options({'retrieval':config})
    except (ValueError,TypeError,KeyError) as exc: raise AppError('Invalid retrieval configuration: '+str(exc)) from exc
    normalized={'mode':cfg.get('mode','bm25'),'top_k':cfg.get('top_k',5),'candidate_k':cfg.get('candidate_k',100),
                'rrf_k':cfg.get('rrf_k',60),'min_cosine':cfg.get('min_cosine',0.),
                'mmr':{'enabled':cfg.get('mmr',{}).get('enabled',False),'lambda':cfg.get('mmr',{}).get('lambda',.7)},
                'reranker':{'mode':cfg.get('reranker',{}).get('mode','none'),**cfg.get('reranker',{})}}
    for key in ('embedding_model','embedding_digest'):
        if key in cfg: normalized[key]=cfg[key]
    return normalized


def prepare_bound_package(svc,db,user,data,course_id):
    """Canonicalize optional {sources:[{source_id,chunk_keys}]} package binding."""
    binding=data.get('curriculum')
    if binding is None: return dict(data)
    if not isinstance(binding,dict) or set(binding)-{'assessment_key','sources','manifest_sha256'} or not isinstance(binding.get('sources'),list) or not 1<=len(binding['sources'])<=20:
        raise AppError('Curriculum binding requires 1–20 source references')
    assessment_key=_text(binding,'assessment_key',100)
    if not re.fullmatch('[A-Za-z0-9_.-]+',assessment_key): raise AppError('Assessment key uses letters, digits, underscore, dot or hyphen')
    exam=_date(data.get('exam_date'),'exam_date');evidence=[];manifest=[];seen=set();tested_config=None
    for ref in binding['sources']:
        if not isinstance(ref,dict) or set(ref)-{'source_id','chunk_keys','content_sha256','gold_run_id'}: raise AppError('Invalid curriculum source binding')
        source=_source(svc,db,user,ref.get('source_id'),True)
        if source['id'] in seen: raise AppError('Duplicate curriculum source binding')
        seen.add(source['id'])
        if source['course_id']!=course_id: raise AppError('Curriculum source belongs to another course',403)
        if source['access_class']!='course': raise AppError('Restricted-faculty sources cannot be copied into general assessment packages',403)
        if _status(db,source)[0]!='active': raise AppError('Curriculum source is not active with its latest approved retrieval gate',409)
        if exam<source['effective_from'] or source['effective_until'] and exam>source['effective_until']: raise AppError('Curriculum source is outside the assessment effective interval',409)
        chunks=_chunks(db,source['id']);_check_source(source,chunks);by_key={c['chunk_key']:c for c in chunks}
        keys=ref.get('chunk_keys')
        if not isinstance(keys,list) or not keys or any(not isinstance(k,str) for k in keys) or len(keys)!=len(set(keys)) or any(k not in by_key for k in keys): raise AppError('Select unique existing curriculum chunk keys')
        gate=_gate(db,source)
        gold_config=json.loads(_latest_gold(db,source['id'])['config_json'])['retrieval']
        if tested_config is not None and _normalized_retrieval(tested_config)!=_normalized_retrieval(gold_config):
            raise AppError('Bound sources must pass gold retrieval gates with the same retrieval configuration',409)
        tested_config=gold_config
        for key in keys:
            chunk=by_key[key];evidence.append({'id':f'S{source["id"]}_{key}','title':source['title'],'text':chunk['text'],'effective_date':source['effective_from'],
                **({'effective_until':source['effective_until']} if source['effective_until'] else {}),
                'citation_metadata':{'title':source['title'],'locator':f'{chunk["anchor"]}; characters {chunk["start_offset"]}..{chunk["end_offset"]}',
                                     'version':source['version_label'],'license':source['rights_basis']+': '+source['rights_reference'][:900]}})
        manifest.append({'source_id':source['id'],'chunk_keys':keys,'content_sha256':source['content_sha256'],'gold_run_id':gate['id']})
    if len(evidence)>100: raise AppError('Bound package permits at most 100 curriculum chunks')
    if 'retrieval' in data and _normalized_retrieval(data['retrieval'])!=_normalized_retrieval(tested_config):
        raise AppError('Package retrieval configuration differs from its approved source gold gate',409)
    return {**data,'retrieval':tested_config,'evidence':evidence,'curriculum':{'assessment_key':assessment_key,'sources':manifest,'manifest_sha256':retrieval.digest({'assessment_key':assessment_key,'sources':manifest})}}


def validate_package_sources(svc,db,user,package_data,course_id):
    if 'curriculum' not in package_data: return
    canonical=prepare_bound_package(svc,db,user,package_data,course_id)
    if canonical['curriculum']!=package_data['curriculum'] or canonical['evidence']!=package_data['evidence']:
        raise AppError('Stored curriculum binding differs from current source/gate; create and approve a new package version',409)


def guard_active_package(svc,db,package):
    content=json.loads(package['data']) if isinstance(package['data'],str) else package['data']
    binding=content.get('curriculum')
    if not binding: return
    if package['status']!='approved': raise AppError('Governed package is not approved for new work',409)
    latest=db.execute('SELECT * FROM curriculum_package_activations WHERE course_id=? AND assessment_key=? ORDER BY id DESC LIMIT 1',(package['course_id'],binding['assessment_key'])).fetchone()
    if not latest or latest['status']!='active' or latest['package_id']!=package['id']:
        raise AppError('This governed assessment package version is not currently active',409)
    gate=_package_gate(db,package)
    if not gate or gate['id']!=latest['gold_run_id']: raise AppError('Combined-package retrieval gate changed or failed; validate and reactivate this package',409)
    # No actor is available in the worker hook; check immutable source and current gates directly.
    for ref in binding['sources']:
        source=db.execute('SELECT * FROM curriculum_sources WHERE id=?',(ref['source_id'],)).fetchone()
        if not source or source['course_id']!=package['course_id'] or _status(db,source)[0]!='active': raise AppError('Bound source is suspended, retired or awaiting a retrieval gate',409)
        gate=_gate(db,source)
        if not gate or gate['id']!=ref['gold_run_id'] or source['content_sha256']!=ref['content_sha256']: raise AppError('Bound curriculum gate changed; revise and reapprove the package',409)
        _check_source(source,_chunks(db,source['id']))


def state(svc,db,user):
    if user['role']=='admin': return {'curriculum':{'sources':[],'activations':[]}}
    rows=[]
    for raw in db.execute('SELECT s.* FROM curriculum_sources s JOIN course_members m ON m.course_id=s.course_id WHERE m.user_id=? ORDER BY s.id DESC',(user['id'],)):
        item={k:raw[k] for k in raw.keys() if k!='original'};item['parser']=json.loads(item.pop('parser_json'))
        item['status'],approval,event=_status(db,raw);item['approved_by']=approval['approved_by'] if approval else None;item['event_id']=event['id'] if event else 0
        item['can_download']=raw['access_class']=='course' or user['role'] in FACULTY
        chunks=_chunks(db,raw['id']);item['chunks']=[{k:v for k,v in c.items() if k!='text' or item['can_download']} for c in chunks]
        gold=_latest_gold(db,raw['id']);item['gold']=dict(gold) if gold and item['can_download'] and user['role'] in {'owner','moderator','analyst','auditor'} else None
        if item['gold']:
            item['gold']['config']=json.loads(item['gold'].pop('config_json'))
        item['runs']=[{**{k:r[k] for k in ('id','gold_id','passed','actor_id','created_at')},'result':json.loads(r['result_json'])} for r in db.execute('SELECT * FROM curriculum_gold_runs WHERE source_id=? ORDER BY id DESC LIMIT 20',(raw['id'],))] if item['can_download'] and user['role'] in {'owner','moderator','analyst','auditor'} else []
        rows.append(item)
    activations=[dict(r) for r in db.execute('SELECT a.* FROM curriculum_package_activations a JOIN course_members m ON m.course_id=a.course_id WHERE m.user_id=? AND NOT EXISTS(SELECT 1 FROM curriculum_package_activations n WHERE n.course_id=a.course_id AND n.assessment_key=a.assessment_key AND n.id>a.id) ORDER BY a.id DESC',(user['id'],))]
    package_gates=[]
    for package in db.execute('SELECT p.* FROM packages p JOIN course_members m ON m.course_id=p.course_id WHERE m.user_id=? ORDER BY p.id DESC',(user['id'],)):
        if not json.loads(package['data']).get('curriculum'): continue
        gold=_latest_package_gold(db,package['id']);item={'package_id':package['id'],'course_id':package['course_id'],'gold':None,'runs':[],'gate_passed':bool(_package_gate(db,package))}
        try:
            guard_active_package(svc,db,package);item.update(active_for_new_work=True,execution_block_reason=None)
        except AppError as exc:
            item.update(active_for_new_work=False,execution_block_reason=str(exc))
        if gold and user['role'] in {'owner','moderator','analyst','auditor'}:
            item['gold']=dict(gold);item['gold']['config']=json.loads(item['gold'].pop('config_json'))
            item['runs']=[{**{k:r[k] for k in ('id','gold_id','passed','actor_id','created_at')},'result':json.loads(r['result_json'])} for r in db.execute('SELECT * FROM curriculum_package_gold_runs WHERE package_id=? ORDER BY id DESC LIMIT 20',(package['id'],))]
        package_gates.append(item)
    return {'curriculum':{'sources':rows,'activations':activations,'package_gates':package_gates}}


def report(svc,db,user,data):
    kind=data.get('kind')
    if kind not in REPORT_ROLES: raise AppError('Unknown curriculum report')
    svc._role(user,*REPORT_ROLES[kind]);cid=svc._course(db,user,data['course_id']) if data.get('course_id') else None
    sources=[s for s in state(svc,db,user)['curriculum']['sources'] if cid is None or s['course_id']==cid];rows=[]
    if kind=='curriculum_register':
        columns=['source_id','course_id','source_key','title','version_label','format','rights_basis','access_class','effective_from','effective_until','status','chunks','original_sha256','content_sha256','approved_by']
        rows=[{'source_id':s['id'],**{k:s[k] for k in columns if k not in {'source_id','chunks'}},'chunks':len(s['chunks'])} for s in sources]
    else:
        columns=['entity_type','source_id','package_id','course_id','run_id','gold_id','passed','query_count','k','recall','mrr','ndcg','created_at']
        # Report all retained runs, not the GUI's recent-window subset; no source text exported.
        for source in sources:
            for run in db.execute('SELECT * FROM curriculum_gold_runs WHERE source_id=? ORDER BY id',(source['id'],)):
                result=json.loads(run['result_json']);rows.append({'entity_type':'source','source_id':source['id'],'package_id':None,'course_id':source['course_id'],'run_id':run['id'],'gold_id':run['gold_id'],'passed':bool(run['passed']),
                    'query_count':result['query_count'],'k':result['k'],**result['metrics'],'created_at':run['created_at']})
        for run in db.execute('SELECT r.*,p.course_id FROM curriculum_package_gold_runs r JOIN packages p ON p.id=r.package_id JOIN course_members m ON m.course_id=p.course_id WHERE m.user_id=? ORDER BY r.id',(user['id'],)):
            if cid is not None and run['course_id']!=cid: continue
            result=json.loads(run['result_json']);rows.append({'entity_type':'package','source_id':None,'package_id':run['package_id'],'course_id':run['course_id'],'run_id':run['id'],'gold_id':run['gold_id'],'passed':bool(run['passed']),'query_count':result['query_count'],'k':result['k'],**result['metrics'],'created_at':run['created_at']})
    for scope in sorted({s['course_id'] for s in sources}|{r['course_id'] for r in rows}) or [cid]: svc._audit(db,user['id'],'report_requested',kind,scope,{'kind':kind,'rows':sum(r['course_id']==scope for r in rows)})
    return {'title':kind.replace('_',' ').title(),'columns':columns,'rows':rows,'metadata':{'kind':kind,'generated_at':_now(),'course_id':cid,
        'scope':'Authorized course source metadata and explicitly labelled retrieval validation. A passed gate does not establish academic model accuracy.'}}
