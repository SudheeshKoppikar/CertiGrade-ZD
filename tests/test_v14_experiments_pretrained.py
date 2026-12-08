"""Lightweight adapter/security contracts. Fakes are NOT pretrained evidence."""
import copy,json,os,sys,tempfile,types,unittest
from pathlib import Path
from unittest.mock import patch
from experiments.pretrained_v14 import (validate_b1_options,encoder_directory_digest,resolve_encoder_asset,
    verify_binding,training_contract,_load_components,LocalTransformerOrdinal)
from experiments.workflow import synthetic_demo
from experiments.predictors import predict_rows

class PretrainedContractTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);self.asset=self.root/'asset';self.asset.mkdir()
        (self.asset/'config.json').write_text('{"model_type":"bert","hidden_size":4}')
        (self.asset/'tokenizer.json').write_text('{}');(self.asset/'model.safetensors').write_bytes(b'TEST-DOUBLE-NOT-REAL-WEIGHTS')
        self.registry=self.root/'registry.json';self.registry.write_text(json.dumps({'encoder_a':{'directory':str(self.asset),'sha256':encoder_directory_digest(self.asset)}}))
        self.env=patch.dict(os.environ,{'CERTIGRADE_RESEARCH_ENCODER_REGISTRY':str(self.registry),'CERTIGRADE_RESEARCH_ENCODER_ARTIFACTS':str(self.root/'trained')});self.env.start()
        self.rows,self.cfg=synthetic_demo(40);self.train=[r for r in self.rows if r['split']=='train']
    def tearDown(self):self.env.stop();self.temp.cleanup()
    def test_defaults_and_bounded_request_fields(self):
        c=validate_b1_options({'encoder':'local_transformer','asset_id':'encoder_a'});self.assertEqual(c['max_tokens'],256)
        for extra in ({'directory':'/tmp/x'},{'_binding':{}},{'model':'remote/model'},{'max_tokens':513},{'epochs':6},{'batch_size':17},{'max_steps':1001},{'learning_rate':float('nan')}):
            with self.subTest(extra=extra),self.assertRaises(ValueError):validate_b1_options({'encoder':'local_transformer','asset_id':'encoder_a',**extra})
    def test_registry_pin_all_bytes_and_env_swap(self):
        binding=resolve_encoder_asset('encoder_a')
        with patch.dict(os.environ,{'CERTIGRADE_RESEARCH_ENCODER_REGISTRY':'/absent/swapped.json'}):self.assertEqual(verify_binding(binding,'encoder_a'),binding)
        (self.asset/'tokenizer.json').write_text('{"changed":true}')
        with self.assertRaisesRegex(ValueError,'changed'):verify_binding(binding,'encoder_a')
    def test_unsafe_code_pickle_symlink_and_shards_rejected(self):
        for filename in ('model.bin','custom.py'):
            p=self.asset/filename;p.write_text('unsafe')
            with self.assertRaises(ValueError):encoder_directory_digest(self.asset)
            p.unlink()
        p=self.asset/'link';p.symlink_to(self.asset/'config.json')
        with self.assertRaisesRegex(ValueError,'symbolic'):encoder_directory_digest(self.asset)
        p.unlink();(self.asset/'model.safetensors.index.json').write_text('{"weight_map":{"x":"../outside.safetensors"}}')
        with self.assertRaisesRegex(ValueError,'shard'):encoder_directory_digest(self.asset)
    def test_custom_architecture_forbidden(self):
        (self.asset/'config.json').write_text('{"auto_map":{"AutoModel":"custom.Class"}}')
        with self.assertRaisesRegex(ValueError,'auto_map'):encoder_directory_digest(self.asset)
    def test_training_partition_and_no_silent_budget_truncation(self):
        cfg=validate_b1_options({'encoder':'local_transformer','asset_id':'encoder_a'})
        self.assertEqual(training_contract(self.train,cfg),6)
        with self.assertRaisesRegex(ValueError,'TRAIN'):training_contract([self.rows[-1]],cfg)
        with self.assertRaisesRegex(ValueError,'max_steps'):training_contract(self.train,{**cfg,'max_steps':1})
    def test_safe_local_loader_contract_with_fake_backend(self):
        calls=[]
        class Tokenizer:
            @staticmethod
            def from_pretrained(path,**kwargs):calls.append(('tokenizer',path,kwargs));return types.SimpleNamespace(is_fast=True)
        class Model:
            @staticmethod
            def from_pretrained(path,**kwargs):calls.append(('model',path,kwargs));return object(),{'missing_keys':[],'mismatched_keys':[],'error_msgs':[]}
        modules={'torch':types.SimpleNamespace(float32='float32'),'transformers':types.SimpleNamespace(AutoModel=Model,AutoTokenizer=Tokenizer),'safetensors':types.ModuleType('safetensors'),'safetensors.torch':types.ModuleType('safetensors.torch')}
        with patch.dict(sys.modules,modules):_load_components(resolve_encoder_asset('encoder_a'))
        for name,path,kwargs in calls:
            self.assertEqual(path,str(self.asset));self.assertTrue(kwargs['local_files_only']);self.assertFalse(kwargs['trust_remote_code']);self.assertFalse(kwargs['token'])
            if name=='model':
                self.assertTrue(kwargs['use_safetensors']);self.assertTrue(kwargs['weights_only']);self.assertTrue(kwargs['output_loading_info']);self.assertEqual(kwargs['dtype'],'float32');self.assertEqual(kwargs['attn_implementation'],'eager')
    def test_missing_dependencies_fail_closed(self):
        with patch.dict(sys.modules,{'torch':None}),self.assertRaisesRegex(RuntimeError,'dependencies'): _load_components(resolve_encoder_asset('encoder_a'))
    def test_real_workflow_dispatch_train_only_and_artifact_contract(self):
        captured=[]
        class FakeBackend:
            def __init__(self,rows,binding,cfg,seed):captured.append(rows);self.training={'origin':'TEST_DOUBLE_NOT_REAL_TRAINING'}
            def save(self,path):(path/'trained.safetensors').write_bytes(b'TEST_DOUBLE_ARTIFACT')
            def predict(self,row):return {'predicted':0.,'raw_confidence':.1,'class_probabilities':[1.]+[0.]*10}
        cfg=copy.deepcopy(self.cfg);cfg['methods']=['B1'];cfg['method_options']={'B1':{'encoder':'local_transformer','asset_id':'encoder_a'}}
        with patch('experiments.pretrained_v14._TorchOrdinalBackend',FakeBackend):predictions,assets=predict_rows(self.rows,cfg)
        self.assertEqual(len(captured[0]),10);self.assertTrue(all(r['split']=='train' for r in captured[0]));self.assertEqual(len(predictions),40)
        asset=assets['B1'];self.assertEqual(asset['encoder'],'local_transformer');self.assertTrue((self.root/'trained'/asset['trained_artifact_id']/'training_manifest.json').exists())
        self.assertEqual(asset['training']['origin'],'TEST_DOUBLE_NOT_REAL_TRAINING')

if __name__=='__main__':unittest.main()
