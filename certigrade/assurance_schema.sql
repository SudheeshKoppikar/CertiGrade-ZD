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
