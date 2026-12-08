PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY,value TEXT NOT NULL);
INSERT OR IGNORE INTO metadata VALUES('schema_version','5');
CREATE TABLE IF NOT EXISTS users(
 id INTEGER PRIMARY KEY,username TEXT UNIQUE NOT NULL COLLATE NOCASE,password_hash TEXT NOT NULL,
 role TEXT NOT NULL CHECK(role IN ('admin','owner','operator','reviewer','moderator','release','analyst','auditor')),
 active INTEGER NOT NULL DEFAULT 1 CHECK(active IN(0,1)),created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY,user_id INTEGER NOT NULL REFERENCES users(id),csrf TEXT NOT NULL,expires_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS login_limits(username_hash TEXT PRIMARY KEY,failures INTEGER NOT NULL,locked_until REAL NOT NULL);
CREATE TABLE IF NOT EXISTS courses(id INTEGER PRIMARY KEY,code TEXT UNIQUE NOT NULL,title TEXT NOT NULL,created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS course_members(course_id INTEGER NOT NULL REFERENCES courses(id),user_id INTEGER NOT NULL REFERENCES users(id),PRIMARY KEY(course_id,user_id));
CREATE TABLE IF NOT EXISTS packages(
 id INTEGER PRIMARY KEY,course_id INTEGER NOT NULL REFERENCES courses(id),title TEXT NOT NULL,version_label TEXT NOT NULL,
 data TEXT NOT NULL,status TEXT NOT NULL CHECK(status IN('draft','approved','archived')),
 author_id INTEGER NOT NULL REFERENCES users(id),approved_by INTEGER REFERENCES users(id),created_at TEXT NOT NULL,approved_at TEXT,
 UNIQUE(course_id,title,version_label));
CREATE TABLE IF NOT EXISTS responses(
 id INTEGER PRIMARY KEY,package_id INTEGER NOT NULL REFERENCES packages(id),course_id INTEGER NOT NULL REFERENCES courses(id),
 candidate_code TEXT NOT NULL,answer TEXT NOT NULL,answer_hash TEXT NOT NULL,source_type TEXT NOT NULL,transcription_confirmed INTEGER NOT NULL,
 submitted_by INTEGER NOT NULL REFERENCES users(id),idempotency_key TEXT NOT NULL,request_hash TEXT NOT NULL,
 status TEXT NOT NULL CHECK(status IN('submitted','queued','running','awaiting_review','failed','reviewed','adjudicated','released','appeal_open','withdrawn')),
 final_mark REAL,feedback TEXT NOT NULL DEFAULT '',revision INTEGER NOT NULL DEFAULT 1,cycle INTEGER NOT NULL DEFAULT 0,
 created_at TEXT NOT NULL,updated_at TEXT NOT NULL,released_at TEXT,
 UNIQUE(submitted_by,idempotency_key));
CREATE UNIQUE INDEX IF NOT EXISTS one_current_candidate ON responses(package_id,candidate_code) WHERE status!='withdrawn';
CREATE TABLE IF NOT EXISTS response_replacements(
 original_id INTEGER PRIMARY KEY REFERENCES responses(id),replacement_id INTEGER UNIQUE NOT NULL REFERENCES responses(id),
 reason TEXT NOT NULL,actor_id INTEGER NOT NULL REFERENCES users(id),created_at TEXT NOT NULL,CHECK(original_id!=replacement_id));
CREATE TABLE IF NOT EXISTS jobs(
 id INTEGER PRIMARY KEY,response_id INTEGER NOT NULL REFERENCES responses(id),attempt INTEGER NOT NULL,
 status TEXT NOT NULL CHECK(status IN('queued','running','done','failed','recovered','cancelled')),
 lease_token TEXT,lease_until REAL,created_at TEXT NOT NULL,started_at TEXT,finished_at TEXT,error TEXT,
 UNIQUE(response_id,attempt));
CREATE UNIQUE INDEX IF NOT EXISTS one_live_job ON jobs(response_id) WHERE status IN('queued','running');
CREATE TABLE IF NOT EXISTS results(
 id INTEGER PRIMARY KEY,response_id INTEGER NOT NULL REFERENCES responses(id),job_id INTEGER NOT NULL UNIQUE REFERENCES jobs(id),
 result_json TEXT,error TEXT,created_at TEXT NOT NULL,CHECK(result_json IS NOT NULL OR error IS NOT NULL));
CREATE TABLE IF NOT EXISTS reviews(
 id INTEGER PRIMARY KEY,response_id INTEGER NOT NULL REFERENCES responses(id),cycle INTEGER NOT NULL,reviewer_id INTEGER NOT NULL REFERENCES users(id),
 mark REAL NOT NULL,reason TEXT NOT NULL,criterion_marks TEXT NOT NULL,feedback TEXT NOT NULL,created_at TEXT NOT NULL,
 UNIQUE(response_id,cycle,reviewer_id));
CREATE TABLE IF NOT EXISTS decisions(
 id INTEGER PRIMARY KEY,response_id INTEGER NOT NULL REFERENCES responses(id),cycle INTEGER NOT NULL,actor_id INTEGER NOT NULL REFERENCES users(id),
 mark REAL NOT NULL,reason TEXT NOT NULL,feedback TEXT NOT NULL,kind TEXT NOT NULL CHECK(kind IN('adjudicate','appeal')),created_at TEXT NOT NULL,
 UNIQUE(response_id,cycle));
CREATE TABLE IF NOT EXISTS appeals(
 id INTEGER PRIMARY KEY,response_id INTEGER NOT NULL REFERENCES responses(id),cycle INTEGER NOT NULL,opened_by INTEGER NOT NULL REFERENCES users(id),
 reason TEXT NOT NULL,status TEXT NOT NULL CHECK(status IN('open','resolved')),created_at TEXT NOT NULL,resolved_at TEXT,
 UNIQUE(response_id,cycle));
CREATE TABLE IF NOT EXISTS policies(course_id INTEGER PRIMARY KEY REFERENCES courses(id),paused INTEGER NOT NULL DEFAULT 0 CHECK(paused IN(0,1)),reason TEXT NOT NULL,updated_by INTEGER NOT NULL REFERENCES users(id),updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS audit(
 seq INTEGER PRIMARY KEY AUTOINCREMENT,timestamp TEXT NOT NULL,actor_id INTEGER REFERENCES users(id),action TEXT NOT NULL,
 entity TEXT NOT NULL,course_id INTEGER REFERENCES courses(id),payload TEXT NOT NULL,prev_hash TEXT NOT NULL,event_hash TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS response_course_status ON responses(course_id,status);
CREATE INDEX IF NOT EXISTS audit_course ON audit(course_id,seq);
CREATE TRIGGER IF NOT EXISTS packages_content_immutable BEFORE UPDATE OF data,course_id,title,version_label,author_id,created_at ON packages BEGIN SELECT RAISE(ABORT,'Package content is immutable; create a new version'); END;
CREATE TRIGGER IF NOT EXISTS responses_content_immutable BEFORE UPDATE OF package_id,course_id,candidate_code,answer,answer_hash,source_type,transcription_confirmed,submitted_by,idempotency_key,request_hash,created_at ON responses BEGIN SELECT RAISE(ABORT,'Submitted content is immutable'); END;
CREATE TRIGGER IF NOT EXISTS results_no_update BEFORE UPDATE ON results BEGIN SELECT RAISE(ABORT,'Results are immutable'); END;
CREATE TRIGGER IF NOT EXISTS results_no_delete BEFORE DELETE ON results BEGIN SELECT RAISE(ABORT,'Results are immutable'); END;
CREATE TRIGGER IF NOT EXISTS reviews_no_update BEFORE UPDATE ON reviews BEGIN SELECT RAISE(ABORT,'Reviews are immutable'); END;
CREATE TRIGGER IF NOT EXISTS reviews_no_delete BEFORE DELETE ON reviews BEGIN SELECT RAISE(ABORT,'Reviews are immutable'); END;
CREATE TRIGGER IF NOT EXISTS decisions_no_update BEFORE UPDATE ON decisions BEGIN SELECT RAISE(ABORT,'Decisions are immutable'); END;
CREATE TRIGGER IF NOT EXISTS decisions_no_delete BEFORE DELETE ON decisions BEGIN SELECT RAISE(ABORT,'Decisions are immutable'); END;
CREATE TRIGGER IF NOT EXISTS audit_no_update BEFORE UPDATE ON audit BEGIN SELECT RAISE(ABORT,'Audit log is append-only'); END;
CREATE TRIGGER IF NOT EXISTS audit_no_delete BEFORE DELETE ON audit BEGIN SELECT RAISE(ABORT,'Audit log is append-only'); END;
CREATE TRIGGER IF NOT EXISTS responses_no_delete BEFORE DELETE ON responses BEGIN SELECT RAISE(ABORT,'Use withdrawal instead of deletion'); END;
CREATE TRIGGER IF NOT EXISTS packages_no_delete BEFORE DELETE ON packages BEGIN SELECT RAISE(ABORT,'Use archival instead of deletion'); END;

-- Additive integrity guards apply to newly created and already initialized v1
-- databases. They defend against accidental inconsistent SQL writes; anyone
-- controlling the database file can bypass triggers and is not a trust boundary.
CREATE TRIGGER IF NOT EXISTS package_approval_consistent BEFORE UPDATE OF status,approved_by,approved_at ON packages BEGIN
 SELECT CASE WHEN NEW.status='approved' AND (NEW.approved_by IS NULL OR NEW.approved_at IS NULL OR NEW.approved_by=NEW.author_id) THEN RAISE(ABORT,'Independent package approval is required') END;
 SELECT CASE WHEN OLD.status IN('approved','archived') AND (NEW.status='draft' OR NEW.approved_by IS NOT OLD.approved_by OR NEW.approved_at IS NOT OLD.approved_at) THEN RAISE(ABORT,'Approval provenance is immutable') END;
 SELECT CASE WHEN OLD.status='archived' AND NEW.status!='archived' THEN RAISE(ABORT,'Archived packages cannot be reopened') END;
END;
CREATE TRIGGER IF NOT EXISTS response_insert_consistent BEFORE INSERT ON responses BEGIN
 SELECT CASE WHEN NEW.course_id != (SELECT course_id FROM packages WHERE id=NEW.package_id) THEN RAISE(ABORT,'Response and package course must agree') END;
 SELECT CASE WHEN (SELECT status FROM packages WHERE id=NEW.package_id)!='approved' THEN RAISE(ABORT,'An approved package is required') END;
 SELECT CASE WHEN NEW.source_type NOT IN('typed','verified_transcription') OR NEW.transcription_confirmed NOT IN(0,1) OR (NEW.source_type='verified_transcription' AND NEW.transcription_confirmed!=1) THEN RAISE(ABORT,'Invalid answer source confirmation') END;
 SELECT CASE WHEN NEW.status!='submitted' OR NEW.revision!=1 OR NEW.cycle!=0 OR NEW.final_mark IS NOT NULL OR NEW.released_at IS NOT NULL THEN RAISE(ABORT,'Responses must begin as an unmarked submission') END;
END;
DROP TRIGGER IF EXISTS response_update_consistent;
CREATE TRIGGER IF NOT EXISTS response_update_consistent BEFORE UPDATE ON responses BEGIN
 SELECT CASE WHEN NEW.revision!=OLD.revision+1 THEN RAISE(ABORT,'Response revision must advance exactly once') END;
 SELECT CASE WHEN NEW.cycle!=OLD.cycle AND NOT(NEW.cycle=OLD.cycle+1 AND OLD.status='released' AND NEW.status='appeal_open') THEN RAISE(ABORT,'An appeal must advance the marking cycle') END;
 SELECT CASE WHEN NOT (
  (OLD.status='submitted' AND NEW.status IN('queued','awaiting_review','withdrawn')) OR
  (OLD.status='queued' AND NEW.status IN('running','withdrawn')) OR
  (OLD.status='queued' AND NEW.status='failed' AND EXISTS(SELECT 1 FROM jobs j WHERE j.response_id=OLD.id AND j.status='cancelled' AND j.id=(SELECT MAX(j2.id) FROM jobs j2 WHERE j2.response_id=OLD.id))) OR
  (OLD.status='running' AND NEW.status IN('awaiting_review','failed','withdrawn')) OR
  (OLD.status='failed' AND NEW.status IN('queued','awaiting_review','withdrawn')) OR
  (OLD.status='awaiting_review' AND NEW.status IN('awaiting_review','reviewed','withdrawn')) OR
  (OLD.status='reviewed' AND NEW.status IN('adjudicated','withdrawn')) OR
  (OLD.status='adjudicated' AND NEW.status='released') OR
  (OLD.status='released' AND NEW.status='appeal_open' AND NEW.cycle=OLD.cycle+1) OR
  (OLD.status='appeal_open' AND NEW.status IN('appeal_open','adjudicated'))
 ) THEN RAISE(ABORT,'Invalid response status transition') END;
 SELECT CASE WHEN NEW.status IN('adjudicated','released') AND NOT EXISTS(SELECT 1 FROM decisions d WHERE d.response_id=NEW.id AND d.cycle=NEW.cycle AND d.mark IS NEW.final_mark AND d.feedback=NEW.feedback) THEN RAISE(ABORT,'A matching current-cycle decision is required') END;
 SELECT CASE WHEN NEW.status NOT IN('adjudicated','released') AND NEW.final_mark IS NOT NULL THEN RAISE(ABORT,'Only adjudicated responses can have a final mark') END;
 SELECT CASE WHEN (NEW.status='released' AND NEW.released_at IS NULL) OR (NEW.status!='released' AND NEW.released_at IS NOT NULL) THEN RAISE(ABORT,'Release timestamp must agree with status') END;
END;
CREATE TRIGGER IF NOT EXISTS result_job_consistent BEFORE INSERT ON results BEGIN
 SELECT CASE WHEN NEW.response_id != (SELECT response_id FROM jobs WHERE id=NEW.job_id) THEN RAISE(ABORT,'Result must belong to its job response') END;
END;
CREATE TRIGGER IF NOT EXISTS review_cycle_consistent BEFORE INSERT ON reviews BEGIN
 SELECT CASE WHEN NOT EXISTS(SELECT 1 FROM responses r WHERE r.id=NEW.response_id AND r.cycle=NEW.cycle AND r.status IN('submitted','awaiting_review','failed','reviewed','appeal_open')) THEN RAISE(ABORT,'Review must belong to an open current cycle') END;
 SELECT CASE WHEN (SELECT COUNT(*) FROM reviews WHERE response_id=NEW.response_id AND cycle=NEW.cycle)>=2 THEN RAISE(ABORT,'Only two independent reviews are allowed per cycle') END;
 SELECT CASE WHEN NEW.mark<0 OR NEW.mark>(SELECT json_extract(p.data,'$.max_mark') FROM packages p JOIN responses r ON r.package_id=p.id WHERE r.id=NEW.response_id) THEN RAISE(ABORT,'Review mark is outside the rubric bounds') END;
END;
CREATE TRIGGER IF NOT EXISTS decision_cycle_consistent BEFORE INSERT ON decisions BEGIN
 SELECT CASE WHEN NOT EXISTS(SELECT 1 FROM responses r WHERE r.id=NEW.response_id AND r.cycle=NEW.cycle AND ((NEW.kind='adjudicate' AND r.status='reviewed' AND NEW.cycle=0) OR (NEW.kind='appeal' AND r.status='appeal_open' AND NEW.cycle>0))) THEN RAISE(ABORT,'Decision must belong to the open marking cycle') END;
 SELECT CASE WHEN (SELECT COUNT(*) FROM reviews WHERE response_id=NEW.response_id AND cycle=NEW.cycle)!=2 THEN RAISE(ABORT,'Two current-cycle reviews are required') END;
 SELECT CASE WHEN EXISTS(SELECT 1 FROM reviews WHERE response_id=NEW.response_id AND reviewer_id=NEW.actor_id) THEN RAISE(ABORT,'Decision actor cannot have reviewed this response') END;
 SELECT CASE WHEN NEW.mark<0 OR NEW.mark>(SELECT json_extract(p.data,'$.max_mark') FROM packages p JOIN responses r ON r.package_id=p.id WHERE r.id=NEW.response_id) THEN RAISE(ABORT,'Decision mark is outside the rubric bounds') END;
END;

CREATE TRIGGER IF NOT EXISTS replacement_consistent BEFORE INSERT ON response_replacements BEGIN
 SELECT CASE WHEN NOT EXISTS(SELECT 1 FROM responses old JOIN responses new ON new.id=NEW.replacement_id WHERE old.id=NEW.original_id AND old.status='withdrawn' AND new.status='submitted' AND old.package_id=new.package_id AND old.candidate_code=new.candidate_code) THEN RAISE(ABORT,'Replacement must preserve the withdrawn candidate and package') END;
END;
CREATE TRIGGER IF NOT EXISTS replacements_no_update BEFORE UPDATE ON response_replacements BEGIN SELECT RAISE(ABORT,'Replacement links are immutable'); END;
CREATE TRIGGER IF NOT EXISTS replacements_no_delete BEFORE DELETE ON response_replacements BEGIN SELECT RAISE(ABORT,'Replacement links are immutable'); END;

CREATE TABLE IF NOT EXISTS package_review_events(
 id INTEGER PRIMARY KEY,package_id INTEGER UNIQUE NOT NULL REFERENCES packages(id),actor_id INTEGER NOT NULL REFERENCES users(id),
 outcome TEXT NOT NULL CHECK(outcome IN('approved','rejected')),reason TEXT NOT NULL,created_at TEXT NOT NULL);
CREATE TRIGGER IF NOT EXISTS package_review_no_update BEFORE UPDATE ON package_review_events BEGIN SELECT RAISE(ABORT,'Package review is immutable'); END;
CREATE TRIGGER IF NOT EXISTS package_review_no_delete BEFORE DELETE ON package_review_events BEGIN SELECT RAISE(ABORT,'Package review is retained'); END;
CREATE TRIGGER IF NOT EXISTS package_review_consistent BEFORE INSERT ON package_review_events BEGIN
 SELECT CASE WHEN NOT EXISTS(SELECT 1 FROM packages p WHERE p.id=NEW.package_id AND p.author_id!=NEW.actor_id AND
 ((NEW.outcome='approved' AND p.status='approved' AND p.approved_by=NEW.actor_id) OR
 (NEW.outcome='rejected' AND p.status='archived' AND p.approved_by IS NULL))) THEN RAISE(ABORT,'Package review must match an independent decision') END;
END;

-- Academic plans are immutable versions; approvals are separate append-only records.
CREATE TABLE IF NOT EXISTS academic_plans(
 id INTEGER PRIMARY KEY,course_id INTEGER NOT NULL REFERENCES courses(id),
 kind TEXT NOT NULL CHECK(kind IN('grading','exam','course','semester')),title TEXT NOT NULL,
 version_label TEXT NOT NULL,config TEXT NOT NULL CHECK(json_valid(config)),
 revision INTEGER NOT NULL DEFAULT 1 CHECK(revision=1),author_id INTEGER NOT NULL REFERENCES users(id),created_at TEXT NOT NULL,
 UNIQUE(course_id,kind,title,version_label));
CREATE TABLE IF NOT EXISTS academic_plan_approvals(
 plan_id INTEGER PRIMARY KEY REFERENCES academic_plans(id),approved_by INTEGER NOT NULL REFERENCES users(id),approved_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS academic_roster(
 id INTEGER PRIMARY KEY,plan_id INTEGER NOT NULL REFERENCES academic_plans(id),candidate_code TEXT NOT NULL,
 status TEXT NOT NULL CHECK(status IN('present','absent','exempt')),reason TEXT NOT NULL,
 revision INTEGER NOT NULL CHECK(revision>0),author_id INTEGER NOT NULL REFERENCES users(id),created_at TEXT NOT NULL,
 UNIQUE(plan_id,candidate_code,revision));
CREATE TABLE IF NOT EXISTS academic_roster_approvals(
 roster_id INTEGER PRIMARY KEY REFERENCES academic_roster(id),approved_by INTEGER NOT NULL REFERENCES users(id),approved_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS academic_questions(
 id INTEGER PRIMARY KEY,plan_id INTEGER NOT NULL REFERENCES academic_plans(id),candidate_code TEXT NOT NULL,question_id TEXT NOT NULL,
 status TEXT NOT NULL CHECK(status IN('not_attempted','clear')),reason TEXT NOT NULL,
 revision INTEGER NOT NULL CHECK(revision>0),author_id INTEGER NOT NULL REFERENCES users(id),created_at TEXT NOT NULL,
 UNIQUE(plan_id,candidate_code,question_id,revision));
CREATE TABLE IF NOT EXISTS academic_question_approvals(
 entry_id INTEGER PRIMARY KEY REFERENCES academic_questions(id),approved_by INTEGER NOT NULL REFERENCES users(id),approved_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS academic_roster_latest ON academic_roster(plan_id,candidate_code,revision DESC);
CREATE INDEX IF NOT EXISTS academic_question_latest ON academic_questions(plan_id,candidate_code,question_id,revision DESC);
CREATE TRIGGER IF NOT EXISTS academic_plans_no_update BEFORE UPDATE ON academic_plans BEGIN SELECT RAISE(ABORT,'Create a new academic plan version'); END;
CREATE TRIGGER IF NOT EXISTS academic_plans_no_delete BEFORE DELETE ON academic_plans BEGIN SELECT RAISE(ABORT,'Academic plans are retained'); END;
CREATE TRIGGER IF NOT EXISTS academic_plan_approval_guard BEFORE INSERT ON academic_plan_approvals BEGIN
 SELECT CASE WHEN NEW.approved_by=(SELECT author_id FROM academic_plans WHERE id=NEW.plan_id) THEN RAISE(ABORT,'Independent plan approval required') END;
END;
CREATE TRIGGER IF NOT EXISTS academic_roster_approval_guard BEFORE INSERT ON academic_roster_approvals BEGIN
 SELECT CASE WHEN NEW.approved_by=(SELECT author_id FROM academic_roster WHERE id=NEW.roster_id) THEN RAISE(ABORT,'Independent roster approval required') END;
 SELECT CASE WHEN EXISTS(SELECT 1 FROM academic_roster old JOIN academic_roster newer ON newer.plan_id=old.plan_id AND newer.candidate_code=old.candidate_code AND newer.revision>old.revision WHERE old.id=NEW.roster_id) THEN RAISE(ABORT,'Stale roster revision') END;
END;
CREATE TRIGGER IF NOT EXISTS academic_question_approval_guard BEFORE INSERT ON academic_question_approvals BEGIN
 SELECT CASE WHEN NEW.approved_by=(SELECT author_id FROM academic_questions WHERE id=NEW.entry_id) THEN RAISE(ABORT,'Independent question approval required') END;
 SELECT CASE WHEN EXISTS(SELECT 1 FROM academic_questions old JOIN academic_questions newer ON newer.plan_id=old.plan_id AND newer.candidate_code=old.candidate_code AND newer.question_id=old.question_id AND newer.revision>old.revision WHERE old.id=NEW.entry_id) THEN RAISE(ABORT,'Stale question revision') END;
END;
CREATE TRIGGER IF NOT EXISTS academic_roster_no_update BEFORE UPDATE ON academic_roster BEGIN SELECT RAISE(ABORT,'Roster history is append-only'); END;
CREATE TRIGGER IF NOT EXISTS academic_roster_no_delete BEFORE DELETE ON academic_roster BEGIN SELECT RAISE(ABORT,'Roster history is retained'); END;
CREATE TRIGGER IF NOT EXISTS academic_questions_no_update BEFORE UPDATE ON academic_questions BEGIN SELECT RAISE(ABORT,'Question history is append-only'); END;
CREATE TRIGGER IF NOT EXISTS academic_questions_no_delete BEFORE DELETE ON academic_questions BEGIN SELECT RAISE(ABORT,'Question history is retained'); END;
CREATE TRIGGER IF NOT EXISTS academic_plan_approvals_no_update BEFORE UPDATE ON academic_plan_approvals BEGIN SELECT RAISE(ABORT,'Approval is immutable'); END;
CREATE TRIGGER IF NOT EXISTS academic_plan_approvals_no_delete BEFORE DELETE ON academic_plan_approvals BEGIN SELECT RAISE(ABORT,'Approval is retained'); END;
CREATE TRIGGER IF NOT EXISTS academic_roster_approvals_no_update BEFORE UPDATE ON academic_roster_approvals BEGIN SELECT RAISE(ABORT,'Approval is immutable'); END;
CREATE TRIGGER IF NOT EXISTS academic_roster_approvals_no_delete BEFORE DELETE ON academic_roster_approvals BEGIN SELECT RAISE(ABORT,'Approval is retained'); END;
CREATE TRIGGER IF NOT EXISTS academic_question_approvals_no_update BEFORE UPDATE ON academic_question_approvals BEGIN SELECT RAISE(ABORT,'Approval is immutable'); END;
CREATE TRIGGER IF NOT EXISTS academic_question_approvals_no_delete BEFORE DELETE ON academic_question_approvals BEGIN SELECT RAISE(ABORT,'Approval is retained'); END;
CREATE TRIGGER IF NOT EXISTS academic_roster_insert_guard BEFORE INSERT ON academic_roster BEGIN
 SELECT CASE WHEN NOT EXISTS(SELECT 1 FROM academic_plans p JOIN academic_plan_approvals a ON a.plan_id=p.id WHERE p.id=NEW.plan_id AND p.kind='exam') THEN RAISE(ABORT,'An approved exam plan is required') END;
 SELECT CASE WHEN NEW.revision!=COALESCE((SELECT MAX(revision) FROM academic_roster WHERE plan_id=NEW.plan_id AND candidate_code=NEW.candidate_code),0)+1 THEN RAISE(ABORT,'Roster revision must advance exactly once') END;
END;
CREATE TRIGGER IF NOT EXISTS academic_question_insert_guard BEFORE INSERT ON academic_questions BEGIN
 SELECT CASE WHEN NOT EXISTS(SELECT 1 FROM academic_plans p JOIN academic_plan_approvals a ON a.plan_id=p.id WHERE p.id=NEW.plan_id AND p.kind='exam') THEN RAISE(ABORT,'An approved exam plan is required') END;
 SELECT CASE WHEN NEW.revision!=COALESCE((SELECT MAX(revision) FROM academic_questions WHERE plan_id=NEW.plan_id AND candidate_code=NEW.candidate_code AND question_id=NEW.question_id),0)+1 THEN RAISE(ABORT,'Question revision must advance exactly once') END;
 SELECT CASE WHEN NOT EXISTS(SELECT 1 FROM academic_roster WHERE plan_id=NEW.plan_id AND candidate_code=NEW.candidate_code) THEN RAISE(ABORT,'An exam roster entry is required') END;
 SELECT CASE WHEN NOT EXISTS(SELECT 1 FROM academic_plans p,json_each(p.config,'$.groups') g,json_each(g.value,'$.questions') q WHERE p.id=NEW.plan_id AND json_extract(q.value,'$.id')=NEW.question_id) THEN RAISE(ABORT,'Unknown exam question') END;
END;

-- Additive v1.3: retain v1.2 plan rows and CHECK constraints without rebuilding history.
-- IDs share a namespace, allocated under BEGIN IMMEDIATE across both plan tables.
CREATE TABLE IF NOT EXISTS academic_governed_plans(
 id INTEGER PRIMARY KEY,course_id INTEGER NOT NULL REFERENCES courses(id),
 kind TEXT NOT NULL CHECK(kind IN('outcomes','cumulative')),title TEXT NOT NULL,
 version_label TEXT NOT NULL,config TEXT NOT NULL CHECK(json_valid(config)),
 revision INTEGER NOT NULL DEFAULT 1 CHECK(revision=1),author_id INTEGER NOT NULL REFERENCES users(id),created_at TEXT NOT NULL,
 UNIQUE(course_id,kind,title,version_label));
CREATE TABLE IF NOT EXISTS academic_governed_approvals(
 plan_id INTEGER PRIMARY KEY REFERENCES academic_governed_plans(id),approved_by INTEGER NOT NULL REFERENCES users(id),approved_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS academic_surveys(
 id INTEGER PRIMARY KEY,plan_id INTEGER NOT NULL REFERENCES academic_governed_plans(id),outcome_id TEXT NOT NULL,
 population_count INTEGER NOT NULL CHECK(typeof(population_count)='integer' AND population_count>=0),
 respondent_count INTEGER NOT NULL CHECK(typeof(respondent_count)='integer' AND respondent_count>=0 AND respondent_count<=population_count),
 attained_count INTEGER NOT NULL CHECK(typeof(attained_count)='integer' AND attained_count>=0 AND attained_count<=respondent_count),
 reason TEXT NOT NULL,evidence_reference TEXT NOT NULL,revision INTEGER NOT NULL CHECK(revision>0),
 author_id INTEGER NOT NULL REFERENCES users(id),created_at TEXT NOT NULL,
 UNIQUE(plan_id,outcome_id,revision));
CREATE TABLE IF NOT EXISTS academic_survey_approvals(
 survey_id INTEGER PRIMARY KEY REFERENCES academic_surveys(id),approved_by INTEGER NOT NULL REFERENCES users(id),approved_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS academic_survey_latest ON academic_surveys(plan_id,outcome_id,revision DESC);
CREATE TRIGGER IF NOT EXISTS academic_legacy_id_guard AFTER INSERT ON academic_plans BEGIN
 SELECT CASE WHEN EXISTS(SELECT 1 FROM academic_governed_plans WHERE id=NEW.id) THEN RAISE(ABORT,'Academic plan id already exists') END;
END;
CREATE TRIGGER IF NOT EXISTS academic_governed_id_guard AFTER INSERT ON academic_governed_plans BEGIN
 SELECT CASE WHEN EXISTS(SELECT 1 FROM academic_plans WHERE id=NEW.id) THEN RAISE(ABORT,'Academic plan id already exists') END;
END;
CREATE TRIGGER IF NOT EXISTS academic_governed_no_update BEFORE UPDATE ON academic_governed_plans BEGIN SELECT RAISE(ABORT,'Create a new governed plan version'); END;
CREATE TRIGGER IF NOT EXISTS academic_governed_no_delete BEFORE DELETE ON academic_governed_plans BEGIN SELECT RAISE(ABORT,'Governed plans are retained'); END;
CREATE TRIGGER IF NOT EXISTS academic_governed_approval_guard BEFORE INSERT ON academic_governed_approvals BEGIN
 SELECT CASE WHEN NEW.approved_by=(SELECT author_id FROM academic_governed_plans WHERE id=NEW.plan_id) THEN RAISE(ABORT,'Independent plan approval required') END;
END;
CREATE TRIGGER IF NOT EXISTS academic_governed_approvals_no_update BEFORE UPDATE ON academic_governed_approvals BEGIN SELECT RAISE(ABORT,'Approval is immutable'); END;
CREATE TRIGGER IF NOT EXISTS academic_governed_approvals_no_delete BEFORE DELETE ON academic_governed_approvals BEGIN SELECT RAISE(ABORT,'Approval is retained'); END;
CREATE TRIGGER IF NOT EXISTS academic_survey_no_update BEFORE UPDATE ON academic_surveys BEGIN SELECT RAISE(ABORT,'Survey history is append-only'); END;
CREATE TRIGGER IF NOT EXISTS academic_survey_no_delete BEFORE DELETE ON academic_surveys BEGIN SELECT RAISE(ABORT,'Survey history is retained'); END;
CREATE TRIGGER IF NOT EXISTS academic_survey_insert_guard BEFORE INSERT ON academic_surveys BEGIN
 SELECT CASE WHEN NOT EXISTS(SELECT 1 FROM academic_governed_plans p JOIN academic_governed_approvals a ON a.plan_id=p.id WHERE p.id=NEW.plan_id AND p.kind='outcomes') THEN RAISE(ABORT,'An approved outcomes plan is required') END;
 SELECT CASE WHEN NEW.revision!=COALESCE((SELECT MAX(revision) FROM academic_surveys WHERE plan_id=NEW.plan_id AND outcome_id=NEW.outcome_id),0)+1 THEN RAISE(ABORT,'Survey revision must advance exactly once') END;
 SELECT CASE WHEN NOT EXISTS(SELECT 1 FROM academic_governed_plans p,json_each(p.config,'$.outcomes') o WHERE p.id=NEW.plan_id AND json_extract(o.value,'$.id')=NEW.outcome_id) THEN RAISE(ABORT,'Unknown outcome') END;
END;
CREATE TRIGGER IF NOT EXISTS academic_survey_approval_guard BEFORE INSERT ON academic_survey_approvals BEGIN
 SELECT CASE WHEN NEW.approved_by=(SELECT author_id FROM academic_surveys WHERE id=NEW.survey_id) THEN RAISE(ABORT,'Independent survey approval required') END;
 SELECT CASE WHEN EXISTS(SELECT 1 FROM academic_surveys old JOIN academic_surveys newer ON newer.plan_id=old.plan_id AND newer.outcome_id=old.outcome_id AND newer.revision>old.revision WHERE old.id=NEW.survey_id) THEN RAISE(ABORT,'Stale survey revision') END;
END;
CREATE TRIGGER IF NOT EXISTS academic_survey_approvals_no_update BEFORE UPDATE ON academic_survey_approvals BEGIN SELECT RAISE(ABORT,'Approval is immutable'); END;
CREATE TRIGGER IF NOT EXISTS academic_survey_approvals_no_delete BEFORE DELETE ON academic_survey_approvals BEGIN SELECT RAISE(ABORT,'Approval is retained'); END;

-- Originals and every transcription revision are retained inside database backups.
CREATE TABLE IF NOT EXISTS ingestion_documents (
 id INTEGER PRIMARY KEY, course_id INTEGER NOT NULL REFERENCES courses(id),
 package_id INTEGER NOT NULL REFERENCES packages(id), candidate_code TEXT NOT NULL,
 filename TEXT NOT NULL, mime_type TEXT NOT NULL CHECK(mime_type IN ('image/png','image/jpeg','application/pdf')),
 kind TEXT NOT NULL CHECK(kind IN ('text','diagram','mixed')),
 original BLOB NOT NULL CHECK(length(original)>0 AND length(original)<=8388608),
 sha256 TEXT NOT NULL CHECK(length(sha256)=64), page_count INTEGER NOT NULL CHECK(page_count BETWEEN 1 AND 10),
 uploaded_by INTEGER NOT NULL REFERENCES users(id), idempotency_key TEXT NOT NULL, request_hash TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'draft' CHECK(status IN ('draft','verified')),
 revision INTEGER NOT NULL DEFAULT 1 CHECK(revision>0), created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
 UNIQUE(uploaded_by,idempotency_key)
);
CREATE TABLE IF NOT EXISTS ingestion_pages (
 document_id INTEGER NOT NULL REFERENCES ingestion_documents(id), page_number INTEGER NOT NULL CHECK(page_number BETWEEN 1 AND 10),
 png BLOB NOT NULL, sha256 TEXT NOT NULL CHECK(length(sha256)=64), width INTEGER NOT NULL CHECK(width>0), height INTEGER NOT NULL CHECK(height>0),
 PRIMARY KEY(document_id,page_number), CHECK(width*height<=16000000)
);
CREATE TABLE IF NOT EXISTS ingestion_drafts (
 id INTEGER PRIMARY KEY, document_id INTEGER NOT NULL REFERENCES ingestion_documents(id), revision INTEGER NOT NULL,
 text TEXT NOT NULL CHECK(length(text)<=20000), sha256 TEXT NOT NULL, source TEXT NOT NULL CHECK(source IN ('manual','ocr')),
 actor_id INTEGER NOT NULL REFERENCES users(id), created_at TEXT NOT NULL, UNIQUE(document_id,revision)
);
CREATE TABLE IF NOT EXISTS ingestion_ocr_runs (
 id INTEGER PRIMARY KEY, document_id INTEGER NOT NULL REFERENCES ingestion_documents(id), document_revision INTEGER NOT NULL,
 engine TEXT NOT NULL, language TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('succeeded','failed')),
 mean_confidence REAL CHECK(mean_confidence IS NULL OR mean_confidence BETWEEN 0 AND 100),
 word_count INTEGER NOT NULL CHECK(word_count>=0), text_sha256 TEXT, pages_json TEXT NOT NULL,
 error TEXT, actor_id INTEGER NOT NULL REFERENCES users(id), created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS ingestion_verifications (
 document_id INTEGER PRIMARY KEY REFERENCES ingestion_documents(id), response_id INTEGER NOT NULL UNIQUE REFERENCES responses(id),
 draft_id INTEGER NOT NULL REFERENCES ingestion_drafts(id), verified_by INTEGER NOT NULL REFERENCES users(id),
 statement TEXT NOT NULL, created_at TEXT NOT NULL, request_hash TEXT NOT NULL CHECK(length(request_hash)=64)
);
CREATE INDEX IF NOT EXISTS ingestion_course_idx ON ingestion_documents(course_id,id);
CREATE TRIGGER IF NOT EXISTS ingestion_documents_no_delete BEFORE DELETE ON ingestion_documents BEGIN SELECT RAISE(ABORT,'Original documents are immutable'); END;
CREATE TRIGGER IF NOT EXISTS ingestion_documents_identity BEFORE UPDATE ON ingestion_documents
WHEN NEW.course_id!=OLD.course_id OR NEW.package_id!=OLD.package_id OR NEW.candidate_code!=OLD.candidate_code OR NEW.filename!=OLD.filename OR NEW.mime_type!=OLD.mime_type OR NEW.kind!=OLD.kind OR NEW.original!=OLD.original OR NEW.sha256!=OLD.sha256 OR NEW.page_count!=OLD.page_count OR NEW.uploaded_by!=OLD.uploaded_by OR NEW.idempotency_key!=OLD.idempotency_key OR NEW.request_hash!=OLD.request_hash OR NEW.created_at!=OLD.created_at OR OLD.status='verified' OR NEW.revision!=OLD.revision+1
BEGIN SELECT RAISE(ABORT,'Original identity and verified documents are immutable'); END;
CREATE TRIGGER IF NOT EXISTS ingestion_pages_no_update BEFORE UPDATE ON ingestion_pages BEGIN SELECT RAISE(ABORT,'Pages are immutable'); END;
CREATE TRIGGER IF NOT EXISTS ingestion_pages_no_delete BEFORE DELETE ON ingestion_pages BEGIN SELECT RAISE(ABORT,'Pages are immutable'); END;
CREATE TRIGGER IF NOT EXISTS ingestion_drafts_no_update BEFORE UPDATE ON ingestion_drafts BEGIN SELECT RAISE(ABORT,'Draft history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS ingestion_drafts_no_delete BEFORE DELETE ON ingestion_drafts BEGIN SELECT RAISE(ABORT,'Draft history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS ingestion_ocr_no_update BEFORE UPDATE ON ingestion_ocr_runs BEGIN SELECT RAISE(ABORT,'OCR provenance is immutable'); END;
CREATE TRIGGER IF NOT EXISTS ingestion_ocr_no_delete BEFORE DELETE ON ingestion_ocr_runs BEGIN SELECT RAISE(ABORT,'OCR provenance is immutable'); END;
CREATE TRIGGER IF NOT EXISTS ingestion_verify_no_update BEFORE UPDATE ON ingestion_verifications BEGIN SELECT RAISE(ABORT,'Verification is immutable'); END;
CREATE TRIGGER IF NOT EXISTS ingestion_verify_no_delete BEFORE DELETE ON ingestion_verifications BEGIN SELECT RAISE(ABORT,'Verification is immutable'); END;
CREATE TRIGGER IF NOT EXISTS ingestion_verified_link BEFORE UPDATE OF status ON ingestion_documents WHEN NEW.status='verified' AND NOT EXISTS(SELECT 1 FROM ingestion_verifications WHERE document_id=NEW.id) BEGIN SELECT RAISE(ABORT,'Verification link required'); END;
CREATE TRIGGER IF NOT EXISTS ingestion_verify_consistency BEFORE INSERT ON ingestion_verifications
WHEN NOT EXISTS(SELECT 1 FROM ingestion_documents d JOIN ingestion_drafts f ON f.document_id=d.id JOIN responses r ON r.package_id=d.package_id AND r.candidate_code=d.candidate_code WHERE d.id=NEW.document_id AND f.id=NEW.draft_id AND r.id=NEW.response_id AND d.status='draft' AND r.answer=f.text AND r.answer_hash=f.sha256 AND r.source_type='verified_transcription' AND r.transcription_confirmed=1)
BEGIN SELECT RAISE(ABORT,'Verification must link the original to its exact verified response'); END;
CREATE TRIGGER IF NOT EXISTS ingestion_pages_insert_guard BEFORE INSERT ON ingestion_pages WHEN NOT EXISTS(SELECT 1 FROM ingestion_documents WHERE id=NEW.document_id AND status='draft' AND NEW.page_number<=page_count) BEGIN SELECT RAISE(ABORT,'Invalid original page'); END;
CREATE TRIGGER IF NOT EXISTS ingestion_drafts_insert_guard BEFORE INSERT ON ingestion_drafts WHEN NOT EXISTS(SELECT 1 FROM ingestion_documents WHERE id=NEW.document_id AND status='draft' AND NEW.revision=revision+1) BEGIN SELECT RAISE(ABORT,'Invalid transcription revision'); END;

-- Candidate access and manually controlled export integrations; all data local.
CREATE TABLE IF NOT EXISTS candidate_tokens(
 id INTEGER PRIMARY KEY,course_id INTEGER NOT NULL REFERENCES courses(id),candidate_code TEXT NOT NULL,
 token_hash TEXT UNIQUE NOT NULL,issued_by INTEGER NOT NULL REFERENCES users(id),created_at TEXT NOT NULL,
 expires_at REAL NOT NULL,revoked_at TEXT,revoked_by INTEGER REFERENCES users(id),revoke_reason TEXT);
CREATE INDEX IF NOT EXISTS candidate_token_scope ON candidate_tokens(course_id,candidate_code);
CREATE TABLE IF NOT EXISTS candidate_requests(
 id INTEGER PRIMARY KEY,course_id INTEGER NOT NULL REFERENCES courses(id),candidate_code TEXT NOT NULL,
 response_id INTEGER NOT NULL REFERENCES responses(id),cycle INTEGER NOT NULL,source_released_at TEXT NOT NULL,
 reason TEXT NOT NULL,token_id INTEGER NOT NULL REFERENCES candidate_tokens(id),idempotency_key TEXT NOT NULL,
 request_hash TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN('pending','accepted','rejected')),
 decision_reason TEXT,decided_by INTEGER REFERENCES users(id),decided_at TEXT,appeal_id INTEGER REFERENCES appeals(id),created_at TEXT NOT NULL,
 UNIQUE(course_id,candidate_code,idempotency_key),UNIQUE(response_id,cycle));
CREATE TABLE IF NOT EXISTS release_export_batches(
 id INTEGER PRIMARY KEY,course_id INTEGER NOT NULL REFERENCES courses(id),package_id INTEGER REFERENCES packages(id),
 format TEXT NOT NULL CHECK(format IN('csv','json')),destination TEXT NOT NULL,content TEXT NOT NULL,
 content_sha256 TEXT NOT NULL,manifest TEXT NOT NULL,row_count INTEGER NOT NULL CHECK(row_count>0),
 created_by INTEGER NOT NULL REFERENCES users(id),created_at TEXT NOT NULL,idempotency_key TEXT NOT NULL,request_hash TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN('pending','failed','acknowledged')),
 UNIQUE(created_by,idempotency_key));
CREATE TABLE IF NOT EXISTS release_export_events(
 id INTEGER PRIMARY KEY,batch_id INTEGER NOT NULL REFERENCES release_export_batches(id),actor_id INTEGER NOT NULL REFERENCES users(id),
 action TEXT NOT NULL CHECK(action IN('created','failed','retry','acknowledged')),reason TEXT NOT NULL,receipt TEXT NOT NULL DEFAULT '',
 idempotency_key TEXT NOT NULL,request_hash TEXT NOT NULL,created_at TEXT NOT NULL,UNIQUE(batch_id,idempotency_key));
CREATE TABLE IF NOT EXISTS integration_notifications(
 id INTEGER PRIMARY KEY,course_id INTEGER NOT NULL REFERENCES courses(id),candidate_code TEXT,
 audience TEXT NOT NULL CHECK(audience IN('staff','candidate')),kind TEXT NOT NULL,entity_id INTEGER NOT NULL,
 message TEXT NOT NULL,created_at TEXT NOT NULL,CHECK((audience='candidate' AND candidate_code IS NOT NULL) OR audience='staff'));
CREATE TABLE IF NOT EXISTS integration_notification_reads(
 notification_id INTEGER NOT NULL REFERENCES integration_notifications(id),reader_key TEXT NOT NULL,read_at TEXT NOT NULL,
 PRIMARY KEY(notification_id,reader_key));
CREATE TRIGGER IF NOT EXISTS candidate_token_content_immutable BEFORE UPDATE OF course_id,candidate_code,token_hash,issued_by,created_at,expires_at ON candidate_tokens BEGIN SELECT RAISE(ABORT,'Candidate token scope is immutable'); END;
CREATE TRIGGER IF NOT EXISTS candidate_token_no_delete BEFORE DELETE ON candidate_tokens BEGIN SELECT RAISE(ABORT,'Revoke candidate tokens instead of deleting'); END;
CREATE TRIGGER IF NOT EXISTS candidate_token_revocation_final BEFORE UPDATE ON candidate_tokens WHEN OLD.revoked_at IS NOT NULL BEGIN SELECT RAISE(ABORT,'Revocation is final'); END;
CREATE TRIGGER IF NOT EXISTS candidate_request_content_immutable BEFORE UPDATE OF course_id,candidate_code,response_id,cycle,source_released_at,reason,token_id,idempotency_key,request_hash,created_at ON candidate_requests BEGIN SELECT RAISE(ABORT,'Candidate appeal request is immutable'); END;
CREATE TRIGGER IF NOT EXISTS candidate_request_decision_final BEFORE UPDATE ON candidate_requests WHEN OLD.status!='pending' BEGIN SELECT RAISE(ABORT,'Candidate appeal decision is final'); END;
CREATE TRIGGER IF NOT EXISTS candidate_request_no_delete BEFORE DELETE ON candidate_requests BEGIN SELECT RAISE(ABORT,'Candidate requests are retained'); END;
CREATE TRIGGER IF NOT EXISTS candidate_request_consistent BEFORE INSERT ON candidate_requests BEGIN
 SELECT CASE WHEN NOT EXISTS(SELECT 1 FROM responses r WHERE r.id=NEW.response_id AND r.course_id=NEW.course_id AND r.candidate_code=NEW.candidate_code AND r.status='released' AND r.cycle=NEW.cycle AND r.released_at=NEW.source_released_at) THEN RAISE(ABORT,'Candidate request must reference a current release') END;
END;
CREATE TRIGGER IF NOT EXISTS export_batch_immutable BEFORE UPDATE OF course_id,package_id,format,destination,content,content_sha256,manifest,row_count,created_by,created_at,idempotency_key,request_hash ON release_export_batches BEGIN SELECT RAISE(ABORT,'Export snapshots are immutable'); END;
CREATE TRIGGER IF NOT EXISTS export_batch_no_delete BEFORE DELETE ON release_export_batches BEGIN SELECT RAISE(ABORT,'Export snapshots are retained'); END;
CREATE TRIGGER IF NOT EXISTS export_status_transition BEFORE UPDATE OF status ON release_export_batches BEGIN
 SELECT CASE WHEN NOT((OLD.status='pending' AND NEW.status IN('failed','acknowledged')) OR (OLD.status='failed' AND NEW.status='pending')) THEN RAISE(ABORT,'Invalid export status transition') END;
END;
CREATE TRIGGER IF NOT EXISTS export_event_no_update BEFORE UPDATE ON release_export_events BEGIN SELECT RAISE(ABORT,'Export events are immutable'); END;
CREATE TRIGGER IF NOT EXISTS export_event_no_delete BEFORE DELETE ON release_export_events BEGIN SELECT RAISE(ABORT,'Export events are immutable'); END;
CREATE TRIGGER IF NOT EXISTS notification_no_update BEFORE UPDATE ON integration_notifications BEGIN SELECT RAISE(ABORT,'Notifications are immutable'); END;
CREATE TRIGGER IF NOT EXISTS notification_no_delete BEFORE DELETE ON integration_notifications BEGIN SELECT RAISE(ABORT,'Notifications are retained'); END;
CREATE TRIGGER IF NOT EXISTS notification_read_no_update BEFORE UPDATE ON integration_notification_reads BEGIN SELECT RAISE(ABORT,'Read receipts are immutable'); END;
CREATE TRIGGER IF NOT EXISTS notification_read_no_delete BEFORE DELETE ON integration_notification_reads BEGIN SELECT RAISE(ABORT,'Read receipts are retained'); END;

CREATE TABLE IF NOT EXISTS mfa_credentials(
 user_id INTEGER PRIMARY KEY REFERENCES users(id),secret_ciphertext TEXT NOT NULL,
 enabled INTEGER NOT NULL DEFAULT 0 CHECK(enabled IN(0,1)),expires_at REAL NOT NULL,
 last_step INTEGER NOT NULL DEFAULT -1,failures INTEGER NOT NULL DEFAULT 0,
 locked_until REAL NOT NULL DEFAULT 0,created_at TEXT NOT NULL);

-- Assignment and issue histories are append-only. Current rows are projections.
CREATE TABLE IF NOT EXISTS workflow_policy_events(
 id INTEGER PRIMARY KEY,course_id INTEGER NOT NULL REFERENCES courses(id),version INTEGER NOT NULL CHECK(version>0),
 required INTEGER NOT NULL CHECK(required IN(0,1)),reason TEXT NOT NULL,actor_id INTEGER NOT NULL REFERENCES users(id),created_at TEXT NOT NULL,
 UNIQUE(course_id,version));
CREATE TABLE IF NOT EXISTS workflow_policy_approvals(
 policy_id INTEGER PRIMARY KEY REFERENCES workflow_policy_events(id),approved_by INTEGER NOT NULL REFERENCES users(id),approved_at TEXT NOT NULL);
CREATE TRIGGER IF NOT EXISTS workflow_policy_approval_no_update BEFORE UPDATE ON workflow_policy_approvals BEGIN SELECT RAISE(ABORT,'Workflow policy approvals are immutable'); END;
CREATE TRIGGER IF NOT EXISTS workflow_policy_approval_no_delete BEFORE DELETE ON workflow_policy_approvals BEGIN SELECT RAISE(ABORT,'Workflow policy approvals are retained'); END;
CREATE TRIGGER IF NOT EXISTS workflow_policy_approval_independent BEFORE INSERT ON workflow_policy_approvals BEGIN
 SELECT CASE WHEN NEW.approved_by=(SELECT actor_id FROM workflow_policy_events WHERE id=NEW.policy_id) THEN RAISE(ABORT,'Independent policy approval required') END;
END;
CREATE TABLE IF NOT EXISTS workflow_assignment_events(
 id INTEGER PRIMARY KEY,response_id INTEGER NOT NULL REFERENCES responses(id),course_id INTEGER NOT NULL REFERENCES courses(id),cycle INTEGER NOT NULL CHECK(cycle>=0),
 slot TEXT NOT NULL CHECK(slot IN('review1','review2','moderator','release')),user_id INTEGER REFERENCES users(id),due_at TEXT,
 version INTEGER NOT NULL CHECK(version>0),reason TEXT NOT NULL,assigned_by INTEGER NOT NULL REFERENCES users(id),created_at TEXT NOT NULL,
 UNIQUE(response_id,cycle,slot,version));
CREATE TABLE IF NOT EXISTS workflow_conflicts(
 id INTEGER PRIMARY KEY,response_id INTEGER NOT NULL REFERENCES responses(id),course_id INTEGER NOT NULL REFERENCES courses(id),
 user_id INTEGER NOT NULL REFERENCES users(id),reason TEXT NOT NULL,created_at TEXT NOT NULL,UNIQUE(response_id,user_id));
CREATE TABLE IF NOT EXISTS workflow_issues(
 id INTEGER PRIMARY KEY,package_id INTEGER NOT NULL REFERENCES packages(id),response_id INTEGER REFERENCES responses(id),course_id INTEGER NOT NULL REFERENCES courses(id),
 title TEXT NOT NULL,reason TEXT NOT NULL,opened_by INTEGER NOT NULL REFERENCES users(id),created_at TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'open' CHECK(status IN('open','dismissed','corrected')),version INTEGER NOT NULL DEFAULT 1 CHECK(version IN(1,2)),
 resolution_reason TEXT,replacement_package_id INTEGER REFERENCES packages(id),resolved_by INTEGER REFERENCES users(id),resolved_at TEXT,
 CHECK((status='open' AND version=1 AND resolved_by IS NULL AND resolved_at IS NULL AND resolution_reason IS NULL AND replacement_package_id IS NULL) OR
 (status IN('dismissed','corrected') AND version=2 AND resolved_by IS NOT NULL AND resolved_by!=opened_by AND resolved_at IS NOT NULL AND resolution_reason IS NOT NULL AND
 ((status='dismissed' AND replacement_package_id IS NULL) OR (status='corrected' AND replacement_package_id IS NOT NULL AND replacement_package_id!=package_id)))));
CREATE TABLE IF NOT EXISTS workflow_issue_impacts(
 issue_id INTEGER NOT NULL REFERENCES workflow_issues(id),response_id INTEGER NOT NULL REFERENCES responses(id),source_cycle INTEGER NOT NULL,
 source_status TEXT NOT NULL,appeal_id INTEGER REFERENCES appeals(id),PRIMARY KEY(issue_id,response_id));
CREATE INDEX IF NOT EXISTS workflow_issue_scope ON workflow_issues(package_id,response_id,status);
CREATE TRIGGER IF NOT EXISTS workflow_policy_no_update BEFORE UPDATE ON workflow_policy_events BEGIN SELECT RAISE(ABORT,'Workflow policy history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS workflow_policy_no_delete BEFORE DELETE ON workflow_policy_events BEGIN SELECT RAISE(ABORT,'Workflow policy history is retained'); END;
CREATE TRIGGER IF NOT EXISTS workflow_assignment_no_update BEFORE UPDATE ON workflow_assignment_events BEGIN SELECT RAISE(ABORT,'Assignment history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS workflow_assignment_no_delete BEFORE DELETE ON workflow_assignment_events BEGIN SELECT RAISE(ABORT,'Assignment history is retained'); END;
CREATE TRIGGER IF NOT EXISTS workflow_assignment_scope BEFORE INSERT ON workflow_assignment_events BEGIN
 SELECT CASE WHEN NOT EXISTS(SELECT 1 FROM responses WHERE id=NEW.response_id AND course_id=NEW.course_id AND cycle=NEW.cycle) THEN RAISE(ABORT,'Assignment must reference current response cycle') END;
 SELECT CASE WHEN NEW.version!=COALESCE((SELECT MAX(version)+1 FROM workflow_assignment_events WHERE response_id=NEW.response_id AND cycle=NEW.cycle AND slot=NEW.slot),1) THEN RAISE(ABORT,'Assignment version must advance once') END;
END;
CREATE TRIGGER IF NOT EXISTS workflow_policy_version BEFORE INSERT ON workflow_policy_events BEGIN
 SELECT CASE WHEN NEW.version!=COALESCE((SELECT MAX(version)+1 FROM workflow_policy_events WHERE course_id=NEW.course_id),1) THEN RAISE(ABORT,'Policy version must advance once') END;
END;
CREATE TRIGGER IF NOT EXISTS workflow_conflict_no_update BEFORE UPDATE ON workflow_conflicts BEGIN SELECT RAISE(ABORT,'Recusals are immutable'); END;
CREATE TRIGGER IF NOT EXISTS workflow_conflict_no_delete BEFORE DELETE ON workflow_conflicts BEGIN SELECT RAISE(ABORT,'Recusals are retained'); END;
CREATE TRIGGER IF NOT EXISTS workflow_conflict_scope BEFORE INSERT ON workflow_conflicts BEGIN
 SELECT CASE WHEN NOT EXISTS(SELECT 1 FROM responses WHERE id=NEW.response_id AND course_id=NEW.course_id) THEN RAISE(ABORT,'Recusal course mismatch') END;
END;
CREATE TRIGGER IF NOT EXISTS workflow_issue_content_immutable BEFORE UPDATE OF package_id,response_id,course_id,title,reason,opened_by,created_at ON workflow_issues BEGIN SELECT RAISE(ABORT,'Issue content is immutable'); END;
CREATE TRIGGER IF NOT EXISTS workflow_issue_final BEFORE UPDATE ON workflow_issues WHEN OLD.status!='open' BEGIN SELECT RAISE(ABORT,'Issue disposition is final'); END;
CREATE TRIGGER IF NOT EXISTS workflow_issue_no_delete BEFORE DELETE ON workflow_issues BEGIN SELECT RAISE(ABORT,'Issues are retained'); END;
CREATE TRIGGER IF NOT EXISTS workflow_issue_scope BEFORE INSERT ON workflow_issues BEGIN
 SELECT CASE WHEN NOT EXISTS(SELECT 1 FROM packages WHERE id=NEW.package_id AND course_id=NEW.course_id) OR (NEW.response_id IS NOT NULL AND NOT EXISTS(SELECT 1 FROM responses WHERE id=NEW.response_id AND package_id=NEW.package_id)) THEN RAISE(ABORT,'Issue scope mismatch') END;
END;
CREATE TRIGGER IF NOT EXISTS workflow_impact_no_update BEFORE UPDATE ON workflow_issue_impacts BEGIN SELECT RAISE(ABORT,'Issue impact snapshots are immutable'); END;
CREATE TRIGGER IF NOT EXISTS workflow_impact_no_delete BEFORE DELETE ON workflow_issue_impacts BEGIN SELECT RAISE(ABORT,'Issue impacts are retained'); END;

CREATE TABLE IF NOT EXISTS workflow_issue_inspections(
 issue_id INTEGER NOT NULL REFERENCES workflow_issues(id),user_id INTEGER NOT NULL REFERENCES users(id),created_at TEXT NOT NULL,PRIMARY KEY(issue_id,user_id));
CREATE TRIGGER IF NOT EXISTS workflow_inspection_no_update BEFORE UPDATE ON workflow_issue_inspections BEGIN SELECT RAISE(ABORT,'Issue inspections are immutable'); END;
CREATE TRIGGER IF NOT EXISTS workflow_inspection_no_delete BEFORE DELETE ON workflow_issue_inspections BEGIN SELECT RAISE(ABORT,'Issue inspections are retained'); END;

-- Optional outbound delivery. Secrets and endpoints are deployment-only.
CREATE TABLE IF NOT EXISTS delivery_contacts(
 id INTEGER PRIMARY KEY,course_id INTEGER NOT NULL REFERENCES courses(id),candidate_code TEXT NOT NULL,
 email TEXT NOT NULL,revision INTEGER NOT NULL CHECK(revision>0),active INTEGER NOT NULL CHECK(active IN(0,1)),
 verified_by INTEGER NOT NULL REFERENCES users(id),verified_at TEXT NOT NULL,reason TEXT NOT NULL,
 UNIQUE(course_id,candidate_code));
CREATE TABLE IF NOT EXISTS delivery_jobs(
 id INTEGER PRIMARY KEY,course_id INTEGER NOT NULL REFERENCES courses(id),channel TEXT NOT NULL CHECK(channel IN('erp','email')),
 batch_id INTEGER REFERENCES release_export_batches(id),notification_id INTEGER REFERENCES integration_notifications(id),
 contact_id INTEGER REFERENCES delivery_contacts(id),contact_revision INTEGER,
 created_by INTEGER NOT NULL REFERENCES users(id),created_at TEXT NOT NULL,idempotency_key TEXT NOT NULL,request_hash TEXT NOT NULL,
 send_key TEXT NOT NULL UNIQUE,payload_sha256 TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'queued' CHECK(status IN('queued','sending','retryable','ambiguous','blocked','sent','cancelled')),
 attempts INTEGER NOT NULL DEFAULT 0,lease_token TEXT,lease_until REAL,receipt TEXT NOT NULL DEFAULT '',last_outcome TEXT NOT NULL DEFAULT '',
 updated_at TEXT NOT NULL,target_hash TEXT NOT NULL DEFAULT '',
 UNIQUE(created_by,idempotency_key),
 CHECK((channel='erp' AND batch_id IS NOT NULL AND notification_id IS NULL AND contact_id IS NULL AND contact_revision IS NULL) OR
 (channel='email' AND batch_id IS NULL AND notification_id IS NOT NULL AND contact_id IS NOT NULL AND contact_revision IS NOT NULL)));
CREATE UNIQUE INDEX IF NOT EXISTS delivery_live_batch ON delivery_jobs(channel,batch_id) WHERE status NOT IN('blocked','cancelled');
CREATE UNIQUE INDEX IF NOT EXISTS delivery_live_notification ON delivery_jobs(channel,notification_id) WHERE status NOT IN('blocked','cancelled');
CREATE INDEX IF NOT EXISTS delivery_claim ON delivery_jobs(status,id);
CREATE TABLE IF NOT EXISTS delivery_attempts(
 id INTEGER PRIMARY KEY,job_id INTEGER NOT NULL REFERENCES delivery_jobs(id),attempt INTEGER NOT NULL,
 lease_token TEXT NOT NULL UNIQUE,started_at TEXT NOT NULL,finished_at TEXT,
 outcome TEXT NOT NULL DEFAULT 'sending',receipt TEXT NOT NULL DEFAULT '',UNIQUE(job_id,attempt));
CREATE TABLE IF NOT EXISTS delivery_events(
 id INTEGER PRIMARY KEY,job_id INTEGER NOT NULL REFERENCES delivery_jobs(id),actor_id INTEGER REFERENCES users(id),
 action TEXT NOT NULL,reason TEXT NOT NULL,created_at TEXT NOT NULL);
CREATE TRIGGER IF NOT EXISTS delivery_job_content_immutable BEFORE UPDATE OF course_id,channel,batch_id,notification_id,contact_id,contact_revision,created_by,created_at,idempotency_key,request_hash,send_key,payload_sha256 ON delivery_jobs BEGIN SELECT RAISE(ABORT,'Delivery identity is immutable'); END;
CREATE TRIGGER IF NOT EXISTS delivery_job_no_delete BEFORE DELETE ON delivery_jobs BEGIN SELECT RAISE(ABORT,'Delivery jobs are retained'); END;
CREATE TRIGGER IF NOT EXISTS delivery_contact_no_delete BEFORE DELETE ON delivery_contacts BEGIN SELECT RAISE(ABORT,'Disable delivery contacts instead of deleting'); END;
CREATE TRIGGER IF NOT EXISTS delivery_contact_scope_immutable BEFORE UPDATE OF course_id,candidate_code ON delivery_contacts BEGIN SELECT RAISE(ABORT,'Contact scope is immutable'); END;
CREATE TRIGGER IF NOT EXISTS delivery_attempt_final BEFORE UPDATE ON delivery_attempts WHEN OLD.finished_at IS NOT NULL BEGIN SELECT RAISE(ABORT,'Finished attempts are immutable'); END;
CREATE TRIGGER IF NOT EXISTS delivery_attempt_identity BEFORE UPDATE OF job_id,attempt,lease_token,started_at ON delivery_attempts BEGIN SELECT RAISE(ABORT,'Attempt identity is immutable'); END;
CREATE TRIGGER IF NOT EXISTS delivery_attempt_no_delete BEFORE DELETE ON delivery_attempts BEGIN SELECT RAISE(ABORT,'Attempts are retained'); END;
CREATE TRIGGER IF NOT EXISTS delivery_event_no_update BEFORE UPDATE ON delivery_events BEGIN SELECT RAISE(ABORT,'Delivery events are immutable'); END;
CREATE TRIGGER IF NOT EXISTS delivery_event_no_delete BEFORE DELETE ON delivery_events BEGIN SELECT RAISE(ABORT,'Delivery events are retained'); END;
CREATE TRIGGER IF NOT EXISTS delivery_target_immutable BEFORE UPDATE OF target_hash ON delivery_jobs WHEN OLD.target_hash!='' AND NEW.target_hash!=OLD.target_hash BEGIN SELECT RAISE(ABORT,'A claimed delivery destination is immutable'); END;
CREATE TRIGGER IF NOT EXISTS delivery_state_transition BEFORE UPDATE OF status ON delivery_jobs WHEN NEW.status!=OLD.status BEGIN
 SELECT CASE WHEN NOT((OLD.status='queued' AND NEW.status IN('sending','blocked','cancelled')) OR (OLD.status='sending' AND NEW.status IN('retryable','ambiguous','blocked','sent')) OR (OLD.status IN('retryable','ambiguous') AND NEW.status IN('queued','cancelled')) OR (OLD.status='blocked' AND NEW.status='cancelled')) THEN RAISE(ABORT,'Invalid delivery transition') END;
END;
CREATE TRIGGER IF NOT EXISTS delivery_contact_revision BEFORE UPDATE ON delivery_contacts WHEN NEW.revision!=OLD.revision+1 BEGIN SELECT RAISE(ABORT,'Contact revision must increase exactly once'); END;
CREATE TRIGGER IF NOT EXISTS delivery_source_consistent BEFORE INSERT ON delivery_jobs BEGIN
 SELECT CASE WHEN NEW.channel='erp' AND NOT EXISTS(SELECT 1 FROM release_export_batches b WHERE b.id=NEW.batch_id AND b.course_id=NEW.course_id AND b.content_sha256=NEW.payload_sha256) THEN RAISE(ABORT,'Delivery batch scope mismatch') END;
 SELECT CASE WHEN NEW.channel='email' AND NOT EXISTS(SELECT 1 FROM integration_notifications n JOIN delivery_contacts c ON c.course_id=n.course_id AND c.candidate_code=n.candidate_code WHERE n.id=NEW.notification_id AND n.audience='candidate' AND n.course_id=NEW.course_id AND c.id=NEW.contact_id AND c.revision=NEW.contact_revision AND c.active=1) THEN RAISE(ABORT,'Delivery contact scope mismatch') END;
END;

-- Calibration labels, frozen assets and decisions are append-only.
CREATE TABLE IF NOT EXISTS governance_labels(
 id INTEGER PRIMARY KEY,course_id INTEGER NOT NULL REFERENCES courses(id),package_id INTEGER NOT NULL REFERENCES packages(id),
 response_id INTEGER NOT NULL REFERENCES responses(id),result_id INTEGER NOT NULL REFERENCES results(id),cycle INTEGER NOT NULL,
 partition TEXT NOT NULL CHECK(partition IN('calibration','monitoring','test')),snapshot TEXT NOT NULL CHECK(json_valid(snapshot)),snapshot_sha256 TEXT NOT NULL,
 author_id INTEGER NOT NULL REFERENCES users(id),reason TEXT NOT NULL,created_at TEXT NOT NULL,
 revision INTEGER NOT NULL DEFAULT 1 CHECK(revision>0),replaces_label_id INTEGER REFERENCES governance_labels(id),UNIQUE(response_id,cycle,revision));
CREATE TABLE IF NOT EXISTS governance_label_approvals(
 label_id INTEGER PRIMARY KEY REFERENCES governance_labels(id),approved_by INTEGER NOT NULL REFERENCES users(id),approved_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS governance_assets(
 id INTEGER PRIMARY KEY,course_id INTEGER NOT NULL REFERENCES courses(id),package_id INTEGER NOT NULL REFERENCES packages(id),
 title TEXT NOT NULL,version_label TEXT NOT NULL,target TEXT NOT NULL CHECK(target IN('analytic_mark','fuzzy_mark')),
 body TEXT NOT NULL CHECK(json_valid(body)),body_sha256 TEXT NOT NULL,author_id INTEGER NOT NULL REFERENCES users(id),reason TEXT NOT NULL,created_at TEXT NOT NULL,
 UNIQUE(package_id,title,version_label));
CREATE TABLE IF NOT EXISTS governance_asset_approvals(
 asset_id INTEGER PRIMARY KEY REFERENCES governance_assets(id),approved_by INTEGER NOT NULL REFERENCES users(id),approved_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS governance_asset_events(
 id INTEGER PRIMARY KEY,asset_id INTEGER NOT NULL REFERENCES governance_assets(id),status TEXT NOT NULL CHECK(status IN('active','suspended')),
 reason TEXT NOT NULL,actor_id INTEGER NOT NULL REFERENCES users(id),created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS governance_windows(
 id INTEGER PRIMARY KEY,asset_id INTEGER NOT NULL REFERENCES governance_assets(id),course_id INTEGER NOT NULL REFERENCES courses(id),
 body TEXT NOT NULL CHECK(json_valid(body)),body_sha256 TEXT NOT NULL,actor_id INTEGER NOT NULL REFERENCES users(id),created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS governance_window_labels(
 window_id INTEGER NOT NULL REFERENCES governance_windows(id),asset_id INTEGER NOT NULL REFERENCES governance_assets(id),label_id INTEGER NOT NULL REFERENCES governance_labels(id),
 PRIMARY KEY(asset_id,label_id));
CREATE TRIGGER IF NOT EXISTS governance_label_approval_independent BEFORE INSERT ON governance_label_approvals BEGIN
 SELECT CASE WHEN NEW.approved_by=(SELECT author_id FROM governance_labels WHERE id=NEW.label_id) THEN RAISE(ABORT,'Independent reference approval required') END;
END;
CREATE TRIGGER IF NOT EXISTS governance_asset_approval_independent BEFORE INSERT ON governance_asset_approvals BEGIN
 SELECT CASE WHEN NEW.approved_by=(SELECT author_id FROM governance_assets WHERE id=NEW.asset_id) THEN RAISE(ABORT,'Independent asset approval required') END;
END;
CREATE TRIGGER IF NOT EXISTS governance_labels_no_update BEFORE UPDATE ON governance_labels BEGIN SELECT RAISE(ABORT,'Governance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS governance_labels_no_delete BEFORE DELETE ON governance_labels BEGIN SELECT RAISE(ABORT,'Governance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS governance_label_approvals_no_update BEFORE UPDATE ON governance_label_approvals BEGIN SELECT RAISE(ABORT,'Governance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS governance_label_approvals_no_delete BEFORE DELETE ON governance_label_approvals BEGIN SELECT RAISE(ABORT,'Governance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS governance_assets_no_update BEFORE UPDATE ON governance_assets BEGIN SELECT RAISE(ABORT,'Governance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS governance_assets_no_delete BEFORE DELETE ON governance_assets BEGIN SELECT RAISE(ABORT,'Governance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS governance_asset_approvals_no_update BEFORE UPDATE ON governance_asset_approvals BEGIN SELECT RAISE(ABORT,'Governance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS governance_asset_approvals_no_delete BEFORE DELETE ON governance_asset_approvals BEGIN SELECT RAISE(ABORT,'Governance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS governance_asset_events_no_update BEFORE UPDATE ON governance_asset_events BEGIN SELECT RAISE(ABORT,'Governance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS governance_asset_events_no_delete BEFORE DELETE ON governance_asset_events BEGIN SELECT RAISE(ABORT,'Governance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS governance_windows_no_update BEFORE UPDATE ON governance_windows BEGIN SELECT RAISE(ABORT,'Governance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS governance_windows_no_delete BEFORE DELETE ON governance_windows BEGIN SELECT RAISE(ABORT,'Governance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS governance_window_labels_no_update BEFORE UPDATE ON governance_window_labels BEGIN SELECT RAISE(ABORT,'Governance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS governance_window_labels_no_delete BEFORE DELETE ON governance_window_labels BEGIN SELECT RAISE(ABORT,'Governance history is immutable'); END;
CREATE TABLE IF NOT EXISTS governance_quick_assignments(
 id INTEGER PRIMARY KEY,course_id INTEGER NOT NULL REFERENCES courses(id),asset_id INTEGER NOT NULL REFERENCES governance_assets(id),
 response_id INTEGER NOT NULL REFERENCES responses(id),result_id INTEGER NOT NULL REFERENCES results(id),cycle INTEGER NOT NULL,
 assigned_to INTEGER NOT NULL REFERENCES users(id),assigned_by INTEGER NOT NULL REFERENCES users(id),reason TEXT NOT NULL,
 assessment TEXT NOT NULL CHECK(json_valid(assessment)),created_at TEXT NOT NULL,UNIQUE(asset_id,response_id,result_id,cycle));
CREATE TABLE IF NOT EXISTS governance_quick_decisions(
 assignment_id INTEGER PRIMARY KEY REFERENCES governance_quick_assignments(id),outcome TEXT NOT NULL CHECK(outcome IN('confirm','escalate')),
 reason TEXT NOT NULL,evidence TEXT NOT NULL,checked_by INTEGER NOT NULL REFERENCES users(id),checked_at TEXT NOT NULL);
CREATE TRIGGER IF NOT EXISTS governance_quick_assignment_no_update BEFORE UPDATE ON governance_quick_assignments BEGIN SELECT RAISE(ABORT,'Quick-check assignments are immutable'); END;
CREATE TRIGGER IF NOT EXISTS governance_quick_assignment_no_delete BEFORE DELETE ON governance_quick_assignments BEGIN SELECT RAISE(ABORT,'Quick-check assignments are retained'); END;
CREATE TRIGGER IF NOT EXISTS governance_quick_decision_no_update BEFORE UPDATE ON governance_quick_decisions BEGIN SELECT RAISE(ABORT,'Quick-check decisions are immutable'); END;
CREATE TRIGGER IF NOT EXISTS governance_quick_decision_no_delete BEFORE DELETE ON governance_quick_decisions BEGIN SELECT RAISE(ABORT,'Quick-check decisions are retained'); END;
CREATE TRIGGER IF NOT EXISTS governance_quick_decision_assignee BEFORE INSERT ON governance_quick_decisions BEGIN
 SELECT CASE WHEN NEW.checked_by!=(SELECT assigned_to FROM governance_quick_assignments WHERE id=NEW.assignment_id) THEN RAISE(ABORT,'Only the assigned quick-check owner may decide') END;
END;
CREATE TRIGGER IF NOT EXISTS governance_label_revision_guard BEFORE INSERT ON governance_labels BEGIN
 SELECT CASE WHEN NEW.revision!=COALESCE((SELECT MAX(revision) FROM governance_labels WHERE response_id=NEW.response_id AND cycle=NEW.cycle),0)+1 THEN RAISE(ABORT,'Reference revision must advance exactly once') END;
 SELECT CASE WHEN NEW.revision>1 AND NOT EXISTS(SELECT 1 FROM governance_labels old WHERE old.id=NEW.replaces_label_id AND old.response_id=NEW.response_id AND old.cycle=NEW.cycle AND old.result_id=NEW.result_id AND old.partition=NEW.partition AND old.revision=NEW.revision-1) THEN RAISE(ABORT,'Reference correction must replace the previous matching revision') END;
 SELECT CASE WHEN NEW.revision=1 AND NEW.replaces_label_id IS NOT NULL THEN RAISE(ABORT,'A first reference has no replaced revision') END;
END;

CREATE TABLE IF NOT EXISTS curriculum_sources (
 id INTEGER PRIMARY KEY, course_id INTEGER NOT NULL REFERENCES courses(id),
 source_key TEXT NOT NULL, title TEXT NOT NULL, version_label TEXT NOT NULL,
 filename TEXT NOT NULL, format TEXT NOT NULL CHECK(format IN('txt','pdf','docx')),
 original BLOB NOT NULL CHECK(length(original) BETWEEN 1 AND 8388608), original_sha256 TEXT NOT NULL CHECK(length(original_sha256)=64),
 rights_basis TEXT NOT NULL CHECK(rights_basis IN('institution_owned','permission','open_license','public_domain')),
 rights_reference TEXT NOT NULL, access_class TEXT NOT NULL CHECK(access_class IN('course','faculty_restricted')),
 effective_from TEXT NOT NULL, effective_until TEXT, parser_json TEXT NOT NULL CHECK(json_valid(parser_json)),
 content_sha256 TEXT NOT NULL CHECK(length(content_sha256)=64), author_id INTEGER NOT NULL REFERENCES users(id), created_at TEXT NOT NULL,
 UNIQUE(course_id,source_key,version_label), CHECK(effective_until IS NULL OR effective_until>=effective_from)
);
CREATE TABLE IF NOT EXISTS curriculum_chunks (
 id INTEGER PRIMARY KEY, source_id INTEGER NOT NULL REFERENCES curriculum_sources(id), chunk_key TEXT NOT NULL,
 ordinal INTEGER NOT NULL CHECK(ordinal>0), anchor TEXT NOT NULL, start_offset INTEGER NOT NULL CHECK(start_offset>=0),
 end_offset INTEGER NOT NULL CHECK(end_offset>start_offset), text TEXT NOT NULL CHECK(length(text) BETWEEN 1 AND 4000),
 text_sha256 TEXT NOT NULL CHECK(length(text_sha256)=64), tags_json TEXT NOT NULL CHECK(json_valid(tags_json)),
 UNIQUE(source_id,chunk_key), UNIQUE(source_id,ordinal)
);
CREATE TABLE IF NOT EXISTS curriculum_source_approvals (
 source_id INTEGER PRIMARY KEY REFERENCES curriculum_sources(id), approved_by INTEGER NOT NULL REFERENCES users(id),
 reason TEXT NOT NULL, approved_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS curriculum_gold_sets (
 id INTEGER PRIMARY KEY, source_id INTEGER NOT NULL REFERENCES curriculum_sources(id), version_label TEXT NOT NULL,
 config_json TEXT NOT NULL CHECK(json_valid(config_json)), config_sha256 TEXT NOT NULL CHECK(length(config_sha256)=64),
 source_sha256 TEXT NOT NULL, author_id INTEGER NOT NULL REFERENCES users(id), created_at TEXT NOT NULL,
 UNIQUE(source_id,version_label)
);
CREATE TABLE IF NOT EXISTS curriculum_gold_approvals (
 gold_id INTEGER PRIMARY KEY REFERENCES curriculum_gold_sets(id), approved_by INTEGER NOT NULL REFERENCES users(id),
 reason TEXT NOT NULL, approved_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS curriculum_gold_runs (
 id INTEGER PRIMARY KEY, gold_id INTEGER NOT NULL REFERENCES curriculum_gold_sets(id), source_id INTEGER NOT NULL REFERENCES curriculum_sources(id),
 result_json TEXT NOT NULL CHECK(json_valid(result_json)), result_sha256 TEXT NOT NULL CHECK(length(result_sha256)=64),
 passed INTEGER NOT NULL CHECK(passed IN(0,1)), actor_id INTEGER NOT NULL REFERENCES users(id), created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS curriculum_source_events (
 id INTEGER PRIMARY KEY, source_id INTEGER NOT NULL REFERENCES curriculum_sources(id),
 action TEXT NOT NULL CHECK(action IN('active','suspended','retired')), gold_run_id INTEGER REFERENCES curriculum_gold_runs(id),
 reason TEXT NOT NULL, actor_id INTEGER NOT NULL REFERENCES users(id), created_at TEXT NOT NULL,
 CHECK(action!='active' OR gold_run_id IS NOT NULL)
);
CREATE TABLE IF NOT EXISTS curriculum_package_gold_sets (
 id INTEGER PRIMARY KEY, package_id INTEGER NOT NULL REFERENCES packages(id), version_label TEXT NOT NULL,
 config_json TEXT NOT NULL CHECK(json_valid(config_json)), config_sha256 TEXT NOT NULL CHECK(length(config_sha256)=64),
 package_sha256 TEXT NOT NULL CHECK(length(package_sha256)=64), author_id INTEGER NOT NULL REFERENCES users(id), created_at TEXT NOT NULL,
 UNIQUE(package_id,version_label)
);
CREATE TABLE IF NOT EXISTS curriculum_package_gold_approvals (
 gold_id INTEGER PRIMARY KEY REFERENCES curriculum_package_gold_sets(id), approved_by INTEGER NOT NULL REFERENCES users(id),
 reason TEXT NOT NULL, approved_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS curriculum_package_gold_runs (
 id INTEGER PRIMARY KEY, gold_id INTEGER NOT NULL REFERENCES curriculum_package_gold_sets(id), package_id INTEGER NOT NULL REFERENCES packages(id),
 result_json TEXT NOT NULL CHECK(json_valid(result_json)), result_sha256 TEXT NOT NULL CHECK(length(result_sha256)=64),
 passed INTEGER NOT NULL CHECK(passed IN(0,1)), actor_id INTEGER NOT NULL REFERENCES users(id), created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS curriculum_package_activations (
 id INTEGER PRIMARY KEY, course_id INTEGER NOT NULL REFERENCES courses(id), assessment_key TEXT NOT NULL,
 package_id INTEGER NOT NULL REFERENCES packages(id), gold_run_id INTEGER REFERENCES curriculum_package_gold_runs(id), status TEXT NOT NULL CHECK(status IN('active','retired')),
 reason TEXT NOT NULL, actor_id INTEGER NOT NULL REFERENCES users(id), created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS curriculum_package_activation_latest ON curriculum_package_activations(course_id,assessment_key,id DESC);
CREATE INDEX IF NOT EXISTS curriculum_source_scope ON curriculum_sources(course_id,source_key);
CREATE INDEX IF NOT EXISTS curriculum_source_event_latest ON curriculum_source_events(source_id,id DESC);
CREATE INDEX IF NOT EXISTS curriculum_gold_latest ON curriculum_gold_sets(source_id,id DESC);
CREATE TRIGGER IF NOT EXISTS curriculum_sources_no_update BEFORE UPDATE ON curriculum_sources BEGIN SELECT RAISE(ABORT,'Curriculum source versions are immutable'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_sources_no_delete BEFORE DELETE ON curriculum_sources BEGIN SELECT RAISE(ABORT,'Curriculum source versions are retained'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_chunks_no_update BEFORE UPDATE ON curriculum_chunks BEGIN SELECT RAISE(ABORT,'Curriculum chunks are immutable'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_chunks_no_delete BEFORE DELETE ON curriculum_chunks BEGIN SELECT RAISE(ABORT,'Curriculum chunks are retained'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_chunks_insert_guard BEFORE INSERT ON curriculum_chunks WHEN EXISTS(SELECT 1 FROM curriculum_source_approvals WHERE source_id=NEW.source_id) BEGIN SELECT RAISE(ABORT,'Approved source chunks cannot change'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_source_approval_guard BEFORE INSERT ON curriculum_source_approvals WHEN NEW.approved_by=(SELECT author_id FROM curriculum_sources WHERE id=NEW.source_id) OR NOT EXISTS(SELECT 1 FROM curriculum_chunks WHERE source_id=NEW.source_id) BEGIN SELECT RAISE(ABORT,'Independent approval of populated source required'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_source_approvals_no_update BEFORE UPDATE ON curriculum_source_approvals BEGIN SELECT RAISE(ABORT,'Source approval is immutable'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_source_approvals_no_delete BEFORE DELETE ON curriculum_source_approvals BEGIN SELECT RAISE(ABORT,'Source approval retained'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_gold_sets_no_update BEFORE UPDATE ON curriculum_gold_sets BEGIN SELECT RAISE(ABORT,'Gold relevance sets are immutable'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_gold_sets_no_delete BEFORE DELETE ON curriculum_gold_sets BEGIN SELECT RAISE(ABORT,'Gold relevance sets retained'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_gold_approval_guard BEFORE INSERT ON curriculum_gold_approvals WHEN NEW.approved_by=(SELECT author_id FROM curriculum_gold_sets WHERE id=NEW.gold_id) BEGIN SELECT RAISE(ABORT,'Gold relevance approval must be independent'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_gold_approvals_no_update BEFORE UPDATE ON curriculum_gold_approvals BEGIN SELECT RAISE(ABORT,'Gold approval immutable'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_gold_approvals_no_delete BEFORE DELETE ON curriculum_gold_approvals BEGIN SELECT RAISE(ABORT,'Gold approval retained'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_gold_runs_no_update BEFORE UPDATE ON curriculum_gold_runs BEGIN SELECT RAISE(ABORT,'Retrieval gate runs immutable'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_gold_runs_no_delete BEFORE DELETE ON curriculum_gold_runs BEGIN SELECT RAISE(ABORT,'Retrieval gate runs retained'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_source_events_no_update BEFORE UPDATE ON curriculum_source_events BEGIN SELECT RAISE(ABORT,'Source lifecycle events immutable'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_source_events_no_delete BEFORE DELETE ON curriculum_source_events BEGIN SELECT RAISE(ABORT,'Source lifecycle events retained'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_source_activation_guard BEFORE INSERT ON curriculum_source_events WHEN NEW.action='active' AND NOT EXISTS(SELECT 1 FROM curriculum_gold_runs r JOIN curriculum_gold_sets g ON g.id=r.gold_id JOIN curriculum_gold_approvals a ON a.gold_id=g.id JOIN curriculum_source_approvals s ON s.source_id=r.source_id WHERE r.id=NEW.gold_run_id AND r.source_id=NEW.source_id AND r.passed=1 AND g.id=(SELECT MAX(id) FROM curriculum_gold_sets WHERE source_id=NEW.source_id)) BEGIN SELECT RAISE(ABORT,'Approved source and current passed gold gate required'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_package_activations_no_update BEFORE UPDATE ON curriculum_package_activations BEGIN SELECT RAISE(ABORT,'Assessment activation history immutable'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_package_activations_no_delete BEFORE DELETE ON curriculum_package_activations BEGIN SELECT RAISE(ABORT,'Assessment activation history retained'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_package_activation_guard BEFORE INSERT ON curriculum_package_activations WHEN NOT EXISTS(SELECT 1 FROM packages p WHERE p.id=NEW.package_id AND p.course_id=NEW.course_id AND (NEW.status='retired' OR (p.status='approved' AND p.author_id!=NEW.actor_id))) BEGIN SELECT RAISE(ABORT,'Independent activation of approved same-course package required'); END;

CREATE INDEX IF NOT EXISTS curriculum_package_gold_latest ON curriculum_package_gold_sets(package_id,id DESC);
CREATE TRIGGER IF NOT EXISTS curriculum_package_gold_sets_no_update BEFORE UPDATE ON curriculum_package_gold_sets BEGIN SELECT RAISE(ABORT,'Package gold validation records are immutable'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_package_gold_sets_no_delete BEFORE DELETE ON curriculum_package_gold_sets BEGIN SELECT RAISE(ABORT,'Package gold validation records are immutable'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_package_gold_approvals_no_update BEFORE UPDATE ON curriculum_package_gold_approvals BEGIN SELECT RAISE(ABORT,'Package gold validation records are immutable'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_package_gold_approvals_no_delete BEFORE DELETE ON curriculum_package_gold_approvals BEGIN SELECT RAISE(ABORT,'Package gold validation records are immutable'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_package_gold_runs_no_update BEFORE UPDATE ON curriculum_package_gold_runs BEGIN SELECT RAISE(ABORT,'Package gold validation records are immutable'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_package_gold_runs_no_delete BEFORE DELETE ON curriculum_package_gold_runs BEGIN SELECT RAISE(ABORT,'Package gold validation records are immutable'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_package_gold_approval_guard BEFORE INSERT ON curriculum_package_gold_approvals WHEN NEW.approved_by=(SELECT author_id FROM curriculum_package_gold_sets WHERE id=NEW.gold_id) BEGIN SELECT RAISE(ABORT,'Package gold relevance approval must be independent'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_package_gold_activation_guard BEFORE INSERT ON curriculum_package_activations WHEN NEW.status='active' AND NOT EXISTS(SELECT 1 FROM curriculum_package_gold_runs r JOIN curriculum_package_gold_sets g ON g.id=r.gold_id JOIN curriculum_package_gold_approvals a ON a.gold_id=g.id WHERE r.id=NEW.gold_run_id AND r.package_id=NEW.package_id AND r.passed=1 AND g.id=(SELECT MAX(id) FROM curriculum_package_gold_sets WHERE package_id=NEW.package_id)) BEGIN SELECT RAISE(ABORT,'Current approved combined-package retrieval gate required'); END;

-- Formative selective outcomes never write official response marks or releases.
CREATE TABLE IF NOT EXISTS selective_policies(
 id INTEGER PRIMARY KEY,course_id INTEGER NOT NULL REFERENCES courses(id),package_id INTEGER NOT NULL REFERENCES packages(id),
 asset_id INTEGER NOT NULL REFERENCES governance_assets(id),context TEXT NOT NULL CHECK(context IN('formative','summative')),
 title TEXT NOT NULL,version INTEGER NOT NULL CHECK(version>0),body TEXT NOT NULL CHECK(json_valid(body)),body_sha256 TEXT NOT NULL,
 author_id INTEGER NOT NULL REFERENCES users(id),reason TEXT NOT NULL,created_at TEXT NOT NULL,
 UNIQUE(package_id,context,version));
CREATE TABLE IF NOT EXISTS selective_policy_approvals(
 policy_id INTEGER PRIMARY KEY REFERENCES selective_policies(id),approved_by INTEGER NOT NULL REFERENCES users(id),approved_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS selective_policy_events(
 id INTEGER PRIMARY KEY,policy_id INTEGER NOT NULL REFERENCES selective_policies(id),status TEXT NOT NULL CHECK(status IN('active','suspended')),
 actor_id INTEGER NOT NULL REFERENCES users(id),reason TEXT NOT NULL,created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS selective_routes(
 id INTEGER PRIMARY KEY,course_id INTEGER NOT NULL REFERENCES courses(id),response_id INTEGER NOT NULL REFERENCES responses(id),
 result_id INTEGER REFERENCES results(id),policy_id INTEGER NOT NULL REFERENCES selective_policies(id),cycle INTEGER NOT NULL,
 version INTEGER NOT NULL CHECK(version>0),route TEXT NOT NULL CHECK(route IN('AUTO_ACCEPT','QUICK_VERIFY','AUDIT_REVIEW','FULL_REVIEW')),
 body TEXT NOT NULL CHECK(json_valid(body)),body_sha256 TEXT NOT NULL,actor_id INTEGER REFERENCES users(id),actor_key TEXT NOT NULL,
 idempotency_key TEXT NOT NULL,request_hash TEXT NOT NULL,created_at TEXT NOT NULL,
 UNIQUE(response_id,policy_id,version),UNIQUE(actor_key,idempotency_key));
CREATE TABLE IF NOT EXISTS selective_assignments(
 id INTEGER PRIMARY KEY,route_id INTEGER NOT NULL REFERENCES selective_routes(id),version INTEGER NOT NULL CHECK(version>0),
 assigned_to INTEGER NOT NULL REFERENCES users(id),assigned_by INTEGER NOT NULL REFERENCES users(id),reason TEXT NOT NULL,
 created_at TEXT NOT NULL,UNIQUE(route_id,version));
CREATE TABLE IF NOT EXISTS selective_exposures(
 response_id INTEGER NOT NULL REFERENCES responses(id),user_id INTEGER NOT NULL REFERENCES users(id),
 first_route_id INTEGER NOT NULL REFERENCES selective_routes(id),created_at TEXT NOT NULL,PRIMARY KEY(response_id,user_id));
CREATE TABLE IF NOT EXISTS selective_checks(
 route_id INTEGER PRIMARY KEY REFERENCES selective_routes(id),assignment_id INTEGER NOT NULL REFERENCES selective_assignments(id),
 outcome TEXT NOT NULL CHECK(outcome IN('confirm','override','escalate')),mark REAL,criterion_marks TEXT NOT NULL CHECK(json_valid(criterion_marks)),
 critical_error_missed INTEGER NOT NULL CHECK(critical_error_missed IN(0,1)),audit_error INTEGER NOT NULL CHECK(audit_error IN(0,1)),feedback TEXT NOT NULL,evidence TEXT NOT NULL,
 reason TEXT NOT NULL,checked_by INTEGER NOT NULL REFERENCES users(id),created_at TEXT NOT NULL,
 CHECK((outcome='escalate' AND mark IS NULL) OR (outcome IN('confirm','override') AND mark>=0)));
CREATE TRIGGER IF NOT EXISTS selective_policy_version BEFORE INSERT ON selective_policies BEGIN
 SELECT CASE WHEN NEW.version!=COALESCE((SELECT MAX(version) FROM selective_policies WHERE package_id=NEW.package_id AND context=NEW.context),0)+1 THEN RAISE(ABORT,'Selective policy version must advance once') END;
 SELECT CASE WHEN NEW.course_id!=(SELECT course_id FROM packages WHERE id=NEW.package_id) OR NEW.package_id!=(SELECT package_id FROM governance_assets WHERE id=NEW.asset_id) THEN RAISE(ABORT,'Selective policy scope mismatch') END;
END;
CREATE TRIGGER IF NOT EXISTS selective_approval_independent BEFORE INSERT ON selective_policy_approvals BEGIN
 SELECT CASE WHEN NEW.approved_by=(SELECT author_id FROM selective_policies WHERE id=NEW.policy_id) THEN RAISE(ABORT,'Independent selective policy approval required') END;
END;
CREATE TRIGGER IF NOT EXISTS selective_route_scope BEFORE INSERT ON selective_routes BEGIN
 SELECT CASE WHEN NOT EXISTS(SELECT 1 FROM responses r JOIN selective_policies p ON p.package_id=r.package_id WHERE r.id=NEW.response_id AND p.id=NEW.policy_id AND r.course_id=NEW.course_id AND r.cycle=NEW.cycle) THEN RAISE(ABORT,'Selective route scope or cycle mismatch') END;
 SELECT CASE WHEN NEW.result_id IS NOT NULL AND NOT EXISTS(SELECT 1 FROM results WHERE id=NEW.result_id AND response_id=NEW.response_id) THEN RAISE(ABORT,'Selective result scope mismatch') END;
 SELECT CASE WHEN NEW.version!=COALESCE((SELECT MAX(version) FROM selective_routes WHERE response_id=NEW.response_id AND policy_id=NEW.policy_id),0)+1 THEN RAISE(ABORT,'Selective route version must advance once') END;
END;
CREATE TRIGGER IF NOT EXISTS selective_assignment_version BEFORE INSERT ON selective_assignments BEGIN
 SELECT CASE WHEN NEW.version!=COALESCE((SELECT MAX(version) FROM selective_assignments WHERE route_id=NEW.route_id),0)+1 THEN RAISE(ABORT,'Selective assignment version must advance once') END;
END;
CREATE TRIGGER IF NOT EXISTS selective_check_assignee BEFORE INSERT ON selective_checks BEGIN
 SELECT CASE WHEN NOT EXISTS(SELECT 1 FROM selective_assignments a JOIN selective_routes r ON r.id=a.route_id JOIN packages p ON p.id=(SELECT package_id FROM responses WHERE id=r.response_id) WHERE a.id=NEW.assignment_id AND a.route_id=NEW.route_id AND a.assigned_to=NEW.checked_by AND (NEW.mark IS NULL OR NEW.mark<=json_extract(p.data,'$.max_mark'))) THEN RAISE(ABORT,'Selective check assignee or mark mismatch') END;
END;
CREATE TRIGGER IF NOT EXISTS selective_policies_no_update BEFORE UPDATE ON selective_policies BEGIN SELECT RAISE(ABORT,'Selective history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS selective_policies_no_delete BEFORE DELETE ON selective_policies BEGIN SELECT RAISE(ABORT,'Selective history is retained'); END;
CREATE TRIGGER IF NOT EXISTS selective_policy_approvals_no_update BEFORE UPDATE ON selective_policy_approvals BEGIN SELECT RAISE(ABORT,'Selective history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS selective_policy_approvals_no_delete BEFORE DELETE ON selective_policy_approvals BEGIN SELECT RAISE(ABORT,'Selective history is retained'); END;
CREATE TRIGGER IF NOT EXISTS selective_policy_events_no_update BEFORE UPDATE ON selective_policy_events BEGIN SELECT RAISE(ABORT,'Selective history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS selective_policy_events_no_delete BEFORE DELETE ON selective_policy_events BEGIN SELECT RAISE(ABORT,'Selective history is retained'); END;
CREATE TRIGGER IF NOT EXISTS selective_routes_no_update BEFORE UPDATE ON selective_routes BEGIN SELECT RAISE(ABORT,'Selective history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS selective_routes_no_delete BEFORE DELETE ON selective_routes BEGIN SELECT RAISE(ABORT,'Selective history is retained'); END;
CREATE TRIGGER IF NOT EXISTS selective_assignments_no_update BEFORE UPDATE ON selective_assignments BEGIN SELECT RAISE(ABORT,'Selective history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS selective_assignments_no_delete BEFORE DELETE ON selective_assignments BEGIN SELECT RAISE(ABORT,'Selective history is retained'); END;
CREATE TRIGGER IF NOT EXISTS selective_exposures_no_update BEFORE UPDATE ON selective_exposures BEGIN SELECT RAISE(ABORT,'Selective exposure is permanent'); END;
CREATE TRIGGER IF NOT EXISTS selective_exposures_no_delete BEFORE DELETE ON selective_exposures BEGIN SELECT RAISE(ABORT,'Selective exposure is permanent'); END;
CREATE TRIGGER IF NOT EXISTS selective_checks_no_update BEFORE UPDATE ON selective_checks BEGIN SELECT RAISE(ABORT,'Selective decision is immutable'); END;
CREATE TRIGGER IF NOT EXISTS selective_checks_no_delete BEFORE DELETE ON selective_checks BEGIN SELECT RAISE(ABORT,'Selective decision is retained'); END;

-- Human-factor research is isolated from official assessment records.
CREATE TABLE IF NOT EXISTS study_protocols(
 id INTEGER PRIMARY KEY,course_id INTEGER NOT NULL REFERENCES courses(id),title TEXT NOT NULL,
 version_label TEXT NOT NULL,approval_reference TEXT NOT NULL,consent_notice TEXT NOT NULL,
 config TEXT NOT NULL CHECK(json_valid(config)),protocol_sha256 TEXT NOT NULL,
 author_id INTEGER NOT NULL REFERENCES users(id),created_at TEXT NOT NULL,
 approved_by INTEGER REFERENCES users(id),approved_at TEXT,closed_at TEXT,
 UNIQUE(course_id,title,version_label),CHECK(approved_by IS NULL OR approved_by!=author_id));
CREATE TABLE IF NOT EXISTS study_cases(
 id INTEGER PRIMARY KEY,protocol_id INTEGER NOT NULL REFERENCES study_protocols(id),
 response_id INTEGER NOT NULL REFERENCES responses(id),result_id INTEGER NOT NULL REFERENCES results(id),
 snapshot TEXT NOT NULL CHECK(json_valid(snapshot)),snapshot_sha256 TEXT NOT NULL,
 UNIQUE(protocol_id,response_id));
CREATE TABLE IF NOT EXISTS study_participants(
 protocol_id INTEGER NOT NULL REFERENCES study_protocols(id),user_id INTEGER NOT NULL REFERENCES users(id),
 invited_by INTEGER NOT NULL REFERENCES users(id),invited_at TEXT NOT NULL,
 consented_at TEXT,consent_digest TEXT,withdrawn_at TEXT,PRIMARY KEY(protocol_id,user_id));
CREATE TABLE IF NOT EXISTS study_assignments(
 id INTEGER PRIMARY KEY,protocol_id INTEGER NOT NULL REFERENCES study_protocols(id),
 participant_id INTEGER NOT NULL REFERENCES users(id),case_id INTEGER NOT NULL REFERENCES study_cases(id),
 condition TEXT NOT NULL CHECK(condition IN('unaided','machine_first','human_first')),
 position INTEGER NOT NULL CHECK(position>0),started_at REAL,revealed_at REAL,finished_at REAL,
 UNIQUE(protocol_id,participant_id,case_id),UNIQUE(protocol_id,participant_id,position));
CREATE TABLE IF NOT EXISTS study_judgments(
 assignment_id INTEGER NOT NULL REFERENCES study_assignments(id),stage TEXT NOT NULL CHECK(stage IN('initial','final')),
 criterion_marks TEXT NOT NULL CHECK(json_valid(criterion_marks)),mark REAL NOT NULL CHECK(mark>=0),
 critical_error INTEGER NOT NULL CHECK(critical_error IN(0,1)),reason TEXT NOT NULL,
 intervention TEXT NOT NULL,confidence INTEGER NOT NULL CHECK(confidence BETWEEN 1 AND 5),
 recorded_at REAL NOT NULL,PRIMARY KEY(assignment_id,stage));
CREATE TABLE IF NOT EXISTS study_events(
 id INTEGER PRIMARY KEY,protocol_id INTEGER NOT NULL REFERENCES study_protocols(id),
 assignment_id INTEGER REFERENCES study_assignments(id),actor_id INTEGER NOT NULL REFERENCES users(id),
 kind TEXT NOT NULL,payload TEXT NOT NULL CHECK(json_valid(payload)),recorded_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS study_feedback(
 protocol_id INTEGER NOT NULL REFERENCES study_protocols(id),participant_id INTEGER NOT NULL REFERENCES users(id),
 items TEXT NOT NULL CHECK(json_valid(items)),comments TEXT NOT NULL CHECK(json_valid(comments)),
 comprehension INTEGER CHECK(comprehension IN(0,1)),created_at TEXT NOT NULL,PRIMARY KEY(protocol_id,participant_id));
CREATE TRIGGER IF NOT EXISTS study_protocol_content_immutable BEFORE UPDATE OF course_id,title,version_label,approval_reference,consent_notice,config,protocol_sha256,author_id,created_at ON study_protocols BEGIN SELECT RAISE(ABORT,'Create a new study protocol version'); END;
CREATE TRIGGER IF NOT EXISTS study_protocol_approval_final BEFORE UPDATE ON study_protocols WHEN OLD.closed_at IS NOT NULL OR (OLD.approved_by IS NOT NULL AND (NEW.approved_by IS NOT OLD.approved_by OR NEW.approved_at IS NOT OLD.approved_at)) BEGIN SELECT RAISE(ABORT,'Study approval and closure are final'); END;
CREATE TRIGGER IF NOT EXISTS study_protocol_no_delete BEFORE DELETE ON study_protocols BEGIN SELECT RAISE(ABORT,'Study protocols are retained'); END;
CREATE TRIGGER IF NOT EXISTS study_cases_no_update BEFORE UPDATE ON study_cases BEGIN SELECT RAISE(ABORT,'Study snapshots are immutable'); END;
CREATE TRIGGER IF NOT EXISTS study_cases_no_delete BEFORE DELETE ON study_cases BEGIN SELECT RAISE(ABORT,'Study snapshots are retained'); END;
CREATE TRIGGER IF NOT EXISTS study_assignment_identity BEFORE UPDATE OF protocol_id,participant_id,case_id,condition,position ON study_assignments BEGIN SELECT RAISE(ABORT,'Study allocation is immutable'); END;
CREATE TRIGGER IF NOT EXISTS study_assignment_times BEFORE UPDATE ON study_assignments WHEN (OLD.started_at IS NOT NULL AND NEW.started_at IS NOT OLD.started_at) OR (OLD.revealed_at IS NOT NULL AND NEW.revealed_at IS NOT OLD.revealed_at) OR (OLD.finished_at IS NOT NULL AND NEW.finished_at IS NOT OLD.finished_at) BEGIN SELECT RAISE(ABORT,'Recorded study timestamps cannot change'); END;
CREATE TRIGGER IF NOT EXISTS study_assignment_no_delete BEFORE DELETE ON study_assignments BEGIN SELECT RAISE(ABORT,'Study assignments are retained'); END;
CREATE TRIGGER IF NOT EXISTS study_judgment_no_update BEFORE UPDATE ON study_judgments BEGIN SELECT RAISE(ABORT,'Study judgments are immutable'); END;
CREATE TRIGGER IF NOT EXISTS study_judgment_no_delete BEFORE DELETE ON study_judgments BEGIN SELECT RAISE(ABORT,'Study judgments are retained'); END;
CREATE TRIGGER IF NOT EXISTS study_event_no_update BEFORE UPDATE ON study_events BEGIN SELECT RAISE(ABORT,'Study events are immutable'); END;
CREATE TRIGGER IF NOT EXISTS study_event_no_delete BEFORE DELETE ON study_events BEGIN SELECT RAISE(ABORT,'Study events are retained'); END;
CREATE TRIGGER IF NOT EXISTS study_feedback_no_update BEFORE UPDATE ON study_feedback BEGIN SELECT RAISE(ABORT,'Study feedback is immutable'); END;
CREATE TRIGGER IF NOT EXISTS study_feedback_no_delete BEFORE DELETE ON study_feedback BEGIN SELECT RAISE(ABORT,'Study feedback is retained'); END;
CREATE TRIGGER IF NOT EXISTS study_participant_no_delete BEFORE DELETE ON study_participants BEGIN SELECT RAISE(ABORT,'Withdraw study participation instead'); END;
CREATE TRIGGER IF NOT EXISTS study_case_insert_guard BEFORE INSERT ON study_cases WHEN NOT EXISTS(SELECT 1 FROM study_protocols p JOIN responses r ON r.course_id=p.course_id WHERE p.id=NEW.protocol_id AND r.id=NEW.response_id AND p.approved_by IS NULL AND p.closed_at IS NULL) BEGIN SELECT RAISE(ABORT,'Cases can only be frozen in a draft same-course study'); END;
CREATE TABLE IF NOT EXISTS replay_export_permissions(
 id INTEGER PRIMARY KEY,package_id INTEGER NOT NULL REFERENCES packages(id),grantee_id INTEGER NOT NULL REFERENCES users(id),
 package_sha256 TEXT NOT NULL,purpose TEXT NOT NULL,rights_reference TEXT NOT NULL,expires_at TEXT NOT NULL,
 requested_by INTEGER NOT NULL REFERENCES users(id),requested_at TEXT NOT NULL,
 approved_by INTEGER REFERENCES users(id),approved_at TEXT,revoked_at TEXT,
 CHECK(approved_by IS NULL OR (approved_by!=requested_by AND approved_by!=grantee_id)));
CREATE TRIGGER IF NOT EXISTS replay_permission_identity BEFORE UPDATE OF package_id,grantee_id,package_sha256,purpose,rights_reference,expires_at,requested_by,requested_at ON replay_export_permissions BEGIN SELECT RAISE(ABORT,'Export permission scope is immutable'); END;
CREATE TRIGGER IF NOT EXISTS replay_permission_final BEFORE UPDATE ON replay_export_permissions WHEN OLD.revoked_at IS NOT NULL OR (OLD.approved_by IS NOT NULL AND (NEW.approved_by IS NOT OLD.approved_by OR NEW.approved_at IS NOT OLD.approved_at)) BEGIN SELECT RAISE(ABORT,'Export approval and revocation are final'); END;
CREATE TRIGGER IF NOT EXISTS replay_permission_no_delete BEFORE DELETE ON replay_export_permissions BEGIN SELECT RAISE(ABORT,'Export permissions are retained'); END;

-- v1.4 faculty assurance histories. Original reviews and model traces are retained.
CREATE TABLE IF NOT EXISTS assurance_review_seals(
 review_id INTEGER PRIMARY KEY REFERENCES reviews(id),initial_action TEXT NOT NULL DEFAULT 'independent_review' CHECK(initial_action='independent_review'),reason_code TEXT NOT NULL CHECK(reason_code IN('manual_assessment','arithmetic','rubric_application','misread_response','alternative_valid','missing_evidence','mislinked_evidence','span_boundary','contradiction')),created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS assurance_review_corrections(
 id INTEGER PRIMARY KEY,review_id INTEGER NOT NULL REFERENCES reviews(id),response_id INTEGER NOT NULL REFERENCES responses(id),
 course_id INTEGER NOT NULL REFERENCES courses(id),cycle INTEGER NOT NULL CHECK(cycle>=0),version INTEGER NOT NULL CHECK(version>0),
 prior_correction_id INTEGER REFERENCES assurance_review_corrections(id),mark REAL NOT NULL CHECK(mark>=0),
 criterion_marks TEXT NOT NULL CHECK(json_valid(criterion_marks)),reason_code TEXT NOT NULL CHECK(reason_code IN('manual_assessment','arithmetic','rubric_application','misread_response','alternative_valid','missing_evidence','mislinked_evidence','span_boundary','contradiction')),
 reason TEXT NOT NULL,feedback TEXT NOT NULL,actor_id INTEGER NOT NULL REFERENCES users(id),created_at TEXT NOT NULL,payload_sha256 TEXT NOT NULL,
 UNIQUE(review_id,version));
CREATE TABLE IF NOT EXISTS assurance_evidence_links(
 id INTEGER PRIMARY KEY,response_id INTEGER NOT NULL REFERENCES responses(id),course_id INTEGER NOT NULL REFERENCES courses(id),cycle INTEGER NOT NULL CHECK(cycle>=0),
 criterion_id TEXT NOT NULL,version INTEGER NOT NULL CHECK(version>0),prior_link_id INTEGER REFERENCES assurance_evidence_links(id),
 body TEXT NOT NULL CHECK(json_valid(body)),reason_code TEXT NOT NULL CHECK(reason_code IN('manual_assessment','arithmetic','rubric_application','misread_response','alternative_valid','missing_evidence','mislinked_evidence','span_boundary','contradiction')),
 reason TEXT NOT NULL,actor_id INTEGER NOT NULL REFERENCES users(id),created_at TEXT NOT NULL,UNIQUE(response_id,cycle,criterion_id,actor_id,version));
CREATE TABLE IF NOT EXISTS assurance_monitor_schedules(
 id INTEGER PRIMARY KEY,asset_id INTEGER NOT NULL REFERENCES governance_assets(id),course_id INTEGER NOT NULL REFERENCES courses(id),
 interval_minutes INTEGER NOT NULL CHECK(interval_minutes BETWEEN 5 AND 43200),author_id INTEGER NOT NULL REFERENCES users(id),reason TEXT NOT NULL,created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS assurance_schedule_approvals(
 schedule_id INTEGER PRIMARY KEY REFERENCES assurance_monitor_schedules(id),approved_by INTEGER NOT NULL REFERENCES users(id),approved_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS assurance_schedule_disables(
 schedule_id INTEGER PRIMARY KEY REFERENCES assurance_monitor_schedules(id),actor_id INTEGER NOT NULL REFERENCES users(id),reason TEXT NOT NULL,created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS assurance_monitor_runs(
 id INTEGER PRIMARY KEY,schedule_id INTEGER NOT NULL REFERENCES assurance_monitor_schedules(id),course_id INTEGER NOT NULL REFERENCES courses(id),due_slot INTEGER NOT NULL CHECK(due_slot>0),
 status TEXT NOT NULL CHECK(status IN('completed','invalid','no_labels','blocked','failed')),window_id INTEGER REFERENCES governance_windows(id),
 body TEXT NOT NULL CHECK(json_valid(body)),created_at TEXT NOT NULL,UNIQUE(schedule_id,due_slot));
CREATE TRIGGER IF NOT EXISTS assurance_review_correction_guard BEFORE INSERT ON assurance_review_corrections BEGIN
 SELECT CASE WHEN NOT EXISTS(SELECT 1 FROM reviews v JOIN responses r ON r.id=v.response_id JOIN assurance_review_seals s ON s.review_id=v.id WHERE v.id=NEW.review_id AND v.reviewer_id=NEW.actor_id AND v.response_id=NEW.response_id AND v.cycle=NEW.cycle AND r.cycle=NEW.cycle AND r.course_id=NEW.course_id AND r.status IN('submitted','awaiting_review','failed','appeal_open')) THEN RAISE(ABORT,'Review correction must belong to its sealed author and current open cycle') END;
 SELECT CASE WHEN (SELECT COUNT(*) FROM reviews WHERE response_id=NEW.response_id AND cycle=NEW.cycle)!=1 OR EXISTS(SELECT 1 FROM decisions WHERE response_id=NEW.response_id AND cycle=NEW.cycle) THEN RAISE(ABORT,'Blind correction window is closed') END;
 SELECT CASE WHEN NEW.version!=COALESCE((SELECT MAX(version) FROM assurance_review_corrections WHERE review_id=NEW.review_id),0)+1 THEN RAISE(ABORT,'Review correction version must advance once') END;
 SELECT CASE WHEN NEW.version=1 AND NEW.prior_correction_id IS NOT NULL THEN RAISE(ABORT,'First correction has no predecessor') END;
 SELECT CASE WHEN NEW.version>1 AND NOT EXISTS(SELECT 1 FROM assurance_review_corrections p WHERE p.id=NEW.prior_correction_id AND p.review_id=NEW.review_id AND p.version=NEW.version-1) THEN RAISE(ABORT,'Correction predecessor must be the latest version') END;
 SELECT CASE WHEN NEW.mark>(SELECT json_extract(p.data,'$.max_mark') FROM packages p JOIN responses r ON r.package_id=p.id WHERE r.id=NEW.response_id) OR ABS(NEW.mark-(SELECT SUM(json_extract(value,'$.mark')) FROM json_each(NEW.criterion_marks)))>0.00000001 THEN RAISE(ABORT,'Correction total is inconsistent or out of bounds') END;
END;
CREATE TRIGGER IF NOT EXISTS assurance_evidence_link_guard BEFORE INSERT ON assurance_evidence_links BEGIN
 SELECT CASE WHEN NOT EXISTS(SELECT 1 FROM responses WHERE id=NEW.response_id AND course_id=NEW.course_id AND cycle=NEW.cycle AND status IN('submitted','awaiting_review','failed','reviewed','appeal_open')) THEN RAISE(ABORT,'Evidence link must reference current open response cycle') END;
 SELECT CASE WHEN NEW.version!=COALESCE((SELECT MAX(version) FROM assurance_evidence_links WHERE response_id=NEW.response_id AND cycle=NEW.cycle AND criterion_id=NEW.criterion_id AND actor_id=NEW.actor_id),0)+1 THEN RAISE(ABORT,'Evidence link version must advance once') END;
 SELECT CASE WHEN NEW.version=1 AND NEW.prior_link_id IS NOT NULL THEN RAISE(ABORT,'First evidence link has no predecessor') END;
 SELECT CASE WHEN NEW.version>1 AND NOT EXISTS(SELECT 1 FROM assurance_evidence_links p WHERE p.id=NEW.prior_link_id AND p.response_id=NEW.response_id AND p.cycle=NEW.cycle AND p.criterion_id=NEW.criterion_id AND p.actor_id=NEW.actor_id AND p.version=NEW.version-1) THEN RAISE(ABORT,'Evidence predecessor must be the latest matching link') END;
END;
CREATE TRIGGER IF NOT EXISTS assurance_schedule_scope BEFORE INSERT ON assurance_monitor_schedules BEGIN
 SELECT CASE WHEN NOT EXISTS(SELECT 1 FROM governance_assets WHERE id=NEW.asset_id AND course_id=NEW.course_id) THEN RAISE(ABORT,'Monitoring asset course must match') END;
END;
CREATE TRIGGER IF NOT EXISTS assurance_schedule_independent BEFORE INSERT ON assurance_schedule_approvals BEGIN
 SELECT CASE WHEN NEW.approved_by=(SELECT author_id FROM assurance_monitor_schedules WHERE id=NEW.schedule_id) THEN RAISE(ABORT,'Independent monitoring approval required') END;
END;
CREATE TRIGGER IF NOT EXISTS assurance_monitor_run_scope BEFORE INSERT ON assurance_monitor_runs BEGIN
 SELECT CASE WHEN NOT EXISTS(SELECT 1 FROM assurance_monitor_schedules WHERE id=NEW.schedule_id AND course_id=NEW.course_id) THEN RAISE(ABORT,'Monitoring run course must match schedule') END;
END;
CREATE TRIGGER IF NOT EXISTS assurance_review_seals_no_update BEFORE UPDATE ON assurance_review_seals BEGIN SELECT RAISE(ABORT,'Assurance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS assurance_review_seals_no_delete BEFORE DELETE ON assurance_review_seals BEGIN SELECT RAISE(ABORT,'Assurance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS assurance_review_corrections_no_update BEFORE UPDATE ON assurance_review_corrections BEGIN SELECT RAISE(ABORT,'Assurance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS assurance_review_corrections_no_delete BEFORE DELETE ON assurance_review_corrections BEGIN SELECT RAISE(ABORT,'Assurance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS assurance_evidence_links_no_update BEFORE UPDATE ON assurance_evidence_links BEGIN SELECT RAISE(ABORT,'Assurance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS assurance_evidence_links_no_delete BEFORE DELETE ON assurance_evidence_links BEGIN SELECT RAISE(ABORT,'Assurance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS assurance_monitor_schedules_no_update BEFORE UPDATE ON assurance_monitor_schedules BEGIN SELECT RAISE(ABORT,'Assurance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS assurance_monitor_schedules_no_delete BEFORE DELETE ON assurance_monitor_schedules BEGIN SELECT RAISE(ABORT,'Assurance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS assurance_schedule_approvals_no_update BEFORE UPDATE ON assurance_schedule_approvals BEGIN SELECT RAISE(ABORT,'Assurance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS assurance_schedule_approvals_no_delete BEFORE DELETE ON assurance_schedule_approvals BEGIN SELECT RAISE(ABORT,'Assurance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS assurance_schedule_disables_no_update BEFORE UPDATE ON assurance_schedule_disables BEGIN SELECT RAISE(ABORT,'Assurance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS assurance_schedule_disables_no_delete BEFORE DELETE ON assurance_schedule_disables BEGIN SELECT RAISE(ABORT,'Assurance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS assurance_monitor_runs_no_update BEFORE UPDATE ON assurance_monitor_runs BEGIN SELECT RAISE(ABORT,'Assurance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS assurance_monitor_runs_no_delete BEFORE DELETE ON assurance_monitor_runs BEGIN SELECT RAISE(ABORT,'Assurance history is immutable'); END;

-- Offline datasets and research jobs never write official marks.
CREATE TABLE IF NOT EXISTS research_datasets(
 id INTEGER PRIMARY KEY,course_id INTEGER NOT NULL REFERENCES courses(id),title TEXT NOT NULL,
 source_reference TEXT NOT NULL,ethics_reference TEXT NOT NULL,body TEXT NOT NULL,body_sha256 TEXT NOT NULL,
 author_id INTEGER NOT NULL REFERENCES users(id),created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS research_dataset_approvals(
 dataset_id INTEGER PRIMARY KEY REFERENCES research_datasets(id),approved_by INTEGER NOT NULL REFERENCES users(id),
 reason TEXT NOT NULL,approved_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS research_runs(
 id INTEGER PRIMARY KEY,dataset_id INTEGER NOT NULL REFERENCES research_datasets(id),course_id INTEGER NOT NULL REFERENCES courses(id),
 config TEXT NOT NULL,config_sha256 TEXT NOT NULL,requested_by INTEGER NOT NULL REFERENCES users(id),
 idempotency_key TEXT NOT NULL,request_sha256 TEXT NOT NULL,status TEXT NOT NULL CHECK(status IN('queued','running','done','failed','cancelled')),
 lease_token TEXT,lease_until REAL,attempt INTEGER NOT NULL DEFAULT 0,created_at TEXT NOT NULL,updated_at TEXT NOT NULL,
 UNIQUE(requested_by,idempotency_key)
);
CREATE TABLE IF NOT EXISTS research_run_attempts(
 id INTEGER PRIMARY KEY,run_id INTEGER NOT NULL REFERENCES research_runs(id),attempt INTEGER NOT NULL,
 outcome TEXT NOT NULL CHECK(outcome IN('done','failed','recovered')),body TEXT,body_sha256 TEXT,error TEXT,
 started_at TEXT NOT NULL,finished_at TEXT NOT NULL,UNIQUE(run_id,attempt)
);
CREATE INDEX IF NOT EXISTS research_queue ON research_runs(status,id);
CREATE TRIGGER IF NOT EXISTS research_datasets_no_update BEFORE UPDATE ON research_datasets BEGIN SELECT RAISE(ABORT,'Immutable research dataset'); END;
CREATE TRIGGER IF NOT EXISTS research_datasets_no_delete BEFORE DELETE ON research_datasets BEGIN SELECT RAISE(ABORT,'Immutable research dataset'); END;
CREATE TRIGGER IF NOT EXISTS research_approvals_no_update BEFORE UPDATE ON research_dataset_approvals BEGIN SELECT RAISE(ABORT,'Immutable research approval'); END;
CREATE TRIGGER IF NOT EXISTS research_approvals_no_delete BEFORE DELETE ON research_dataset_approvals BEGIN SELECT RAISE(ABORT,'Immutable research approval'); END;
CREATE TRIGGER IF NOT EXISTS research_approval_independent BEFORE INSERT ON research_dataset_approvals
 WHEN NEW.approved_by=(SELECT author_id FROM research_datasets WHERE id=NEW.dataset_id)
 BEGIN SELECT RAISE(ABORT,'Independent dataset approval required'); END;
CREATE TRIGGER IF NOT EXISTS research_runs_identity BEFORE UPDATE ON research_runs
 WHEN NEW.dataset_id!=OLD.dataset_id OR NEW.course_id!=OLD.course_id OR NEW.config!=OLD.config OR NEW.config_sha256!=OLD.config_sha256
 OR NEW.requested_by!=OLD.requested_by OR NEW.idempotency_key!=OLD.idempotency_key OR NEW.request_sha256!=OLD.request_sha256 OR NEW.created_at!=OLD.created_at
 BEGIN SELECT RAISE(ABORT,'Immutable research run configuration'); END;
CREATE TRIGGER IF NOT EXISTS research_runs_no_delete BEFORE DELETE ON research_runs BEGIN SELECT RAISE(ABORT,'Research history retained'); END;
CREATE TRIGGER IF NOT EXISTS research_attempts_no_update BEFORE UPDATE ON research_run_attempts BEGIN SELECT RAISE(ABORT,'Immutable research attempt'); END;
CREATE TRIGGER IF NOT EXISTS research_attempts_no_delete BEFORE DELETE ON research_run_attempts BEGIN SELECT RAISE(ABORT,'Immutable research attempt'); END;

