// Imported by browser_smoke.mjs on a DISPOSABLE seeded training database only.
// Browser actions below require actual Chromium; syntax checking is not acceptance.
import assert from 'node:assert/strict';

export async function v14BlindCorrectionAcceptance({page,state,signIn,section,dialog,finish,close,record,openCase,candidate,responseId}) {
  // Invoke after reviewer1's first review and BEFORE reviewer2 submits.
  await signIn('reviewer1');
  let current=await state();const response=current.responses.find(r=>r.id===responseId);
  const packageData=current.packages.find(p=>p.id===response.package_id).data;
  const original=current.assurance.own_reviews.find(v=>v.response_id===responseId&&v.cycle===response.cycle);
  assert.ok(original.can_correct,'First sealed review must remain correctable while blinded');
  assert.equal(response.result,null,'Machine result must remain concealed until both independent reviews exist');
  await openCase(candidate);await dialog().getByRole('button',{name:'Correct blind review',exact:true}).click();
  for(const criterion of packageData.criteria){
    const previous=original.criterion_marks.find(m=>m.id===criterion.id).mark;
    await dialog().locator(`[name="criterion_${criterion.id}"]`).fill(String(Math.max(0,previous-.25)));
  }
  await dialog().getByLabel('Reason category',{exact:true}).selectOption('rubric_application');
  await dialog().getByLabel('Reason and justification',{exact:true}).fill('Synthetic browser acceptance: rechecked every approved level descriptor before seeing any peer or model mark.');
  await dialog().getByLabel('Feedback',{exact:true}).fill('Training-only corrected rubric feedback.');
  await finish('Correct your blind review');
  current=await state();const effective=current.assurance.own_reviews.find(v=>v.id===original.id);
  assert.equal(effective.review_version,1);assert.ok(effective.mark<original.mark);
  assert.ok(current.assurance.corrections.some(c=>c.review_id===original.id&&c.version===1));
  assert.equal(current.responses.find(r=>r.id===responseId).result,null);
  record('v14_blind_correction_preserves_original_and_withholds_machine');

  await openCase(candidate);await dialog().getByRole('button',{name:'Link faculty evidence',exact:true}).click();
  const source=packageData.evidence[0];
  await dialog().getByLabel('Rubric criterion',{exact:true}).selectOption(packageData.criteria[0].id);
  await dialog().getByLabel('Approved source',{exact:true}).selectOption(source.id);
  await dialog().getByLabel('Response start offset',{exact:true}).fill('0');
  await dialog().getByLabel('Response end offset',{exact:true}).fill(String(Math.min(2000,Array.from(response.answer).length)));
  await dialog().getByLabel('Source start offset',{exact:true}).fill('0');
  await dialog().getByLabel('Source end offset',{exact:true}).fill(String(Math.min(2000,Array.from(source.text).length)));
  await dialog().getByLabel('Evidence relation',{exact:true}).selectOption('supports');
  await dialog().getByLabel('Reason category',{exact:true}).selectOption('mislinked_evidence');
  await dialog().getByLabel('Reason and justification',{exact:true}).fill('Synthetic browser acceptance: exact approved source and original response spans inspected.');
  await finish('Link faculty evidence');
  const links=(await state()).assurance.evidence.filter(l=>l.response_id===responseId);
  assert.equal(links.length,1);assert.equal(links[0].body.blinded,true);
  await signIn('reviewer2');current=await state();
  assert.equal(current.assurance.corrections.filter(c=>c.response_id===responseId).length,0);
  assert.equal(current.assurance.evidence.filter(c=>c.response_id===responseId).length,0);
  record('v14_exact_span_link_recorded_and_hidden_from_peer');
}

export async function v14ModuleNavigationAcceptance({page,state,signIn,section,dialog,finish,close,record}) {
  await v14CurriculumPackageFormAcceptance({page,state,signIn,section,dialog,finish,close,record});
  await signIn('owner');
  const steps=[
    ['Curriculum sources','+ Register source version','Curriculum source file'],
    ['Reviewer study','Create research protocol','Full participant information and consent notice'],
    ['Experiments','Register annotated dataset','Dataset rows (JSON array)'],
  ];
  for(const [tab,button,label] of steps){
    await section(tab);await page.getByRole('button',{name:button,exact:true}).click();
    await dialog().getByLabel(label,{exact:true}).waitFor();await close();
  }
  for(const tab of ['Formative feedback','Corrections & assurance'])await section(tab);
  await signIn('reviewer1');
  for(const tab of ['Formative feedback','Reviewer study','Corrections & assurance'])await section(tab);
  assert.equal(await page.getByRole('button',{name:'Create monitoring schedule',exact:true}).count(),0);
  assert.equal(await page.getByRole('button',{name:'Register annotated dataset',exact:true}).count(),0);
  record('v14_module_factories_render_and_role_scoped_forms_open');
}


export async function v14CurriculumPackageFormAcceptance({page,state,signIn,section,dialog,finish,close,record}) {
  // Real source/approval/gate setup through the authenticated backend; the
  // regression under test is the actual browser form and canonical saved record.
  const post=async(action,data)=>page.evaluate(async({action,data})=>{
    const current=await (await fetch('/api/state')).json();
    const response=await fetch('/api/'+action,{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':current.csrf},body:JSON.stringify(data)});
    const result=await response.json();if(!response.ok)throw new Error(action+': '+JSON.stringify(result));return result;
  },{action,data});
  await signIn('owner');const courseId=(await state()).courses[0].id,tag='BIND-'+Date.now(),sourceText=' Atomicity means all or nothing. ',examDate=new Date().toISOString().slice(0,10);
  const source=await post('curriculum_upload',{course_id:courseId,source_key:tag,title:'Browser curriculum fixture '+tag,version_label:'v1',filename:'atomicity.txt',content_base64:Buffer.from(sourceText).toString('base64'),rights_basis:'institution_owned',rights_reference:'Synthetic test text authored for this disposable acceptance database',rights_confirmed:true,access_class:'course',effective_from:'2020-01-01',effective_until:'2099-12-31'});
  const config={queries:[{id:'G1',query:'Atomicity all or nothing',relevance:{C0001:3}}],retrieval:{mode:'bm25',top_k:5},thresholds:{min_recall:.8,min_mrr:.8,min_ndcg:.8,min_queries:1},judgments_complete:true};
  const gold=await post('curriculum_gold_save',{source_id:source.id,version_label:'g1',config});
  await signIn('moderator');await post('curriculum_source_approve',{source_id:source.id,rights_checked:true,original_and_chunks_checked:true,reason:'Synthetic fixture original and exact anchored chunk checked'});await post('curriculum_gold_approve',{source_id:source.id,gold_id:gold.id,reason:'Synthetic complete-pool gold labels checked'});
  await signIn('owner');assert.equal((await post('curriculum_gold_run',{source_id:source.id})).passed,true);await post('curriculum_source_status',{source_id:source.id,status:'active',reason:'Synthetic gold query gate passed',expected_event_id:0});
  const canonical=await post('curriculum_bind_preview',{course_id:courseId,exam_date:examDate,curriculum:{assessment_key:tag,sources:[{source_id:source.id,chunk_keys:['C0001']}]}});
  const modelConfig=JSON.stringify({curriculum:canonical.curriculum,retrieval:canonical.retrieval});
  await section('Question packages');await page.getByRole('button',{name:'+ Create question package',exact:true}).click();
  await dialog().getByLabel('Package title',{exact:true}).fill(tag);await dialog().getByLabel('Question',{exact:true}).fill('Explain atomicity.');
  await dialog().getByLabel('Criterion label',{exact:true}).fill('Atomicity');await dialog().getByLabel('Maximum marks',{exact:true}).nth(1).fill('10');await dialog().getByLabel('Required concepts (comma separated)',{exact:true}).fill('atomicity');
  const excerpt=dialog().getByLabel('Reference excerpt',{exact:true}),citation=dialog().getByLabel('Citation metadata (JSON, optional)',{exact:true});
  await excerpt.fill('Preserve this manual draft when switching modes.');await citation.fill('{invalid unused citation');
  await dialog().locator('details').filter({has:page.getByText('Retrieval and semantic verification · approved model settings',{exact:true})}).locator('summary').click();
  const settings=dialog().getByLabel('Model configuration (JSON, optional)',{exact:true});
  await settings.fill(modelConfig);assert.equal(await excerpt.isDisabled(),true);assert.equal(await excerpt.evaluate(e=>e.required),false);
  assert.equal(await dialog().getByRole('button',{name:'+ Add evidence',exact:true}).isDisabled(),true);
  assert.equal(await dialog().locator('form').evaluate(f=>f.checkValidity()),true,'Empty manual citation/title fields must not block a bound package');
  for(const invalid of ['{invalid model json',JSON.stringify({curriculum:{assessment_key:tag,sources:[]}}),'{}']){
    await settings.fill(invalid);assert.equal(await excerpt.isDisabled(),false);assert.equal(await excerpt.evaluate(e=>e.required),true);assert.equal(await excerpt.inputValue(),'Preserve this manual draft when switching modes.');
  }
  // Once ordinary fields are complete, malformed model JSON must still reach
  // the existing parser error and must never issue a package-save request.
  await dialog().getByLabel('Source title / citation',{exact:true}).fill('Manual draft title');await citation.fill('{}');await settings.fill('{invalid model json');
  let sent=0;const watch=request=>{if(new URL(request.url()).pathname==='/api/package_save')sent++;};page.on('request',watch);
  await dialog().getByRole('button',{name:'Save immutable draft',exact:true}).click();await dialog().getByRole('alert').filter({hasText:'Model configuration must contain valid JSON.'}).waitFor();page.off('request',watch);assert.equal(sent,0);
  await dialog().getByLabel('Source title / citation',{exact:true}).fill('');await citation.fill('{invalid unused citation');await settings.fill(modelConfig);
  await finish('Save immutable draft');const saved=(await state()).packages.find(p=>p.title===tag);assert.ok(saved);assert.deepEqual(saved.data.evidence,canonical.evidence);assert.equal(saved.data.evidence[0].text,sourceText);
  await page.getByRole('row').filter({hasText:tag}).getByRole('button',{name:'Inspect',exact:true}).click();await dialog().getByRole('button',{name:'Create new version',exact:true}).click();
  const copied=dialog().getByLabel('Reference excerpt',{exact:true});assert.equal(await copied.isDisabled(),true);assert.equal(await copied.inputValue(),sourceText);assert.equal(await dialog().getByLabel('Effective until (inclusive, optional)',{exact:true}).inputValue(),'2099-12-31');
  await dialog().locator('details').filter({has:page.getByText('Retrieval and semantic verification · approved model settings',{exact:true})}).locator('summary').click();await dialog().getByLabel('Model configuration (JSON, optional)',{exact:true}).fill('{}');assert.equal(await copied.isDisabled(),false);assert.equal(await copied.inputValue(),sourceText);assert.equal(await dialog().getByLabel('Effective until (inclusive, optional)',{exact:true}).inputValue(),'2099-12-31');await close();
  record('v14_curriculum_binding_disables_manual_required_fields_and_materializes_exact_server_evidence');
  record('v14_package_form_invalid_configuration_restores_manual_mode_and_preserves_copied_values');
}
