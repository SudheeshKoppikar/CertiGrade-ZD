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
