PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY,value TEXT NOT NULL);
INSERT OR IGNORE INTO metadata VALUES('schema_version','1');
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
 UNIQUE(package_id,candidate_code),UNIQUE(submitted_by,idempotency_key));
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

