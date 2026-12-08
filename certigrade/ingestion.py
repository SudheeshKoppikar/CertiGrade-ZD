"""Bounded local scan ingestion, genuine Tesseract OCR and verified image marking.

No original is sent to a remote service. OCR is a transcription draft, never a
mark. Diagram/mixed originals take the existing independent human-marking path.
Expensive native processing happens outside SQLite write transactions.
"""
from __future__ import annotations
import base64
import binascii
import csv
import hashlib
import io
import json
import re
import shutil
import subprocess
import tempfile
import time
import warnings
from pathlib import Path

from .service import AppError, _id, _json, _now, _sha, _text

ACTIONS = {'ingestion_upload', 'ingestion_ocr', 'ingestion_draft', 'ingestion_verify', 'document_download'}
READ_ACTIONS = {'document_download'}
LONG_ACTIONS = {'ingestion_upload', 'ingestion_ocr'}
REPORT_KINDS = {'ingestion_register', 'transcription_audit'}
REPORT_ROLES = {kind: {'owner', 'operator', 'reviewer', 'moderator', 'release', 'analyst', 'auditor'} for kind in REPORT_KINDS}
MAX_BYTES = 8 * 1024 * 1024
MAX_PAGE_PIXELS = 16_000_000
MAX_TOTAL_PIXELS = 40_000_000
MAX_TEXT = 20000
READERS = {'owner', 'operator', 'reviewer', 'moderator', 'release'}
EDITORS = {'owner', 'operator'}
VERIFICATION_STATEMENT = 'I inspected every original page and verified the transcription and diagram description against it.'


def _hash(raw):
    return hashlib.sha256(raw).hexdigest()


def _tool(name):
    path = shutil.which(name)
    if not path:
        raise AppError(f'{name} is not installed or is absent from PATH; see docs/INGESTION.md', 503)
    return path


def _run(command, folder, timeout=30, output_limit=4*1024*1024, watched=()):
    """No shell; wall deadline and bounded stdout/stderr/known generated files."""
    folder = Path(folder)
    with tempfile.TemporaryFile(dir=folder) as stdout, tempfile.TemporaryFile(dir=folder) as stderr:
        try:
            proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr)
        except OSError as exc:
            raise AppError('Local document processing could not start', 503) from exc
        deadline = time.monotonic() + timeout
        try:
            while proc.poll() is None:
                if time.monotonic() > deadline:
                    raise AppError('Local document processing exceeded its time limit', 422)
                sizes = [stdout.seek(0, 2), stderr.seek(0, 2)]
                sizes.extend(p.stat().st_size for p in watched if p.exists())
                if any(size > output_limit for size in sizes):
                    raise AppError('Local document processing exceeded its output limit', 422)
                time.sleep(.02)
            if stdout.seek(0, 2) > output_limit or stderr.seek(0, 2) > output_limit or any(p.exists() and p.stat().st_size > output_limit for p in watched):
                raise AppError('Local document processing exceeded its output limit', 422)
            if proc.returncode:
                raise AppError('Local document processor rejected this file; inspect its format or installed language pack', 422)
            stdout.seek(0)
            return stdout.read(output_limit + 1)
        finally:
            if proc.poll() is None:
                proc.kill()
            proc.wait()


def _image(raw):
    try:
        from PIL import Image, ImageOps, UnidentifiedImageError
    except ImportError as exc:
        raise AppError('Pillow is required for scan ingestion; install requirements.txt', 503) from exc
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(raw)) as src:
                if src.format not in {'PNG', 'JPEG'} or getattr(src, 'n_frames', 1) != 1:
                    raise AppError('Use a single-frame PNG or JPEG image')
                if src.width * src.height > MAX_PAGE_PIXELS:
                    raise AppError('A page may contain at most 16 million pixels', 413)
                src.load()
                oriented = ImageOps.exif_transpose(src).convert('RGBA')
                fixed = Image.new('RGB', oriented.size, 'white')
                fixed.paste(oriented, (0, 0), oriented.getchannel('A'))
                out = io.BytesIO()
                fixed.save(out, format='PNG')
                content = out.getvalue()
                if len(content) > 64*1024*1024:
                    raise AppError('Normalized page exceeds its size limit', 413)
                return {'png': content, 'sha256': _hash(content), 'width': fixed.width, 'height': fixed.height}
    except AppError:
        raise
    except (OSError, ValueError, UnidentifiedImageError, Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        raise AppError('Image is invalid, damaged or too large', 422) from exc


def render_document(raw):
    if raw.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'image/png', [_image(raw)]
    if raw.startswith(b'\xff\xd8\xff'):
        return 'image/jpeg', [_image(raw)]
    if not raw.startswith(b'%PDF-'):
        raise AppError('Only PNG, JPEG and PDF uploads are accepted')
    with tempfile.TemporaryDirectory(prefix='certigrade-render-') as tmp:
        root = Path(tmp)
        source = root / 'original.pdf'
        source.write_bytes(raw)
        info = _run([_tool('pdfinfo'), str(source)], root, output_limit=65536).decode('utf-8', 'replace')
        match = re.search(r'^Pages:\s+(\d+)\s*$', info, re.M)
        if not match or not 1 <= int(match[1]) <= 10:
            raise AppError('A PDF must have between 1 and 10 pages', 413)
        if re.search(r'^Encrypted:\s+yes', info, re.M | re.I):
            raise AppError('Encrypted PDFs are not accepted', 422)
        pages, pixels = [], 0
        deadline = time.monotonic() + 120
        for n in range(1, int(match[1]) + 1):
            dest = root / f'page-{n}'
            png = dest.with_suffix('.png')
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise AppError('PDF rendering exceeded its total time limit', 422)
            _run([_tool('pdftoppm'), '-f', str(n), '-l', str(n), '-r', '120', '-scale-to', '3000', '-singlefile', '-png', str(source), str(dest)], root,
                 timeout=min(30, remaining), output_limit=64*1024*1024, watched=[png])
            if not png.exists():
                raise AppError('PDF renderer did not produce a page', 422)
            page = _image(png.read_bytes())
            pixels += page['width'] * page['height']
            if pixels > MAX_TOTAL_PIXELS:
                raise AppError('Rendered PDF exceeds the total limit of 40 million pixels', 413)
            pages.append(page)
        return 'application/pdf', pages


def _ocr(pages, language):
    if not isinstance(language, str) or not re.fullmatch(r'[a-z]{3}(?:\+[a-z]{3}){0,3}', language):
        raise AppError('Language must use installed Tesseract codes such as eng or eng+mar')
    with tempfile.TemporaryDirectory(prefix='certigrade-ocr-') as tmp:
        root = Path(tmp)
        executable = _tool('tesseract')
        version = _run([executable, '--version'], root, output_limit=65536).decode('utf-8', 'replace').splitlines()[0]
        all_text, confidence, provenance = [], [], []
        deadline = time.monotonic() + 180
        for n, page in enumerate(pages, 1):
            image = root / f'page-{n}.png'
            image.write_bytes(page['png'])
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise AppError('OCR exceeded its total time limit', 422)
            raw = _run([executable, str(image), 'stdout', '-l', language, '--psm', '3', 'tsv'], root,
                       timeout=min(45, remaining), output_limit=4*1024*1024)
            tsv = raw.decode('utf-8', 'strict')
            reader = csv.DictReader(io.StringIO(tsv), delimiter='\t')
            if not reader.fieldnames or not {'level', 'block_num', 'par_num', 'line_num', 'conf', 'text'}.issubset(reader.fieldnames):
                raise AppError('OCR engine returned an invalid TSV schema', 422)
            lines, prior = [], None
            for row in reader:
                if row['level'] != '5' or not row.get('text', '').strip():
                    continue
                line = (row['block_num'], row['par_num'], row['line_num'])
                if line != prior:
                    lines.append([])
                    prior = line
                lines[-1].append(row['text'].strip())
                try:
                    score = float(row['conf'])
                    if 0 <= score <= 100:
                        confidence.append(score)
                except (TypeError, ValueError):
                    raise AppError('OCR confidence output was malformed', 422)
            text = '\n'.join(' '.join(words) for words in lines)
            all_text.append(text)
            provenance.append({'page': n, 'image_sha256': page['sha256'], 'tsv_sha256': _hash(raw), 'tsv': tsv, 'text_sha256': _sha(text)})
        result = '\n\n'.join(all_text)
        if len(result) > MAX_TEXT:
            raise AppError('OCR text exceeds 20,000 characters; split the original into question-specific documents', 413)
        return {'engine': version, 'language': language, 'text': result, 'mean_confidence': sum(confidence)/len(confidence) if confidence else None,
                'word_count': len(confidence), 'pages': provenance}


def _document(svc, db, user, data, edit=False):
    did = _id(data.get('document_id'), 'document_id')
    doc = db.execute('SELECT * FROM ingestion_documents WHERE id=?', (did,)).fetchone()
    if not doc:
        raise AppError('Document not found', 404)
    svc._course(db, user, doc['course_id'], live=edit)
    svc._role(user, *(EDITORS if edit or doc['status'] != 'verified' else READERS))
    if edit:
        if doc['status'] != 'draft':
            raise AppError('Verified documents are immutable; upload a correction and replace the withdrawn response', 409)
        if _id(data.get('revision'), 'revision') != doc['revision']:
            raise AppError('Document changed; refresh before editing', 409)
    return doc


def _upload_request(svc, db, user, data):
    svc._role(user, *EDITORS)
    package = svc._package(db, user, data.get('package_id'), True)
    if package['status'] != 'approved':
        raise AppError('Only approved packages can receive originals', 409)
    candidate = _text(data, 'candidate_code', 100)
    if not re.fullmatch(r'[A-Za-z0-9_.-]{1,100}', candidate):
        raise AppError('Use a pseudonymous candidate code containing letters, digits, dots, underscores or hyphens')
    filename = _text(data, 'filename', 200)
    if '/' in filename or '\\' in filename or ':' in filename or '..' in filename or any(ord(c) < 32 or ord(c) == 127 for c in filename):
        raise AppError('Filename must not contain paths or control characters')
    kind = data.get('kind', 'text')
    if not isinstance(kind, str) or kind not in {'text', 'diagram', 'mixed'}:
        raise AppError('kind must be text, diagram or mixed')
    encoded = data.get('content_base64')
    if not isinstance(encoded, str) or len(encoded) > ((MAX_BYTES+2)//3)*4:
        raise AppError('Upload is limited to 8 MiB', 413)
    try:
        raw = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise AppError('Upload must contain valid base64 file bytes') from exc
    if not 1 <= len(raw) <= MAX_BYTES:
        raise AppError('Upload must contain between 1 byte and 8 MiB', 413)
    key = _text(data, 'idempotency_key', 200)
    request_hash = _sha(_json({'package_id': package['id'], 'candidate_code': candidate, 'filename': filename, 'kind': kind, 'sha256': _hash(raw)}))
    prior = db.execute('SELECT id,revision,page_count,request_hash FROM ingestion_documents WHERE uploaded_by=? AND idempotency_key=?', (user['id'], key)).fetchone()
    if prior and prior['request_hash'] != request_hash:
        raise AppError('This upload idempotency key belongs to different content', 409)
    return package, candidate, filename, kind, raw, key, request_hash, prior


def execute(svc, user, name, data):
    """Long-action entry point; caller must NOT hold a database transaction."""
    if name == 'ingestion_upload':
        with svc._tx(read_only=True) as db:
            actor = svc._user(db, user)
            request = _upload_request(svc, db, actor, data)
            if request[-1]:
                p = request[-1]
                return {'id': p['id'], 'document_id': p['id'], 'revision': p['revision'], 'page_count': p['page_count'], 'duplicate': True}
        mime, pages = render_document(request[4])
        suffixes = {'image/png': {'.png'}, 'image/jpeg': {'.jpg', '.jpeg'}, 'application/pdf': {'.pdf'}}
        if Path(request[2]).suffix.lower() not in suffixes[mime]:
            raise AppError('Filename extension must match its PNG, JPEG or PDF content')
        with svc._tx() as db:
            actor = svc._user(db, user)
            package, candidate, filename, kind, raw, key, digest, prior = _upload_request(svc, db, actor, data)
            if prior:
                return {'id': prior['id'], 'document_id': prior['id'], 'revision': prior['revision'], 'page_count': prior['page_count'], 'duplicate': True}
            now = _now()
            did = db.execute('INSERT INTO ingestion_documents(course_id,package_id,candidate_code,filename,mime_type,kind,original,sha256,page_count,uploaded_by,idempotency_key,request_hash,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                (package['course_id'], package['id'], candidate, filename, mime, kind, raw, _hash(raw), len(pages), actor['id'], key, digest, now, now)).lastrowid
            for n, page in enumerate(pages, 1):
                db.execute('INSERT INTO ingestion_pages VALUES(?,?,?,?,?,?)', (did, n, page['png'], page['sha256'], page['width'], page['height']))
            svc._audit(db, actor['id'], name, did, package['course_id'], {'sha256': _hash(raw), 'page_count': len(pages), 'kind': kind})
            return {'id': did, 'document_id': did, 'revision': 1, 'page_count': len(pages), 'duplicate': False}
    if name != 'ingestion_ocr':
        raise AppError('Unknown long ingestion action', 404)
    language = data.get('language', 'eng')
    # Reject invalid values before invoking native processors.
    if not isinstance(language, str) or not re.fullmatch(r'[a-z]{3}(?:\+[a-z]{3}){0,3}', language):
        raise AppError('Language must use installed Tesseract codes such as eng or eng+mar')
    with svc._tx(read_only=True) as db:
        actor = svc._user(db, user)
        doc = _document(svc, db, actor, data, edit=True)
        pages = [dict(p) for p in db.execute('SELECT * FROM ingestion_pages WHERE document_id=? ORDER BY page_number', (doc['id'],))]
        if _hash(doc['original']) != doc['sha256'] or len(pages) != doc['page_count'] or any(_hash(page['png']) != page['sha256'] for page in pages):
            raise AppError('Stored original or page checksum mismatch; restore a verified backup', 409)
    error, result = None, None
    try:
        result = _ocr(pages, language)
    except AppError as exc:
        error = str(exc)
    with svc._tx() as db:
        actor = svc._user(db, user)
        doc = _document(svc, db, actor, data, edit=True)
        revision = doc['revision'] + 1
        value = result or {'engine': 'tesseract', 'language': language, 'mean_confidence': None, 'word_count': 0, 'pages': [], 'text': ''}
        run_id = db.execute('INSERT INTO ingestion_ocr_runs(document_id,document_revision,engine,language,status,mean_confidence,word_count,text_sha256,pages_json,error,actor_id,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
            (doc['id'], doc['revision'], value['engine'], language, 'failed' if error else 'succeeded', value['mean_confidence'], value['word_count'], None if error else _sha(value['text']), _json(value['pages']), error, actor['id'], _now())).lastrowid
        if not error:
            db.execute('INSERT INTO ingestion_drafts(document_id,revision,text,sha256,source,actor_id,created_at) VALUES(?,?,?,?,?,?,?)', (doc['id'], revision, value['text'], _sha(value['text']), 'ocr', actor['id'], _now()))
        db.execute('UPDATE ingestion_documents SET revision=?,updated_at=? WHERE id=?', (revision, _now(), doc['id']))
        svc._audit(db, actor['id'], name, doc['id'], doc['course_id'], {'run_id': run_id, 'status': 'failed' if error else 'succeeded', 'text_sha256': None if error else _sha(value['text'])})
        return {'id': doc['id'], 'document_id': doc['id'], 'revision': revision, 'ok': not error, 'error': error, 'text': value['text'], 'mean_confidence': value['mean_confidence'], 'word_count': value['word_count'], 'run_id': run_id}


def action(svc, db, user, name, data):
    if name in LONG_ACTIONS:
        raise AppError('Long ingestion actions must run outside a database transaction', 503)
    if name == 'document_download':
        doc = _document(svc, db, user, data)
        if data.get('page') not in (None, ''):
            n = _id(data['page'], 'page')
            page = db.execute('SELECT * FROM ingestion_pages WHERE document_id=? AND page_number=?', (doc['id'], n)).fetchone()
            if not page:
                raise AppError('Page not found', 404)
            raw, mime, filename, digest = page['png'], 'image/png', f'document-{doc["id"]}-page-{n}.png', page['sha256']
        else:
            raw, mime, filename, digest = doc['original'], doc['mime_type'], doc['filename'], doc['sha256']
        if _hash(raw) != digest:
            raise AppError('Stored original or page checksum mismatch; restore a verified backup', 409)
        return {'filename': filename, 'mime_type': mime, 'content_base64': base64.b64encode(raw).decode('ascii'), 'sha256': digest}
    if name == 'ingestion_verify':
        prior_doc = _document(svc, db, user, data)
        if prior_doc['status'] == 'verified':
            svc._role(user, 'operator')
            prior = db.execute('SELECT r.*,v.request_hash AS verification_request_hash FROM ingestion_verifications v JOIN responses r ON r.id=v.response_id WHERE v.document_id=?', (prior_doc['id'],)).fetchone()
            request_hash = _sha(_json({key: data.get(key) for key in ('document_id', 'revision', 'confirmed', 'idempotency_key', 'replaces_response_id', 'reason')}))
            if data.get('confirmed') is True and prior and prior['submitted_by'] == user['id'] and prior['verification_request_hash'] == request_hash:
                return {'id': prior['id'], 'response_id': prior['id'], 'document_id': prior_doc['id'], 'document_revision': prior_doc['revision'], 'revision': prior['revision'], 'status': prior['status'], 'duplicate': True, 'requires_human_review': prior_doc['kind'] in {'diagram', 'mixed'}}
            raise AppError('This document is already verified; use its existing response', 409)
    doc = _document(svc, db, user, data, edit=True)
    revision = doc['revision'] + 1
    if name == 'ingestion_draft':
        text = data.get('text')
        if not isinstance(text, str) or len(text) > MAX_TEXT or '\x00' in text:
            raise AppError('Transcription must be text of at most 20,000 characters')
        _json(text)
        draft = db.execute('INSERT INTO ingestion_drafts(document_id,revision,text,sha256,source,actor_id,created_at) VALUES(?,?,?,?,?,?,?)', (doc['id'], revision, text, _sha(text), 'manual', user['id'], _now())).lastrowid
        db.execute('UPDATE ingestion_documents SET revision=?,updated_at=? WHERE id=?', (revision, _now(), doc['id']))
        svc._audit(db, user['id'], name, doc['id'], doc['course_id'], {'draft_id': draft, 'text_sha256': _sha(text)})
        return {'id': doc['id'], 'document_id': doc['id'], 'revision': revision, 'draft_id': draft}
    if name != 'ingestion_verify':
        raise AppError('Unknown ingestion action', 404)
    svc._role(user, 'operator')
    if data.get('confirmed') is not True:
        raise AppError('Confirm that every original page and the complete transcription were inspected')
    pages = db.execute('SELECT png,sha256 FROM ingestion_pages WHERE document_id=?', (doc['id'],)).fetchall()
    if _hash(doc['original']) != doc['sha256'] or len(pages) != doc['page_count'] or any(_hash(page['png']) != page['sha256'] for page in pages):
        raise AppError('Stored original or page checksum mismatch; restore a verified backup', 409)
    draft = db.execute('SELECT * FROM ingestion_drafts WHERE document_id=? ORDER BY revision DESC LIMIT 1', (doc['id'],)).fetchone()
    if not draft:
        raise AppError('Save a verified transcription or diagram description before submission', 409)
    original = None
    replacement = data.get('replaces_response_id')
    if replacement not in (None, ''):
        original = svc._response(db, user, {'response_id': replacement}, True)
        if original['package_id'] != doc['package_id'] or original['candidate_code'] != doc['candidate_code'] or original['status'] != 'withdrawn':
            raise AppError('A correction must replace a withdrawn response for the same candidate and package', 409)
        if db.execute('SELECT 1 FROM response_replacements WHERE original_id=?', (original['id'],)).fetchone():
            raise AppError('The withdrawn response already has a replacement', 409)
        reason = _text(data, 'reason', 10000)
    submitted = svc._submit(db, user, {'package_id': doc['package_id'], 'candidate_code': doc['candidate_code'], 'answer': draft['text'], 'source_type': 'verified_transcription', 'transcription_confirmed': True, 'idempotency_key': _text(data, 'idempotency_key', 200)}, replaces=original['id'] if original else None)
    if submitted['duplicate']:
        raise AppError('Submission key already belongs to another response; choose a new key', 409)
    request_hash = _sha(_json({key: data.get(key) for key in ('document_id', 'revision', 'confirmed', 'idempotency_key', 'replaces_response_id', 'reason')}))
    db.execute('INSERT INTO ingestion_verifications VALUES(?,?,?,?,?,?,?)', (doc['id'], submitted['id'], draft['id'], user['id'], VERIFICATION_STATEMENT, _now(), request_hash))
    db.execute("UPDATE ingestion_documents SET status='verified',revision=?,updated_at=? WHERE id=?", (revision, _now(), doc['id']))
    if original:
        db.execute('INSERT INTO response_replacements VALUES(?,?,?,?,?)', (original['id'], submitted['id'], reason, user['id'], _now()))
        svc._audit(db, user['id'], 'response_replace', original['id'], doc['course_id'], {'replacement_id': submitted['id'], 'document_id': doc['id'], 'reason': reason})
    svc._audit(db, user['id'], name, doc['id'], doc['course_id'], {'response_id': submitted['id'], 'draft_id': draft['id'], 'original_sha256': doc['sha256'], 'text_sha256': draft['sha256'], 'kind': doc['kind'], 'statement': VERIFICATION_STATEMENT})
    return {**submitted, 'response_id': submitted['id'], 'document_id': doc['id'], 'document_revision': revision, 'requires_human_review': doc['kind'] in {'diagram', 'mixed'}}


def requires_human_review(db, response_id):
    return bool(db.execute("SELECT 1 FROM ingestion_verifications v JOIN ingestion_documents d ON d.id=v.document_id WHERE v.response_id=? AND d.kind IN ('diagram','mixed')", (response_id,)).fetchone())


def has_original(db, response_id):
    return bool(db.execute('SELECT 1 FROM ingestion_verifications WHERE response_id=?', (response_id,)).fetchone())


def state(svc, db, user):
    if user['role'] == 'admin':
        return {'ingestion': []}
    columns = 'd.id,d.course_id,d.package_id,d.candidate_code,d.filename,d.mime_type,d.kind,d.sha256,d.page_count,d.status,d.revision,d.created_at,d.updated_at,d.uploaded_by,v.response_id AS verified_response_id'
    documents = []
    for row in db.execute(f'SELECT {columns} FROM ingestion_documents d JOIN course_members m ON m.course_id=d.course_id LEFT JOIN ingestion_verifications v ON v.document_id=d.id WHERE m.user_id=? ORDER BY d.id DESC', (user['id'],)):
        item = dict(row)
        # Metadata is available to audit/analysis roles; original content is not.
        item['can_download'] = user['role'] in READERS and (item['status'] == 'verified' or user['role'] in EDITORS)
        item['requires_human_review'] = item['kind'] in {'diagram', 'mixed'}
        if user['role'] in EDITORS:
            draft = db.execute('SELECT text FROM ingestion_drafts WHERE document_id=? ORDER BY revision DESC LIMIT 1', (item['id'],)).fetchone()
            item['draft_text'] = draft['text'] if draft else ''
        item['ocr_runs'] = [dict(r) for r in db.execute('SELECT id,document_revision,engine,language,status,mean_confidence,word_count,text_sha256,error,actor_id,created_at FROM ingestion_ocr_runs WHERE document_id=? ORDER BY id', (item['id'],))]
        documents.append(item)
    return {'ingestion': documents}


def report(svc, db, user, data):
    kind = data.get('kind')
    if kind not in REPORT_KINDS:
        raise AppError('Unknown ingestion report', 400)
    svc._role(user, *REPORT_ROLES[kind])
    requested = data.get('course_id')
    course = svc._course(db, user, requested) if requested not in (None, '') else None
    documents = [d for d in state(svc, db, user)['ingestion'] if course is None or d['course_id'] == course]
    rows = []
    if kind == 'ingestion_register':
        columns = ['document_id', 'course_id', 'package_id', 'candidate_code', 'filename', 'mime_type', 'kind', 'original_sha256', 'page_count', 'status', 'revision', 'response_id', 'uploaded_by', 'created_at']
        for d in documents:
            rows.append({'document_id': d['id'], 'course_id': d['course_id'], 'package_id': d['package_id'], 'candidate_code': d['candidate_code'], 'filename': d['filename'], 'mime_type': d['mime_type'], 'kind': d['kind'], 'original_sha256': d['sha256'], 'page_count': d['page_count'], 'status': d['status'], 'revision': d['revision'], 'response_id': d['verified_response_id'], 'uploaded_by': d['uploaded_by'], 'created_at': d['created_at']})
    else:
        columns = ['document_id', 'course_id', 'event_type', 'record_id', 'revision', 'actor_id', 'source_or_engine', 'language', 'status', 'text_sha256', 'mean_confidence', 'word_count', 'response_id', 'created_at']
        for d in documents:
            for draft in db.execute('SELECT * FROM ingestion_drafts WHERE document_id=? ORDER BY revision', (d['id'],)):
                rows.append({'document_id': d['id'], 'course_id': d['course_id'], 'event_type': 'draft', 'record_id': draft['id'], 'revision': draft['revision'], 'actor_id': draft['actor_id'], 'source_or_engine': draft['source'], 'language': None, 'status': 'retained', 'text_sha256': draft['sha256'], 'mean_confidence': None, 'word_count': None, 'response_id': None, 'created_at': draft['created_at']})
            for run in d['ocr_runs']:
                rows.append({'document_id': d['id'], 'course_id': d['course_id'], 'event_type': 'ocr', 'record_id': run['id'], 'revision': run['document_revision'], 'actor_id': run['actor_id'], 'source_or_engine': run['engine'], 'language': run['language'], 'status': run['status'], 'text_sha256': run['text_sha256'], 'mean_confidence': run['mean_confidence'], 'word_count': run['word_count'], 'response_id': None, 'created_at': run['created_at']})
            verified = db.execute('SELECT v.*,f.sha256 FROM ingestion_verifications v JOIN ingestion_drafts f ON f.id=v.draft_id WHERE v.document_id=?', (d['id'],)).fetchone()
            if verified:
                rows.append({'document_id': d['id'], 'course_id': d['course_id'], 'event_type': 'verification', 'record_id': d['id'], 'revision': d['revision'], 'actor_id': verified['verified_by'], 'source_or_engine': 'human_original_comparison', 'language': None, 'status': 'verified', 'text_sha256': verified['sha256'], 'mean_confidence': None, 'word_count': None, 'response_id': verified['response_id'], 'created_at': verified['created_at']})
    return {'title': kind.replace('_', ' ').title(), 'columns': columns, 'rows': rows, 'metadata': {'report_kind': kind, 'course_id': course, 'generated_at': _now(), 'row_count': len(rows), 'note': 'OCR confidence measures engine recognition, not marking accuracy. Original content is excluded from this report.'}}
