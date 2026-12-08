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
