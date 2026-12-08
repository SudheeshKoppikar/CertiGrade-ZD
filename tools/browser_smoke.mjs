// GUI acceptance test: execute ONLY on a disposable seeded demonstration DB.
// Run from the project root with Node.js 20+ and the Python environment installed.
// In a separate terminal, create a NEW disposable database and start its server:
// python -m certigrade --db data/browser-training.sqlite3 demo --credentials data/browser_credentials.json
// python -m certigrade --db data/browser-training.sqlite3 serve
// It creates assessment records, records reviews, releases and appeals results.
// This manual-review flow does not need the worker or verify live-model inference.
// npm install --no-save playwright@1.62.1
// npx playwright install chromium
// node tools/browser_smoke.mjs data/browser_credentials.json http://127.0.0.1:8080
// Optional BROWSER_EXECUTABLE_PATH selects a locally installed Chromium binary.
// An unexecuted script is not evidence that the browser acceptance gate passed.
import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import {chromium} from 'playwright';
import {extensionAcceptance} from './browser_extension_smoke.mjs';
import {v14BlindCorrectionAcceptance,v14ModuleNavigationAcceptance} from './browser_v14_smoke.mjs';
const file=process.argv[2]||'data/demo_credentials.json';
const base=process.argv[3]||'http://127.0.0.1:8080';
const credentials=JSON.parse(fs.readFileSync(file,'utf8')).accounts;
const output='artifacts/browser';fs.mkdirSync(output,{recursive:true});
const launchOptions={headless:true};
if(process.env.BROWSER_EXECUTABLE_PATH)launchOptions.executablePath=process.env.BROWSER_EXECUTABLE_PATH;
let browser;
const result={status:'not_started',page_errors:[],checks:[],downloads:[],started_at:new Date().toISOString()};
const record=(check)=>result.checks.push(check);
try {
  browser=await chromium.launch(launchOptions);
  const page=await browser.newPage({viewport:{width:1440,height:1040}});
  page.on('pageerror',e=>result.page_errors.push(e.message));
  page.setDefaultTimeout(15000);
  const dialog=()=>page.locator('dialog[open]');
  const state=()=>page.evaluate(async()=>{const response=await fetch('/api/state');if(!response.ok)throw new Error('State unavailable');return response.json();});
  const signIn=async username=>{
    const signOut=page.getByRole('button',{name:'Sign out',exact:true});
    if(await signOut.isVisible())await signOut.click();
    await page.getByLabel('Username',{exact:true}).fill(username);
    await page.getByLabel('Password',{exact:true}).fill(credentials[username].password);
    await page.getByRole('button',{name:'Sign in',exact:true}).click();
    await signOut.waitFor();
    assert.equal((await state()).user.username,username);
  };
  const section=async name=>page.getByRole('button',{name,exact:true}).click();
  const openCase=async candidate=>{
    await section('Submissions & review');
    await page.getByLabel('Search responses').fill(candidate);
    const searched=page.waitForResponse(r=>new URL(r.url()).pathname==='/api/state');
    await page.getByRole('button',{name:'Search all records',exact:true}).click();await searched;
    await page.waitForFunction(()=>document.getElementById('app').getAttribute('aria-busy')!=='true');
    await page.getByRole('button',{name:'Open case',exact:true}).first().click();
    await dialog().waitFor();
  };
  const finish=async name=>{
    // mutation closes the dialog before its state refresh finishes. Await the
    // refresh response too, so the next login/action cannot race the old render.
    const refreshed=page.waitForResponse(response=>new URL(response.url()).pathname==='/api/state'&&response.request().method()==='GET');
    await dialog().getByRole('button',{name,exact:true}).click();
    await page.locator('dialog').waitFor({state:'hidden'});
    const response=await refreshed;assert.equal(response.status(),200);await response.finished();
    await page.waitForFunction(()=>document.getElementById('app').getAttribute('aria-busy')!=='true');
  };
  const close=async()=>page.getByRole('button',{name:'Close dialog',exact:true}).click();
  const candidate='GUI-'+Date.now();
  const title='GUI acceptance '+candidate;
  await page.goto(base);
  await signIn('owner');
  await section('Question packages');
  await page.getByRole('button',{name:'Inspect',exact:true}).first().click();
  await dialog().getByRole('button',{name:'Create new version',exact:true}).click();
  await dialog().getByLabel('Package title',{exact:true}).fill(title);
  await dialog().getByLabel('Version label',{exact:true}).fill(candidate);
  await finish('Save immutable draft');
  let current=await state();
  const packageId=current.packages.find(p=>p.title===title).id;
  record('owner_creates_immutable_package_version');
  await signIn('moderator');
  await section('Question packages');
  await page.getByRole('row').filter({hasText:title}).getByRole('button',{name:'Inspect',exact:true}).click();
  await dialog().getByRole('button',{name:'Approve package',exact:true}).click();
  await finish('Approve package');
  assert.equal((await state()).packages.find(p=>p.id===packageId).status,'approved');
  record('independent_package_approval');
  await signIn('operator');
  await section('Submissions & review');
  await page.getByRole('button',{name:'+ Submit answer',exact:true}).click();
  await dialog().getByLabel('Approved question package',{exact:true}).selectOption(String(packageId));
  await dialog().getByLabel('Pseudonymous candidate code',{exact:true}).fill(candidate);
  await dialog().getByLabel('Complete answer',{exact:true}).fill('Incorrectly transcribed intake text.');
  await finish('Submit answer');
  await openCase(candidate);
  await dialog().getByRole('button',{name:'Withdraw submission',exact:true}).click();
  await dialog().getByLabel('Reason',{exact:true}).fill('Correct the verified transcription intake error.');
  await finish('Withdraw submission');
  await openCase(candidate);
  await dialog().getByRole('button',{name:'Create corrected replacement',exact:true}).click();
  await dialog().getByLabel('Corrected complete answer',{exact:true}).fill('A stack follows last in first out. Push adds and pop removes the top element. Undo is an application.');
  await dialog().getByLabel('Correction reason',{exact:true}).fill('Replaced the intake transcription with the original candidate answer.');
  await finish('Submit corrected replacement');
  current=await state();
  const replacement=current.responses.find(r=>r.candidate_code===candidate&&r.status==='submitted');
  assert.ok(replacement?.replacement_of);
  record('intake_withdrawal_and_audited_replacement');
  const review=async(username,marks)=>{
    await signIn(username);
    let response=(await state()).responses.find(r=>r.id===replacement.id);
    assert.equal(response.result,null,'This manual-review fixture should not contain an engine result');
    await openCase(candidate);
    await dialog().getByRole('button',{name:'Record independent review',exact:true}).click();
    for(let i=0;i<marks.length;i++)await dialog().getByLabel(new RegExp('^C'+(i+1)+' ·')).fill(String(marks[i]));
    await dialog().getByLabel('Assessment rationale',{exact:true}).fill('Independent assessment against the complete approved analytic rubric.');
    await dialog().getByLabel('Feedback for the candidate',{exact:true}).fill('Explain the mechanism and application precisely.');
    await finish('Record independent review');
  };
  await review('reviewer1',[3,4,3]);
  await v14BlindCorrectionAcceptance({page,state,signIn,section,dialog,finish,close,record,openCase,candidate,responseId:replacement.id});
  await review('reviewer2',[2,3,3]);
  record('two_independent_reviews');
  await signIn('moderator');
  await openCase(candidate);
  await dialog().getByRole('button',{name:'Adjudicate reviews',exact:true}).click();
  await dialog().getByLabel('Final moderated mark',{exact:true}).fill('9');
  await dialog().getByLabel('Adjudication reason',{exact:true}).fill('Both reviews considered; application deserves partial additional credit.');
  await dialog().getByLabel('Final feedback for the candidate',{exact:true}).fill('State the application mechanism more precisely.');
  await finish('Save adjudication');
  const release=async()=>{
    await signIn('release');await openCase(candidate);
    await dialog().getByRole('button',{name:'Release final result',exact:true}).click();
    await finish('Release final result');
  };
  await release();
  assert.equal((await state()).responses.find(r=>r.id===replacement.id).final_mark,9);
  record('moderation_and_separate_release');
  await signIn('operator');await openCase(candidate);
  await dialog().getByRole('button',{name:'Open appeal',exact:true}).click();
  await dialog().getByLabel('Reason',{exact:true}).fill('Candidate requests reconsideration of the application criterion.');
  await finish('Open appeal');
  await review('reviewer1',[2,3,3]);await review('reviewer2',[2,3,3]);
  await signIn('moderator2');await openCase(candidate);
  await dialog().getByRole('button',{name:'Resolve appeal',exact:true}).click();
  await dialog().getByLabel('Final moderated mark',{exact:true}).fill('8');
  await dialog().getByLabel('Appeal resolution reason',{exact:true}).fill('Fresh independent reviews confirm the revised criterion awards.');
  await dialog().getByLabel('Final feedback for the candidate',{exact:true}).fill('Appeal resolved with revised mark and retained decision history.');
  await finish('Resolve appeal');await release();
  current=await state();
  assert.equal(current.responses.find(r=>r.id===replacement.id).final_mark,8);
  assert.equal(current.responses.find(r=>r.id===replacement.id).cycle,1);
  record('appeal_fresh_reviews_new_moderator_revised_release');
  await extensionAcceptance({page,state,signIn,section,dialog,finish,close,record,packageId,candidate,responseId:replacement.id});
  await v14ModuleNavigationAcceptance({page,state,signIn,section,dialog,finish,close,record});
  await section('Overview');
  await page.screenshot({path:path.join(output,'dashboard.png'),fullPage:true});
  // Download each server-authorised report format once across all available roles.
  const exported=new Set();
  for(const username of ['analyst','auditor','operator','moderator','owner','release','admin']){
    await signIn(username);current=await state();if(current.courses.length){const refreshed=page.waitForResponse(r=>new URL(r.url()).pathname==='/api/state');await page.getByLabel('Course scope',{exact:true}).selectOption(String(current.courses[0].id));await refreshed;await page.waitForFunction(()=>document.getElementById('app').getAttribute('aria-busy')!=='true');}await section('Reports');
    for(const kind of current.report_kinds){
      if(exported.has(kind))continue;
      const label=kind.replaceAll('_',' ').replace(/^./,c=>c.toUpperCase());
      const card=page.locator('.report-card').filter({has:page.getByRole('heading',{name:label,exact:true})});
      for(const format of ['csv','xlsx','pdf','json']){
        const promised=page.waitForEvent('download');
        await card.getByRole('button',{name:format.toUpperCase(),exact:true}).click();
        const download=await promised;
        const target=path.join(output,kind+'.'+format);await download.saveAs(target);
        assert.ok(fs.statSync(target).size>0,'Report download must not be empty');
        result.downloads.push(kind+'.'+format);
      }
      exported.add(kind);
    }
  }
  record('all_authorised_report_cards_all_four_formats');
  await signIn('auditor');await section('Governance');
  await page.getByRole('button',{name:'Verify audit chain',exact:true}).click();
  assert.equal(JSON.parse(await dialog().locator('pre').textContent()).valid,true);await close();
  record('auditor_verifies_chain');
  await section('Reports');
  await page.screenshot({path:path.join(output,'reports.png'),fullPage:true});
  await page.setViewportSize({width:390,height:844});
  await page.screenshot({path:path.join(output,'mobile.png'),fullPage:true});
  result.mobile_horizontal_overflow=await page.evaluate(()=>document.documentElement.scrollWidth>window.innerWidth);
  assert.equal(result.mobile_horizontal_overflow,false);
  assert.deepEqual(result.page_errors,[]);
  record('responsive_reports_without_horizontal_page_overflow');
  result.status='passed';
}catch(error){result.status=browser?'failed':'browser_launch_blocked';result.error=String(error);process.exitCode=1;}
finally{
  if(browser)await browser.close();
  result.finished_at=new Date().toISOString();
  fs.writeFileSync(path.join(output,'result.json'),JSON.stringify(result,null,2));
  console.log(JSON.stringify(result,null,2));
}
