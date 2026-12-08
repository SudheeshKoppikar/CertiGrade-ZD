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
