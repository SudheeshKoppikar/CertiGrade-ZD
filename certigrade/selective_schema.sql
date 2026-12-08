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
