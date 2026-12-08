"use strict";
window.CertigradeResearch=function(ctx){
 const {el,button,field,table,panel,badge,role,courses,simpleForm,customForm,json,run,api,mutate,showDialog,downloadText}=ctx;
 const data=()=>ctx.state()?.research||{};
 const runKind=r=>{try{return (typeof r.config==='string'?JSON.parse(r.config):r.config)?.experiment_kind==='paired_intervention'?'Paired intervention':'Baseline comparison';}catch{return 'Unknown configuration';}};
 const reason=()=>field('Reason','reason',{type:'textarea',required:true,minlength:5}).wrap;
 function create(){simpleForm('Register research dataset','research_dataset_save',[
  field('Course','course_id',{choices:courses(),required:true}).wrap,
  field('Dataset title','title',{required:true}).wrap,
  field('Faculty annotation / source reference','source_reference',{required:true}).wrap,
  field('Institutional research and consent reference','ethics_reference',{required:true}).wrap,
  el('p',{class:'help'},'Paste 8–2000 pseudonymous rows. Each row contains student_id, question_id, course_id, exam_id, answer, max_mark, human1, human2, adjudicated and method-specific critical_errors. Optional split is train, development, calibration or test. Omit all splits to construct a frozen grouped split. Synthetic experiments require SYNTHETIC_ student IDs. A separate moderator approves this immutable dataset.'),
  field('Dataset rows (JSON array)','rows',{type:'textarea',rows:16,required:true,value:'[]'}).wrap],
  fd=>({course_id:Number(fd.get('course_id')),title:fd.get('title'),source_reference:fd.get('source_reference'),ethics_reference:fd.get('ethics_reference'),rows:json(fd.get('rows'),'Dataset')}),'Dataset retained for independent approval.');}
 function queue(d){simpleForm('Queue research experiment','research_run_queue',[
  el('p',{class:'help'},'The research worker executes these experiments separately. lexical runs B0. synthetic is explicitly artificial data. local uses configured local model assets; missing dependencies fail the run. Choose methods before examining test results.'),
  field('Experiment configuration (JSON)','config',{type:'textarea',rows:18,required:true,value:JSON.stringify({mode:'lexical',methods:['B0'],seed:42,ratios:[.4,.2,.2,.2],near_threshold:.9,policy:{pass_percent:40,grade_thresholds:[40,60,80],tolerance:1},calibration:{method:'isotonic',features:['raw_confidence']},bootstrap:200,ablations:[],package_ids:{}},null,2)}).wrap],
  fd=>{const config=json(fd.get('config'));if(config.package_ids&&Object.keys(config.package_ids).length===0)delete config.package_ids;return {dataset_id:d.id,config,idempotency_key:ctx.id()};},'Experiment queued. Keep the research worker running, then refresh.');}
 function queueIntervention(d){
  const requestKey=ctx.id(),approved=(ctx.state()?.packages||[]).filter(p=>p.status==='approved'&&p.course_id===d.course_id);
  const interventionChoices=[['none','Unchanged control'],['restricted_top_k','Restricted retrieval: one evidence chunk'],['no_authorized_evidence','No authorized evidence'],['future_dated_sources','Evidence dated after the assessment'],['fixture_view_disagreement','Synthetic fixture: disagreeing views'],['fixture_verifier_unknown','Synthetic fixture: unknown verifier']];
  const numeric=(label,name,value,min,max,step=1)=>field(label,name,{type:'number',value,min,max,step,required:true}).wrap;
  simpleForm('Queue paired intervention audit','research_run_queue',[
   el('p',{class:'callout'},'Compare the fixed and cause-aware pre-calibration engine on the same frozen held-out answers. Probability calibration and conformal intervals are not fitted by this audit. These are offline stress tests; they never release marks. Synthetic fixtures do not measure real model accuracy.'),
   field('Execution mode','mode',{choices:[{value:'synthetic',label:'Synthetic fixtures only'},{value:'local',label:'Pinned local model · approved research data'}],required:true}).wrap,
   el('p',{class:'help'},'Select interventions before viewing test results. Fixture interventions are refused in local mode. Each held-out answer × selected intervention creates one paired case; excessive budgets fail before execution and are never silently truncated.'),
   ...interventionChoices.map(([value,label])=>field(label,'intervention_'+value,{type:'checkbox',value:'on',checked:!value.startsWith('fixture_')}).wrap),
   panel('Approved question packages',table(['Package ID','Title'],approved.map(p=>[p.id,p.title||p.data?.title||'Question package']))),
   field('Dataset question ID to package ID (JSON)','package_ids',{type:'textarea',required:true,value:'{}',help:'Map every dataset question to one approved package in this course, for example {"Q1": 12}. Matching package marks are checked before execution.'}).wrap,
   numeric('Frozen split seed','seed',42,0,2147483647),
   field('Train, development, calibration and test ratios (JSON)','ratios',{required:true,value:'[0.4, 0.2, 0.2, 0.2]',help:'Used only when all dataset split fields are omitted. Existing complete split assignments are audited and retained.'}).wrap,
   numeric('Near-duplicate leakage threshold','near_threshold',.9,.0001,1,.0001),
   field('Optional holdout dimension','holdout_dimension',{choices:[{value:'none',label:'No additional holdout'},{value:'holdout_question',label:'Entire question held out'},{value:'holdout_course',label:'Entire course held out'}]}).wrap,
   field('Holdout question or course identifier','holdout_value',{help:'Required when a holdout dimension is selected; uses dataset identifiers.'}).wrap,
   numeric('Approved pass percentage','pass_percent',40,0,100,.01),
   field('Approved grade thresholds · percentages (JSON)','grade_thresholds',{required:true,value:'[40, 60, 80]'}).wrap,
   numeric('Approved acceptable-error tolerance · marks on 0–10 scale','tolerance',1,0,10,.01),
   numeric('Minimum lexical coverage for controller','minimum_lexical_coverage',.8,0,1,.01),
   numeric('View dispersion threshold','dispersion_threshold',.15,0,1,.01),
   numeric('Maximum extra views per arm','max_extra_views',2,0,2),
   numeric('Maximum model calls per arm','max_total_calls',32,3,32),
   numeric('Maximum output-token reservation per arm','max_output_tokens',32768,12288,32768),
   numeric('Maximum paired cases · reject larger runs','max_cases',100,1,100),
   numeric('Maximum reserved model calls for the run','max_run_model_calls',6400,6,6400),
   numeric('Maximum reserved output tokens for the run','max_run_output_tokens',6553600,24576,6553600)
  ],fd=>{
   const config={experiment_kind:'paired_intervention',mode:fd.get('mode'),methods:['B7'],seed:Number(fd.get('seed')),ratios:json(fd.get('ratios'),'Split ratios'),near_threshold:Number(fd.get('near_threshold')),package_ids:json(fd.get('package_ids'),'Package mapping'),policy:{pass_percent:Number(fd.get('pass_percent')),grade_thresholds:json(fd.get('grade_thresholds'),'Grade thresholds'),tolerance:Number(fd.get('tolerance'))},intervention_audit:{interventions:interventionChoices.filter(([key])=>fd.get('intervention_'+key)==='on').map(([key])=>key)}};
   for(const key of ['minimum_lexical_coverage','dispersion_threshold','max_extra_views','max_total_calls','max_output_tokens','max_cases','max_run_model_calls','max_run_output_tokens'])config.intervention_audit[key]=Number(fd.get(key));
   if(fd.get('holdout_dimension')!=='none'){if(!fd.get('holdout_value').trim())throw new Error('Enter the selected holdout identifier.');config[fd.get('holdout_dimension')]=fd.get('holdout_value').trim();}
   return {dataset_id:d.id,config,idempotency_key:requestKey};
  },'Paired intervention audit queued. Keep the research worker running, then refresh.');
 }
 async function preview(d,page=1){const value=await api('research_dataset_detail',{dataset_id:d.id,page});showDialog('Dataset '+d.id+' · page '+page,el('div',{},el('pre',{class:'pre'},JSON.stringify(value,null,2)),el('div',{class:'row'},page>1?button('Previous records',run(()=>preview(d,page-1))):null,page<value.pages?button('Next records',run(()=>preview(d,page+1))):null)));}
 async function inspect(r){
  const result=await api('research_run_detail',{run_id:r.id});
  const body=el('div',{},el('p',{class:'callout'},result.caveat));
  for(const attempt of result.attempts||[]){
   const evidence=attempt.body;if(evidence?.manifest?.kind!=='paired_intervention_audit')continue;
   body.append(el('h3',{},`Paired intervention audit · attempt ${attempt.attempt}`),el('p',{class:'help'},evidence.manifest.caveat));
   const summaries=Object.entries(evidence.metrics?.interventions||{});
   body.append(panel('Intervention summary',table(['Intervention','Pairs','Diagnostic evaluable / resolved','Mean extra reserved calls','Expected / source-gate blocked','Source gate unobserved','Provenance escapes'],summaries.map(([key,v])=>[key,v.pairs,`${v.diagnostic_evaluable_pairs} / ${v.diagnostic_resolved_pairs}`,v.mean_added_model_calls_reserved,`${v.expected_block_pairs} / ${v.both_arms_blocked_pairs}`,v.expected_source_gate_unobserved_pairs,v.provenance_escape_count]))));
   const pairs=evidence.artifacts?.intervention_pairs||[];
   if(pairs.length)body.append(panel('Held-out paired observations',table(['Participant / question','Intervention','Fixed / cause-aware mark','Fixed / cause-aware reserved calls','Diagnostic resolved','Provenance escapes'],pairs.map(p=>[`${p.student_id} / ${p.question_id}`,p.intervention,`${p.fixed_mark??'abstained'} / ${p.cause_aware_mark??'abstained'}`,`${p.fixed_model_calls_reserved} / ${p.cause_aware_model_calls_reserved}`,p.diagnostic_resolved===null?'unavailable':p.diagnostic_resolved?'yes':'no',p.provenance_escape_count]))));
  }
  body.append(el('details',{},el('summary',{},'Complete stored run and attempt evidence'),el('pre',{class:'pre'},JSON.stringify(result,null,2))),button('Download run JSON',()=>downloadText(`research_run_${r.id}.json`,JSON.stringify(result,null,2),'application/json')));
  showDialog('Research run '+r.id,body);
 }
 function renderResearch(target){const s=data();target.append(el('div',{class:'callout'},s.caveat||'Research experiments never change official marks.'));
  if(role('owner','analyst'))target.append(button('Register annotated dataset',create,'primary'));
  target.append(panel('Research datasets',table(['Dataset','Rows','Digest','Approval','Actions'],(s.datasets||[]).filter(d=>!ctx.course()||String(d.course_id)===ctx.course()).map(d=>[`${d.id} · ${d.title}`,d.row_count,d.body_sha256,d.approved_by?'Approved':'Pending',el('div',{class:'row'},role('owner','moderator','analyst')?button('Inspect dataset',run(()=>preview(d)),'small'):null,role('moderator')&&!d.approved_by?button('Approve dataset',()=>simpleForm('Approve research dataset','research_dataset_approve',[el('p',{},`Verify source ${d.source_reference}; research authority ${d.ethics_reference}; digest ${d.body_sha256}.`),reason()],fd=>({dataset_id:d.id,reason:fd.get('reason')}),'Research dataset approved.'),'small'):null,role('owner','analyst')&&d.approved_by?el('div',{class:'row'},button('Queue baseline experiment',()=>queue(d),'small'),button('Queue paired intervention audit',()=>queueIntervention(d),'small')):null)]))));
  target.append(panel('Persisted research runs',table(['Run / dataset','Experiment','Status','Attempt','Created','Actions'],(s.runs||[]).filter(r=>!ctx.course()||String(r.course_id)===ctx.course()).map(r=>[`${r.id} / ${r.dataset_id}`,runKind(r),badge(r.status),r.attempt,r.created_at,el('div',{class:'row'},button('Inspect run',run(()=>inspect(r)),'small'),role('owner','analyst')&&r.status==='queued'?button('Cancel queued run',()=>simpleForm('Cancel research run','research_run_cancel',[reason()],fd=>({run_id:r.id,reason:fd.get('reason')}),'Queued run cancelled.'),'small'):null,role('owner','analyst')&&r.status==='running'?button('Recover expired worker',()=>simpleForm('Recover research worker','research_run_recover',[reason()],fd=>({run_id:r.id,reason:fd.get('reason')}),'Expired lease recovered; work requeued.'),'small'):null)]))));
  target.append(el('p',{class:'help'},'Export Research runs, Research predictions, Research metrics, Operations metrics, Intervention pairs and Intervention summary from Reports in CSV, XLSX, PDF or JSON. Inspected attempts retain the frozen split, configuration, result digests and failure history.'));
 }
 return {renderResearch};
};
