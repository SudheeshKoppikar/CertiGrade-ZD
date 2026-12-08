"""Execute actual GUI helpers with a minimal DOM contract double, not a browser.

Native Node FormData receives the HTML successful-controls projection. This
checks shared checkbox values and actual request builders; rendered interaction,
constraint validation and accessibility acceptance remain separate browser gates.
"""
import json
from pathlib import Path
import shutil
import subprocess
import unittest

from certigrade import research


NODE = shutil.which('node')
ROOT = Path(__file__).resolve().parents[1]
DOM_SCRIPT = r'''
const fs=require('node:fs'), vm=require('node:vm'), assert=require('node:assert/strict');
class Node {
 constructor(tag){this.tag=tag;this.children=[];this.attrs={};this.checked=false;this.disabled=false;}
 append(...xs){this.children.push(...xs);}
 setAttribute(k,v){this.attrs[k]=String(v);if(['name','type','id'].includes(k))this[k]=String(v);}
 addEventListener(k,v){this['on'+k]=v;}
 set value(v){this._value=String(v);}
 get value(){return this._value??(this.type==='checkbox'?'on':'');}
}
const document={createElement:t=>new Node(t),createTextNode:t=>({tag:'#text',textContent:t,children:[]})};
const source=fs.readFileSync('certigrade/static/app.js','utf8');
const elementSource=source.slice(source.indexOf('  function el('),source.indexOf('  const button ='));
const fieldSource=source.slice(source.indexOf('  function field('),source.indexOf('  function formShell('));
assert.ok(elementSource&&fieldSource,'Extract actual production helpers');
vm.runInThisContext('globalThis.actualHelpers=(function(document,Node){const text=v=>String(v);'+elementSource+fieldSource+'return {el,field};})(globalThis.fixtureDocument,globalThis.fixtureNode)',{filename:'actual_app_helpers.js'});
const {el,field}=globalThis.actualHelpers;
const walk=n=>[n,...(n.children||[]).flatMap(walk)];
function successfulControls(form){
 const fd=new FormData();
 for(const input of walk(form)){
  if(!['input','select','textarea'].includes(input.tag)||!input.name||input.disabled)continue;
  if(input.type==='checkbox'&&!input.checked)continue;
  fd.append(input.name,input.value);
 }
 return fd;
}
'''
# Install the tiny DOM before evaluating the extracted production code.
DOM_SCRIPT = DOM_SCRIPT.replace("vm.runInThisContext('globalThis.actualHelpers", "globalThis.fixtureDocument=document;globalThis.fixtureNode=Node;\nvm.runInThisContext('globalThis.actualHelpers")


@unittest.skipUnless(NODE, 'Node.js is required for GUI component contract tests')
class GUIFormContractTests(unittest.TestCase):
    def execute(self,script):
        result=subprocess.run([NODE,'-e',DOM_SCRIPT+'\n'+script],cwd=ROOT,capture_output=True,text=True,timeout=20)
        self.assertEqual(result.returncode,0,result.stderr)
        return json.loads(result.stdout)

    def test_shared_field_checked_value_unchecked_absence_and_explicit_value(self):
        result=self.execute(r'''
const controls=[field('Rights confirmed','rights',{type:'checkbox',required:true,checked:true}),
 field('Optional OCR','ocr',{type:'checkbox'}),field('Custom consent value','custom',{type:'checkbox',value:'yes',checked:true}),
 field('Explicit empty','empty',{type:'checkbox',value:'',checked:true}),
 field('Disabled','disabled',{type:'checkbox',checked:true,disabled:true}),field('Title','title')];
const form=el('form',{},controls.map(c=>c.wrap)),first=successfulControls(form);
assert.equal(first.get('rights'),'on');assert.equal(first.get('ocr'),null);
assert.equal(first.get('custom'),'yes');assert.equal(first.get('empty'),'');
assert.equal(first.get('disabled'),null);assert.equal(first.get('title'),'');
controls[0].input.checked=false;controls[1].input.checked=true;
const second=successfulControls(form);
assert.equal(second.get('rights'),null);assert.equal(second.get('ocr'),'on');
console.log(JSON.stringify({first:Object.fromEntries(first),second:Object.fromEntries(second)}));
''')
        self.assertEqual(result['first']['rights'],'on')
        self.assertNotIn('rights',result['second'])
        self.assertEqual(result['second']['ocr'],'on')

    def test_actual_intervention_form_builds_selected_protocol_and_retry_key(self):
        result=self.execute(r'''
globalThis.window={};vm.runInThisContext(fs.readFileSync('certigrade/static/research_ui.js','utf8'));
let formSpec,ids=0;
const state={user:{role:'owner'},packages:[{id:12,course_id:1,status:'approved',title:'Approved package'}],
 research:{datasets:[{id:8,course_id:1,title:'Synthetic data',row_count:8,approved_by:2}],runs:[]}};
const ctx={el,field,button:(label,fn)=>{const b=el('button',{},label);b.onclick=fn;return b;},
 table:(headers,rows)=>el('table',{},rows),panel:(title,body)=>el('section',{},title,body),badge:v=>v,
 role:(...roles)=>roles.includes('owner'),state:()=>state,course:()=>'',courses:()=>[],id:()=>`retry-${++ids}`,
 json:JSON.parse,run:fn=>fn,downloadText:()=>{},api:()=>{},mutate:()=>{},showDialog:()=>{},customForm:()=>{},
 simpleForm:(title,action,fields,build)=>{formSpec={title,action,form:el('form',{},fields),build};}};
const root=el('div');window.CertigradeResearch(ctx).renderResearch(root);
const button=walk(root).find(n=>n.tag==='button'&&n.children.some(c=>c.textContent==='Queue paired intervention audit'));
assert.ok(button);button.onclick();assert.equal(formSpec.action,'research_run_queue');
walk(formSpec.form).find(n=>n.name==='package_ids').value='{"Q1":12}';
const first=formSpec.build(successfulControls(formSpec.form)),retry=formSpec.build(successfulControls(formSpec.form));
assert.equal(first.idempotency_key,retry.idempotency_key);assert.equal(ids,1);
assert.deepEqual(first.config.intervention_audit.interventions,['none','restricted_top_k','no_authorized_evidence','future_dated_sources']);
walk(formSpec.form).find(n=>n.name==='intervention_none').checked=false;
walk(formSpec.form).find(n=>n.name==='intervention_fixture_view_disagreement').checked=true;
const modified=formSpec.build(successfulControls(formSpec.form));
assert.deepEqual(modified.config.intervention_audit.interventions,['restricted_top_k','no_authorized_evidence','future_dated_sources','fixture_view_disagreement']);
console.log(JSON.stringify({first,retry,modified}));
''')
        first=result['first'];self.assertEqual(first['dataset_id'],8)
        validated=research.configuration(first['config'])
        self.assertEqual(validated['experiment_kind'],'paired_intervention')
        self.assertEqual(validated['methods'],['B7'])
        self.assertEqual(validated['intervention_audit']['max_total_calls'],32)
        self.assertEqual(first['idempotency_key'],result['retry']['idempotency_key'])
        research.configuration(result['modified']['config'])

    def test_actual_curriculum_upload_forwards_checked_rights_and_ocr(self):
        result=self.execute(r'''
(async()=>{
 globalThis.window={};vm.runInThisContext(fs.readFileSync('certigrade/static/curriculum_ui.js','utf8'));
 let submitted;
 const state={user:{role:'owner'},courses:[{id:1,code:'TEST',title:'Synthetic course'}],packages:[],curriculum:{sources:[],activations:[]}};
 const ctx={el,field,button:(label,fn)=>{const b=el('button',{},label);b.onclick=fn;return b;},
  table:(headers,rows)=>el('table',{},rows),panel:(title,body,action)=>el('section',{},title,body,action),badge:v=>v,
  state:()=>state,course:()=>'',notify:message=>{throw new Error(message);},api:()=>{},mutate:()=>{},showDialog:()=>{},
  formShell:(action,build)=>{const form=el('form');submitted={action,build,form};return form;},submitRow:()=>el('button')};
 const target=el('div');window.CertigradeCurriculum(ctx).renderCurriculum(target);
 const button=walk(target).find(n=>n.tag==='button'&&n.children.some(c=>c.textContent==='+ Register source version'));
 await button.onclick();assert.equal(submitted.action,'curriculum_upload');
 const input=name=>walk(submitted.form).find(n=>n.name===name);
 for(const [name,value] of Object.entries({source_key:'NOTES',title:'Synthetic notes',rights_reference:'Institutional test material',effective_from:'2026-09-20'}))input(name).value=value;
 const file=new Blob(['Isolation separates processes.']);file.name='notes.txt';input('original').files=[file];
 input('rights_confirmed').checked=true;input('ocr_if_needed').checked=true;
 const checked=await submitted.build(successfulControls(submitted.form));
 assert.equal(checked.rights_confirmed,true);assert.equal(checked.ocr_if_needed,true);
 input('rights_confirmed').checked=false;input('ocr_if_needed').checked=false;
 const unchecked=await submitted.build(successfulControls(submitted.form));
 assert.equal(unchecked.rights_confirmed,false);assert.equal(unchecked.ocr_if_needed,false);
 assert.equal(checked.filename,'notes.txt');assert.equal(checked.content_base64,btoa('Isolation separates processes.'));
 console.log(JSON.stringify({checked,unchecked}));
})().catch(error=>{console.error(error);process.exitCode=1;});
''')
        self.assertTrue(result['checked']['rights_confirmed'])
        self.assertTrue(result['checked']['ocr_if_needed'])
        self.assertFalse(result['unchecked']['rights_confirmed'])
        self.assertFalse(result['unchecked']['ocr_if_needed'])
