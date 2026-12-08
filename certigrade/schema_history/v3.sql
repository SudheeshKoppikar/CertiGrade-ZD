PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY,value TEXT NOT NULL);
INSERT OR IGNORE INTO metadata VALUES('schema_version','3');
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
CREATE TRIGGER IF NOT EXISTS response_update_consistent BEFORE UPDATE ON responses BEGIN
 SELECT CASE WHEN NEW.revision!=OLD.revision+1 THEN RAISE(ABORT,'Response revision must advance exactly once') END;
 SELECT CASE WHEN NEW.cycle!=OLD.cycle AND NOT(NEW.cycle=OLD.cycle+1 AND OLD.status='released' AND NEW.status='appeal_open') THEN RAISE(ABORT,'An appeal must advance the marking cycle') END;
 SELECT CASE WHEN NOT (
  (OLD.status='submitted' AND NEW.status IN('queued','awaiting_review','withdrawn')) OR
  (OLD.status='queued' AND NEW.status IN('running','withdrawn')) OR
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
