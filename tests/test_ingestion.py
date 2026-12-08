"""Real PNG/scanned-PDF OCR, permissions, transactional races and preservation."""
import base64
import copy
import io
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image, ImageDraw, ImageFont
from certigrade import ingestion
from certigrade.service import AppError, Service, _json
from certigrade.reports import export
from test_service import PACKAGE, PASSWORD


def scan_bytes(pdf=False):
    im = Image.new('RGB', (1500, 360), 'white')
    font_candidates = ['/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 'C:/Windows/Fonts/arial.ttf']
    font = next((ImageFont.truetype(p, 52) for p in font_candidates if Path(p).exists()), ImageFont.load_default(size=52))
    ImageDraw.Draw(im).text((35, 100), 'Isolation separates processes.', fill='black', font=font)
    out = io.BytesIO()
    im.save(out, format='PDF' if pdf else 'PNG', resolution=120)
    return out.getvalue()


class IngestionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = tempfile.TemporaryDirectory()
        cls.base_path = Path(cls.base.name) / 'base.db'
        svc = Service(cls.base_path)
        svc.initialize()
        cls.users = {'admin': svc.bootstrap_admin('admin', PASSWORD)}
        cls.course = svc.dispatch('course_create', cls.users['admin'], {'code': 'SCAN', 'title': 'Scan course'})['id']
        for name, role in [('owner', 'owner'), ('operator', 'operator'), ('reviewer1', 'reviewer'), ('reviewer2', 'reviewer'), ('moderator', 'moderator'), ('release', 'release'), ('analyst', 'analyst'), ('auditor', 'auditor'), ('outside', 'reviewer')]:
            uid = svc.dispatch('user_create', cls.users['admin'], {'username': name, 'password': PASSWORD, 'role': role})['id']
            cls.users[name] = {'id': uid, 'role': role, 'username': name}
            if name != 'outside':
                svc.dispatch('member_add', cls.users['admin'], {'course_id': cls.course, 'user_id': uid})
        cls.package = svc.dispatch('package_save', cls.users['owner'], {**PACKAGE, 'course_id': cls.course})['id']
        svc.dispatch('package_approve', cls.users['moderator'], {'package_id': cls.package})
        cls.png = scan_bytes()

    @classmethod
    def tearDownClass(cls):
        cls.base.cleanup()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / 'test.db'
        with sqlite3.connect(self.base_path) as source, sqlite3.connect(self.path) as target:
            source.backup(target)
        self.svc = Service(self.path)

    def tearDown(self):
        self.temp.cleanup()

    def action(self, action, who='operator', **data):
        return self.svc.dispatch(action, self.users[who], data)

    def upload(self, candidate='S1', kind='text', raw=None, **changes):
        data = {'package_id': self.package, 'candidate_code': candidate, 'filename': candidate+'.png', 'kind': kind, 'content_base64': base64.b64encode(raw or self.png).decode(), 'idempotency_key': 'upload-'+candidate}
        data.update(changes)
        return self.action('ingestion_upload', **data)

    def draft(self, uploaded, text='Isolation separates processes.'):
        return self.action('ingestion_draft', document_id=uploaded['document_id'], revision=uploaded['revision'], text=text)

    def verify(self, drafted, **changes):
        data = {'document_id': drafted['document_id'], 'revision': drafted['revision'], 'confirmed': True, 'idempotency_key': 'verify-'+str(drafted['document_id'])}
        data.update(changes)
        return self.action('ingestion_verify', **data)

    def test_actual_png_ocr_preserves_hash_and_word_confidence(self):
        up = self.upload()
        result = self.action('ingestion_ocr', document_id=up['id'], revision=1, language='eng')
        self.assertTrue(result['ok'], result)
        self.assertIn('Isolation', result['text'])
        self.assertGreater(result['word_count'], 1)
        self.assertGreater(result['mean_confidence'], 50)
        original = self.action('document_download', document_id=up['id'])
        self.assertEqual(base64.b64decode(original['content_base64']), self.png)
        with self.svc._tx(read_only=True) as db:
            row = db.execute('SELECT * FROM ingestion_ocr_runs').fetchone()
            self.assertIn('tesseract', row['engine'])
            pages = json.loads(row['pages_json'])
            self.assertEqual(pages[0]['image_sha256'], db.execute('SELECT sha256 FROM ingestion_pages').fetchone()[0])
            self.assertIn('conf', pages[0]['tsv'])

    def test_actual_scanned_pdf_render_and_ocr(self):
        up = self.upload(raw=scan_bytes(pdf=True), filename='scan.pdf')
        result = self.action('ingestion_ocr', document_id=up['id'], revision=1, language='eng')
        self.assertTrue(result['ok'], result)
        self.assertIn('Isolation', result['text'])
        page = self.action('document_download', document_id=up['id'], page=1)
        self.assertTrue(base64.b64decode(page['content_base64']).startswith(b'\x89PNG'))

    def test_diagram_independent_human_marking_and_release(self):
        doc = self.draft(self.upload(kind='diagram'), 'Two processes separated by a memory boundary; see original diagram.')
        submitted = self.verify(doc)
        rid = submitted['response_id']
        with self.assertRaises(AppError):
            self.action('enqueue', response_id=rid)
        for who in ['reviewer1', 'reviewer2']:
            self.action('review', who, response_id=rid, mark=8, reason='Inspected original diagram and rubric', feedback='Correct boundary', criterion_marks=[{'id':'c1','mark':4},{'id':'c2','mark':4}])
        self.action('adjudicate', 'moderator', response_id=rid, mark=8, reason='Independent diagram moderation', feedback='Verified diagram')
        self.action('release', 'release', response_id=rid)
        with self.svc._tx(read_only=True) as db:
            self.assertEqual(db.execute('SELECT status FROM responses WHERE id=?', (rid,)).fetchone()[0], 'released')
            self.assertTrue(ingestion.requires_human_review(db, rid))
        self.assertEqual(self.action('document_download', 'reviewer1', document_id=doc['id'])['sha256'], ingestion._hash(self.png))

    def test_text_scan_can_enter_model_queue_after_verification(self):
        rid = self.verify(self.draft(self.upload()))['response_id']
        self.assertEqual(self.action('enqueue', response_id=rid)['status'], 'queued')

    def test_original_access_roles_and_unverified_restriction(self):
        up = self.upload()
        for role in ['admin', 'reviewer1', 'outside', 'analyst', 'auditor']:
            with self.assertRaises(AppError):
                self.action('document_download', role, document_id=up['id'])
        self.verify(self.draft(up))
        for role in ['reviewer1', 'moderator', 'release', 'owner', 'operator']:
            self.assertEqual(self.action('document_download', role, document_id=up['id'])['mime_type'], 'image/png')
        for role in ['analyst', 'auditor', 'outside']:
            with self.assertRaises(AppError):
                self.action('document_download', role, document_id=up['id'])

    def test_immutable_original_revisions_and_verified_content(self):
        up = self.upload()
        draft = self.draft(up)
        second = self.draft(draft, 'Corrected transcription')
        self.verify(second)
        with self.assertRaises(AppError):
            self.draft(second, 'Mutated')
        with self.svc._tx(read_only=True) as db:
            self.assertEqual(db.execute('SELECT count(*) FROM ingestion_drafts').fetchone()[0], 2)
        for sql in ["UPDATE ingestion_documents SET original=x'00'", "DELETE FROM ingestion_pages", "UPDATE ingestion_drafts SET text='changed'", "DELETE FROM ingestion_verifications"]:
            with self.assertRaises(AppError):
                with self.svc._tx() as db:
                    db.execute(sql)

    def test_upload_idempotency_and_conflicting_reuse(self):
        one = self.upload()
        two = self.upload()
        self.assertEqual(one['id'], two['id'])
        self.assertTrue(two['duplicate'])
        with self.assertRaises(AppError):
            self.upload(kind='mixed')

    def test_verification_retry_is_idempotent_only_for_same_request(self):
        doc = self.draft(self.upload())
        one = self.verify(doc)
        two = self.verify(doc)
        self.assertEqual(one['response_id'], two['response_id'])
        self.assertTrue(two['duplicate'])
        with self.assertRaises(AppError):
            self.verify(doc, reason='Changed request')
        with self.assertRaises(AppError):
            self.verify(doc, revision=doc['revision'] + 1)

    def test_original_and_page_corruption_are_detected_before_use(self):
        up = self.upload()
        with self.svc._tx() as db:
            db.execute('DROP TRIGGER ingestion_documents_identity')
            db.execute("UPDATE ingestion_documents SET original=x'0001'")
        for name, data in [('document_download', {'document_id':up['id']}), ('ingestion_ocr', {'document_id':up['id'],'revision':1})]:
            with self.assertRaises(AppError) as error:
                self.action(name, **data)
            self.assertEqual(error.exception.status, 409)
        doc = self.draft(up)
        with self.assertRaises(AppError):
            self.verify(doc)

    def test_normalized_page_corruption_is_detected(self):
        up = self.upload()
        with self.svc._tx() as db:
            db.execute('DROP TRIGGER ingestion_pages_no_update')
            db.execute("UPDATE ingestion_pages SET png=x'0001'")
        with self.assertRaises(AppError):
            self.action('document_download', document_id=up['id'], page=1)
        with self.assertRaises(AppError):
            self.action('ingestion_ocr', document_id=up['id'], revision=1)

    def test_transparency_is_composited_on_white_and_exif_orientation_applied(self):
        alpha = Image.new('RGBA', (12, 20), (0, 0, 0, 0))
        out = io.BytesIO()
        alpha.save(out, 'PNG')
        page = ingestion._image(out.getvalue())
        with Image.open(io.BytesIO(page['png'])) as decoded:
            self.assertEqual(decoded.getpixel((1, 1)), (255, 255, 255))
        jpg = Image.new('RGB', (30, 20), 'white')
        exif = Image.Exif()
        exif[274] = 6
        out = io.BytesIO()
        jpg.save(out, 'JPEG', exif=exif)
        page = ingestion._image(out.getvalue())
        self.assertEqual((page['width'], page['height']), (20, 30))

    def test_pdf_page_count_image_pixels_and_extension_limits(self):
        page = Image.new('RGB', (20, 20), 'white')
        out = io.BytesIO()
        page.save(out, 'PDF', save_all=True, append_images=[page]*10)
        with self.assertRaises(AppError):
            self.upload(raw=out.getvalue(), filename='eleven.pdf')
        out = io.BytesIO()
        Image.new('RGB', (5000, 4000), 'white').save(out, 'PNG')
        with self.assertRaises(AppError):
            self.upload(raw=out.getvalue())
        with self.assertRaises(AppError):
            self.upload(filename='misnamed.pdf')

    def test_invalid_file_oversize_path_language_and_stale_revision(self):
        for changes in [{'filename':'../secret.png'}, {'content_base64':'%%%bad'}, {'kind':'unknown'}, {'content_base64':base64.b64encode(b'<svg/>').decode()}]:
            with self.assertRaises(AppError):
                self.upload(**changes)
        with patch.object(ingestion, 'MAX_BYTES', 2):
            with self.assertRaises(AppError):
                self.upload()
        up = self.upload()
        self.draft(up)
        with self.assertRaises(AppError):
            self.draft(up)
        with self.assertRaises(AppError):
            self.action('ingestion_ocr', document_id=up['id'], revision=2, language='eng;touch')

    def test_ocr_failure_recorded_without_replacing_draft(self):
        doc = self.draft(self.upload(), 'Preserve this draft')
        with patch.object(ingestion, '_ocr', side_effect=AppError('OCR deliberately unavailable', 503)):
            result = self.action('ingestion_ocr', document_id=doc['id'], revision=doc['revision'])
        self.assertFalse(result['ok'])
        with self.svc._tx(read_only=True) as db:
            self.assertEqual(db.execute('SELECT text FROM ingestion_drafts ORDER BY id DESC').fetchone()[0], 'Preserve this draft')
            self.assertEqual(db.execute('SELECT status FROM ingestion_ocr_runs').fetchone()[0], 'failed')

    def test_account_revocation_during_render_prevents_persistence(self):
        original = ingestion.render_document
        def revoke(raw):
            self.action('user_update', 'admin', user_id=self.users['operator']['id'], active=False)
            return original(raw)
        with patch.object(ingestion, 'render_document', side_effect=revoke):
            with self.assertRaises(AppError) as error:
                self.upload()
        self.assertEqual(error.exception.status, 401)
        with self.svc._tx(read_only=True) as db:
            self.assertEqual(db.execute('SELECT count(*) FROM ingestion_documents').fetchone()[0], 0)

    def test_concurrent_draft_while_ocr_runs_prevents_stale_commit(self):
        up = self.upload()
        def edit_during_ocr(pages, language):
            self.draft(up, 'Newer operator edit')
            return {'engine':'fixture', 'language':'eng', 'text':'stale OCR', 'mean_confidence':90, 'word_count':2, 'pages':[]}
        with patch.object(ingestion, '_ocr', side_effect=edit_during_ocr):
            with self.assertRaises(AppError) as error:
                self.action('ingestion_ocr', document_id=up['id'], revision=1)
        self.assertEqual(error.exception.status, 409)
        with self.svc._tx(read_only=True) as db:
            self.assertEqual(db.execute('SELECT count(*) FROM ingestion_ocr_runs').fetchone()[0], 0)
            self.assertEqual(db.execute('SELECT text FROM ingestion_drafts').fetchone()[0], 'Newer operator edit')

    def test_verify_confirmation_role_and_draft_required(self):
        up = self.upload()
        with self.assertRaises(AppError):
            self.verify(up)
        doc = self.draft(up)
        with self.assertRaises(AppError):
            self.verify(doc, confirmed=False)
        with self.assertRaises(AppError):
            self.action('ingestion_verify', 'owner', document_id=doc['id'], revision=doc['revision'], confirmed=True, idempotency_key='owner-verify')

    def test_correction_retains_original_and_replacement_link(self):
        first = self.verify(self.draft(self.upload()))
        self.action('withdraw', response_id=first['response_id'], reason='Incorrect transcription')
        with self.assertRaises(AppError):
            self.action('response_replace', response_id=first['response_id'], reason='Cannot lose image', answer='Changed', source_type='typed', transcription_confirmed=False, idempotency_key='bad')
        second = self.upload(idempotency_key='new-original')
        linked = self.verify(self.draft(second, 'Verified corrected answer'), replaces_response_id=first['response_id'], reason='Original comparison correction')
        with self.svc._tx(read_only=True) as db:
            self.assertEqual(db.execute('SELECT replacement_id FROM response_replacements').fetchone()[0], linked['response_id'])
            self.assertEqual(db.execute('SELECT count(*) FROM ingestion_verifications').fetchone()[0], 2)

    def test_metadata_reports_export_all_formats_without_text_leak(self):
        self.verify(self.draft(self.upload(), 'PRIVATE ORIGINAL TRANSCRIPTION'))
        for who in ['analyst', 'auditor']:
            with self.svc._tx(read_only=True) as db:
                state = ingestion.state(self.svc, db, self.users[who])
                self.assertNotIn('PRIVATE ORIGINAL', _json(state))
                self.assertNotIn('draft_text', state['ingestion'][0])
                for kind in ingestion.REPORT_KINDS:
                    report = ingestion.report(self.svc, db, self.users[who], {'kind':kind})
                    self.assertNotIn('PRIVATE ORIGINAL', _json(report))
                    self.assertTrue(report['rows'])
                    for fmt in ['csv', 'xlsx', 'pdf', 'json']:
                        raw, mime = export(report, fmt)
                        self.assertGreater(len(raw), 30)


if __name__ == '__main__':
    unittest.main()
