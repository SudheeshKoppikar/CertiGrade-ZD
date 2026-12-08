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
