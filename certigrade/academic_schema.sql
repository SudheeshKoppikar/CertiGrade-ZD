-- Academic plans are immutable versions; approvals are separate append-only records.
CREATE TABLE IF NOT EXISTS academic_plans(
 id INTEGER PRIMARY KEY,course_id INTEGER NOT NULL REFERENCES courses(id),
 kind TEXT NOT NULL CHECK(kind IN('grading','exam','course','semester')),title TEXT NOT NULL,
 version_label TEXT NOT NULL,config TEXT NOT NULL CHECK(json_valid(config)),
 revision INTEGER NOT NULL DEFAULT 1 CHECK(revision=1),author_id INTEGER NOT NULL REFERENCES users(id),created_at TEXT NOT NULL,
 UNIQUE(course_id,kind,title,version_label));
CREATE TABLE IF NOT EXISTS academic_plan_approvals(
 plan_id INTEGER PRIMARY KEY REFERENCES academic_plans(id),approved_by INTEGER NOT NULL REFERENCES users(id),approved_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS academic_roster(
 id INTEGER PRIMARY KEY,plan_id INTEGER NOT NULL REFERENCES academic_plans(id),candidate_code TEXT NOT NULL,
 status TEXT NOT NULL CHECK(status IN('present','absent','exempt')),reason TEXT NOT NULL,
 revision INTEGER NOT NULL CHECK(revision>0),author_id INTEGER NOT NULL REFERENCES users(id),created_at TEXT NOT NULL,
 UNIQUE(plan_id,candidate_code,revision));
CREATE TABLE IF NOT EXISTS academic_roster_approvals(
 roster_id INTEGER PRIMARY KEY REFERENCES academic_roster(id),approved_by INTEGER NOT NULL REFERENCES users(id),approved_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS academic_questions(
 id INTEGER PRIMARY KEY,plan_id INTEGER NOT NULL REFERENCES academic_plans(id),candidate_code TEXT NOT NULL,question_id TEXT NOT NULL,
 status TEXT NOT NULL CHECK(status IN('not_attempted','clear')),reason TEXT NOT NULL,
 revision INTEGER NOT NULL CHECK(revision>0),author_id INTEGER NOT NULL REFERENCES users(id),created_at TEXT NOT NULL,
 UNIQUE(plan_id,candidate_code,question_id,revision));
CREATE TABLE IF NOT EXISTS academic_question_approvals(
 entry_id INTEGER PRIMARY KEY REFERENCES academic_questions(id),approved_by INTEGER NOT NULL REFERENCES users(id),approved_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS academic_roster_latest ON academic_roster(plan_id,candidate_code,revision DESC);
CREATE INDEX IF NOT EXISTS academic_question_latest ON academic_questions(plan_id,candidate_code,question_id,revision DESC);
CREATE TRIGGER IF NOT EXISTS academic_plans_no_update BEFORE UPDATE ON academic_plans BEGIN SELECT RAISE(ABORT,'Create a new academic plan version'); END;
CREATE TRIGGER IF NOT EXISTS academic_plans_no_delete BEFORE DELETE ON academic_plans BEGIN SELECT RAISE(ABORT,'Academic plans are retained'); END;
CREATE TRIGGER IF NOT EXISTS academic_plan_approval_guard BEFORE INSERT ON academic_plan_approvals BEGIN
 SELECT CASE WHEN NEW.approved_by=(SELECT author_id FROM academic_plans WHERE id=NEW.plan_id) THEN RAISE(ABORT,'Independent plan approval required') END;
END;
CREATE TRIGGER IF NOT EXISTS academic_roster_approval_guard BEFORE INSERT ON academic_roster_approvals BEGIN
 SELECT CASE WHEN NEW.approved_by=(SELECT author_id FROM academic_roster WHERE id=NEW.roster_id) THEN RAISE(ABORT,'Independent roster approval required') END;
 SELECT CASE WHEN EXISTS(SELECT 1 FROM academic_roster old JOIN academic_roster newer ON newer.plan_id=old.plan_id AND newer.candidate_code=old.candidate_code AND newer.revision>old.revision WHERE old.id=NEW.roster_id) THEN RAISE(ABORT,'Stale roster revision') END;
END;
CREATE TRIGGER IF NOT EXISTS academic_question_approval_guard BEFORE INSERT ON academic_question_approvals BEGIN
 SELECT CASE WHEN NEW.approved_by=(SELECT author_id FROM academic_questions WHERE id=NEW.entry_id) THEN RAISE(ABORT,'Independent question approval required') END;
 SELECT CASE WHEN EXISTS(SELECT 1 FROM academic_questions old JOIN academic_questions newer ON newer.plan_id=old.plan_id AND newer.candidate_code=old.candidate_code AND newer.question_id=old.question_id AND newer.revision>old.revision WHERE old.id=NEW.entry_id) THEN RAISE(ABORT,'Stale question revision') END;
END;
CREATE TRIGGER IF NOT EXISTS academic_roster_no_update BEFORE UPDATE ON academic_roster BEGIN SELECT RAISE(ABORT,'Roster history is append-only'); END;
CREATE TRIGGER IF NOT EXISTS academic_roster_no_delete BEFORE DELETE ON academic_roster BEGIN SELECT RAISE(ABORT,'Roster history is retained'); END;
CREATE TRIGGER IF NOT EXISTS academic_questions_no_update BEFORE UPDATE ON academic_questions BEGIN SELECT RAISE(ABORT,'Question history is append-only'); END;
CREATE TRIGGER IF NOT EXISTS academic_questions_no_delete BEFORE DELETE ON academic_questions BEGIN SELECT RAISE(ABORT,'Question history is retained'); END;
CREATE TRIGGER IF NOT EXISTS academic_plan_approvals_no_update BEFORE UPDATE ON academic_plan_approvals BEGIN SELECT RAISE(ABORT,'Approval is immutable'); END;
CREATE TRIGGER IF NOT EXISTS academic_plan_approvals_no_delete BEFORE DELETE ON academic_plan_approvals BEGIN SELECT RAISE(ABORT,'Approval is retained'); END;
CREATE TRIGGER IF NOT EXISTS academic_roster_approvals_no_update BEFORE UPDATE ON academic_roster_approvals BEGIN SELECT RAISE(ABORT,'Approval is immutable'); END;
CREATE TRIGGER IF NOT EXISTS academic_roster_approvals_no_delete BEFORE DELETE ON academic_roster_approvals BEGIN SELECT RAISE(ABORT,'Approval is retained'); END;
CREATE TRIGGER IF NOT EXISTS academic_question_approvals_no_update BEFORE UPDATE ON academic_question_approvals BEGIN SELECT RAISE(ABORT,'Approval is immutable'); END;
CREATE TRIGGER IF NOT EXISTS academic_question_approvals_no_delete BEFORE DELETE ON academic_question_approvals BEGIN SELECT RAISE(ABORT,'Approval is retained'); END;
CREATE TRIGGER IF NOT EXISTS academic_roster_insert_guard BEFORE INSERT ON academic_roster BEGIN
 SELECT CASE WHEN NOT EXISTS(SELECT 1 FROM academic_plans p JOIN academic_plan_approvals a ON a.plan_id=p.id WHERE p.id=NEW.plan_id AND p.kind='exam') THEN RAISE(ABORT,'An approved exam plan is required') END;
 SELECT CASE WHEN NEW.revision!=COALESCE((SELECT MAX(revision) FROM academic_roster WHERE plan_id=NEW.plan_id AND candidate_code=NEW.candidate_code),0)+1 THEN RAISE(ABORT,'Roster revision must advance exactly once') END;
END;
CREATE TRIGGER IF NOT EXISTS academic_question_insert_guard BEFORE INSERT ON academic_questions BEGIN
 SELECT CASE WHEN NOT EXISTS(SELECT 1 FROM academic_plans p JOIN academic_plan_approvals a ON a.plan_id=p.id WHERE p.id=NEW.plan_id AND p.kind='exam') THEN RAISE(ABORT,'An approved exam plan is required') END;
 SELECT CASE WHEN NEW.revision!=COALESCE((SELECT MAX(revision) FROM academic_questions WHERE plan_id=NEW.plan_id AND candidate_code=NEW.candidate_code AND question_id=NEW.question_id),0)+1 THEN RAISE(ABORT,'Question revision must advance exactly once') END;
 SELECT CASE WHEN NOT EXISTS(SELECT 1 FROM academic_roster WHERE plan_id=NEW.plan_id AND candidate_code=NEW.candidate_code) THEN RAISE(ABORT,'An exam roster entry is required') END;
 SELECT CASE WHEN NOT EXISTS(SELECT 1 FROM academic_plans p,json_each(p.config,'$.groups') g,json_each(g.value,'$.questions') q WHERE p.id=NEW.plan_id AND json_extract(q.value,'$.id')=NEW.question_id) THEN RAISE(ABORT,'Unknown exam question') END;
END;

-- Additive v1.3: retain v1.2 plan rows and CHECK constraints without rebuilding history.
-- IDs share a namespace, allocated under BEGIN IMMEDIATE across both plan tables.
CREATE TABLE IF NOT EXISTS academic_governed_plans(
 id INTEGER PRIMARY KEY,course_id INTEGER NOT NULL REFERENCES courses(id),
 kind TEXT NOT NULL CHECK(kind IN('outcomes','cumulative')),title TEXT NOT NULL,
 version_label TEXT NOT NULL,config TEXT NOT NULL CHECK(json_valid(config)),
 revision INTEGER NOT NULL DEFAULT 1 CHECK(revision=1),author_id INTEGER NOT NULL REFERENCES users(id),created_at TEXT NOT NULL,
 UNIQUE(course_id,kind,title,version_label));
CREATE TABLE IF NOT EXISTS academic_governed_approvals(
 plan_id INTEGER PRIMARY KEY REFERENCES academic_governed_plans(id),approved_by INTEGER NOT NULL REFERENCES users(id),approved_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS academic_surveys(
 id INTEGER PRIMARY KEY,plan_id INTEGER NOT NULL REFERENCES academic_governed_plans(id),outcome_id TEXT NOT NULL,
 population_count INTEGER NOT NULL CHECK(typeof(population_count)='integer' AND population_count>=0),
 respondent_count INTEGER NOT NULL CHECK(typeof(respondent_count)='integer' AND respondent_count>=0 AND respondent_count<=population_count),
 attained_count INTEGER NOT NULL CHECK(typeof(attained_count)='integer' AND attained_count>=0 AND attained_count<=respondent_count),
 reason TEXT NOT NULL,evidence_reference TEXT NOT NULL,revision INTEGER NOT NULL CHECK(revision>0),
 author_id INTEGER NOT NULL REFERENCES users(id),created_at TEXT NOT NULL,
 UNIQUE(plan_id,outcome_id,revision));
CREATE TABLE IF NOT EXISTS academic_survey_approvals(
 survey_id INTEGER PRIMARY KEY REFERENCES academic_surveys(id),approved_by INTEGER NOT NULL REFERENCES users(id),approved_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS academic_survey_latest ON academic_surveys(plan_id,outcome_id,revision DESC);
CREATE TRIGGER IF NOT EXISTS academic_legacy_id_guard AFTER INSERT ON academic_plans BEGIN
 SELECT CASE WHEN EXISTS(SELECT 1 FROM academic_governed_plans WHERE id=NEW.id) THEN RAISE(ABORT,'Academic plan id already exists') END;
END;
CREATE TRIGGER IF NOT EXISTS academic_governed_id_guard AFTER INSERT ON academic_governed_plans BEGIN
 SELECT CASE WHEN EXISTS(SELECT 1 FROM academic_plans WHERE id=NEW.id) THEN RAISE(ABORT,'Academic plan id already exists') END;
END;
CREATE TRIGGER IF NOT EXISTS academic_governed_no_update BEFORE UPDATE ON academic_governed_plans BEGIN SELECT RAISE(ABORT,'Create a new governed plan version'); END;
CREATE TRIGGER IF NOT EXISTS academic_governed_no_delete BEFORE DELETE ON academic_governed_plans BEGIN SELECT RAISE(ABORT,'Governed plans are retained'); END;
CREATE TRIGGER IF NOT EXISTS academic_governed_approval_guard BEFORE INSERT ON academic_governed_approvals BEGIN
 SELECT CASE WHEN NEW.approved_by=(SELECT author_id FROM academic_governed_plans WHERE id=NEW.plan_id) THEN RAISE(ABORT,'Independent plan approval required') END;
END;
CREATE TRIGGER IF NOT EXISTS academic_governed_approvals_no_update BEFORE UPDATE ON academic_governed_approvals BEGIN SELECT RAISE(ABORT,'Approval is immutable'); END;
CREATE TRIGGER IF NOT EXISTS academic_governed_approvals_no_delete BEFORE DELETE ON academic_governed_approvals BEGIN SELECT RAISE(ABORT,'Approval is retained'); END;
CREATE TRIGGER IF NOT EXISTS academic_survey_no_update BEFORE UPDATE ON academic_surveys BEGIN SELECT RAISE(ABORT,'Survey history is append-only'); END;
CREATE TRIGGER IF NOT EXISTS academic_survey_no_delete BEFORE DELETE ON academic_surveys BEGIN SELECT RAISE(ABORT,'Survey history is retained'); END;
CREATE TRIGGER IF NOT EXISTS academic_survey_insert_guard BEFORE INSERT ON academic_surveys BEGIN
 SELECT CASE WHEN NOT EXISTS(SELECT 1 FROM academic_governed_plans p JOIN academic_governed_approvals a ON a.plan_id=p.id WHERE p.id=NEW.plan_id AND p.kind='outcomes') THEN RAISE(ABORT,'An approved outcomes plan is required') END;
 SELECT CASE WHEN NEW.revision!=COALESCE((SELECT MAX(revision) FROM academic_surveys WHERE plan_id=NEW.plan_id AND outcome_id=NEW.outcome_id),0)+1 THEN RAISE(ABORT,'Survey revision must advance exactly once') END;
 SELECT CASE WHEN NOT EXISTS(SELECT 1 FROM academic_governed_plans p,json_each(p.config,'$.outcomes') o WHERE p.id=NEW.plan_id AND json_extract(o.value,'$.id')=NEW.outcome_id) THEN RAISE(ABORT,'Unknown outcome') END;
END;
CREATE TRIGGER IF NOT EXISTS academic_survey_approval_guard BEFORE INSERT ON academic_survey_approvals BEGIN
 SELECT CASE WHEN NEW.approved_by=(SELECT author_id FROM academic_surveys WHERE id=NEW.survey_id) THEN RAISE(ABORT,'Independent survey approval required') END;
 SELECT CASE WHEN EXISTS(SELECT 1 FROM academic_surveys old JOIN academic_surveys newer ON newer.plan_id=old.plan_id AND newer.outcome_id=old.outcome_id AND newer.revision>old.revision WHERE old.id=NEW.survey_id) THEN RAISE(ABORT,'Stale survey revision') END;
END;
CREATE TRIGGER IF NOT EXISTS academic_survey_approvals_no_update BEFORE UPDATE ON academic_survey_approvals BEGIN SELECT RAISE(ABORT,'Approval is immutable'); END;
CREATE TRIGGER IF NOT EXISTS academic_survey_approvals_no_delete BEFORE DELETE ON academic_survey_approvals BEGIN SELECT RAISE(ABORT,'Approval is retained'); END;
