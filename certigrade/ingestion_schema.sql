-- Originals and every transcription revision are retained inside database backups.
CREATE TABLE IF NOT EXISTS ingestion_documents (
 id INTEGER PRIMARY KEY, course_id INTEGER NOT NULL REFERENCES courses(id),
 package_id INTEGER NOT NULL REFERENCES packages(id), candidate_code TEXT NOT NULL,
 filename TEXT NOT NULL, mime_type TEXT NOT NULL CHECK(mime_type IN ('image/png','image/jpeg','application/pdf')),
 kind TEXT NOT NULL CHECK(kind IN ('text','diagram','mixed')),
 original BLOB NOT NULL CHECK(length(original)>0 AND length(original)<=8388608),
 sha256 TEXT NOT NULL CHECK(length(sha256)=64), page_count INTEGER NOT NULL CHECK(page_count BETWEEN 1 AND 10),
 uploaded_by INTEGER NOT NULL REFERENCES users(id), idempotency_key TEXT NOT NULL, request_hash TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'draft' CHECK(status IN ('draft','verified')),
 revision INTEGER NOT NULL DEFAULT 1 CHECK(revision>0), created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
 UNIQUE(uploaded_by,idempotency_key)
);
CREATE TABLE IF NOT EXISTS ingestion_pages (
 document_id INTEGER NOT NULL REFERENCES ingestion_documents(id), page_number INTEGER NOT NULL CHECK(page_number BETWEEN 1 AND 10),
 png BLOB NOT NULL, sha256 TEXT NOT NULL CHECK(length(sha256)=64), width INTEGER NOT NULL CHECK(width>0), height INTEGER NOT NULL CHECK(height>0),
 PRIMARY KEY(document_id,page_number), CHECK(width*height<=16000000)
);
CREATE TABLE IF NOT EXISTS ingestion_drafts (
 id INTEGER PRIMARY KEY, document_id INTEGER NOT NULL REFERENCES ingestion_documents(id), revision INTEGER NOT NULL,
 text TEXT NOT NULL CHECK(length(text)<=20000), sha256 TEXT NOT NULL, source TEXT NOT NULL CHECK(source IN ('manual','ocr')),
 actor_id INTEGER NOT NULL REFERENCES users(id), created_at TEXT NOT NULL, UNIQUE(document_id,revision)
);
CREATE TABLE IF NOT EXISTS ingestion_ocr_runs (
 id INTEGER PRIMARY KEY, document_id INTEGER NOT NULL REFERENCES ingestion_documents(id), document_revision INTEGER NOT NULL,
 engine TEXT NOT NULL, language TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('succeeded','failed')),
 mean_confidence REAL CHECK(mean_confidence IS NULL OR mean_confidence BETWEEN 0 AND 100),
 word_count INTEGER NOT NULL CHECK(word_count>=0), text_sha256 TEXT, pages_json TEXT NOT NULL,
 error TEXT, actor_id INTEGER NOT NULL REFERENCES users(id), created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS ingestion_verifications (
 document_id INTEGER PRIMARY KEY REFERENCES ingestion_documents(id), response_id INTEGER NOT NULL UNIQUE REFERENCES responses(id),
 draft_id INTEGER NOT NULL REFERENCES ingestion_drafts(id), verified_by INTEGER NOT NULL REFERENCES users(id),
 statement TEXT NOT NULL, created_at TEXT NOT NULL, request_hash TEXT NOT NULL CHECK(length(request_hash)=64)
);
CREATE INDEX IF NOT EXISTS ingestion_course_idx ON ingestion_documents(course_id,id);
CREATE TRIGGER IF NOT EXISTS ingestion_documents_no_delete BEFORE DELETE ON ingestion_documents BEGIN SELECT RAISE(ABORT,'Original documents are immutable'); END;
CREATE TRIGGER IF NOT EXISTS ingestion_documents_identity BEFORE UPDATE ON ingestion_documents
WHEN NEW.course_id!=OLD.course_id OR NEW.package_id!=OLD.package_id OR NEW.candidate_code!=OLD.candidate_code OR NEW.filename!=OLD.filename OR NEW.mime_type!=OLD.mime_type OR NEW.kind!=OLD.kind OR NEW.original!=OLD.original OR NEW.sha256!=OLD.sha256 OR NEW.page_count!=OLD.page_count OR NEW.uploaded_by!=OLD.uploaded_by OR NEW.idempotency_key!=OLD.idempotency_key OR NEW.request_hash!=OLD.request_hash OR NEW.created_at!=OLD.created_at OR OLD.status='verified' OR NEW.revision!=OLD.revision+1
BEGIN SELECT RAISE(ABORT,'Original identity and verified documents are immutable'); END;
CREATE TRIGGER IF NOT EXISTS ingestion_pages_no_update BEFORE UPDATE ON ingestion_pages BEGIN SELECT RAISE(ABORT,'Pages are immutable'); END;
CREATE TRIGGER IF NOT EXISTS ingestion_pages_no_delete BEFORE DELETE ON ingestion_pages BEGIN SELECT RAISE(ABORT,'Pages are immutable'); END;
CREATE TRIGGER IF NOT EXISTS ingestion_drafts_no_update BEFORE UPDATE ON ingestion_drafts BEGIN SELECT RAISE(ABORT,'Draft history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS ingestion_drafts_no_delete BEFORE DELETE ON ingestion_drafts BEGIN SELECT RAISE(ABORT,'Draft history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS ingestion_ocr_no_update BEFORE UPDATE ON ingestion_ocr_runs BEGIN SELECT RAISE(ABORT,'OCR provenance is immutable'); END;
CREATE TRIGGER IF NOT EXISTS ingestion_ocr_no_delete BEFORE DELETE ON ingestion_ocr_runs BEGIN SELECT RAISE(ABORT,'OCR provenance is immutable'); END;
CREATE TRIGGER IF NOT EXISTS ingestion_verify_no_update BEFORE UPDATE ON ingestion_verifications BEGIN SELECT RAISE(ABORT,'Verification is immutable'); END;
CREATE TRIGGER IF NOT EXISTS ingestion_verify_no_delete BEFORE DELETE ON ingestion_verifications BEGIN SELECT RAISE(ABORT,'Verification is immutable'); END;
CREATE TRIGGER IF NOT EXISTS ingestion_verified_link BEFORE UPDATE OF status ON ingestion_documents WHEN NEW.status='verified' AND NOT EXISTS(SELECT 1 FROM ingestion_verifications WHERE document_id=NEW.id) BEGIN SELECT RAISE(ABORT,'Verification link required'); END;
CREATE TRIGGER IF NOT EXISTS ingestion_verify_consistency BEFORE INSERT ON ingestion_verifications
WHEN NOT EXISTS(SELECT 1 FROM ingestion_documents d JOIN ingestion_drafts f ON f.document_id=d.id JOIN responses r ON r.package_id=d.package_id AND r.candidate_code=d.candidate_code WHERE d.id=NEW.document_id AND f.id=NEW.draft_id AND r.id=NEW.response_id AND d.status='draft' AND r.answer=f.text AND r.answer_hash=f.sha256 AND r.source_type='verified_transcription' AND r.transcription_confirmed=1)
BEGIN SELECT RAISE(ABORT,'Verification must link the original to its exact verified response'); END;
CREATE TRIGGER IF NOT EXISTS ingestion_pages_insert_guard BEFORE INSERT ON ingestion_pages WHEN NOT EXISTS(SELECT 1 FROM ingestion_documents WHERE id=NEW.document_id AND status='draft' AND NEW.page_number<=page_count) BEGIN SELECT RAISE(ABORT,'Invalid original page'); END;
CREATE TRIGGER IF NOT EXISTS ingestion_drafts_insert_guard BEFORE INSERT ON ingestion_drafts WHEN NOT EXISTS(SELECT 1 FROM ingestion_documents WHERE id=NEW.document_id AND status='draft' AND NEW.revision=revision+1) BEGIN SELECT RAISE(ABORT,'Invalid transcription revision'); END;
