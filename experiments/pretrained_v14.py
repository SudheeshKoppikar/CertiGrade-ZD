"""Optional genuine local pretrained-transformer ordinal fine-tuning.

Assets are selected by server registry ID, never a request-provided path. No hub
download, pickle weight loading or remote model code is permitted. Importing
this module does not require torch/transformers. Their absence fails closed.
"""
from __future__ import annotations
import hashlib,json,math,os,re,uuid
from pathlib import Path
from .datasets import sha

REGISTRY_ENV='CERTIGRADE_RESEARCH_ENCODER_REGISTRY'
ARTIFACT_ENV='CERTIGRADE_RESEARCH_ENCODER_ARTIFACTS'
HEX=re.compile('[0-9a-f]{64}')
ID=re.compile('[A-Za-z0-9_-]{1,80}')

def _integer(v,name,low,high):
    if isinstance(v,bool) or not isinstance(v,int) or not low<=v<=high:raise ValueError(f'{name} must be an integer in [{low},{high}]')
    return v

def validate_b1_options(options):
    if not isinstance(options,dict):raise ValueError('B1 options must be an object')
    mode=options.get('encoder','learned')
    if mode=='learned':
        if set(options)-{'encoder','epochs','dimension','learning_rate'}:raise ValueError('Unknown learned-encoder options; filesystem paths are forbidden')
        cfg={'encoder':mode,'epochs':300,'dimension':24,'learning_rate':.15,**options}
        _integer(cfg['epochs'],'epochs',10,5000);_integer(cfg['dimension'],'dimension',2,128)
        low,high=0.,1.
    elif mode=='local_transformer':
        if set(options)-{'encoder','asset_id','epochs','batch_size','max_tokens','learning_rate','max_steps'}:raise ValueError('Unknown pretrained options; request-provided paths/bindings are forbidden')
        cfg={'encoder':mode,'epochs':2,'batch_size':4,'max_tokens':256,'learning_rate':2e-5,'max_steps':500,**options}
        if not isinstance(cfg.get('asset_id'),str) or not ID.fullmatch(cfg['asset_id']):raise ValueError('Choose a registered encoder asset_id')
        for name,lo,hi in [('epochs',1,5),('batch_size',1,16),('max_tokens',32,512),('max_steps',1,1000)]:_integer(cfg[name],name,lo,hi)
        low,high=1e-6,1e-3
    else:raise ValueError('B1 encoder must be learned or local_transformer')
    rate=cfg['learning_rate']
    if isinstance(rate,bool) or not isinstance(rate,(int,float)) or not math.isfinite(rate) or rate>high or rate<low or rate==0:raise ValueError(f'learning_rate must be finite in [{low},{high}] and positive')
    return cfg

def encoder_directory_manifest(directory):
    root=Path(directory)
    if not root.is_absolute() or root.is_symlink() or not root.is_dir():raise ValueError('Registry encoder directory must be an existing absolute nonsymlink directory')
    files=[];total=0
    for path in sorted(root.rglob('*')):
        if path.is_symlink():raise ValueError('Encoder snapshots cannot contain symbolic links; install standalone copied assets')
        if not path.is_file():continue
        if path.suffix.lower() in {'.py','.pyc','.bin','.pt','.pth','.pkl','.pickle','.ckpt','.h5','.msgpack'}:raise ValueError('Remote code and unsafe/non-safetensors weight files are forbidden')
        size=path.stat().st_size;total+=size
        if total>2_000_000_000 or len(files)>=10000:raise ValueError('Encoder snapshot exceeds bounded file/byte budget')
        h=hashlib.sha256()
        with path.open('rb') as stream:
            for chunk in iter(lambda:stream.read(1024*1024),b''):h.update(chunk)
        files.append({'path':path.relative_to(root).as_posix(),'bytes':size,'sha256':h.hexdigest()})
    names={r['path'] for r in files}
    if 'config.json' not in names or 'tokenizer.json' not in names or not any(n.endswith('.safetensors') for n in names):raise ValueError('A local config, fast tokenizer.json and safe weights are required')
    config=json.loads((root/'config.json').read_text())
    if config.get('auto_map'):raise ValueError('Custom/remote auto_map model architectures are not allowed')
    tokenizer_config=root/'tokenizer_config.json'
    if tokenizer_config.exists() and json.loads(tokenizer_config.read_text()).get('auto_map'):raise ValueError('Custom tokenizer auto_map is forbidden')
    for index in root.glob('*.safetensors.index.json'):
        mapping=json.loads(index.read_text()).get('weight_map')
        if not isinstance(mapping,dict) or not mapping:raise ValueError('Invalid safe-weight shard index')
        for name in mapping.values():
            if not isinstance(name,str) or name not in names or not name.endswith('.safetensors') or Path(name).is_absolute() or '..' in Path(name).parts:raise ValueError('Safe-weight shard must reference a hashed in-directory safetensors file')
    return {'algorithm':'relative-path-size-sha256-json-v1','files':files,'total_bytes':total}

def encoder_directory_digest(directory):return sha(encoder_directory_manifest(directory))

def resolve_encoder_asset(asset_id):
    """Queue-time helper; only an administrator-set registry can supply a path."""
    if not isinstance(asset_id,str) or not ID.fullmatch(asset_id):raise ValueError('Invalid registered encoder asset ID')
    registry_path=os.environ.get(REGISTRY_ENV)
    if not registry_path:raise ValueError(REGISTRY_ENV+' is required; no pretrained asset was substituted')
    path=Path(registry_path)
    if not path.is_absolute() or not path.is_file() or path.stat().st_size>1000000:raise ValueError('Server encoder registry must be an absolute JSON file <=1 MB')
    raw=path.read_bytes();registry=json.loads(raw)
    entry=registry.get(asset_id) if isinstance(registry,dict) else None
    if not isinstance(entry,dict) or set(entry)!={'directory','sha256'} or not isinstance(entry['sha256'],str) or not HEX.fullmatch(entry['sha256']):raise ValueError('Unknown asset or invalid registered directory/digest entry')
    observed=encoder_directory_digest(entry['directory'])
    if observed!=entry['sha256']:raise ValueError('Encoder snapshot digest differs from the administrator pin')
    binding={'asset_id':asset_id,'directory':str(Path(entry['directory']).resolve()),'expected_digest':observed,
             'registry_file':str(path.resolve()),'registry_sha256':hashlib.sha256(raw).hexdigest()}
    binding['binding_sha256']=sha(binding);return binding

def verify_binding(binding,asset_id):
    required={'asset_id','directory','expected_digest','registry_file','registry_sha256','binding_sha256'}
    if not isinstance(binding,dict) or set(binding)!=required or binding['asset_id']!=asset_id or binding['binding_sha256']!=sha({k:v for k,v in binding.items() if k!='binding_sha256'}):raise ValueError('Invalid frozen server encoder binding')
    if encoder_directory_digest(binding['directory'])!=binding['expected_digest']:raise ValueError('Pinned pretrained encoder bytes changed after queueing')
    return binding

def training_contract(rows,cfg):
    if not isinstance(rows,list) or not rows:raise ValueError('Pretrained B1 requires adjudicated training rows')
    if len(rows)>2500:raise ValueError('Pretrained training is bounded to 2500 records')
    for row in rows:
        if row.get('split')!='train':raise ValueError('Pretrained optimization accepts TRAIN rows only')
        if not isinstance(row.get('answer'),str) or len(row['answer'])>20000:raise ValueError('Bounded training answer text required')
        y=row.get('adjudicated');maximum=row.get('max_mark')
        if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) for v in (y,maximum)) or not 0<=y<=maximum or maximum<=0:raise ValueError('Finite bounded adjudicated training marks required')
    steps=math.ceil(len(rows)/cfg['batch_size'])*cfg['epochs']
    if steps>cfg['max_steps']:raise ValueError('Requested epochs/data exceed max_steps; change preregistered batch/epochs rather than silently truncate training')
    return steps

def _load_components(binding):
    try:
        import torch
        from transformers import AutoModel,AutoTokenizer
        import safetensors.torch
    except ImportError as exc:raise RuntimeError('Optional pretrained B1 dependencies are unavailable; install experiments/requirements-pretrained.txt and approved local assets') from exc
    verify_binding(binding,binding['asset_id'])
    common={'local_files_only':True,'trust_remote_code':False,'token':False}
    tokenizer=AutoTokenizer.from_pretrained(binding['directory'],use_fast=True,**common)
    if not getattr(tokenizer,'is_fast',False):raise ValueError('A local fast tokenizer is required')
    encoder,info=AutoModel.from_pretrained(binding['directory'],use_safetensors=True,weights_only=True,output_loading_info=True,dtype=torch.float32,attn_implementation='eager',**common)
    if info.get('missing_keys') or info.get('mismatched_keys') or info.get('error_msgs'):raise ValueError('Pretrained encoder checkpoint is incomplete/incompatible; no random encoder fallback allowed')
    verify_binding(binding,binding['asset_id'])
    return torch,tokenizer,encoder,info

class _TorchOrdinalBackend:
    def __init__(self,rows,binding,cfg,seed):
        torch,tokenizer,encoder,info=_load_components(binding);self.torch=torch;self.tokenizer=tokenizer;self.cfg=cfg
        hidden=getattr(encoder.config,'hidden_size',None)
        if not isinstance(hidden,int) or not 1<=hidden<=4096:raise ValueError('Encoder must expose a bounded hidden_size and last_hidden_state')
        if sum(p.numel() for p in encoder.parameters())>150_000_000:raise ValueError('Research encoder limit is 150 million parameters')
        positions=getattr(encoder.config,'max_position_embeddings',cfg['max_tokens'])
        if cfg['max_tokens']>positions:raise ValueError('max_tokens exceeds the pinned encoder position limit')
        class OrdinalModel(torch.nn.Module):
            def __init__(self):
                super().__init__();self.encoder=encoder;self.head=torch.nn.Linear(hidden,1);self.thresholds=torch.nn.Parameter(torch.linspace(-2,2,10))
            def forward(self,inputs):
                states=self.encoder(**inputs).last_hidden_state;mask=inputs['attention_mask'].unsqueeze(-1).to(states.dtype)
                pooled=(states*mask).sum(1)/mask.sum(1).clamp_min(1)
                return self.head(pooled)-torch.sort(self.thresholds).values.unsqueeze(0)
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(seed);self.model=OrdinalModel().to('cpu').float()
            for parameter in self.model.parameters():parameter.requires_grad_(True)
            optimizer=torch.optim.AdamW(self.model.parameters(),lr=cfg['learning_rate'],weight_decay=.01)
            generator=torch.Generator(device='cpu').manual_seed(seed);steps=0;losses=[];self.model.train()
            for epoch in range(cfg['epochs']):
                order=torch.randperm(len(rows),generator=generator).tolist()
                for offset in range(0,len(order),cfg['batch_size']):
                    batch=[rows[i] for i in order[offset:offset+cfg['batch_size']]]
                    inputs=self._tokens([r['answer'] for r in batch]);labels=torch.tensor([min(10,int(math.floor(10*r['adjudicated']/r['max_mark']+.5))) for r in batch])
                    target=(labels[:,None]>torch.arange(10)[None,:]).float();optimizer.zero_grad(set_to_none=True)
                    loss=torch.nn.functional.binary_cross_entropy_with_logits(self.model(inputs),target)
                    if not bool(torch.isfinite(loss)):raise ValueError('Pretrained training generated nonfinite loss')
                    loss.backward();torch.nn.utils.clip_grad_norm_(self.model.parameters(),1.,error_if_nonfinite=True);optimizer.step();steps+=1;losses.append(float(loss.detach()))
            self.model.eval()
        self.training={'optimizer':'AdamW','trainable_encoder':True,'device':'cpu','precision':'float32','steps':steps,'first_batch_loss':losses[0],'last_batch_loss':losses[-1],
            'torch_version':torch.__version__,'loading_unexpected_keys':list(info.get('unexpected_keys',[])),
            'loss_note':'First/last shuffled training batch losses are diagnostics, not held-out performance or a guaranteed monotone learning curve'}
    def _tokens(self,texts):
        return self.tokenizer(texts,padding=True,truncation=True,max_length=self.cfg['max_tokens'],return_tensors='pt')
    def predict(self,row):
        torch=self.torch
        with torch.no_grad():
            p=torch.sigmoid(self.model(self._tokens([row['answer']])))[0]
            classes=torch.cat((1-p[:1],p[:-1]-p[1:],p[-1:]))
        return {'predicted':float(p.sum()/10)*row['max_mark'],'raw_confidence':float(classes.max()),'class_probabilities':classes.tolist(),
            'confidence_meaning':'Largest ordinal class probability; not acceptable-mark probability','encoder_mode':'local_transformer'}
    def save(self,path):
        from safetensors.torch import save_file
        state={k:v.detach().cpu().contiguous().clone() for k,v in self.model.state_dict().items()}
        save_file(state,str(path/'trained.safetensors'));self.model.encoder.config.save_pretrained(str(path));self.tokenizer.save_pretrained(str(path))

class LocalTransformerOrdinal:
    def __init__(self,rows,seed=42,asset_id=None,epochs=2,batch_size=4,max_tokens=256,learning_rate=2e-5,max_steps=500,_binding=None):
        cfg=validate_b1_options({'encoder':'local_transformer','asset_id':asset_id,'epochs':epochs,'batch_size':batch_size,'max_tokens':max_tokens,'learning_rate':learning_rate,'max_steps':max_steps})
        _integer(seed,'seed',0,2**31-1);training_contract(rows,cfg)
        binding=resolve_encoder_asset(asset_id) if _binding is None else verify_binding(_binding,asset_id)
        artifact_root=os.environ.get(ARTIFACT_ENV)
        if not artifact_root or not Path(artifact_root).is_absolute() or Path(artifact_root).is_symlink():raise ValueError(ARTIFACT_ENV+' must name an absolute server-controlled output directory')
        Path(artifact_root).mkdir(parents=True,exist_ok=True)
        self.backend=_TorchOrdinalBackend(rows,binding,cfg,seed);verify_binding(binding,asset_id)
        artifact_id='encoder_'+uuid.uuid4().hex;target=Path(artifact_root)/artifact_id;target.mkdir(mode=0o700)
        try:
            self.backend.save(target)
            weights=target/'trained.safetensors'
            h=hashlib.sha256()
            with weights.open('rb') as stream:
                for chunk in iter(lambda:stream.read(1024*1024),b''):h.update(chunk)
            self.asset={'method':'B1','encoder':'local_transformer','architecture':'Fine-tuned pretrained transformer, attention-mask mean pooling, cumulative ordinal head',
                'asset_id':asset_id,'pretrained_sha256':binding['expected_digest'],'registry_sha256':binding['registry_sha256'],'binding_sha256':binding['binding_sha256'],
                'trained_artifact_id':artifact_id,'trained_weights_sha256':h.hexdigest(),'training_sha256':sha(rows),'training_n':len(rows),'seed':seed,'configuration':cfg,'training':self.backend.training,
                'validation':'Execution records training only; real held-out academic validation remains a separate required experiment'}
            self.asset['asset_sha256']=sha(self.asset);(target/'training_manifest.json').write_text(json.dumps(self.asset,indent=2,allow_nan=False)+'\n')
        except Exception:
            # An incomplete directory is never advertised as a trained artifact.
            (target/'INCOMPLETE').write_text('Training artifact save did not complete. Do not register or load.\n');raise
    def predict(self,row):return self.backend.predict(row)
    def manifest(self):return self.asset
