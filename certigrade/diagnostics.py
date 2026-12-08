"""Frozen measurable diagnostics; no target labels enter an online request.

Lexical shift is a reference percentile, not a probability of being OOD.
Verifier-bin frequencies have held-out measurements, not academic certification.
All profiles are immutable-by-digest and bound to the authorized package scope.
"""
from __future__ import annotations

import collections
import hashlib
import json
import math
import re
import statistics

from .adaptive import _int, _unit, diagnostic_composite


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def _text(value, name, maximum=500):
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise ValueError(name + ' must be nonempty bounded text')
    return value


def _pin(value, name='SHA256'):
    if not isinstance(value, str) or not re.fullmatch('[0-9a-f]{64}', value):
        raise ValueError(name + ' must be a lowercase SHA256 digest')
    return value


def _seal(value):
    return {**value, 'sha256': _digest(value)}


def _check(value, fields, kind):
    if not isinstance(value, dict) or set(value) != set(fields) | {'sha256'}:
        raise ValueError('invalid ' + kind + ' schema')
    if _digest({k:v for k,v in value.items() if k != 'sha256'}) != value['sha256']:
        raise ValueError(kind + ' digest mismatch')
    if type(value.get('schema_version')) is not int or value['schema_version'] != 1:
        raise ValueError(kind + ' schema_version must be 1')
    _text(value['version'], kind + ' version', 100)
    _pin(value['scope_sha256'], kind + ' scope')


def diagnostic_scope(package):
    """Bind measurements to question/rubric/evidence/retrieval/verifier/date.

    Excludes answer, execution IDs, diagnostics and human decisions. This is not
    the separate calibrator configuration digest, which binds more components.
    """
    return _digest({key: package.get(key) for key in ('question', 'max_mark', 'criteria', 'evidence', 'exam_date', 'retrieval', 'semantic_verification')})


def _tokens(text):
    return re.findall(r'\w+', text.casefold(), re.UNICODE)


def _vector(text, idf):
    counts = collections.Counter(_tokens(text))
    vector = {token:(1 + math.log(count)) * idf[token] for token,count in counts.items() if token in idf}
    norm = math.sqrt(sum(x*x for x in vector.values()))
    return {k:v/norm for k,v in vector.items()} if norm else {}


def _distance(vector, centroid):
    return min(1., max(0., 1 - sum(value * centroid.get(key, 0.) for key,value in vector.items())))


def fit_ood_reference(rows, scope_sha256, version='lexical-reference-v1'):
    """Fit a normalized TF-IDF centroid and distance ECDF on TRAIN text only.

    rows: id, split='train', text. Stored profile contains text hashes, no text.
    The empirical midrank distance percentile is a lexical novelty proxy.
    """
    _pin(scope_sha256); _text(version, 'reference version', 100)
    if not isinstance(rows, list) or not 5 <= len(rows) <= 10000:
        raise ValueError('lexical reference needs 5..10000 TRAIN rows')
    ids, hashes, documents = [], [], []
    for row in rows:
        if not isinstance(row, dict) or set(row) != {'id','split','text'} or row['split'] != 'train':
            raise ValueError('lexical fitting permits only explicit TRAIN rows')
        ids.append(_text(row['id'], 'training id', 100))
        text = _text(row['text'], 'training text', 60000)
        hashes.append(_digest(text)); documents.append(set(_tokens(text)))
        if not documents[-1]:
            raise ValueError('training text has no word tokens')
    if len(set(ids)) != len(ids) or len(set(hashes)) != len(hashes):
        raise ValueError('duplicate lexical training IDs or text hashes')
    frequencies = collections.Counter(token for document in documents for token in document)
    if len(frequencies) > 20000:
        raise ValueError('lexical vocabulary exceeds 20000 tokens')
    idf = {token:math.log((1+len(rows))/(1+count))+1 for token,count in sorted(frequencies.items())}
    vectors = [_vector(row['text'], idf) for row in rows]
    centroid = dict.fromkeys(idf, 0.)
    for vector in vectors:
        for token,value in vector.items(): centroid[token] += value/len(vectors)
    norm = math.sqrt(sum(x*x for x in centroid.values()))
    centroid = {token:value/norm for token,value in centroid.items()}
    return _seal({'schema_version':1,'version':version,'scope_sha256':scope_sha256,
                  'method':'train-tfidf-cosine-midrank-ecdf-v1','training_ids':ids,'training_text_sha256':hashes,
                  'idf':idf,'centroid':centroid,'reference_distances':sorted(_distance(v,centroid) for v in vectors),
                  'meaning':'Empirical TRAIN-reference lexical-distance percentile, not a true OOD probability.'})


def _grounding_rows(rows, split):
    if not isinstance(rows, list) or not 10 <= len(rows) <= 10000:
        raise ValueError('grounding ' + split + ' requires 10..10000 labeled pairs')
    normalized = []
    for row in rows:
        if not isinstance(row, dict) or set(row) != {'id','group_id','pair_sha256','split','verdict','supported'} or row['split'] != split:
            raise ValueError('grounding rows must use the declared disjoint split')
        _text(row['id'],'grounding row id',100); _text(row['group_id'],'grounding group id',100)
        _pin(row['pair_sha256'],'grounding pair hash')
        if row['verdict'] not in ('entailed','contradicted','unknown') or type(row['supported']) is not bool:
            raise ValueError('grounding requires verifier verdict and independently adjudicated boolean support')
        normalized.append(dict(row))
    if len({r['id'] for r in rows}) != len(rows) or len({r['pair_sha256'] for r in rows}) != len(rows):
        raise ValueError('duplicate grounding IDs or pairs')
    if len({r['supported'] for r in rows}) != 2:
        raise ValueError('grounding measurement needs positive and negative support labels')
    return normalized


def fit_grounding_reference(train_rows, validation_rows, scope_sha256, model_digest,
                            version='grounding-bin-v1', validation_reference=''):
    """Fit verdict-bin support rates on TRAIN, measure on held-out VALIDATION.

    Labels must come from an independent, documented human adjudication process.
    Group, pair and row identities cannot cross splits. Five observations per
    fitted bin are a technical minimum, not a claim of adequate sample size.
    """
    _pin(scope_sha256); _pin(model_digest); _text(version,'grounding version',100)
    _text(validation_reference,'independent validation reference',2000)
    train = _grounding_rows(train_rows,'train'); validation = _grounding_rows(validation_rows,'validation')
    for field in ('id','group_id','pair_sha256'):
        if {r[field] for r in train} & {r[field] for r in validation}:
            raise ValueError('grounding split leakage: ' + field)
    bins = {}
    for verdict in ('entailed','contradicted','unknown'):
        values = [r['supported'] for r in train if r['verdict'] == verdict]
        bins[verdict] = {'n':len(values),'supported':sum(values),'value':sum(values)/len(values) if len(values)>=5 else None}
    if any(bins[r['verdict']]['value'] is None for r in validation):
        raise ValueError('held-out verdict has fewer than five training examples')
    brier = statistics.mean((bins[r['verdict']]['value'] - r['supported'])**2 for r in validation)
    return _seal({'schema_version':1,'version':version,'scope_sha256':scope_sha256,'model_digest':model_digest,
                  'method':'train-verdict-bin-support-frequency-v1','train':train,'validation':validation,'bins':bins,
                  'validation_brier':brier,'validation_reference':validation_reference,
                  'meaning':'Mark-weighted independently labeled support-frequency mapping. Held-out metrics do not establish campus validity.'})


def build_retrieval_reference(package, criteria, validation_reference, version='retrieval-reference-v1'):
    """Freeze independently authored relevance, source anchors and source quality.

    Each criterion maps all evidence IDs to relevance grades (0..3) and measured
    source-quality values (0..1), plus every essential concept to exact anchors.
    An empty anchor list explicitly denotes an unsupported essential concept.
    """
    value = _seal({'schema_version':1,'version':version,'scope_sha256':diagnostic_scope(package),
                  'criteria':criteria,'weights':[.4,.4,.2],'validation_reference':validation_reference,
                  'method':'gold-ndcg-anchor-coverage-source-quality-v1'})
    _validate_retrieval_reference(value,package)
    return value


def _validate_retrieval_reference(asset, package):
    _check(asset, {'schema_version','version','scope_sha256','criteria','weights','validation_reference','method'}, 'retrieval reference')
    if asset['method'] != 'gold-ndcg-anchor-coverage-source-quality-v1' or asset['weights'] != [.4,.4,.2]:
        raise ValueError('unknown retrieval measurement method or weights')
    _text(asset['validation_reference'],'retrieval validation reference',2000)
    expected = {c['id']:c for c in package['criteria']}; evidence = {e['id']:e['text'] for e in package['evidence']}
    if not isinstance(asset['criteria'],dict) or set(asset['criteria']) != set(expected):
        raise ValueError('retrieval reference must cover exactly the package criteria')
    for cid,row in asset['criteria'].items():
        if not isinstance(row,dict) or set(row) != {'relevance','concept_anchors','source_quality'}:
            raise ValueError('invalid retrieval criterion reference')
        if not isinstance(row['relevance'],dict) or set(row['relevance']) != set(evidence) or not isinstance(row['source_quality'],dict) or set(row['source_quality']) != set(evidence):
            raise ValueError('relevance and quality must cover exactly all evidence IDs')
        for grade in row['relevance'].values():
            _int(grade,'relevance grade',0,3)
        for quality in row['source_quality'].values():
            _unit(quality,'source quality')
        concepts = expected[cid]['concepts']
        if not isinstance(row['concept_anchors'],dict) or set(row['concept_anchors']) != set(concepts):
            raise ValueError('all essential concepts require explicit anchor lists')
        for anchors in row['concept_anchors'].values():
            if not isinstance(anchors,list) or len(anchors)>40:
                raise ValueError('concept anchor list exceeds limit')
            for anchor in anchors:
                if not isinstance(anchor,dict) or set(anchor) != {'evidence_id','start','end'} or anchor['evidence_id'] not in evidence:
                    raise ValueError('anchor must reference authorized evidence')
                a,b = anchor['start'],anchor['end']
                if type(a) is not int or type(b) is not int or not 0 <= a < b <= len(evidence[anchor['evidence_id']]):
                    raise ValueError('reference anchor offsets invalid')


def build_diagnostic_reference(package, *, ood_reference=None, grounding_reference=None,
                               retrieval_reference=None, provider=None, version='diagnostics-v1'):
    value = _seal({'schema_version':1,'version':version,'scope_sha256':diagnostic_scope(package),
                  'ood_reference':ood_reference,'grounding_reference':grounding_reference,
                  'retrieval_reference':retrieval_reference,'provider':provider})
    validate_diagnostic_reference({**package,'diagnostic_reference':value})
    return value


def validate_diagnostic_reference(package):
    value = package.get('diagnostic_reference')
    if value is None:
        return None
    _check(value, {'schema_version','version','scope_sha256','ood_reference','grounding_reference','retrieval_reference','provider'}, 'diagnostic profile')
    if value['scope_sha256'] != diagnostic_scope(package):
        raise ValueError('diagnostic profile scope mismatch; refit or revalidate the changed package')
    for key in ('ood_reference','grounding_reference','retrieval_reference'):
        asset = value[key]
        if asset is not None and (not isinstance(asset,dict) or asset.get('scope_sha256') != value['scope_sha256']):
            raise ValueError('diagnostic asset scope mismatch')
    asset = value['ood_reference']
    if asset is not None:
        _check(asset, {'schema_version','version','scope_sha256','method','training_ids','training_text_sha256','idf','centroid','reference_distances','meaning'}, 'lexical reference')
        if asset['method'] != 'train-tfidf-cosine-midrank-ecdf-v1':
            raise ValueError('unknown lexical reference method')
        ids,hashes,distances = asset['training_ids'],asset['training_text_sha256'],asset['reference_distances']
        if not all(isinstance(x,list) for x in (ids,hashes,distances)) or not 5 <= len(ids) <= 10000 or len(ids)!=len(hashes) or len(ids)!=len(distances):
            raise ValueError('invalid lexical reference counts')
        for identifier in ids: _text(identifier,'training id',100)
        for pin in hashes: _pin(pin,'training text hash')
        if len(set(ids))!=len(ids) or len(set(hashes))!=len(hashes):
            raise ValueError('duplicate lexical training identities')
        for distance in distances: _unit(distance,'reference distance')
        if distances != sorted(distances): raise ValueError('reference distances must be sorted')
        if not isinstance(asset['idf'],dict) or not 1 <= len(asset['idf']) <= 20000 or not isinstance(asset['centroid'],dict) or set(asset['idf']) != set(asset['centroid']):
            raise ValueError('invalid lexical vectors')
        for token,idf in asset['idf'].items():
            _text(token,'vocabulary token',1000)
            if type(idf) not in (int,float) or not math.isfinite(idf) or not 1 <= idf <= math.log(1+len(ids))+1:
                raise ValueError('invalid IDF value')
            _unit(asset['centroid'][token],'centroid component')
        if abs(sum(x*x for x in asset['centroid'].values())-1)>1e-8:
            raise ValueError('centroid must be L2 normalized')
    asset = value['grounding_reference']
    if asset is not None:
        _check(asset, {'schema_version','version','scope_sha256','model_digest','method','train','validation','bins','validation_brier','validation_reference','meaning'}, 'grounding reference')
        rebuilt = fit_grounding_reference(asset['train'],asset['validation'],asset['scope_sha256'],asset['model_digest'],asset['version'],asset['validation_reference'])
        if asset != rebuilt:
            raise ValueError('grounding fitted mapping or held-out metrics mismatch')
    if value['retrieval_reference'] is not None:
        _validate_retrieval_reference(value['retrieval_reference'],package)
    provider = value['provider']
    if provider is not None:
        if not isinstance(provider,dict) or set(provider) != {'id','version','asset_sha256','fields','validation_reference'}:
            raise ValueError('invalid diagnostic provider specification')
        _text(provider['id'],'provider id',100); _text(provider['version'],'provider version',100); _pin(provider['asset_sha256'])
        _text(provider['validation_reference'],'provider validation reference',2000)
        if not isinstance(provider['fields'],dict) or not provider['fields'] or set(provider['fields'])-{'R','G','O'}:
            raise ValueError('provider fields must be a nonempty subset of R,G,O')
        for key,meaning in provider['fields'].items():
            _text(meaning,'measurement meaning',1000)
            if value[{'R':'retrieval_reference','G':'grounding_reference','O':'ood_reference'}[key]] is not None:
                raise ValueError('duplicate builtin and injected diagnostic source')
    return value


def _retrieval_measurement(asset, retrieval, criteria, cutoff=5):
    rows=[]
    for criterion in criteria:
        cid=criterion['id']; ref=asset['criteria'][cid]
        sources=retrieval['criteria'][cid]['sources']; ids=[r['id'] for r in sources]
        # IDCG uses only currently eligible evidence, not expired/future chunks.
        excluded={r['id'] for r in retrieval.get('excluded',[]) if isinstance(r,dict)}
        eligible=set(ref['relevance'])-excluded
        ideal=sorted((ref['relevance'][eid] for eid in eligible),reverse=True)[:cutoff]
        dcg=sum((2**ref['relevance'][eid]-1)/math.log2(rank+2) for rank,eid in enumerate(ids[:cutoff]))
        idcg=sum((2**g-1)/math.log2(rank+2) for rank,g in enumerate(ideal))
        ndcg=dcg/idcg if idcg else None
        concepts=ref['concept_anchors']
        coverage=sum(any(anchor['evidence_id'] in ids for anchor in anchors) for anchors in concepts.values())/len(concepts) if concepts else None
        quality=statistics.mean(ref['source_quality'][eid] for eid in ids) if ids else None
        components=[ndcg,coverage,quality]
        score=sum(w*x for w,x in zip(asset['weights'],components)) if all(x is not None for x in components) else None
        rows.append({'criterion_id':cid,'selected_ids':ids,'ndcg_cutoff':cutoff,'dcg':dcg,'idcg':idcg,'ndcg':ndcg,
                     'anchored_concept_coverage':coverage,'source_quality':quality,'value':score,'max_mark':criterion['max_mark']})
    value=sum(row['value']*row['max_mark'] for row in rows)/sum(row['max_mark'] for row in rows) if all(r['value'] is not None for r in rows) else None
    return {'value':value,'criteria':rows,'asset_sha256':asset['sha256'],'meaning':'Gold relevance nDCG, exact authorized concept anchors, independently measured source quality.'}


def _grounding_measurement(asset, semantic, criteria):
    if semantic is None or semantic.get('model_digest')!=asset['model_digest']:
        return {'value':None,'reason':'independent_verifier_missing_or_model_mismatch','asset_sha256':asset['sha256']}
    pairs=semantic['pairs']; current={p['id'] for p in pairs}
    if current & {r['pair_sha256'] for r in asset['train']+asset['validation']}:
        return {'value':None,'reason':'current_pair_is_fitting_or_validation_record','asset_sha256':asset['sha256']}
    verdicts={r['id']:r['verdict'] for r in semantic['output']['verdicts']}; rows=[]
    for criterion in criteria:
        selected=[p for p in pairs if p['criterion_id']==criterion['id']]
        values=[asset['bins'][verdicts[p['id']]]['value'] for p in selected]
        # Empty claims/evidence and unmeasured bins cannot become favorable support.
        value=statistics.mean(values) if values and all(v is not None for v in values) and all(p['claim'] and p['premise'] and p['evidence_id'] for p in selected) else None
        rows.append({'criterion_id':criterion['id'],'pair_ids':[p['id'] for p in selected],'value':value,'max_mark':criterion['max_mark']})
    value=sum(r['value']*r['max_mark'] for r in rows)/sum(r['max_mark'] for r in rows) if all(r['value'] is not None for r in rows) else None
    return {'value':value,'criteria':rows,'asset_sha256':asset['sha256'],'validation_brier':asset['validation_brier'],
            'meaning':'Past independently labeled verifier-bin support rates, averaged per criterion then mark weighted.'}


def _validate_provider_output(output,spec):
    if not isinstance(output,dict) or set(output) != {'schema_version','signals','evidence'} or type(output['schema_version']) is not int or output['schema_version']!=1:
        raise ValueError('invalid diagnostic provider output schema')
    if not isinstance(output['signals'],dict) or set(output['signals'])!=set(spec['fields']) or not isinstance(output['evidence'],dict) or set(output['evidence'])!=set(spec['fields']):
        raise ValueError('diagnostic provider must supply exactly the registered fields')
    for key,value in output['signals'].items():
        evidence=output['evidence'][key]
        if not isinstance(evidence,dict) or set(evidence) != {'measurement_sha256','sample_count','note'}:
            raise ValueError('diagnostic output requires measurement evidence')
        _pin(evidence['measurement_sha256']); _int(evidence['sample_count'],'measurement sample count',1,100000000)
        _text(evidence['note'],'measurement note',2000)
        if value is not None: _unit(value,'diagnostic '+key)
    return output


def measure_diagnostics(package,answer,retrieval,observations,fuzzy,diagnostic,semantic=None,provider=None,saved=None):
    """Measure frozen profiles; injectable provider must be pure local code.

    Provider metadata must equal id/version/asset_sha256. measure(request) returns
    schema_version, registered unit-valued signals, and per-signal evidence. It
    may not make model/network calls: those belong in separately budgeted engine
    adapters. Saved outputs reproduce the exact request and asset without code
    execution. No future reviewer labels are present in this request.
    """
    profile=validate_diagnostic_reference(package)
    if profile is None:
        return None
    request={'scope_sha256':profile['scope_sha256'],'profile_sha256':profile['sha256'],'answer':answer,
             'answer_sha256':_digest(answer),'retrieval':retrieval,'observations':observations,'fuzzy':fuzzy,
             'semantic':semantic,'criteria':package['criteria']}
    request_hash=_digest(request); measurements={}; signals={'D':fuzzy['raw_dc'],'R':None,'G':None,
        'S':diagnostic['cross_view_stability'],'margin':fuzzy['margin'],'F':diagnostic['contradiction_free_observation_fraction'],'O':None}
    asset=profile['ood_reference']
    if asset is not None:
        tokens=_tokens(answer); distance=_distance(_vector(answer,asset['idf']),asset['centroid']); reference=asset['reference_distances']
        percentile=(sum(x<distance for x in reference)+.5*sum(x==distance for x in reference))/len(reference)
        leakage=_digest(answer) in asset['training_text_sha256']
        signals['O']=None if leakage or not tokens else percentile
        measurements['O']={'value':signals['O'],'cosine_distance':distance,'reference_n':len(reference),
            'unseen_token_fraction':sum(token not in asset['idf'] for token in tokens)/len(tokens) if tokens else None,
            'reason':'current_answer_in_training_reference' if leakage else 'no_word_tokens' if not tokens else None,
            'asset_sha256':asset['sha256'],'meaning':asset['meaning']}
    if profile['retrieval_reference'] is not None:
        measurements['R']=_retrieval_measurement(profile['retrieval_reference'],retrieval,package['criteria'],package.get('retrieval',{}).get('top_k',5)); signals['R']=measurements['R']['value']
    if profile['grounding_reference'] is not None:
        measurements['G']=_grounding_measurement(profile['grounding_reference'],semantic,package['criteria']); signals['G']=measurements['G']['value']
    provider_trace=None
    if profile['provider'] is not None:
        spec=profile['provider']; identity={k:spec[k] for k in ('id','version','asset_sha256')}
        if saved is not None:
            if saved.get('input_sha256')!=request_hash or saved.get('profile_sha256')!=profile['sha256']:
                raise ValueError('saved diagnostic request/profile mismatch')
            provider_trace=saved.get('provider')
            if not isinstance(provider_trace,dict) or provider_trace.get('identity')!=identity:
                raise ValueError('saved diagnostic provider identity mismatch')
            output=provider_trace.get('output')
        else:
            if provider is None or getattr(provider,'metadata',None)!=identity:
                raise ValueError('registered diagnostic provider unavailable or identity mismatch')
            output=provider.measure(request)
            provider_trace={'identity':identity,'output':output}
        _validate_provider_output(output,spec)
        for key,value in output['signals'].items():
            signals[key]=value; measurements[key]={'value':value,**output['evidence'][key], 'meaning':spec['fields'][key], 'asset_sha256':spec['asset_sha256']}
    trace=_seal({'schema_version':1,'input_sha256':request_hash,'profile_sha256':profile['sha256'],
                 'signals':signals,'measurements':measurements,'provider':provider_trace,'composite':diagnostic_composite(signals),
                 'validation_note':'Frozen measurement execution and documented held-out metrics; independent academic validation and current-context calibration remain required. Lexical O is a shift proxy, not an OOD probability.'})
    if saved is not None and trace != saved:
        raise ValueError('saved diagnostic measurements do not reproduce')
    diagnostic.update({'retrieval_sufficiency':signals['R'],'semantic_grounding':signals['G'],
                       'ood_risk':signals['O'],'ood_measurement_meaning':measurements.get('O',{}).get('meaning'),
                       'raw_diagnostic_c0':trace['composite']['value'],'c0_components':signals,
                       'diagnostic_reference_sha256':profile['sha256'],'c0_note':trace['validation_note']})
    return trace
