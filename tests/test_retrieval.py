import copy
import json
import math
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from certigrade import engine
from certigrade import retrieval as r
from tests.test_engine import package, ANSWER

PIN = 'a' * 64


def hybrid_package():
    value = package()
    value['retrieval'] = {'mode': 'hybrid', 'top_k': 5, 'embedding_model': 'embed:test', 'embedding_digest': PIN, 'rrf_k': 60, 'min_cosine': 0}
    return value


def semantic_package():
    value = package()
    value['semantic_verification'] = {'enabled': True, 'model': 'semantic:test', 'expected_digest': PIN, 'max_pairs': 24}
    return value


class Embeddings:
    metadata = {'model': 'embed:test', 'model_digest': PIN}
    def __init__(self):
        self.inputs = None
    def embed(self, texts):
        self.inputs = texts
        return [[1., 0.] for text in texts]


class Semantics:
    metadata = {'model': 'semantic:test', 'model_digest': PIN}
    def __init__(self, verdict='entailed'):
        self.verdict = verdict
    def verify(self, pairs):
        return {'verdicts': [{'id': p['id'], 'verdict': self.verdict, 'reason': 'Fixture result; no real inference.'} for p in pairs]}


class RetrievalTests(unittest.TestCase):
    def test_default_bm25_unchanged(self):
        self.assertEqual(engine.retrieve(package())['method'], 'BM25-k1=1.5-b=0.75-top5-positive-only-v1')

    def test_unknown_config_fields_rejected(self):
        for key in ('retrieval', 'semantic_verification'):
            p = package(); p[key] = {'unexpected': True}
            with self.subTest(key=key), self.assertRaises(ValueError):
                engine.validate_package(p)

    def test_configuration_bounds_and_types(self):
        for key, values in {'top_k': [0, 11, True, 1.5], 'rrf_k': [0,101,True], 'min_cosine': [float('nan'),1.01,-1.01,True], 'mode': ['unsupported',None]}.items():
            for value in values:
                p = hybrid_package(); p['retrieval'][key] = value
                with self.subTest(key=key,value=value), self.assertRaises(ValueError):
                    engine.validate_package(p)

    def test_config_pin_required_and_exact(self):
        for pin in [None, '', 'a'*63, 'A'*64, 'sha256:'+PIN, 1]:
            p = hybrid_package(); p['retrieval']['embedding_digest'] = pin
            with self.subTest(pin=pin), self.assertRaises(ValueError):
                engine.validate_package(p)

    def test_bm25_rejects_irrelevant_model_config(self):
        p = hybrid_package();p['retrieval']['mode']='bm25'
        with self.assertRaises(ValueError): engine.validate_package(p)

    def test_semantic_config(self):
        for key,value in [('enabled',1),('model',''),('expected_digest','short'),('max_pairs',0),('max_pairs',25),('max_pairs',True)]:
            p=semantic_package();p['semantic_verification'][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError): engine.validate_package(p)

    def test_rich_rubric_and_citation_preserved(self):
        p=package();c=p['criteria'][0]
        c.update(level_descriptors=['No evidence','Limited','Partial','Good','Complete'],acceptable_alternatives=['Equivalent transaction example'],critical_errors=['Partial commit claimed atomic'])
        p['evidence'][0]['citation_metadata']={'author':'Faculty','title':'Notes','uri':'https://example.edu/notes','locator':'p. 1','version':'2026','license':'Permission granted'}
        engine.validate_package(p)
        self.assertEqual(engine.retrieve(p)['criteria']['c1']['sources'][0]['citation_metadata']['author'],'Faculty')
        result=engine.evaluate(p,ANSWER)
        self.assertIsNotNone(result['analytic_mark'])

    def test_rich_rubric_invalid_values(self):
        for key,value in [('level_descriptors',['a']*4),('level_descriptors',['']*5),('acceptable_alternatives',['x']*41),('critical_errors',['x'*2001])]:
            p=package();p['criteria'][0][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError): engine.validate_package(p)

    def test_unknown_citation_metadata_rejected(self):
        p=package();p['evidence'][0]['citation_metadata']={'external_credentials':'no'}
        with self.assertRaises(ValueError): engine.validate_package(p)

    def test_rrf_matches_hand_calculation(self):
        result=dict(r.reciprocal_rank_fusion(['a','b'],['b','c'],60))
        self.assertAlmostEqual(result['a'],1/61)
        self.assertAlmostEqual(result['b'],1/62+1/61)
        self.assertAlmostEqual(result['c'],1/62)
        self.assertEqual(r.reciprocal_rank_fusion(['a','b'],['b','c'])[0][0],'b')

    def test_rrf_ties_deterministic(self):
        self.assertEqual([x[0] for x in r.reciprocal_rank_fusion(['b'],['a'])],['a','b'])
        with self.assertRaises(ValueError):r.reciprocal_rank_fusion(['a','a'],[])

    def test_cosine_numeric_values_and_large_vectors(self):
        self.assertEqual(r.cosine([1,0],[0,1]),0)
        self.assertEqual(r.cosine([1,0],[-1,0]),-1)
        self.assertAlmostEqual(r.cosine([1e100,1e100],[1e100,1e100]),1)

    def test_vector_validation(self):
        for vectors in [[],[[1]],[[1,0],[1,0,0]],[[0,0]],[[True,0]],[[math.nan,0]],[[math.inf,0]],[[1e101,0]],[[1]*4097]]:
            with self.subTest(vectors=str(vectors)[:50]),self.assertRaises(ValueError):r.validate_vectors(vectors,1)

    def test_hybrid_semantic_only_source_can_be_retrieved(self):
        p=hybrid_package();p['evidence'].append({'id':'e2','title':'Alternative text','text':'Indivisible actions execute wholly.','effective_date':'2026-01-01'})
        result=engine.retrieve(p,Embeddings())
        self.assertIn('e2',[s['id'] for s in result['criteria']['c1']['sources']])
        self.assertIsNotNone(result['dense']['sha256'])

    def test_hybrid_excludes_future_from_network_and_ranking(self):
        p=hybrid_package();p['evidence'].append({'id':'future','title':'Leak','text':'Secret future solution','effective_date':'2027-01-01'})
        provider=Embeddings();result=engine.retrieve(p,provider)
        self.assertNotIn('Secret future solution',provider.inputs)
        self.assertEqual(result['excluded'],[{'id':'future','reason':'effective_after_exam'}])
        self.assertNotIn('future',[s['id'] for s in result['criteria']['c1']['sources']])

    def test_hybrid_topk(self):
        p=hybrid_package();p['retrieval']['top_k']=1
        p['evidence'].append({'id':'e2','text':'atomicity isolation','effective_date':'2026-01-01'})
        self.assertEqual(len(engine.retrieve(p,Embeddings())['criteria']['c1']['sources']),1)

    def test_embedding_provider_identity_mismatch_stops(self):
        fake=Embeddings();fake.metadata={'model':'other','model_digest':PIN}
        result=engine.evaluate(hybrid_package(),ANSWER,embedding_provider=fake)
        self.assertIsNone(result['analytic_mark']);self.assertIn('pin mismatch',result['trace']['failure'])

    def test_hybrid_replay_is_offline(self):
        result=engine.evaluate(hybrid_package(),ANSWER,embedding_provider=Embeddings())
        self.assertIsNotNone(result['analytic_mark'])
        with patch.object(r,'OllamaEmbeddings',side_effect=AssertionError('network forbidden')):
            self.assertTrue(engine.replay(result)['matches'])

    def test_hybrid_replay_detects_vector_tampering(self):
        result=engine.evaluate(hybrid_package(),ANSWER,embedding_provider=Embeddings())
        result['trace']['retrieval']['dense']['vectors'][0][0]=.5
        self.assertFalse(engine.replay(result)['matches'])

    def test_embedding_failure_withholds_score_and_preserves_failure(self):
        fake=Embeddings();fake.embed=lambda _: [[float('nan'),0]]
        result=engine.evaluate(hybrid_package(),ANSWER,embedding_provider=fake)
        self.assertIsNone(result['analytic_mark']);self.assertIn('integration_failure',result['trace'])

    def test_semantic_unknown_withholds_all_machine_marks(self):
        result=engine.evaluate(semantic_package(),ANSWER,semantic_provider=Semantics('unknown'))
        self.assertIsNone(result['analytic_mark']);self.assertIsNone(result['fuzzy_mark'])
        self.assertIn('semantic_grounding_unresolved',result['flags'])
        self.assertEqual(result['route'],'full_review')
        self.assertTrue(engine.replay(result)['matches'])

    def test_semantic_contradiction_withholds_all_machine_marks(self):
        result=engine.evaluate(semantic_package(),ANSWER,semantic_provider=Semantics('contradicted'))
        self.assertIsNone(result['analytic_mark']);self.assertIn('semantic_citation_contradiction',result['flags'])

    def test_semantic_entailed_remains_advisory(self):
        result=engine.evaluate(semantic_package(),ANSWER,semantic_provider=Semantics())
        self.assertIsNotNone(result['analytic_mark']);self.assertEqual(result['route'],'full_review')
        self.assertIsNone(result['calibrated_probability'])
        self.assertIn('semantic_model_advisory_not_academic_validation',result['flags'])

    def test_semantic_and_hybrid_replay_offline(self):
        p=hybrid_package();p['semantic_verification']=semantic_package()['semantic_verification']
        result=engine.evaluate(p,ANSWER,embedding_provider=Embeddings(),semantic_provider=Semantics())
        with patch.object(r,'OllamaEmbeddings',side_effect=AssertionError('network forbidden')), patch.object(r,'OllamaSemanticVerifier',side_effect=AssertionError('network forbidden')):
            self.assertTrue(engine.replay(result)['matches'])

    def test_semantic_tampering_rejected(self):
        result=engine.evaluate(semantic_package(),ANSWER,semantic_provider=Semantics())
        result['trace']['semantic_verification']['output']['verdicts'][0]['verdict']='contradicted'
        with self.assertRaises(ValueError):engine.replay(result)

    def test_semantic_pair_budget_does_not_silently_truncate(self):
        p=semantic_package();p['semantic_verification']['max_pairs']=1
        result=engine.evaluate(p,ANSWER,semantic_provider=Semantics())
        self.assertIsNone(result['analytic_mark']);self.assertIn('pair budget',result['trace']['failure'])

    def test_semantic_schema_failure_retains_raw_output(self):
        fake=Semantics();fake.verify=lambda _: {'verdicts':[]}
        result=engine.evaluate(semantic_package(),ANSWER,semantic_provider=fake)
        self.assertIsNone(result['analytic_mark']);self.assertEqual(result['trace']['integration_failure']['output'],{'verdicts':[]})

    def test_empty_claim_not_entailed(self):
        pair={'id':'p','claim':'','premise':'known fact'}
        with self.assertRaises(ValueError): r.validate_verdicts({'verdicts':[{'id':'p','verdict':'entailed','reason':'yes'}]},[pair])

    def test_semantic_duplicate_unknown_verdict_rejected(self):
        pairs=[{'id':'p','claim':'x','premise':'x'},{'id':'q','claim':'x','premise':'x'}]
        row={'id':'p','verdict':'entailed','reason':'x'}
        with self.assertRaises(ValueError):r.validate_verdicts({'verdicts':[row,row]},pairs)
        row['verdict']='probably'
        with self.assertRaises(ValueError):r.validate_verdicts({'verdicts':[row]},pairs[:1])


class LocalHTTPTests(unittest.TestCase):
    def setUp(self):
        self.state={'digest':PIN,'requests':[],'bad_model':False,'drift':False,'bad_dimensions':False,'remote_inventory':{},'remote_response':{}}
        state=self.state
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_GET(self):
                state['requests'].append(('GET',self.path,None))
                self.reply({'models':[{'name':'embed:test','digest':state['digest'],**state['remote_inventory']}]})
            def do_POST(self):
                payload=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                state['requests'].append(('POST',self.path,payload))
                if self.path=='/api/embed':
                    value={'model':'wrong' if state['bad_model'] else 'embed:test','embeddings':[[1,0,0] if state['bad_dimensions'] else [1,0] for _ in payload['input']]}
                    self.reply({**value,**state['remote_response']})
                    if state['drift']:state['digest']='b'*64
                else:
                    self.reply({'model':'embed:test','done':True,'message':{'role':'assistant','content':'{"answer":4}'},**state['remote_response']})
            def reply(self,value):
                raw=json.dumps(value).encode();self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
        self.server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.url='http://127.0.0.1:'+str(self.server.server_port)
    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join()
    def test_embedding_batches_truncate_disabled_and_pin_after(self):
        client=r.OllamaEmbeddings('embed:test',PIN,self.url,1)
        self.assertEqual(len(client.embed(['sentence']*9)),9)
        posts=[p for method,path,p in self.state['requests'] if method=='POST']
        self.assertEqual([len(p['input']) for p in posts],[8,1])
        self.assertTrue(all(p['truncate'] is False for p in posts))
        self.assertEqual(self.state['requests'][-1][:2],('GET','/api/tags'))
    def test_digest_drift_after_embedding_is_rejected(self):
        client=r.OllamaEmbeddings('embed:test',PIN,self.url,1);self.state['drift']=True
        with self.assertRaises(ValueError):client.embed(['sentence'])
    def test_wrong_model_response_rejected(self):
        client=r.OllamaEmbeddings('embed:test',PIN,self.url,1);self.state['bad_model']=True
        with self.assertRaises(ValueError):client.embed(['sentence'])
    def test_digest_before_request_rejected(self):
        with self.assertRaises(ValueError):r.OllamaEmbeddings('embed:test','c'*64,self.url,1)
        self.assertEqual(len(self.state['requests']),1)
    def test_cloud_inventory_refused_before_any_prompt_or_embedding_is_sent(self):
        for fields in ({'remote_host':'https://ollama.com'},{'remote_model':'cloud-model'},
                       {'remote_host':None},{'remote_model':False}):
            with self.subTest(fields=fields):
                self.state['remote_inventory']=fields;self.state['requests'].clear()
                with self.assertRaisesRegex(ValueError,'remote/cloud'):
                    r.OllamaEmbeddings('embed:test',PIN,self.url,1)
                self.assertEqual([method for method,_,_ in self.state['requests']],['GET'])
    def test_remote_metadata_after_request_is_rejected_for_embedding_and_chat(self):
        # Detect reported remote execution; deployment's OLLAMA_NO_CLOUD=1
        # setting is what prevents cloud egress by a trusted Ollama daemon.
        for field in ('remote_host','remote_model'):
            client=r.OllamaEmbeddings('embed:test',PIN,self.url,1)
            self.state['remote_response']={field:'remote-target'}
            with self.subTest(field=field,operation='embed'),self.assertRaisesRegex(ValueError,'remote/cloud'):
                client.embed(['Synthetic fixture'])
            with self.subTest(field=field,operation='chat'),self.assertRaisesRegex(ValueError,'remote/cloud'):
                client.chat({'question':'Synthetic fixture'},{'type':'object'},'Synthetic fixture')
    def test_context_and_count_budgets(self):
        client=r.OllamaEmbeddings('embed:test',PIN,self.url,1)
        for texts in [[],['s']*133,['x'*20001],['x'*20000]*16]:
            with self.subTest(count=len(texts)),self.assertRaises(ValueError):client.embed(texts)
        self.assertEqual(len(self.state['requests']),1)
    def test_loopback_origin_only(self):
        for url in ['https://127.0.0.1','http://192.168.1.1:11434','http://127.0.0.1/path','http://name:secret@127.0.0.1','http://127.0.0.1?x=1','http://127.0.0.1#x']:
            with self.subTest(url=url),self.assertRaises(ValueError):r.LocalModelClient('embed:test',PIN,url,1)
    def test_timeout_bounds(self):
        for timeout in [0,61,float('nan')]:
            with self.subTest(timeout=timeout),self.assertRaises(ValueError):r.LocalModelClient('embed:test',PIN,self.url,timeout)


class LiveHarnessTests(unittest.TestCase):
    def test_real_harness_calls_fixture_server_and_records_trace(self):
        """Transport fixture, not an actual-model academic acceptance result."""
        import subprocess
        import sys
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def reply(self,value):
                raw=json.dumps(value).encode();self.send_response(200);self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
            def do_GET(self):
                self.reply({'models':[{'name':'fixture:test','digest':PIN}]})
            def do_POST(self):
                payload=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                if self.path=='/api/embed':
                    return self.reply({'model':'fixture:test','embeddings':[[1,0] for _ in payload['input']]})
                data=json.loads(payload['messages'][-1]['content'])
                if 'criteria' in data:
                    output=engine.DemoProvider().judge(data,{},42)
                elif 'pairs' in data:
                    output={'verdicts':[{'id':p['id'],'verdict':'entailed' if p['claim']==p['premise'] else 'contradicted','reason':'Known fixture'} for p in data['pairs']]}
                else: output={'answer':4}
                self.reply({'model':'fixture:test','done':True,'message':{'role':'assistant','content':json.dumps(output)}})
        server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                out=Path(tmp)/'probe.json'
                completed=subprocess.run([sys.executable,'tools/verify_live_model.py','--url',f'http://127.0.0.1:{server.server_port}','--model','fixture:test','--expected-digest',PIN,'--embedding-model','fixture:test','--embedding-digest',PIN,'--out',str(out)],capture_output=True,text=True,timeout=20)
                self.assertEqual(completed.returncode,0,completed.stdout+completed.stderr)
                result=json.loads(out.read_text())
                self.assertTrue(result['passed']);self.assertFalse(result['academic_acceptance'])
                self.assertEqual(len(result['checks']),5)
                self.assertTrue(result['envelopes'])
        finally:
            server.shutdown();server.server_close();thread.join()

    def test_judge_model_changed_after_views_withholds_mark(self):
        class Drift(engine.DemoProvider):
            def finish(self):raise ValueError('judge model digest changed during inference')
        result=engine.evaluate(package(),ANSWER,provider=Drift())
        self.assertIsNone(result['analytic_mark'])
        self.assertIn('digest changed',result['trace']['failure'])

    def test_strict_json_duplicate_and_nonfinite(self):
        for raw in ['{"a":1,"a":2}','{"value":NaN}','{"value":Infinity}']:
            with self.subTest(raw=raw),self.assertRaises(ValueError):r.strict_json(raw)


if __name__=='__main__':unittest.main()
