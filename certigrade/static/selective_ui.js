"use strict";
// Mount as window.CertigradeSelective(ctx).render(target) in authenticated shell.
window.CertigradeSelective=function(ctx){
 const {el,button,field,table,panel,badge,api,mutate,showDialog,role,packages,run,simpleForm,customForm,checkbox,id,json}=ctx;
 const state=()=>ctx.state(),data=()=>state()?.selective||{},scoped=rows=>(rows||[]).filter(r=>!ctx.course()||String(r.course_id)===ctx.course());
 const reason=()=>field('Reason','reason',{type:'textarea',required:true,minlength:5,maxlength:5000}).wrap;
 const detail=(title,value)=>showDialog(title,el('pre',{class:'pre'},JSON.stringify(value,null,2)));
 const local=(date)=>new Date(date.getTime()-date.getTimezoneOffset()*60000).toISOString().slice(0,16);
 function policyForm(){
   const now=new Date(),end=new Date(now.getTime()+30*86400000);
   const assets=scoped(state().governance?.assets).filter(a=>a.status==='active');
   if(!assets.length)throw new Error('Approve an active calibration asset first. Real live-provider references are required; demo references are ineligible.');
   simpleForm('Propose selective policy','selective_policy_create',[
     el('div',{class:'callout warning'},'FORMATIVE auto-accept never creates an official summative mark. Supply the genuine institutional authorization reference; this application does not grant VCET approval.'),
     field('Approved question package','package_id',{choices:packages(),required:true}).wrap,
     field('Approved calibration asset','asset_id',{choices:assets.map(a=>({value:String(a.id),label:`#${a.id} · ${a.title} · package ${a.package_id}`})),required:true}).wrap,
     field('Assessment context','context',{choices:[{value:'formative',label:'Formative practice feedback only'},{value:'summative',label:'Summative — mandatory independent faculty workflow'}]}).wrap,
     field('Policy title','title',{required:true,maxlength:150}).wrap,
     field('Starts at','starts_at',{type:'datetime-local',required:true,value:local(now)}).wrap,
     field('Expires at','expires_at',{type:'datetime-local',required:true,value:local(end),help:'Browser-local time; stored as UTC. Maximum policy duration 366 days.'}).wrap,
     field('Accept probability','accept_probability',{type:'number',min:0,max:1,step:.001,value:.95,required:true}).wrap,
     field('Quick verification probability','quick_probability',{type:'number',min:0,max:1,step:.001,value:.8,required:true}).wrap,
     field('Maximum normalized interval width','max_interval_width_fraction',{type:'number',min:0,max:1,step:.001,value:.2,required:true}).wrap,
     field('Audit sampling fraction','audit_rate',{type:'number',min:.01,max:1,step:.01,value:.1,required:true,help:'At least 1%. Selected cases require faculty audit before formative feedback is available.'}).wrap,
     field('Consequential boundaries','consequential_boundaries',{value:'0.4',help:'Comma-separated normalized values strictly between 0 and 1; blank means no boundary. Use the approved assessment policy.'}).wrap,
     field('Institutional authorization reference','authorization_reference',{type:'textarea',required:true,maxlength:2000}).wrap,reason()
   ],fd=>{const package_id=Number(fd.get('package_id')),context=fd.get('context'),versions=(data().policies||[]).filter(p=>p.package_id===package_id&&p.context===context).map(p=>p.version);return{
     package_id,asset_id:Number(fd.get('asset_id')),context,title:fd.get('title'),expected_version:Math.max(0,...versions),reason:fd.get('reason'),
     config:{starts_at:new Date(fd.get('starts_at')).toISOString(),expires_at:new Date(fd.get('expires_at')).toISOString(),
       accept_probability:Number(fd.get('accept_probability')),quick_probability:Number(fd.get('quick_probability')),
       max_interval_width_fraction:Number(fd.get('max_interval_width_fraction')),audit_rate:Number(fd.get('audit_rate')),
       consequential_boundaries:String(fd.get('consequential_boundaries')).split(',').map(x=>x.trim()).filter(Boolean).map(Number),authorization_reference:fd.get('authorization_reference')}
   };},'Policy proposal recorded. Independent moderator approval and healthy scheduled monitoring are required.');
 }
 function status(p,status){simpleForm(status==='active'?'Activate selective policy':'Suspend selective policy','selective_policy_status',[el('p',{},`${p.title} · ${p.context} · version ${p.version}`),reason()],fd=>({policy_id:p.id,status,reason:fd.get('reason')}),'Selective policy status recorded. Existing formative outcomes are revalidated before access.');}
 function routeForm(){
   const choices=scoped(data().policies).filter(p=>p.approved_by).map(p=>({value:String(p.id),label:`#${p.id} · ${p.title} · ${p.context} v${p.version}`}));
   if(!choices.length)throw new Error('No approved selective policy is available in this course.');
   const key=id();simpleForm('Calculate selective route','selective_route',[
     field('Approved policy','policy_id',{choices,required:true}).wrap,
     field('Response ID','response_id',{type:'number',min:1,step:1,required:true}).wrap,
     el('p',{class:'help'},'Policies, calibration, scheduled monitoring, hard flags, boundaries and current response provenance are checked again. An expired or invalid policy records FULL_REVIEW.')
   ],fd=>{const response_id=Number(fd.get('response_id')),policy_id=Number(fd.get('policy_id')),versions=(data().routes||[]).filter(r=>r.response_id===response_id&&r.policy_id===policy_id).map(r=>r.version);return{response_id,policy_id,expected_version:Math.max(0,...versions),idempotency_key:key};},'Routing decision recorded. Official marks and releases remain under the faculty workflow.');
 }
 function assign(r){
   const staff=(data().staff||[]).filter(u=>u.course_id===r.course_id),previous=(data().assignments||[]).find(a=>a.route_id===r.id);
   if(!staff.length)throw new Error('Grant an independent reviewer or moderator course access first.');
   simpleForm('Assign formative verification','selective_assign',[
     el('div',{class:'callout warning'},'Viewing this formative advisory permanently excludes the assigned person from official blind marking, moderation and release of this response.'),
     field('Assigned faculty member','assigned_to',{choices:staff.map(u=>({value:String(u.id),label:`${u.username} · ${u.role}`})),required:true}).wrap,reason()
   ],fd=>({route_id:r.id,assigned_to:Number(fd.get('assigned_to')),expected_version:previous?.version||0,reason:fd.get('reason')}),'Independent formative responsibility assigned.');
 }
 function inspect(r){
   customForm('Open formative evidence and record exposure',[
     el('div',{class:'callout warning'},'Proceeding records permanent exposure to this machine advisory. You cannot later independently mark, moderate or release this response in the official workflow.'),
     checkbox('I understand the official assessment exclusion','confirmed',false)
   ],async fd=>{
     if(fd.get('confirmed')!=='on')throw new Error('Confirm the assessment exclusion before opening evidence.');
     const value=await api('selective_inspect',{route_id:r.id}),packageData=typeof value.package.data==='string'?JSON.parse(value.package.data):value.package.data;
     const body=el('div',{},el('div',{class:'callout'},'FORMATIVE verification. Exact spans below come from stored structured outputs; they are evidence links, not proof of semantic correctness.'),
       el('h3',{},'Original answer'),el('pre',{class:'pre'},value.response.answer),el('h3',{},'Uncertain criteria first'));
     const ordered=value.criteria_uncertain_first||[],criteria=packageData.criteria||[];
     for(const c of ordered){
       const section=el('section',{class:'card'},el('h3',{},`${c.id} · ${c.label} · ${c.analytic_mark} / ${c.max_mark}`));
       for(const observation of c.observations||[]){
         section.append(el('p',{},observation.rationale||''));
         for(const span of observation.answer_spans||[])section.append(el('details',{},el('summary',{},`Answer characters ${span.start}–${span.end}`),el('pre',{class:'pre'},span.text)));
         for(const evidence of observation.evidence||[])section.append(el('details',{},el('summary',{},`Source ${evidence.id} · characters ${evidence.start}–${evidence.end}`),el('pre',{class:'pre'},evidence.text)));
       }
       body.append(section);
     }
     body.append(button('Inspect complete provenance',()=>detail('Stored formative provenance',value)),button('Record formative decision',()=>check(r,criteria,ordered),'primary'));
     showDialog('Formative evidence and verification',body);
   });
 }
 function check(r,criteria,ordered){
   const controls=criteria.map(c=>field(`${c.id} · ${c.label} (maximum ${c.max_mark})`,`mark_${c.id}`,{type:'number',min:0,max:c.max_mark,step:'any',value:ordered.find(x=>x.id===c.id)?.analytic_mark??0,required:true}));
   const total=el('output',{},'0'),recalc=()=>{total.textContent=String(controls.reduce((sum,f)=>sum+Number(f.input.value||0),0));};controls.forEach(f=>f.input.addEventListener('input',recalc));recalc();
   simpleForm('Record formative decision','selective_check',[
     field('Outcome','outcome',{choices:[{value:'confirm',label:'Confirm calibrated formative proposal'},{value:'override',label:'Correct criterion marks and record their sum'},{value:'escalate',label:'Escalate to full independent faculty review'}]}).wrap,
     el('p',{class:'help'},'Criterion edits apply only to Correct criterion marks. Confirmation uses the calibrated target prediction; escalation releases no formative mark.'),...controls.map(f=>f.wrap),el('p',{},'Corrected criterion total: ',total),
     checkbox('Machine missed a critical rubric error','critical_error_missed',false),
     field('Evidence checked','evidence',{type:'textarea',required:true,minlength:5,maxlength:10000}).wrap,
     field('Formative feedback','feedback',{type:'textarea',required:true,maxlength:20000}).wrap,reason()
   ],fd=>{const marks=criteria.map(c=>({id:c.id,mark:Number(fd.get(`mark_${c.id}`))}));return{route_id:r.id,outcome:fd.get('outcome'),mark:marks.reduce((sum,x)=>sum+x.mark,0),criterion_marks:marks,
     critical_error_missed:fd.get('critical_error_missed')==='on',evidence:fd.get('evidence'),feedback:fd.get('feedback'),reason:fd.get('reason')};},'Immutable formative decision recorded. This does not publish an official mark.');
 }
 function render(target){
   target.append(el('div',{class:'callout warning'},data().caveat||'Formative selective feedback is separate from official summative release.'));
   target.append(el('p',{class:'help'},'History shows the latest 500 routes per course, all current unchecked verification cases and your older assignments, within your permissions. Authorized Reports exports include the complete retained history.'));
   if(role('owner','operator'))target.append(el('div',{class:'row bottom-gap'},role('owner')?button('Propose selective policy',run(policyForm),'primary'):null,button('Calculate selective route',run(routeForm))));
   target.append(panel('Versioned selective policies',table(['Policy','Package / asset','Context','Status','Valid until','Actions'],scoped(data().policies).map(p=>[`${p.title} v${p.version}`,`${p.package_id} / ${p.asset_id}`,p.context,badge(p.status),p.body.expires_at,el('div',{class:'row'},
     button('Inspect policy',()=>detail('Selective policy and approval',p),'small'),role('moderator')&&!p.approved_by&&p.author_id!==state().user.id?button('Approve policy',run(()=>mutate('selective_policy_approve',{policy_id:p.id},'Policy independently approved.')),'small'):null,
     role('owner','moderator','release')&&p.approved_by&&p.status==='active'?button('Suspend immediately',()=>status(p,'suspended'),'small danger'):null,
     role('owner','moderator')&&p.approved_by&&p.status==='suspended'?button('Activate policy',()=>status(p,'active'),'small'):null)]))));
   target.append(panel('Selective formative routes',table(['Route / response','Context','Decision','Current feedback state','Actions'],scoped(data().routes).map(r=>{const assignment=(data().assignments||[]).find(a=>a.route_id===r.id),checked=(data().checks||[]).some(c=>c.route_id===r.id);return[`${r.id} / ${r.response_id}`,r.body.context,badge(r.route),r.decision_blinded?'Hidden before assigned inspection':r.current_outcome?.status||'Withheld',el('div',{class:'row'},
     button('Inspect route metadata',()=>detail('Selective route history',r),'small'),role('owner','operator')&&['QUICK_VERIFY','AUDIT_REVIEW'].includes(r.route)&&!checked?button('Assign verification',()=>assign(r),'small'):null,
     role('reviewer','moderator')&&assignment?.assigned_to===state().user.id&&!checked?button('Open formative evidence',()=>inspect(r),'small'):null)];}))));
   target.append(panel('Faculty formative checks',table(['Route','Outcome','Mark','Audit error','Faculty'],(data().checks||[]).map(c=>[c.route_id,c.outcome,c.mark??'Withheld',c.audit_error?'Flagged':'No recorded error',c.checked_by]))));
 }
 return {render,renderSelective:render};
};
