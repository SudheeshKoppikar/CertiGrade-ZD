-- Calibration labels, frozen assets and decisions are append-only.
CREATE TABLE IF NOT EXISTS governance_labels(
 id INTEGER PRIMARY KEY,course_id INTEGER NOT NULL REFERENCES courses(id),package_id INTEGER NOT NULL REFERENCES packages(id),
 response_id INTEGER NOT NULL REFERENCES responses(id),result_id INTEGER NOT NULL REFERENCES results(id),cycle INTEGER NOT NULL,
 partition TEXT NOT NULL CHECK(partition IN('calibration','monitoring','test')),snapshot TEXT NOT NULL CHECK(json_valid(snapshot)),snapshot_sha256 TEXT NOT NULL,
 author_id INTEGER NOT NULL REFERENCES users(id),reason TEXT NOT NULL,created_at TEXT NOT NULL,
 revision INTEGER NOT NULL DEFAULT 1 CHECK(revision>0),replaces_label_id INTEGER REFERENCES governance_labels(id),UNIQUE(response_id,cycle,revision));
CREATE TABLE IF NOT EXISTS governance_label_approvals(
 label_id INTEGER PRIMARY KEY REFERENCES governance_labels(id),approved_by INTEGER NOT NULL REFERENCES users(id),approved_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS governance_assets(
 id INTEGER PRIMARY KEY,course_id INTEGER NOT NULL REFERENCES courses(id),package_id INTEGER NOT NULL REFERENCES packages(id),
 title TEXT NOT NULL,version_label TEXT NOT NULL,target TEXT NOT NULL CHECK(target IN('analytic_mark','fuzzy_mark')),
 body TEXT NOT NULL CHECK(json_valid(body)),body_sha256 TEXT NOT NULL,author_id INTEGER NOT NULL REFERENCES users(id),reason TEXT NOT NULL,created_at TEXT NOT NULL,
 UNIQUE(package_id,title,version_label));
CREATE TABLE IF NOT EXISTS governance_asset_approvals(
 asset_id INTEGER PRIMARY KEY REFERENCES governance_assets(id),approved_by INTEGER NOT NULL REFERENCES users(id),approved_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS governance_asset_events(
 id INTEGER PRIMARY KEY,asset_id INTEGER NOT NULL REFERENCES governance_assets(id),status TEXT NOT NULL CHECK(status IN('active','suspended')),
 reason TEXT NOT NULL,actor_id INTEGER NOT NULL REFERENCES users(id),created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS governance_windows(
 id INTEGER PRIMARY KEY,asset_id INTEGER NOT NULL REFERENCES governance_assets(id),course_id INTEGER NOT NULL REFERENCES courses(id),
 body TEXT NOT NULL CHECK(json_valid(body)),body_sha256 TEXT NOT NULL,actor_id INTEGER NOT NULL REFERENCES users(id),created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS governance_window_labels(
 window_id INTEGER NOT NULL REFERENCES governance_windows(id),asset_id INTEGER NOT NULL REFERENCES governance_assets(id),label_id INTEGER NOT NULL REFERENCES governance_labels(id),
 PRIMARY KEY(asset_id,label_id));
CREATE TRIGGER IF NOT EXISTS governance_label_approval_independent BEFORE INSERT ON governance_label_approvals BEGIN
 SELECT CASE WHEN NEW.approved_by=(SELECT author_id FROM governance_labels WHERE id=NEW.label_id) THEN RAISE(ABORT,'Independent reference approval required') END;
END;
CREATE TRIGGER IF NOT EXISTS governance_asset_approval_independent BEFORE INSERT ON governance_asset_approvals BEGIN
 SELECT CASE WHEN NEW.approved_by=(SELECT author_id FROM governance_assets WHERE id=NEW.asset_id) THEN RAISE(ABORT,'Independent asset approval required') END;
END;
CREATE TRIGGER IF NOT EXISTS governance_labels_no_update BEFORE UPDATE ON governance_labels BEGIN SELECT RAISE(ABORT,'Governance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS governance_labels_no_delete BEFORE DELETE ON governance_labels BEGIN SELECT RAISE(ABORT,'Governance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS governance_label_approvals_no_update BEFORE UPDATE ON governance_label_approvals BEGIN SELECT RAISE(ABORT,'Governance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS governance_label_approvals_no_delete BEFORE DELETE ON governance_label_approvals BEGIN SELECT RAISE(ABORT,'Governance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS governance_assets_no_update BEFORE UPDATE ON governance_assets BEGIN SELECT RAISE(ABORT,'Governance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS governance_assets_no_delete BEFORE DELETE ON governance_assets BEGIN SELECT RAISE(ABORT,'Governance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS governance_asset_approvals_no_update BEFORE UPDATE ON governance_asset_approvals BEGIN SELECT RAISE(ABORT,'Governance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS governance_asset_approvals_no_delete BEFORE DELETE ON governance_asset_approvals BEGIN SELECT RAISE(ABORT,'Governance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS governance_asset_events_no_update BEFORE UPDATE ON governance_asset_events BEGIN SELECT RAISE(ABORT,'Governance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS governance_asset_events_no_delete BEFORE DELETE ON governance_asset_events BEGIN SELECT RAISE(ABORT,'Governance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS governance_windows_no_update BEFORE UPDATE ON governance_windows BEGIN SELECT RAISE(ABORT,'Governance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS governance_windows_no_delete BEFORE DELETE ON governance_windows BEGIN SELECT RAISE(ABORT,'Governance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS governance_window_labels_no_update BEFORE UPDATE ON governance_window_labels BEGIN SELECT RAISE(ABORT,'Governance history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS governance_window_labels_no_delete BEFORE DELETE ON governance_window_labels BEGIN SELECT RAISE(ABORT,'Governance history is immutable'); END;
CREATE TABLE IF NOT EXISTS governance_quick_assignments(
 id INTEGER PRIMARY KEY,course_id INTEGER NOT NULL REFERENCES courses(id),asset_id INTEGER NOT NULL REFERENCES governance_assets(id),
 response_id INTEGER NOT NULL REFERENCES responses(id),result_id INTEGER NOT NULL REFERENCES results(id),cycle INTEGER NOT NULL,
 assigned_to INTEGER NOT NULL REFERENCES users(id),assigned_by INTEGER NOT NULL REFERENCES users(id),reason TEXT NOT NULL,
 assessment TEXT NOT NULL CHECK(json_valid(assessment)),created_at TEXT NOT NULL,UNIQUE(asset_id,response_id,result_id,cycle));
CREATE TABLE IF NOT EXISTS governance_quick_decisions(
 assignment_id INTEGER PRIMARY KEY REFERENCES governance_quick_assignments(id),outcome TEXT NOT NULL CHECK(outcome IN('confirm','escalate')),
 reason TEXT NOT NULL,evidence TEXT NOT NULL,checked_by INTEGER NOT NULL REFERENCES users(id),checked_at TEXT NOT NULL);
CREATE TRIGGER IF NOT EXISTS governance_quick_assignment_no_update BEFORE UPDATE ON governance_quick_assignments BEGIN SELECT RAISE(ABORT,'Quick-check assignments are immutable'); END;
CREATE TRIGGER IF NOT EXISTS governance_quick_assignment_no_delete BEFORE DELETE ON governance_quick_assignments BEGIN SELECT RAISE(ABORT,'Quick-check assignments are retained'); END;
CREATE TRIGGER IF NOT EXISTS governance_quick_decision_no_update BEFORE UPDATE ON governance_quick_decisions BEGIN SELECT RAISE(ABORT,'Quick-check decisions are immutable'); END;
CREATE TRIGGER IF NOT EXISTS governance_quick_decision_no_delete BEFORE DELETE ON governance_quick_decisions BEGIN SELECT RAISE(ABORT,'Quick-check decisions are retained'); END;
CREATE TRIGGER IF NOT EXISTS governance_quick_decision_assignee BEFORE INSERT ON governance_quick_decisions BEGIN
 SELECT CASE WHEN NEW.checked_by!=(SELECT assigned_to FROM governance_quick_assignments WHERE id=NEW.assignment_id) THEN RAISE(ABORT,'Only the assigned quick-check owner may decide') END;
END;
CREATE TRIGGER IF NOT EXISTS governance_label_revision_guard BEFORE INSERT ON governance_labels BEGIN
 SELECT CASE WHEN NEW.revision!=COALESCE((SELECT MAX(revision) FROM governance_labels WHERE response_id=NEW.response_id AND cycle=NEW.cycle),0)+1 THEN RAISE(ABORT,'Reference revision must advance exactly once') END;
 SELECT CASE WHEN NEW.revision>1 AND NOT EXISTS(SELECT 1 FROM governance_labels old WHERE old.id=NEW.replaces_label_id AND old.response_id=NEW.response_id AND old.cycle=NEW.cycle AND old.result_id=NEW.result_id AND old.partition=NEW.partition AND old.revision=NEW.revision-1) THEN RAISE(ABORT,'Reference correction must replace the previous matching revision') END;
 SELECT CASE WHEN NEW.revision=1 AND NEW.replaces_label_id IS NOT NULL THEN RAISE(ABORT,'A first reference has no replaced revision') END;
END;
