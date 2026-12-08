CREATE TABLE IF NOT EXISTS curriculum_sources (
 id INTEGER PRIMARY KEY, course_id INTEGER NOT NULL REFERENCES courses(id),
 source_key TEXT NOT NULL, title TEXT NOT NULL, version_label TEXT NOT NULL,
 filename TEXT NOT NULL, format TEXT NOT NULL CHECK(format IN('txt','pdf','docx')),
 original BLOB NOT NULL CHECK(length(original) BETWEEN 1 AND 8388608), original_sha256 TEXT NOT NULL CHECK(length(original_sha256)=64),
 rights_basis TEXT NOT NULL CHECK(rights_basis IN('institution_owned','permission','open_license','public_domain')),
 rights_reference TEXT NOT NULL, access_class TEXT NOT NULL CHECK(access_class IN('course','faculty_restricted')),
 effective_from TEXT NOT NULL, effective_until TEXT, parser_json TEXT NOT NULL CHECK(json_valid(parser_json)),
 content_sha256 TEXT NOT NULL CHECK(length(content_sha256)=64), author_id INTEGER NOT NULL REFERENCES users(id), created_at TEXT NOT NULL,
 UNIQUE(course_id,source_key,version_label), CHECK(effective_until IS NULL OR effective_until>=effective_from)
);
CREATE TABLE IF NOT EXISTS curriculum_chunks (
 id INTEGER PRIMARY KEY, source_id INTEGER NOT NULL REFERENCES curriculum_sources(id), chunk_key TEXT NOT NULL,
 ordinal INTEGER NOT NULL CHECK(ordinal>0), anchor TEXT NOT NULL, start_offset INTEGER NOT NULL CHECK(start_offset>=0),
 end_offset INTEGER NOT NULL CHECK(end_offset>start_offset), text TEXT NOT NULL CHECK(length(text) BETWEEN 1 AND 4000),
 text_sha256 TEXT NOT NULL CHECK(length(text_sha256)=64), tags_json TEXT NOT NULL CHECK(json_valid(tags_json)),
 UNIQUE(source_id,chunk_key), UNIQUE(source_id,ordinal)
);
CREATE TABLE IF NOT EXISTS curriculum_source_approvals (
 source_id INTEGER PRIMARY KEY REFERENCES curriculum_sources(id), approved_by INTEGER NOT NULL REFERENCES users(id),
 reason TEXT NOT NULL, approved_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS curriculum_gold_sets (
 id INTEGER PRIMARY KEY, source_id INTEGER NOT NULL REFERENCES curriculum_sources(id), version_label TEXT NOT NULL,
 config_json TEXT NOT NULL CHECK(json_valid(config_json)), config_sha256 TEXT NOT NULL CHECK(length(config_sha256)=64),
 source_sha256 TEXT NOT NULL, author_id INTEGER NOT NULL REFERENCES users(id), created_at TEXT NOT NULL,
 UNIQUE(source_id,version_label)
);
CREATE TABLE IF NOT EXISTS curriculum_gold_approvals (
 gold_id INTEGER PRIMARY KEY REFERENCES curriculum_gold_sets(id), approved_by INTEGER NOT NULL REFERENCES users(id),
 reason TEXT NOT NULL, approved_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS curriculum_gold_runs (
 id INTEGER PRIMARY KEY, gold_id INTEGER NOT NULL REFERENCES curriculum_gold_sets(id), source_id INTEGER NOT NULL REFERENCES curriculum_sources(id),
 result_json TEXT NOT NULL CHECK(json_valid(result_json)), result_sha256 TEXT NOT NULL CHECK(length(result_sha256)=64),
 passed INTEGER NOT NULL CHECK(passed IN(0,1)), actor_id INTEGER NOT NULL REFERENCES users(id), created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS curriculum_source_events (
 id INTEGER PRIMARY KEY, source_id INTEGER NOT NULL REFERENCES curriculum_sources(id),
 action TEXT NOT NULL CHECK(action IN('active','suspended','retired')), gold_run_id INTEGER REFERENCES curriculum_gold_runs(id),
 reason TEXT NOT NULL, actor_id INTEGER NOT NULL REFERENCES users(id), created_at TEXT NOT NULL,
 CHECK(action!='active' OR gold_run_id IS NOT NULL)
);
CREATE TABLE IF NOT EXISTS curriculum_package_gold_sets (
 id INTEGER PRIMARY KEY, package_id INTEGER NOT NULL REFERENCES packages(id), version_label TEXT NOT NULL,
 config_json TEXT NOT NULL CHECK(json_valid(config_json)), config_sha256 TEXT NOT NULL CHECK(length(config_sha256)=64),
 package_sha256 TEXT NOT NULL CHECK(length(package_sha256)=64), author_id INTEGER NOT NULL REFERENCES users(id), created_at TEXT NOT NULL,
 UNIQUE(package_id,version_label)
);
CREATE TABLE IF NOT EXISTS curriculum_package_gold_approvals (
 gold_id INTEGER PRIMARY KEY REFERENCES curriculum_package_gold_sets(id), approved_by INTEGER NOT NULL REFERENCES users(id),
 reason TEXT NOT NULL, approved_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS curriculum_package_gold_runs (
 id INTEGER PRIMARY KEY, gold_id INTEGER NOT NULL REFERENCES curriculum_package_gold_sets(id), package_id INTEGER NOT NULL REFERENCES packages(id),
 result_json TEXT NOT NULL CHECK(json_valid(result_json)), result_sha256 TEXT NOT NULL CHECK(length(result_sha256)=64),
 passed INTEGER NOT NULL CHECK(passed IN(0,1)), actor_id INTEGER NOT NULL REFERENCES users(id), created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS curriculum_package_activations (
 id INTEGER PRIMARY KEY, course_id INTEGER NOT NULL REFERENCES courses(id), assessment_key TEXT NOT NULL,
 package_id INTEGER NOT NULL REFERENCES packages(id), gold_run_id INTEGER REFERENCES curriculum_package_gold_runs(id), status TEXT NOT NULL CHECK(status IN('active','retired')),
 reason TEXT NOT NULL, actor_id INTEGER NOT NULL REFERENCES users(id), created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS curriculum_package_activation_latest ON curriculum_package_activations(course_id,assessment_key,id DESC);
CREATE INDEX IF NOT EXISTS curriculum_source_scope ON curriculum_sources(course_id,source_key);
CREATE INDEX IF NOT EXISTS curriculum_source_event_latest ON curriculum_source_events(source_id,id DESC);
CREATE INDEX IF NOT EXISTS curriculum_gold_latest ON curriculum_gold_sets(source_id,id DESC);
CREATE TRIGGER IF NOT EXISTS curriculum_sources_no_update BEFORE UPDATE ON curriculum_sources BEGIN SELECT RAISE(ABORT,'Curriculum source versions are immutable'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_sources_no_delete BEFORE DELETE ON curriculum_sources BEGIN SELECT RAISE(ABORT,'Curriculum source versions are retained'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_chunks_no_update BEFORE UPDATE ON curriculum_chunks BEGIN SELECT RAISE(ABORT,'Curriculum chunks are immutable'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_chunks_no_delete BEFORE DELETE ON curriculum_chunks BEGIN SELECT RAISE(ABORT,'Curriculum chunks are retained'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_chunks_insert_guard BEFORE INSERT ON curriculum_chunks WHEN EXISTS(SELECT 1 FROM curriculum_source_approvals WHERE source_id=NEW.source_id) BEGIN SELECT RAISE(ABORT,'Approved source chunks cannot change'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_source_approval_guard BEFORE INSERT ON curriculum_source_approvals WHEN NEW.approved_by=(SELECT author_id FROM curriculum_sources WHERE id=NEW.source_id) OR NOT EXISTS(SELECT 1 FROM curriculum_chunks WHERE source_id=NEW.source_id) BEGIN SELECT RAISE(ABORT,'Independent approval of populated source required'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_source_approvals_no_update BEFORE UPDATE ON curriculum_source_approvals BEGIN SELECT RAISE(ABORT,'Source approval is immutable'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_source_approvals_no_delete BEFORE DELETE ON curriculum_source_approvals BEGIN SELECT RAISE(ABORT,'Source approval retained'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_gold_sets_no_update BEFORE UPDATE ON curriculum_gold_sets BEGIN SELECT RAISE(ABORT,'Gold relevance sets are immutable'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_gold_sets_no_delete BEFORE DELETE ON curriculum_gold_sets BEGIN SELECT RAISE(ABORT,'Gold relevance sets retained'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_gold_approval_guard BEFORE INSERT ON curriculum_gold_approvals WHEN NEW.approved_by=(SELECT author_id FROM curriculum_gold_sets WHERE id=NEW.gold_id) BEGIN SELECT RAISE(ABORT,'Gold relevance approval must be independent'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_gold_approvals_no_update BEFORE UPDATE ON curriculum_gold_approvals BEGIN SELECT RAISE(ABORT,'Gold approval immutable'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_gold_approvals_no_delete BEFORE DELETE ON curriculum_gold_approvals BEGIN SELECT RAISE(ABORT,'Gold approval retained'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_gold_runs_no_update BEFORE UPDATE ON curriculum_gold_runs BEGIN SELECT RAISE(ABORT,'Retrieval gate runs immutable'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_gold_runs_no_delete BEFORE DELETE ON curriculum_gold_runs BEGIN SELECT RAISE(ABORT,'Retrieval gate runs retained'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_source_events_no_update BEFORE UPDATE ON curriculum_source_events BEGIN SELECT RAISE(ABORT,'Source lifecycle events immutable'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_source_events_no_delete BEFORE DELETE ON curriculum_source_events BEGIN SELECT RAISE(ABORT,'Source lifecycle events retained'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_source_activation_guard BEFORE INSERT ON curriculum_source_events WHEN NEW.action='active' AND NOT EXISTS(SELECT 1 FROM curriculum_gold_runs r JOIN curriculum_gold_sets g ON g.id=r.gold_id JOIN curriculum_gold_approvals a ON a.gold_id=g.id JOIN curriculum_source_approvals s ON s.source_id=r.source_id WHERE r.id=NEW.gold_run_id AND r.source_id=NEW.source_id AND r.passed=1 AND g.id=(SELECT MAX(id) FROM curriculum_gold_sets WHERE source_id=NEW.source_id)) BEGIN SELECT RAISE(ABORT,'Approved source and current passed gold gate required'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_package_activations_no_update BEFORE UPDATE ON curriculum_package_activations BEGIN SELECT RAISE(ABORT,'Assessment activation history immutable'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_package_activations_no_delete BEFORE DELETE ON curriculum_package_activations BEGIN SELECT RAISE(ABORT,'Assessment activation history retained'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_package_activation_guard BEFORE INSERT ON curriculum_package_activations WHEN NOT EXISTS(SELECT 1 FROM packages p WHERE p.id=NEW.package_id AND p.course_id=NEW.course_id AND (NEW.status='retired' OR (p.status='approved' AND p.author_id!=NEW.actor_id))) BEGIN SELECT RAISE(ABORT,'Independent activation of approved same-course package required'); END;

CREATE INDEX IF NOT EXISTS curriculum_package_gold_latest ON curriculum_package_gold_sets(package_id,id DESC);
CREATE TRIGGER IF NOT EXISTS curriculum_package_gold_sets_no_update BEFORE UPDATE ON curriculum_package_gold_sets BEGIN SELECT RAISE(ABORT,'Package gold validation records are immutable'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_package_gold_sets_no_delete BEFORE DELETE ON curriculum_package_gold_sets BEGIN SELECT RAISE(ABORT,'Package gold validation records are immutable'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_package_gold_approvals_no_update BEFORE UPDATE ON curriculum_package_gold_approvals BEGIN SELECT RAISE(ABORT,'Package gold validation records are immutable'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_package_gold_approvals_no_delete BEFORE DELETE ON curriculum_package_gold_approvals BEGIN SELECT RAISE(ABORT,'Package gold validation records are immutable'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_package_gold_runs_no_update BEFORE UPDATE ON curriculum_package_gold_runs BEGIN SELECT RAISE(ABORT,'Package gold validation records are immutable'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_package_gold_runs_no_delete BEFORE DELETE ON curriculum_package_gold_runs BEGIN SELECT RAISE(ABORT,'Package gold validation records are immutable'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_package_gold_approval_guard BEFORE INSERT ON curriculum_package_gold_approvals WHEN NEW.approved_by=(SELECT author_id FROM curriculum_package_gold_sets WHERE id=NEW.gold_id) BEGIN SELECT RAISE(ABORT,'Package gold relevance approval must be independent'); END;
CREATE TRIGGER IF NOT EXISTS curriculum_package_gold_activation_guard BEFORE INSERT ON curriculum_package_activations WHEN NEW.status='active' AND NOT EXISTS(SELECT 1 FROM curriculum_package_gold_runs r JOIN curriculum_package_gold_sets g ON g.id=r.gold_id JOIN curriculum_package_gold_approvals a ON a.gold_id=g.id WHERE r.id=NEW.gold_run_id AND r.package_id=NEW.package_id AND r.passed=1 AND g.id=(SELECT MAX(id) FROM curriculum_package_gold_sets WHERE package_id=NEW.package_id)) BEGIN SELECT RAISE(ABORT,'Current approved combined-package retrieval gate required'); END;
