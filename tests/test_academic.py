"""Academic calculation, released-mark governance and persistent schema regressions."""
import copy
import json
import sqlite3
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from certigrade import academic
from certigrade.service import AppError, Service
from tests.test_service import PASSWORD, PACKAGE

POLICY={'pass_percent':40,'max_grade_points':10,'fail_grade':'F','fail_points':0,
        'rounding':{'digits':2,'mode':'half_up'},'pass_on':'raw',
        'bands':[{'min_percent':80,'grade':'A','points':10},{'min_percent':60,'grade':'B','points':8},{'min_percent':40,'grade':'P','points':5}],
        'co':{'student_threshold_percent':40,'cohort_target_percent':60,'denominator':'enrolled',
              'levels':[{'min_percent':80,'level':3},{'min_percent':60,'level':2},{'min_percent':0,'level':1}]}}

class AcademicTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base=tempfile.TemporaryDirectory();cls.base_path=Path(cls.base.name)/'base.db';svc=Service(cls.base_path);svc.initialize()
        with svc.connect() as db:
            for statement in svc._schema_statements(Path(academic.__file__).with_name('academic_schema.sql').read_text()):db.execute(statement)
        cls.users={'admin':svc.bootstrap_admin('admin',PASSWORD)}
        cls.cid=svc.dispatch('course_create',cls.users['admin'],{'code':'AC','title':'Academic tests'})['id']
        cls.other=svc.dispatch('course_create',cls.users['admin'],{'code':'OTHER','title':'Other'})['id']
        for name,role in [('owner','owner'),('operator','operator'),('reviewer1','reviewer'),('reviewer2','reviewer'),('moderator','moderator'),('release','release'),('analyst','analyst'),('auditor','auditor'),('outside','analyst')]:
            uid=svc.dispatch('user_create',cls.users['admin'],{'username':name,'password':PASSWORD,'role':role})['id'];cls.users[name]={'id':uid,'username':name,'role':role}
            svc.dispatch('member_add',cls.users['admin'],{'course_id':cls.other if name=='outside' else cls.cid,'user_id':uid})
        cls.pids=[]
        for i in range(3):
            p={**copy.deepcopy(PACKAGE),'course_id':cls.cid,'version_label':str(i)}
            pid=svc.dispatch('package_save',cls.users['owner'],p)['id'];svc.dispatch('package_approve',cls.users['moderator'],{'package_id':pid});cls.pids.append(pid)
    @classmethod
    def tearDownClass(cls):cls.base.cleanup()
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.path=Path(self.temp.name)/'test.db'
        with sqlite3.connect(self.base_path) as source,sqlite3.connect(self.path) as target:source.backup(target)
        self.svc=Service(self.path);self.serial=0
        self.policy=self.plan('grading',copy.deepcopy(POLICY))
        self.exam=self.plan('exam',self.exam_config())
    def tearDown(self):self.temp.cleanup()
    def act(self,name,who='owner',**data):
        with self.svc._tx() as db:return academic.action(self.svc,db,self.svc._user(db,self.users[who]),name,data)
    def plan(self,kind,config,approved=True,cid=None):
        self.serial+=1
        p=self.act('academic_plan_save',course_id=cid or self.cid,kind=kind,title=f'Plan {self.serial}',version_label='v1',config=config)['id']
        if approved:self.act('academic_plan_approve','moderator',plan_id=p,revision=1)
        return p
    def exam_config(self,n=2,best=None,policy=None):
        return {'grading_policy_id':policy or self.policy,'groups':[{'id':'G1','label':'Group','rule':'best' if best else 'all','take':best or n,'weight':100,'questions':[{'id':'Q'+str(i+1),'package_id':self.pids[i],'co_weights':{'CO'+str(i+1):1}} for i in range(n)]}]}
    def roster(self,candidate='C1',status='present',approved=True,revision=0,pid=None):
        r=self.act('academic_roster_set','operator',plan_id=pid or self.exam,candidate_code=candidate,status=status,reason='Verified attendance register',revision=revision)
        if approved:self.act('academic_roster_approve','moderator',roster_id=r['id'],revision=r['revision'])
        return r
    def question(self,qid='Q1',candidate='C1',status='not_attempted',approved=True,revision=0):
        r=self.act('academic_question_set','operator',plan_id=self.exam,candidate_code=candidate,question_id=qid,status=status,reason='Blank answer checked against original',revision=revision)
        if approved:self.act('academic_question_approve','moderator',entry_id=r['id'],revision=r['revision'])
        return r
    def response(self,index=0,mark=8,candidate='C1',release=True):
        r=self.svc.dispatch('submit',self.users['operator'],{'package_id':self.pids[index],'candidate_code':candidate,'answer':'Isolation and virtual memory','source_type':'typed','transcription_confirmed':False,'idempotency_key':f'{candidate}-{self.pids[index]}'})['id']
        if release:
            for who in ('reviewer1','reviewer2'):self.svc.dispatch('review',self.users[who],{'response_id':r,'mark':mark,'reason':'Rubric checked','feedback':'Feedback','criterion_marks':[{'id':'c1','mark':mark/2},{'id':'c2','mark':mark/2}]})
            self.svc.dispatch('adjudicate',self.users['moderator'],{'response_id':r,'mark':mark,'reason':'Independent decision','feedback':'Feedback'})
            self.svc.dispatch('release',self.users['release'],{'response_id':r})
        return r
    def report(self,kind='academic_exam',pid=None,who='analyst'):
        with self.svc._tx() as db:return academic.report(self.svc,db,self.svc._user(db,self.users[who]),{'kind':kind,'plan_id':pid or self.exam})
    def complete(self):
        self.roster();self.response(0,8);self.response(1,6)
    def course(self,components=None,policy=None,credits=3,exemption='incomplete'):
        return self.plan('course',{'grading_policy_id':policy or self.policy,'credits':credits,'exempt_components':exemption,'components':components or [{'id':'IA','exam_plan_id':self.exam,'weight':100,'required_pass_percent':40}]})
    def outcomes_config(self,indirect=20):
        return {'grading_policy_id':self.policy,'direct_weight':100-indirect,'indirect_weight':indirect,'survey_denominator':'respondents','survey_min_responses':1,
                'outcomes':[{'id':'PO1','kind':'PO','label':'Knowledge','target_percent':60,'sources':[{'exam_plan_id':self.exam,'co':'CO1','weight':3},{'exam_plan_id':self.exam,'co':'CO2','weight':1}]}]}
    def survey(self,plan,approved=True,revision=0,**overrides):
        data={'plan_id':plan,'outcome_id':'PO1','population_count':10,'respondent_count':8,'attained_count':6,'reason':'Verified exit survey summary','evidence_reference':'VCET/DEMO/Survey/2026/001','revision':revision,**overrides}
        row=self.act('academic_survey_set','operator',**data)
        if approved:self.act('academic_survey_approve','moderator',survey_id=row['id'],revision=row['revision'])
        return row
    def semester(self,course):
        return self.plan('semester',{'grading_policy_id':self.policy,'courses':[{'course_plan_id':course}]})
    def cumulative_config(self,courses,semesters,policy='latest'):
        return {'grading_policy_id':self.policy,'repeat_policy':policy,'semesters':[{'semester_plan_id':s,'order':i+1} for i,s in enumerate(semesters)],
                'course_keys':[{'course_plan_id':c,'course_key':'CS101'} for c in courses]}
    def repeated_course(self,mark=4,roster=True,credits=3):
        self.pids=list(self.pids)
        pid=self.svc.dispatch('package_save',self.users['owner'],{**copy.deepcopy(PACKAGE),'course_id':self.cid,'version_label':f'retake-{self.serial}'})['id'];self.svc.dispatch('package_approve',self.users['moderator'],{'package_id':pid})
        self.pids[0]=pid;self.exam=self.plan('exam',self.exam_config(n=1))
        if roster:self.roster();self.response(0,mark)
        course=self.course(credits=credits);return course,self.semester(course)
    def test_public_dispatch_exposes_state_actions_and_report(self):
        result=self.svc.dispatch('academic_roster_set',self.users['operator'],{'plan_id':self.exam,'candidate_code':'C1','status':'absent','reason':'Register checked','revision':0})
        self.svc.dispatch('academic_roster_approve',self.users['moderator'],{'roster_id':result['id'],'revision':1})
        state=self.svc.dispatch('state',self.users['operator'],{})
        self.assertEqual(state['academic']['roster'][0]['candidate_code'],'C1')
        report=self.svc.dispatch('report',self.users['analyst'],{'kind':'academic_exam','plan_id':self.exam})
        self.assertEqual(report['rows'][0]['status'],'absent')
    def test_released_exam_math(self):
        self.complete();r=self.report()['rows'][0];self.assertEqual((r['percent'],r['grade'],r['points']), (70,'B',8));self.assertTrue(r['passed'])
    def test_missing_submission_withheld_not_zero(self):
        self.roster();self.response();r=self.report()['rows'][0];self.assertEqual(r['status'],'withheld');self.assertIsNone(r['percent'])
    def test_unreleased_marks_withheld(self):
        self.roster();self.response(0,release=False);self.question('Q2');self.assertIsNone(self.report()['rows'][0]['percent'])
    def test_appeal_withholds_final_aggregate(self):
        self.complete();self.svc.dispatch('appeal',self.users['operator'],{'response_id':1,'reason':'Candidate requested review'})
        self.assertEqual(self.report()['rows'][0]['status'],'withheld')
    def test_approved_not_attempted_counts_zero(self):
        self.roster();self.response(0,8);self.question('Q2');self.assertEqual(self.report()['rows'][0]['percent'],40)
    def test_pending_not_attempted_does_not_infer_zero(self):
        self.roster();self.response(0,8);self.question('Q2',approved=False);self.assertIsNone(self.report()['rows'][0]['percent'])
    def test_clear_declaration_restores_missing(self):
        self.roster();self.response(0,8);self.question('Q2');self.question('Q2',status='clear',revision=1);self.assertEqual(self.report()['rows'][0]['status'],'withheld')
    def test_declaration_conflicting_response_withheld(self):
        self.complete();self.question('Q2');self.assertIn('conflicts',self.report()['rows'][0]['reason'])
    def test_absent_with_response_conflict(self):
        self.roster(status='absent');self.response();self.assertEqual(self.report()['rows'][0]['status'],'withheld')
    def test_absent_zero_never_passes_zero_threshold(self):
        p=copy.deepcopy(POLICY);p['pass_percent']=0;p['bands'][-1]['min_percent']=0
        pol=self.plan('grading',p);self.exam=self.plan('exam',self.exam_config(policy=pol));self.roster(status='absent');r=self.report()['rows'][0];self.assertFalse(r['passed']);self.assertEqual(r['percent'],0)
    def test_exempt_has_no_grade(self):
        self.roster(status='exempt');r=self.report()['rows'][0];self.assertEqual(r['status'],'exempt');self.assertIsNone(r['grade'])
    def test_roster_correction_pending_withholds_previous(self):
        self.complete();self.roster(status='absent',approved=False,revision=1);self.assertEqual(self.report()['rows'][0]['status'],'withheld')
    def test_stale_roster_revision_rejected(self):
        self.roster()
        with self.assertRaises(AppError):self.roster(status='absent',revision=0)
    def test_stale_approval_rejected(self):
        r=self.roster(approved=False);self.roster(status='absent',approved=False,revision=1)
        with self.assertRaises(AppError):self.act('academic_roster_approve','moderator',roster_id=r['id'],revision=1)
    def test_best_of_uses_normalized_score_and_lexical_ties(self):
        self.exam=self.plan('exam',self.exam_config(n=3,best=1));self.roster();self.response(0,8);self.response(1,8);self.response(2,4)
        r=self.report('academic_co_detail')['rows'];self.assertTrue(next(x for x in r if x['co']=='CO1')['eligible']);self.assertFalse(next(x for x in r if x['co']=='CO2')['eligible']);self.assertEqual(self.report()['rows'][0]['percent'],80)
    def test_best_of_pending_still_withheld(self):
        self.exam=self.plan('exam',self.exam_config(n=3,best=1));self.roster();self.response(0,10);self.response(1,10);self.assertEqual(self.report()['rows'][0]['status'],'withheld')
    def test_co_weights_and_denominator(self):
        self.complete();self.roster('C2','absent');rows=self.report('academic_co')['rows'];self.assertTrue(all(r['eligible']==2 and r['attainment_percent']==50 for r in rows))
    def test_present_denominator_excludes_absent(self):
        p=copy.deepcopy(POLICY);p['co']['denominator']='present';pol=self.plan('grading',p);self.exam=self.plan('exam',self.exam_config(policy=pol));self.complete();self.roster('C2','absent');self.assertTrue(all(r['eligible']==1 and r['attainment_percent']==100 for r in self.report('academic_co')['rows']))
    def test_pending_co_withholds_rate(self):
        self.complete();self.roster('C2');self.assertTrue(all(r['status']=='withheld' and r['attainment_percent'] is None for r in self.report('academic_co')['rows']))
    def test_absent_bestof_retains_all_co_opportunities(self):
        self.exam=self.plan('exam',self.exam_config(n=3,best=1));self.roster(status='absent');self.assertTrue(all(r['eligible']==1 for r in self.report('academic_co')['rows']))
    def test_course_and_semester_credit_math(self):
        self.complete();course=self.course();sem=self.plan('semester',{'grading_policy_id':self.policy,'courses':[{'course_plan_id':course}]});r=self.report('academic_semester',sem)['rows'][0];self.assertEqual((r['sgpa'],r['registered_credits'],r['earned_credits']),(8,3,3));self.assertTrue(r['passed'])
    def test_course_required_component_failure(self):
        self.complete();course=self.course([{'id':'IA','exam_plan_id':self.exam,'weight':100,'required_pass_percent':80}]);r=self.report('academic_course',course)['rows'][0];self.assertFalse(r['passed']);self.assertEqual(r['points'],0)
    def test_exemption_policy_is_explicit(self):
        self.roster(status='exempt');course=self.course();self.assertEqual(self.report('academic_course',course)['rows'][0]['status'],'withheld');course2=self.course(exemption='exclude_and_renormalize');self.assertEqual(self.report('academic_course',course2)['rows'][0]['status'],'exempt')
    def test_decimal_rounding_modes(self):
        for mode,want in [('half_up',2.35),('half_even',2.34),('down',2.34)]:
            p=copy.deepcopy(POLICY);p['rounding']['mode']=mode;self.assertEqual(float(academic._round(Decimal('2.345'),p)),want)
    def test_raw_vs_rounded_pass(self):
        p=copy.deepcopy(POLICY);self.assertFalse(academic._grade(Decimal('39.999'),p)['passed']);p['pass_on']='rounded';self.assertTrue(academic._grade(Decimal('39.999'),p)['passed'])
    def test_grade_policy_invalid_inputs(self):
        invalid=[]
        for key,val in [('pass_percent',True),('max_grade_points',0),('pass_on','wrong')]:
            p=copy.deepcopy(POLICY);p[key]=val;invalid.append(p)
        p=copy.deepcopy(POLICY);p['bands'][-1]['min_percent']=39;invalid.append(p)
        p=copy.deepcopy(POLICY);p['rounding']['digits']=8;invalid.append(p)
        for p in invalid:
            with self.subTest(policy=p),self.assertRaises(AppError):self.plan('grading',p)
    def test_exam_weights_and_duplicates_rejected(self):
        for change in ('weight','co','duplicate'):
            c=self.exam_config()
            if change=='weight':c['groups'][0]['weight']=99
            elif change=='co':c['groups'][0]['questions'][0]['co_weights']={'CO1':.7}
            else:c['groups'][0]['questions'][1]['package_id']=self.pids[0]
            with self.subTest(change=change),self.assertRaises(AppError):self.plan('exam',c)
    def test_cross_course_reports_denied(self):
        with self.assertRaises(AppError) as e:self.report(who='outside')
        self.assertEqual(e.exception.status,403)
    def test_admin_and_reviewer_not_academic_report_roles(self):
        for who in ('admin','reviewer1'):
            with self.subTest(who=who),self.assertRaises(AppError):self.report(who=who)
    def test_wrong_role_cannot_set_or_approve(self):
        with self.assertRaises(AppError):self.act('academic_roster_set','owner',plan_id=self.exam,candidate_code='C1',status='present',reason='x')
        with self.assertRaises(AppError):self.act('academic_plan_approve','owner',plan_id=self.exam,revision=1)
    def test_draft_plan_cannot_be_reported(self):
        draft=self.plan('exam',self.exam_config(),False)
        with self.assertRaises(AppError):self.report(pid=draft)
    def test_csv_import_atomic_duplicate_rollback(self):
        with self.assertRaises(AppError):self.act('academic_roster_import','operator',plan_id=self.exam,csv='candidate_code,status,reason\nC1,present,checked\nC1,absent,checked')
        self.assertEqual(self.report()['rows'],[])
    def test_csv_import_and_batch_approval(self):
        rows=self.act('academic_roster_import','operator',plan_id=self.exam,csv='candidate_code,status,reason\nC1,absent,checked\nC2,exempt,checked')['rows'];self.act('academic_roster_approve_batch','moderator',roster_ids=[r['id'] for r in rows]);self.assertEqual([r['status'] for r in self.report()['rows']],['absent','exempt'])
    def test_sql_history_immutable(self):
        r=self.roster()
        with self.svc.connect() as db:
            for sql in ['UPDATE academic_plans SET title=\'changed\'','DELETE FROM academic_plans','UPDATE academic_roster SET status=\'absent\'','DELETE FROM academic_roster_approvals']:
                with self.subTest(sql=sql),self.assertRaises(sqlite3.IntegrityError):db.execute(sql)
    def test_sql_revision_gap_rejected(self):
        with self.svc.connect() as db,self.assertRaises(sqlite3.IntegrityError):
            db.execute("INSERT INTO academic_roster(plan_id,candidate_code,status,reason,revision,author_id,created_at) VALUES(?,?,'present','x',3,?,'now')",(self.exam,'C1',self.users['operator']['id']))
    def test_schema_install_is_atomic_and_repeatable(self):
        with self.svc.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            for statement in self.svc._schema_statements(Path(academic.__file__).with_name('academic_schema.sql').read_text()):
                db.execute(statement);self.assertTrue(db.in_transaction)
            db.rollback();self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(),[])
    def test_state_is_course_scoped_and_keeps_latest_revision(self):
        self.roster();self.roster(status='absent',approved=False,revision=1)
        with self.svc.connect() as db:
            s=academic.state(self.svc,db,self.users['operator'])['academic'];self.assertEqual(s['roster'][0]['revision'],2);self.assertEqual(len(s['roster']),1)
            self.assertEqual(academic.state(self.svc,db,self.users['outside'])['academic']['plans'],[])
    def test_unequal_maxima_best_of_uses_ratio_not_raw_mark(self):
        package={**copy.deepcopy(PACKAGE),'course_id':self.cid,'version_label':'max20','max_mark':20}
        for criterion in package['criteria']:criterion['max_mark']=10
        pid=self.svc.dispatch('package_save',self.users['owner'],package)['id'];self.svc.dispatch('package_approve',self.users['moderator'],{'package_id':pid})
        self.pids=[self.pids[0],pid,self.pids[2]]
        self.exam=self.plan('exam',self.exam_config(best=1));self.roster();self.response(0,8);self.response(1,12)
        self.assertEqual(self.report()['rows'][0]['percent'],80)
    def test_multiple_group_weights(self):
        c=self.exam_config();questions=c['groups'][0]['questions'];c['groups']=[{'id':'A','label':'A','rule':'all','take':1,'weight':70,'questions':[questions[0]]},{'id':'B','label':'B','rule':'all','take':1,'weight':30,'questions':[questions[1]]}]
        self.exam=self.plan('exam',c);self.complete();self.assertEqual(self.report()['rows'][0]['percent'],74)
    def test_exempt_component_renormalization(self):
        self.complete();config=self.exam_config(n=1);config['groups'][0]['questions'][0]['package_id']=self.pids[2];other_exam=self.plan('exam',config);self.roster(pid=other_exam,status='exempt')
        course=self.course([{'id':'A','exam_plan_id':self.exam,'weight':40,'required_pass_percent':None},{'id':'B','exam_plan_id':other_exam,'weight':60,'required_pass_percent':None}],exemption='exclude_and_renormalize')
        self.assertEqual(self.report('academic_course',course)['rows'][0]['percent'],70)
    def test_empty_co_denominator_is_null(self):
        self.roster(status='exempt');self.assertTrue(all(r['attainment_percent'] is None and r['status']=='no_eligible_candidates' for r in self.report('academic_co')['rows']))
    def test_same_underlying_course_cannot_double_count_semester_credits(self):
        course1=self.course();course2=self.course(credits=4)
        with self.assertRaises(AppError):self.plan('semester',{'grading_policy_id':self.policy,'courses':[{'course_plan_id':course1},{'course_plan_id':course2}]})
    def test_sql_independent_plan_approval_guard(self):
        draft=self.plan('exam',self.exam_config(),False)
        with self.svc.connect() as db,self.assertRaises(sqlite3.IntegrityError):db.execute('INSERT INTO academic_plan_approvals VALUES(?,?,?)',(draft,self.users['owner']['id'],'now'))
    def test_weighted_semester_with_failed_course_and_membership_revocation(self):
        self.complete();course1=self.course(credits=3)
        for name,user in self.users.items():
            if name not in {'admin','outside'}:self.svc.dispatch('member_add',self.users['admin'],{'course_id':self.other,'user_id':user['id']})
        old=(self.cid,self.policy,self.exam,self.pids)
        self.cid=self.other;self.policy=self.plan('grading',copy.deepcopy(POLICY));self.pids=[]
        for i in range(2):
            pid=self.svc.dispatch('package_save',self.users['owner'],{**copy.deepcopy(PACKAGE),'course_id':self.cid,'version_label':str(i)})['id'];self.svc.dispatch('package_approve',self.users['moderator'],{'package_id':pid});self.pids.append(pid)
        self.exam=self.plan('exam',self.exam_config());self.roster();self.response(0,2);self.response(1,2);course2=self.course(credits=4)
        self.cid,self.policy,self.exam,self.pids=old
        semester=self.plan('semester',{'grading_policy_id':self.policy,'courses':[{'course_plan_id':course1},{'course_plan_id':course2}]})
        r=self.report('academic_semester',semester)['rows'][0];self.assertEqual((r['sgpa'],r['registered_credits'],r['earned_credits']),(3.43,7,3));self.assertFalse(r['passed'])
        self.svc.dispatch('member_remove',self.users['admin'],{'course_id':self.other,'user_id':self.users['analyst']['id']})
        with self.assertRaises(AppError):self.report('academic_semester',semester)
    def test_duplicate_assessment_across_course_components_rejected(self):
        other=self.plan('exam',self.exam_config(n=1))
        with self.assertRaises(AppError):self.course([{'id':'A','exam_plan_id':self.exam,'weight':50,'required_pass_percent':None},{'id':'B','exam_plan_id':other,'weight':50,'required_pass_percent':None}])
    def test_unrostered_submission_explicit_report_diagnostic(self):
        self.complete();rid=self.response(0,8,'OUTSIDE')
        report=self.report('academic_co');diagnostic=report['metadata']['cohort_diagnostics'][0]
        self.assertEqual(diagnostic['outside_roster_candidates'],['OUTSIDE']);self.assertEqual(diagnostic['outside_roster_response_ids'],[rid]);self.assertTrue(report['metadata']['warnings'])
        self.assertTrue(all(r['enrolled']==1 for r in report['rows']))
    def test_absent_never_attains_even_with_zero_co_threshold(self):
        p=copy.deepcopy(POLICY);p['co']['student_threshold_percent']=0;policy=self.plan('grading',p);self.exam=self.plan('exam',self.exam_config(policy=policy));self.roster(status='absent')
        self.assertTrue(all(r['attained']==0 for r in self.report('academic_co')['rows']))
    def test_fail_points_cannot_exceed_passing_points(self):
        p=copy.deepcopy(POLICY);p['fail_points']=10
        with self.assertRaises(AppError):self.plan('grading',p)
    def test_csv_import_authorization_precedes_candidate_lookup(self):
        self.roster()
        with self.assertRaises(AppError) as error:self.act('academic_roster_import','outside',plan_id=self.exam,csv='candidate_code,status,reason\nC1,present,checked')
        self.assertEqual(error.exception.status,403)
    def test_unrostered_warning_survives_csv_export(self):
        import csv,io
        from certigrade.reports import export
        self.complete();self.response(0,8,'OUTSIDE')
        report=self.report();blob=export(report,'csv')[0];rows=list(csv.DictReader(io.StringIO(blob.decode('utf-8-sig'))))
        self.assertIn('OUTSIDE',rows[0]['outside_roster_candidates']);self.assertTrue(rows[0]['scope_warning'])
    def test_only_unrostered_submissions_cannot_produce_silent_empty_report(self):
        self.response()
        for kind in ('academic_exam','academic_co','academic_co_detail'):
            with self.assertRaises(AppError) as error:self.report(kind)
            self.assertEqual(error.exception.status,409)
    def test_report_columns_match_each_row(self):
        self.complete();course=self.course();semester=self.plan('semester',{'grading_policy_id':self.policy,'courses':[{'course_plan_id':course}]})
        outcomes=self.plan('outcomes',self.outcomes_config());self.survey(outcomes)
        cumulative=self.plan('cumulative',self.cumulative_config([course],[semester]))
        for kind in academic.REPORT_KINDS:
            p=course if kind=='academic_course' else semester if kind=='academic_semester' else outcomes if kind in {'academic_outcomes','academic_survey'} else cumulative if kind=='academic_cumulative' else self.exam;r=self.report(kind,p)
            self.assertTrue(r['rows']);self.assertTrue(all(set(row)==set(r['columns']) for row in r['rows']))

    def test_outcome_weighted_direct_indirect_exact_math(self):
        self.roster();self.response(0,8);self.response(1,2)
        plan=self.plan('outcomes',self.outcomes_config());self.survey(plan)
        row=self.report('academic_outcomes',plan)['rows'][0]
        self.assertEqual((row['direct_percent'],row['indirect_percent'],row['combined_percent']),(75,75,75));self.assertTrue(row['target_met'])
    def test_outcome_population_denominator_counts_nonresponse_explicitly(self):
        self.complete();config=self.outcomes_config();config['survey_denominator']='population'
        plan=self.plan('outcomes',config);self.survey(plan)
        row=self.report('academic_outcomes',plan)['rows'][0];self.assertEqual((row['indirect_percent'],row['combined_percent']),(60,92))
    def test_direct_only_outcome_requires_no_survey(self):
        self.complete();plan=self.plan('outcomes',self.outcomes_config(0))
        self.assertEqual(self.report('academic_outcomes',plan)['rows'][0]['combined_percent'],100)
        self.assertEqual(self.report('academic_survey',plan)['rows'][0]['status'],'not_required')
    def test_missing_pending_and_below_minimum_survey_withhold_outcomes(self):
        self.complete();config=self.outcomes_config();config['survey_min_responses']=8;plan=self.plan('outcomes',config)
        self.assertEqual(self.report('academic_outcomes',plan)['rows'][0]['status'],'withheld')
        survey=self.survey(plan,approved=False);self.assertIsNone(self.report('academic_outcomes',plan)['rows'][0]['combined_percent'])
        self.act('academic_survey_approve','moderator',survey_id=survey['id'],revision=1)
        self.assertEqual(self.report('academic_outcomes',plan)['rows'][0]['status'],'complete')
        self.survey(plan,revision=1,respondent_count=7);self.assertIsNone(self.report('academic_outcomes',plan)['rows'][0]['combined_percent'])
    def test_survey_correction_pending_supersedes_previously_approved_revision(self):
        self.complete();plan=self.plan('outcomes',self.outcomes_config());old=self.survey(plan);self.survey(plan,approved=False,revision=1)
        self.assertEqual(self.report('academic_survey',plan)['rows'][0]['revision'],2);self.assertIsNone(self.report('academic_outcomes',plan)['rows'][0]['combined_percent'])
        with self.assertRaises(AppError):self.act('academic_survey_approve','moderator',survey_id=old['id'],revision=1)
    def test_survey_invalid_counts_and_stale_revision(self):
        plan=self.plan('outcomes',self.outcomes_config())
        for values in [{'population_count':7},{'attained_count':9},{'respondent_count':True},{'respondent_count':1.5},{'outcome_id':'PO2'}]:
            with self.subTest(values=values),self.assertRaises(AppError):self.survey(plan,**values)
        self.survey(plan)
        with self.assertRaises(AppError):self.survey(plan)
    def test_survey_role_and_course_scoping(self):
        plan=self.plan('outcomes',self.outcomes_config())
        with self.assertRaises(AppError):self.act('academic_survey_set','owner',plan_id=plan)
        with self.assertRaises(AppError):self.report('academic_survey',plan,'outside')
        with self.svc.connect() as db:self.assertEqual(academic.state(self.svc,db,self.users['outside'])['academic']['surveys'],[])
    def test_outcome_appeal_and_pending_roster_withhold(self):
        self.complete();plan=self.plan('outcomes',self.outcomes_config(0));self.svc.dispatch('appeal',self.users['operator'],{'response_id':1,'reason':'Recheck'})
        self.assertIsNone(self.report('academic_outcomes',plan)['rows'][0]['combined_percent'])
    def test_outcome_empty_and_exempt_denominators_are_not_zero(self):
        plan=self.plan('outcomes',self.outcomes_config(0))
        self.assertIsNone(self.report('academic_outcomes',plan)['rows'][0]['direct_percent'])
        self.roster(status='exempt');self.assertIsNone(self.report('academic_outcomes',plan)['rows'][0]['direct_percent'])
    def test_outcome_absent_policy_and_pso_mapping(self):
        self.complete();self.roster('C2','absent');config=self.outcomes_config(0);config['outcomes'][0]['kind']='PSO';config['outcomes'][0]['id']='PSO1'
        plan=self.plan('outcomes',config);row=self.report('academic_outcomes',plan)['rows'][0];self.assertEqual((row['outcome_kind'],row['combined_percent']),('PSO',50))
    def test_outcome_bad_mapping_and_weights_rejected(self):
        for mutation in ['sum','co','duplicate','unknown','zero']:
            config=self.outcomes_config()
            if mutation=='sum':config['direct_weight']=70
            elif mutation=='co':config['outcomes'][0]['sources'][0]['co']='CO99'
            elif mutation=='duplicate':config['outcomes'][0]['sources'].append(copy.deepcopy(config['outcomes'][0]['sources'][0]))
            elif mutation=='unknown':config['outcomes'][0]['surprise']=True
            else:config['outcomes'][0]['sources'][0]['weight']=0
            with self.subTest(mutation=mutation),self.assertRaises(AppError):self.plan('outcomes',config)
    def test_outcome_cannot_duplicate_an_assessment_using_two_exam_wrappers(self):
        duplicate=self.plan('exam',self.exam_config());config=self.outcomes_config()
        config['outcomes'][0]['sources'][1]['exam_plan_id']=duplicate
        with self.assertRaises(AppError):self.plan('outcomes',config)
    def test_governed_plan_ids_do_not_collide_with_legacy_after_interleaving(self):
        first=self.plan('outcomes',self.outcomes_config());legacy=self.plan('grading',copy.deepcopy(POLICY));last=self.plan('outcomes',self.outcomes_config())
        self.assertLess(first,legacy);self.assertLess(legacy,last)
        with self.svc.connect() as db:
            plans=academic.state(self.svc,db,self.users['owner'])['academic']['plans'];self.assertEqual(len(plans),len({p['id'] for p in plans}))
            with self.assertRaises(sqlite3.IntegrityError):db.execute('INSERT INTO academic_plans(id,course_id,kind,title,version_label,config,author_id,created_at) SELECT id,course_id,\'semester\',title,version_label,config,author_id,created_at FROM academic_governed_plans WHERE id=?',(first,))
    def test_sql_governed_and_survey_immutability_and_independence(self):
        plan=self.plan('outcomes',self.outcomes_config());survey=self.survey(plan)
        with self.svc.connect() as db:
            for sql in ['UPDATE academic_governed_plans SET title=\'x\'','DELETE FROM academic_governed_approvals','UPDATE academic_surveys SET attained_count=1','DELETE FROM academic_survey_approvals']:
                with self.subTest(sql=sql),self.assertRaises(sqlite3.IntegrityError):db.execute(sql)
        new=self.survey(plan,approved=False,revision=1)
        with self.svc.connect() as db,self.assertRaises(sqlite3.IntegrityError):db.execute('INSERT INTO academic_survey_approvals VALUES(?,?,?)',(new['id'],self.users['operator']['id'],'now'))
    def test_cumulative_single_semester_equals_sgpa(self):
        self.complete();course=self.course();semester=self.semester(course);plan=self.plan('cumulative',self.cumulative_config([course],[semester]))
        row=self.report('academic_cumulative',plan)['rows'][0];self.assertEqual((row['cgpa'],row['included_credits'],row['earned_credits']),(8,3,3))
    def test_cumulative_json_string_ids_are_normalized_before_calculation(self):
        self.complete();course=self.course();semester=self.semester(course);config=self.cumulative_config([course],[semester])
        config['course_keys'][0]['course_plan_id']=str(course);config['semesters'][0]['semester_plan_id']=str(semester)
        plan=self.plan('cumulative',config);self.assertEqual(self.report('academic_cumulative',plan)['rows'][0]['cgpa'],8)
    def test_cumulative_repeat_policies_and_no_duplicate_earned_credits(self):
        self.complete();first=self.course();sem1=self.semester(first);second,sem2=self.repeated_course(4)
        for repeat,points,credits,included in [('latest',5,3,str(second)),('highest',8,3,str(first)),('all_attempts',6.5,6,f'{first},{second}')]:
            plan=self.plan('cumulative',self.cumulative_config([first,second],[sem1,sem2],repeat));row=self.report('academic_cumulative',plan)['rows'][0]
            with self.subTest(repeat=repeat):self.assertEqual((row['cgpa'],row['included_credits'],row['earned_credits'],row['attempted_credits'],row['included_course_plan_ids']),(points,credits,3,6,included))
    def test_highest_repeat_prefers_pass_when_equal_points_but_failure_has_higher_raw_mark(self):
        policy=copy.deepcopy(POLICY);policy['fail_points']=5
        self.policy=self.plan('grading',policy);self.exam=self.plan('exam',self.exam_config())
        self.roster();self.response(0,4.5);self.response(1,4.5)
        first=self.course();sem1=self.semester(first)
        self.repeated_course(7)
        second=self.course([{'id':'Compulsory','exam_plan_id':self.exam,'weight':100,'required_pass_percent':80}]);sem2=self.semester(second)
        failed=self.report('academic_course',second)['rows'][0]
        self.assertEqual((failed['raw_percent'],failed['points'],failed['passed']),(70,5,False))
        plan=self.plan('cumulative',self.cumulative_config([first,second],[sem1,sem2],'highest'))
        row=self.report('academic_cumulative',plan)['rows'][0]
        self.assertEqual((row['cgpa'],row['included_course_plan_ids'],row['earned_credits'],row['passed']),(5,str(first),3,True))
    def test_cumulative_pending_repeat_cannot_silently_select_prior_grade(self):
        self.complete();first=self.course();sem1=self.semester(first);second,sem2=self.repeated_course(4);self.roster(approved=False,revision=1)
        for repeat in ['latest','highest','all_attempts']:
            plan=self.plan('cumulative',self.cumulative_config([first,second],[sem1,sem2],repeat));row=self.report('academic_cumulative',plan)['rows'][0];self.assertEqual(row['status'],'withheld');self.assertIsNone(row['cgpa'])
    def test_cumulative_optional_repeat_roster_does_not_invent_enrollment(self):
        self.complete();first=self.course();sem1=self.semester(first);second,sem2=self.repeated_course(roster=False)
        plan=self.plan('cumulative',self.cumulative_config([first,second],[sem1,sem2]));row=self.report('academic_cumulative',plan)['rows'][0];self.assertEqual((row['cgpa'],row['attempted_credits']),(8,3))
    def test_cumulative_rejects_reused_assessment_packages(self):
        self.complete();first=self.course();second=self.course();sem1=self.semester(first);sem2=self.semester(second)
        with self.assertRaises(AppError):self.plan('cumulative',self.cumulative_config([first,second],[sem1,sem2]))
    def test_cumulative_rejects_credit_mismatch_and_disguised_course_repeats(self):
        self.complete();first=self.course();sem1=self.semester(first);second,sem2=self.repeated_course(credits=4)
        config=self.cumulative_config([first,second],[sem1,sem2])
        with self.assertRaises(AppError):self.plan('cumulative',config)
        config['course_keys'][1]['course_key']='FAKE-DISTINCT'
        with self.assertRaises(AppError):self.plan('cumulative',config)
    def test_cumulative_incomplete_mapping_and_duplicate_semester_rejected(self):
        self.complete();course=self.course();sem=self.semester(course);config=self.cumulative_config([course],[sem]);config['course_keys']=[]
        with self.assertRaises(AppError):self.plan('cumulative',config)
        config=self.cumulative_config([course],[sem,sem])
        with self.assertRaises(AppError):self.plan('cumulative',config)
    def test_cumulative_exempt_and_empty_rosters_no_gpa(self):
        course=self.course(exemption='exclude_and_renormalize');sem=self.semester(course);plan=self.plan('cumulative',self.cumulative_config([course],[sem]))
        self.assertEqual(self.report('academic_cumulative',plan)['rows'],[])
        self.roster(status='exempt');row=self.report('academic_cumulative',plan)['rows'][0];self.assertEqual(row['status'],'exempt');self.assertIsNone(row['cgpa'])
    def test_cumulative_credit_weighting_missing_curriculum_and_revoked_scope(self):
        self.complete();first=self.course(credits=3);sem1=self.semester(first)
        old=(self.cid,self.policy,self.exam,self.pids)
        for name,user in self.users.items():
            if name not in {'admin','outside'}:self.svc.dispatch('member_add',self.users['admin'],{'course_id':self.other,'user_id':user['id']})
        self.cid=self.other;self.policy=self.plan('grading',copy.deepcopy(POLICY));self.pids=[]
        for i in range(2):
            pid=self.svc.dispatch('package_save',self.users['owner'],{**copy.deepcopy(PACKAGE),'course_id':self.cid,'version_label':str(i)})['id'];self.svc.dispatch('package_approve',self.users['moderator'],{'package_id':pid});self.pids.append(pid)
        self.exam=self.plan('exam',self.exam_config());self.roster();self.response(0,2);self.response(1,2);second=self.course(credits=4);sem2=self.semester(second)
        self.cid,self.policy,self.exam,self.pids=old
        config=self.cumulative_config([first,second],[sem1,sem2]);config['course_keys'][1]['course_key']='CS102';plan=self.plan('cumulative',config)
        row=self.report('academic_cumulative',plan)['rows'][0];self.assertEqual((row['cgpa'],row['included_credits'],row['earned_credits']),(3.43,7,3));self.assertFalse(row['passed'])
        self.roster('C2',status='absent');rows=self.report('academic_cumulative',plan)['rows'];self.assertEqual(rows[1]['status'],'withheld');self.assertIn('missing course roster',rows[1]['reason'])
        self.svc.dispatch('member_remove',self.users['admin'],{'course_id':self.other,'user_id':self.users['analyst']['id']})
        with self.assertRaises(AppError):self.report('academic_cumulative',plan)
    def test_survey_public_dispatch_and_latest_state(self):
        plan=self.plan('outcomes',self.outcomes_config());data={'plan_id':plan,'outcome_id':'PO1','population_count':1,'respondent_count':1,'attained_count':1,'reason':'Checked','evidence_reference':'DEMO-1','revision':0}
        r=self.svc.dispatch('academic_survey_set',self.users['operator'],data);self.svc.dispatch('academic_survey_approve',self.users['moderator'],{'survey_id':r['id'],'revision':1})
        state=self.svc.dispatch('state',self.users['operator'],{})['academic'];self.assertEqual(state['surveys'][0]['approved_by'],self.users['moderator']['id'])
        self.assertEqual(next(p for p in state['plans'] if p['id']==plan)['kind'],'outcomes')
    def test_new_reports_four_export_formats(self):
        from certigrade.reports import export
        import csv,io
        from openpyxl import load_workbook
        from pypdf import PdfReader
        self.complete();course=self.course();sem=self.semester(course);outcomes=self.plan('outcomes',self.outcomes_config());self.survey(outcomes);cumulative=self.plan('cumulative',self.cumulative_config([course],[sem]))
        for kind,plan in [('academic_outcomes',outcomes),('academic_survey',outcomes),('academic_cumulative',cumulative)]:
            report=self.report(kind,plan)
            for fmt in ['csv','json','xlsx','pdf']:
                with self.subTest(kind=kind,format=fmt):
                    blob=export(report,fmt)[0]
                    if fmt=='csv':self.assertEqual(len(list(csv.DictReader(io.StringIO(blob.decode('utf-8-sig'))))),len(report['rows']))
                    elif fmt=='json':self.assertEqual(json.loads(blob)['rows'],report['rows'])
                    elif fmt=='xlsx':self.assertGreater(load_workbook(io.BytesIO(blob)).active.max_row,1)
                    else:self.assertIn(report['title'],''.join(p.extract_text() for p in PdfReader(io.BytesIO(blob)).pages))

if __name__=='__main__':unittest.main()
