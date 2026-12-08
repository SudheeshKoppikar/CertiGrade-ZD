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
