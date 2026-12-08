"use strict";
// Faculty assurance uses the same authenticated, course-scoped APIs as marking.
window.CertigradeAssurance=function(ctx){
  const {el,button,field,table,panel,api,mutate,showDialog,role,simpleForm,run}=ctx;
  const state=()=>ctx.state(), info=()=>state()?.assurance||{}, scope=rows=>(rows||[]).filter(r=>!ctx.course()||String(r.course_id)===ctx.course());
  const reasonFields=()=>[field('Reason category','reason_code',{choices:Object.entries(info().reasons||{}).map(([value,label])=>({value,label})),required:true}).wrap,field('Reason and justification','reason',{type:'textarea',required:true,minlength:5}).wrap];
  function correct(r,v){
    const packageRow=(state().packages||[]).find(p=>p.id===r.package_id),criteria=packageRow?.data?.criteria||[];
    const inputs=criteria.map(c=>field(`${c.label} (maximum ${c.max_mark})`,`criterion_${c.id}`,{type:'number',min:0,max:c.max_mark,step:'any',required:true,value:v.criterion_marks.find(m=>m.id===c.id)?.mark??0}));
    simpleForm('Correct your blind review','assurance_review_correct',[el('p',{class:'help'},'Model outputs and other reviews remain hidden until the second review. This correction preserves the original entry. Once two reviews exist, use independent adjudication or an appeal.'),...inputs.map(i=>i.wrap),...reasonFields(),field('Feedback','feedback',{type:'textarea',value:v.feedback||''}).wrap],fd=>{const criterion_marks=criteria.map(c=>({id:c.id,mark:Number(fd.get(`criterion_${c.id}`))}));return{response_id:r.id,revision:r.revision,review_id:v.id,expected_version:v.review_version,criterion_marks,mark:criterion_marks.reduce((n,c)=>n+c.mark,0),reason_code:fd.get('reason_code'),reason:fd.get('reason'),feedback:fd.get('feedback')};},'Append-only review correction saved. Independent faculty review and release are still required.');
  }
  function relink(r){
    const p=(state().packages||[]).find(p=>p.id===r.package_id)?.data;
    if(!p||!p.evidence?.length)throw new Error('An approved evidence source is required.');
    const source=field('Approved source','source_id',{choices:p.evidence.map(e=>({value:e.id,label:e.title||e.id})),required:true});
    const text=el('pre',{class:'pre'},p.evidence[0].text);source.input.onchange=()=>{text.textContent=p.evidence.find(e=>e.id===source.input.value)?.text||'';};
    simpleForm('Link faculty evidence','assurance_evidence_link',[field('Rubric criterion','criterion_id',{choices:p.criteria.map(c=>({value:c.id,label:c.label})),required:true}).wrap,el('p',{class:'help'},'Offsets count Unicode characters, start inclusive and end exclusive. Choose exact spans from the response and approved source. This records a faculty annotation and preserves the machine trace.'),el('pre',{class:'pre'},r.answer),field('Response start offset','answer_start',{type:'number',min:0,step:1,required:true,value:0}).wrap,field('Response end offset','answer_end',{type:'number',min:1,step:1,required:true,value:Array.from(r.answer||'').length}).wrap,source.wrap,text,field('Source start offset','source_start',{type:'number',min:0,step:1,required:true,value:0}).wrap,field('Source end offset','source_end',{type:'number',min:1,step:1,required:true}).wrap,field('Evidence relation','relation',{choices:[{value:'supports',label:'Supports the criterion'},{value:'contradicts',label:'Contradicts the criterion'},{value:'insufficient',label:'Insufficient evidence'}]}).wrap,...reasonFields()],fd=>{
      const criterion_id=fd.get('criterion_id'),source_id=fd.get('source_id'),s=p.evidence.find(e=>e.id===source_id),latest=(info().evidence||[]).filter(e=>e.response_id===r.id&&e.cycle===r.cycle&&e.criterion_id===criterion_id&&e.actor_id===state().user.id).sort((a,b)=>b.version-a.version)[0];
      const span=(str,start,end)=>({start:Number(start),end:Number(end),text:Array.from(str).slice(Number(start),Number(end)).join('')});
      return{response_id:r.id,revision:r.revision,criterion_id,source_id,expected_version:latest?.version||0,answer_span:span(r.answer,fd.get('answer_start'),fd.get('answer_end')),source_span:span(s.text,fd.get('source_start'),fd.get('source_end')),relation:fd.get('relation'),reason_code:fd.get('reason_code'),reason:fd.get('reason')};
    },'Faculty evidence link recorded; machine output and original review history are preserved.');
  }
  function assuranceCase(r){
    const own=(info().own_reviews||[]).find(v=>v.response_id===r.id&&v.cycle===r.cycle),open=['submitted','awaiting_review','failed','reviewed','appeal_open'].includes(r.status);
    return el('div',{class:'row'},own?.can_correct?button('Correct blind review',()=>correct(r,own)):null,role('reviewer','moderator')&&open?button('Link faculty evidence',run(()=>relink(r))):null);
  }
  function createSchedule(){
    const assets=(state().governance?.assets||[]).filter(a=>a.status==='active'&&(!ctx.course()||String(a.course_id)===ctx.course()));
    if(!assets.length)throw new Error('An active independently approved calibration asset is required.');
    simpleForm('Schedule approved monitoring','assurance_schedule_create',[field('Calibration asset','asset_id',{choices:assets.map(a=>({value:a.id,label:`${a.id} · ${a.title}`})),required:true}).wrap,field('Interval in minutes','interval_minutes',{type:'number',min:5,max:43200,step:1,value:1440,required:true}).wrap,field('Reason','reason',{type:'textarea',required:true}).wrap,el('p',{class:'help'},'The monitoring worker must be running. The schedule uses the author’s current authority and requires independent moderator approval. It evaluates every unused monitoring reference for the exact asset; it does not invent missing outcomes.')],fd=>({asset_id:Number(fd.get('asset_id')),interval_minutes:Number(fd.get('interval_minutes')),reason:fd.get('reason')}),'Monitoring schedule created for independent approval.');
  }
  function renderAssurance(target){
    target.append(el('div',{class:'callout'},'Review corrections and evidence links are retained as immutable events. Changes never train a deployed model or release a mark. Monitoring schedules require independent approval and a running monitoring worker.'));
    if(role('owner'))target.append(button('Create monitoring schedule',run(createSchedule),'primary'));
    const inspect=(title,row)=>showDialog(title,el('pre',{class:'pre'},JSON.stringify(row,null,2)));
    target.append(panel('Your current reviews',table(['Response','Review version','Correction window',''],scope(info().own_reviews).map(v=>[v.response_id,v.review_version,v.can_correct?'Blind correction available':'Closed',button('Inspect your review',()=>inspect('Your review',v),'small')]))));
    target.append(panel('Review correction history',table(['Response','Review / version','Reason','Recorded',''],scope(info().corrections).map(v=>[v.response_id,`${v.review_id} / ${v.version}`,v.reason_code,v.created_at,button('Inspect correction',()=>inspect('Immutable review correction',v),'small')]))));
    target.append(panel('Faculty evidence links',table(['Response','Criterion','Version','Reason',''],scope(info().evidence).map(v=>[v.response_id,v.criterion_id,v.version,v.reason_code,button('Inspect exact spans',()=>inspect('Faculty evidence link',v),'small')]))));
    target.append(panel('Monitoring schedules',table(['Schedule / asset','Interval','Status','Actions'],scope(info().schedules).map(s=>[`${s.id} / ${s.asset_id}`,`${s.interval_minutes} minutes`,s.status,el('div',{class:'row'},role('moderator')&&s.status==='pending'&&s.author_id!==state().user.id?button('Approve',run(()=>mutate('assurance_schedule_approve',{schedule_id:s.id},'Monitoring schedule independently approved.')),'small'):null,role('owner','moderator')&&s.status!=='disabled'?button('Disable',()=>simpleForm('Disable monitoring schedule','assurance_schedule_disable',[field('Reason','reason',{type:'textarea',required:true}).wrap],fd=>({schedule_id:s.id,reason:fd.get('reason')}),'Schedule disabled. Existing runs remain available.'),'small danger'):null)]))));
    target.append(panel('Scheduled execution history',table(['Run','Schedule / slot','Status','Window',''],scope(info().runs).map(r=>[r.id,`${r.schedule_id} / ${r.due_slot}`,r.status,r.window_id||'—',button('Inspect execution',()=>inspect('Scheduled monitoring evidence',r),'small')]))));
  }
  return {renderAssurance,assuranceCase};
};
