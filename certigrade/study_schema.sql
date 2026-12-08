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
