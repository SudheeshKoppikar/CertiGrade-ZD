"""Opt-in durable ERP/SMTP adapters; local/mock tests never send real messages.

At-least-once transport. Only a destination with durable idempotency can prevent
remote duplicates. A SMTP acceptance is not proof of recipient delivery.
"""
from __future__ import annotations

import hashlib
import http.client
import json
import math
import os
import re
import secrets
import smtplib
import ssl
import time
from email.message import EmailMessage
from urllib.parse import urlsplit

from . import integrations
from .service import AppError, _bool, _id, _json, _now, _sha, _text

ACTIONS = {'delivery_contact_save', 'delivery_contact_disable', 'delivery_queue', 'delivery_retry', 'delivery_cancel'}
READ_ACTIONS = set()
REPORT_ROLES = {'delivery_outbox': {'operator', 'release', 'auditor'}, 'delivery_attempts': {'operator', 'release', 'auditor'}}
REPORT_KINDS = tuple(REPORT_ROLES)
ROLES = {'operator', 'release', 'auditor'}
EMAIL_SUBJECT = 'CertiGrade update available'
EMAIL_BODY = 'An update is available in CertiGrade. Use your institution\'s approved access procedure to view it. This email does not contain results or access credentials.\n'
MAX_REQUEST = 8 * 1024 * 1024
MAX_RECEIPT = 65536
TIMEOUT = 15
LEASE_SECONDS = 180


def _email(value):
    if not isinstance(value, str) or len(value) > 254 or not re.fullmatch(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?\.[A-Za-z]{2,63}", value):
        raise AppError('Enter a plain ASCII email address without display names or line breaks')
    local, domain = value.rsplit('@', 1)
    if len(local) > 64 or local.startswith('.') or local.endswith('.') or '..' in value or any(not part or len(part) > 63 or part.startswith('-') or part.endswith('-') for part in domain.split('.')):
        raise AppError('Invalid email address')
    return local + '@' + domain.lower()


def _event(svc, db, job, actor, action, reason):
    db.execute('INSERT INTO delivery_events(job_id,actor_id,action,reason,created_at) VALUES(?,?,?,?,?)', (job['id'], actor, action, reason, _now()))
    svc._audit(db, actor, 'delivery_' + action, job['id'], job['course_id'], {'channel': job['channel'], 'reason': reason})


def _public(row):
    return {k: row[k] for k in ('id', 'course_id', 'channel', 'batch_id', 'notification_id', 'contact_id', 'contact_revision', 'created_by', 'created_at', 'status', 'attempts', 'receipt', 'last_outcome', 'updated_at', 'payload_sha256', 'target_hash')}


def _job(svc, db, user, job_id):
    row = db.execute('SELECT * FROM delivery_jobs WHERE id=?', (_id(job_id, 'job_id'),)).fetchone()
    if not row:
        raise AppError('Delivery job not found', 404)
    svc._role(user, *({'release'} if row['channel'] == 'erp' else {'operator', 'release'}))
    svc._course(db, user, row['course_id'])
    return row


def _sources(svc, db, job):
    """Resolve fresh authorization, identity and release snapshot in one transaction."""
    actor = svc._user(db, {'id': job['created_by']})
    svc._role(actor, *({'release'} if job['channel'] == 'erp' else {'operator', 'release'}))
    svc._course(db, actor, job['course_id'], live=True)
    if job['channel'] == 'erp':
        batch = db.execute('SELECT * FROM release_export_batches WHERE id=?', (job['batch_id'],)).fetchone()
        if not batch or batch['course_id'] != job['course_id'] or batch['status'] != 'pending':
            raise AppError('Export batch is not pending in this course', 409)
        manifest = integrations._validate_batch(db, batch)
        if batch['content_sha256'] != job['payload_sha256']:
            raise AppError('Delivery payload hash changed', 409)
        return {'channel': 'erp', 'idempotency_key': job['send_key'], 'batch_id': batch['id'],
                'content_sha256': batch['content_sha256'], 'format': batch['format'], 'content': batch['content'], 'manifest': manifest}
    note = db.execute("SELECT * FROM integration_notifications WHERE id=? AND audience='candidate'", (job['notification_id'],)).fetchone()
    contact = db.execute('SELECT * FROM delivery_contacts WHERE id=?', (job['contact_id'],)).fetchone()
    if not note or not contact or note['course_id'] != job['course_id'] or contact['course_id'] != job['course_id'] or contact['candidate_code'] != note['candidate_code'] or not contact['active'] or contact['revision'] != job['contact_revision']:
        raise AppError('Verified recipient mapping changed or is disabled', 409)
    verifier = svc._user(db, {'id': contact['verified_by']})
    svc._role(verifier, 'operator', 'release')
    svc._course(db, verifier, contact['course_id'])
    payload_hash = _sha(_json({'notification_id': note['id'], 'contact_id': contact['id'], 'revision': contact['revision'], 'email': contact['email'], 'subject': EMAIL_SUBJECT, 'body': EMAIL_BODY}))
    if payload_hash != job['payload_sha256']:
        raise AppError('Delivery payload hash changed', 409)
    return {'channel': 'email', 'idempotency_key': job['send_key'], 'content_sha256': payload_hash, 'to': _email(contact['email']), 'subject': EMAIL_SUBJECT, 'body': EMAIL_BODY}


def action(svc, db, user, name, data):
    if name not in ACTIONS:
        raise AppError('Unknown delivery action', 404)
    if name == 'delivery_contact_save':
        svc._role(user, 'operator', 'release')
        cid = svc._course(db, user, data.get('course_id'))
        candidate = _text(data, 'candidate_code', 100)
        email = _email(data.get('email'))
        reason = _text(data, 'reason', 2000)
        if not _bool(data, 'verified'):
            raise AppError('Staff must verify the candidate email against an authoritative register')
        if not db.execute('SELECT 1 FROM responses WHERE course_id=? AND candidate_code=?', (cid, candidate)).fetchone():
            raise AppError('Candidate has no response in this course', 404)
        revision = data.get('revision')
        if type(revision) is not int or revision < 0:
            raise AppError('revision must be zero for a new contact or its current positive revision')
        row = db.execute('SELECT * FROM delivery_contacts WHERE course_id=? AND candidate_code=?', (cid, candidate)).fetchone()
        if (row is None and revision != 0) or (row is not None and revision != row['revision']):
            raise AppError('Contact changed; refresh before saving', 409)
        if row:
            db.execute('UPDATE delivery_contacts SET email=?,revision=revision+1,active=1,verified_by=?,verified_at=?,reason=? WHERE id=?', (email, user['id'], _now(), reason, row['id']))
            cid_contact = row['id']
        else:
            cid_contact = db.execute('INSERT INTO delivery_contacts(course_id,candidate_code,email,revision,active,verified_by,verified_at,reason) VALUES(?,?,?,1,1,?,?,?)', (cid, candidate, email, user['id'], _now(), reason)).lastrowid
        svc._audit(db, user['id'], name, cid_contact, cid, {'candidate_code': candidate, 'email_sha256': _sha(email), 'revision': revision + 1, 'reason': reason})
        return {'id': cid_contact, 'revision': revision + 1, 'active': True}
    if name == 'delivery_contact_disable':
        svc._role(user, 'operator', 'release')
        row = db.execute('SELECT * FROM delivery_contacts WHERE id=?', (_id(data.get('contact_id'), 'contact_id'),)).fetchone()
        if not row:
            raise AppError('Contact not found', 404)
        svc._course(db, user, row['course_id'])
        reason = _text(data, 'reason', 2000)
        revision = _id(data.get('revision'), 'revision')
        if row['revision'] != revision:
            raise AppError('Contact changed; refresh before disabling', 409)
        if not row['active']:
            return {'id': row['id'], 'revision': revision, 'active': False}
        db.execute('UPDATE delivery_contacts SET active=0,revision=revision+1,verified_by=?,verified_at=?,reason=? WHERE id=?', (user['id'], _now(), reason, row['id']))
        svc._audit(db, user['id'], name, row['id'], row['course_id'], {'reason': reason, 'revision': revision + 1})
        return {'id': row['id'], 'revision': revision + 1, 'active': False}
    if name == 'delivery_queue':
        channel = data.get('channel')
        if channel not in ('erp', 'email'):
            raise AppError('channel must be erp or email')
        svc._role(user, *({'release'} if channel == 'erp' else {'operator', 'release'}))
        key = _text(data, 'idempotency_key', 200)
        source_key = 'batch_id' if channel == 'erp' else 'notification_id'
        source_id = _id(data.get(source_key), source_key)
        request_hash = _sha(_json({'channel': channel, source_key: source_id}))
        prior = db.execute('SELECT * FROM delivery_jobs WHERE created_by=? AND idempotency_key=?', (user['id'], key)).fetchone()
        if prior:
            svc._course(db, user, prior['course_id'])
            if prior['request_hash'] != request_hash:
                raise AppError('Idempotency key has different delivery parameters', 409)
            return _public(prior)
        contact = None
        if channel == 'erp':
            source = db.execute('SELECT * FROM release_export_batches WHERE id=?', (source_id,)).fetchone()
            if not source:
                raise AppError('Export batch not found', 404)
            payload_hash = source['content_sha256']
        else:
            source = db.execute("SELECT * FROM integration_notifications WHERE id=? AND audience='candidate'", (source_id,)).fetchone()
            if not source:
                raise AppError('Candidate notification not found', 404)
        cid = svc._course(db, user, source['course_id'], live=True)
        if channel == 'email':
            contact = db.execute('SELECT * FROM delivery_contacts WHERE course_id=? AND candidate_code=? AND active=1', (cid, source['candidate_code'])).fetchone()
            if not contact:
                raise AppError('No staff-verified active email mapping for this candidate', 409)
            payload_hash = _sha(_json({'notification_id': source_id, 'contact_id': contact['id'], 'revision': contact['revision'], 'email': contact['email'], 'subject': EMAIL_SUBJECT, 'body': EMAIL_BODY}))
        existing = db.execute("SELECT * FROM delivery_jobs WHERE channel=? AND " + source_key + "=? AND status NOT IN('blocked','cancelled')", (channel, source_id)).fetchone()
        if existing:
            raise AppError('This source already has a delivery job; inspect or retry that job', 409)
        now = _now()
        job = {'course_id': cid, 'channel': channel, 'batch_id': source_id if channel == 'erp' else None,
               'notification_id': source_id if channel == 'email' else None, 'contact_id': contact['id'] if contact else None,
               'contact_revision': contact['revision'] if contact else None, 'created_by': user['id'], 'payload_sha256': payload_hash, 'send_key': 'certigrade-' + secrets.token_hex(24)}
        _sources(svc, db, job)
        jid = db.execute('INSERT INTO delivery_jobs(course_id,channel,batch_id,notification_id,contact_id,contact_revision,created_by,created_at,idempotency_key,request_hash,send_key,payload_sha256,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',
                         (cid, channel, job['batch_id'], job['notification_id'], job['contact_id'], job['contact_revision'], user['id'], now, key, request_hash, job['send_key'], payload_hash, now)).lastrowid
        job = db.execute('SELECT * FROM delivery_jobs WHERE id=?', (jid,)).fetchone()
        _event(svc, db, job, user['id'], 'queued', 'Staff explicitly queued outbound delivery')
        return _public(job)
    job = _job(svc, db, user, data.get('job_id'))
    reason = _text(data, 'reason', 2000)
    if name == 'delivery_retry':
        if job['status'] == 'queued':
            return _public(job)
        if job['status'] not in ('retryable', 'ambiguous'):
            raise AppError('Only retryable or ambiguous jobs may be retried; reconcile remote receipt first', 409)
        _sources(svc, db, job)
        status = 'queued'
    else:
        if job['status'] == 'cancelled':
            return _public(job)
        if job['status'] in ('sending', 'sent'):
            raise AppError('An in-flight or acknowledged delivery cannot be cancelled', 409)
        status = 'cancelled'
    db.execute('UPDATE delivery_jobs SET status=?,updated_at=? WHERE id=?', (status, _now(), job['id']))
    _event(svc, db, job, user['id'], 'retry' if status == 'queued' else 'cancelled', reason)
    return _public(db.execute('SELECT * FROM delivery_jobs WHERE id=?', (job['id'],)).fetchone())


def state(svc, db, user):
    result = {'contacts': [], 'jobs': [], 'notifications': []}
    if user['role'] not in ROLES:
        return {'delivery': result}
    scope = [r[0] for r in db.execute('SELECT course_id FROM course_members WHERE user_id=?', (user['id'],))]
    for cid in scope:
        if user['role'] in ('operator', 'release'):
            result['notifications'].extend(dict(r) for r in db.execute("SELECT id,course_id,candidate_code,kind,created_at FROM integration_notifications WHERE course_id=? AND audience='candidate' ORDER BY id DESC LIMIT 500", (cid,)))
        for row in db.execute('SELECT * FROM delivery_contacts WHERE course_id=? ORDER BY id', (cid,)):
            item = dict(row)
            if user['role'] == 'auditor':
                item.pop('email')
                item['email_sha256'] = _sha(row['email'])
            result['contacts'].append(item)
        for row in db.execute('SELECT * FROM delivery_jobs WHERE course_id=? ORDER BY id DESC', (cid,)):
            if row['channel'] == 'email' or user['role'] != 'operator':
                item = _public(row)
                item['attempt_history'] = [dict(r) for r in db.execute('SELECT attempt,started_at,finished_at,outcome,receipt FROM delivery_attempts WHERE job_id=? ORDER BY attempt', (row['id'],))]
                item['events'] = [dict(r) for r in db.execute('SELECT actor_id,action,reason,created_at FROM delivery_events WHERE job_id=? ORDER BY id', (row['id'],))]
                result['jobs'].append(item)
    return {'delivery': result}


def report(svc, db, user, data):
    kind = data.get('kind')
    if not isinstance(kind, str) or kind not in REPORT_ROLES:
        raise AppError('Unknown delivery report')
    svc._role(user, *REPORT_ROLES[kind])
    requested = data.get('course_id')
    scope = [svc._course(db, user, requested)] if requested not in (None, '') else [r[0] for r in db.execute('SELECT course_id FROM course_members WHERE user_id=? ORDER BY course_id', (user['id'],))]
    jobs = [r for r in state(svc, db, user)['delivery']['jobs'] if r['course_id'] in scope]
    if kind == 'delivery_outbox':
        columns = ['id', 'course_id', 'channel', 'batch_id', 'notification_id', 'status', 'attempts', 'receipt', 'last_outcome', 'payload_sha256', 'created_at', 'updated_at']
        rows = [{k: j[k] for k in columns} for j in jobs]
    else:
        columns = ['job_id', 'course_id', 'channel', 'attempt', 'started_at', 'finished_at', 'outcome', 'receipt']
        rows = []
        for job in jobs:
            for row in db.execute('SELECT * FROM delivery_attempts WHERE job_id=? ORDER BY attempt', (job['id'],)):
                rows.append({k: job[k] if k in ('course_id', 'channel') else row[k] for k in columns})
    for cid in scope or [None]:
        svc._audit(db, user['id'], 'report_requested', kind, cid, {'kind': kind, 'row_count': sum(r['course_id'] == cid for r in rows)})
    return {'title': 'CertiGrade ' + kind.replace('_', ' ').title(), 'columns': columns, 'rows': rows,
            'metadata': {'kind': kind, 'course_ids': scope, 'generated_at': _now(), 'generated_by': user['id'], 'row_count': len(rows),
                         'status': 'At-least-once transport; SMTP acceptance does not prove delivery; external academic acceptance is separate'}}


def _strict_json(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError('Duplicate receipt JSON key')
            result[key] = value
        return result
    def constant(_):
        raise ValueError('Non-finite receipt JSON number')
    def number(value):
        result = float(value)
        if not math.isfinite(result):
            raise ValueError('Non-finite receipt JSON number')
        return result
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=constant, parse_float=number)


class ConfiguredTransport:
    """Deployment-owned HTTPS or authenticated TLS SMTP. No user endpoint input."""
    def __init__(self, channel):
        if os.environ.get('CERTIGRADE_DELIVERY_ENABLED') != 'true':
            raise AppError('Outbound delivery is disabled by deployment configuration', 503)
        self.channel = channel
        self.context = ssl.create_default_context()
        self.context.minimum_version = ssl.TLSVersion.TLSv1_2
        if channel == 'erp':
            endpoint = os.environ.get('CERTIGRADE_ERP_URL', '')
            self.url = urlsplit(endpoint)
            try:
                port = self.url.port
            except ValueError as exc:
                raise AppError('Invalid configured ERP port', 503) from exc
            if self.url.scheme != 'https' or not self.url.hostname or self.url.username or self.url.password or self.url.fragment or self.url.query or any(ord(c) <= 32 for c in endpoint) or port == 0:
                raise AppError('Configure one HTTPS ERP endpoint without userinfo, query or fragment', 503)
            self.target_hash = _sha(_json({'channel': 'erp', 'url': endpoint}))
            self.token = os.environ.get('CERTIGRADE_ERP_BEARER_TOKEN', '')
            if not self.token or not self.token.isascii() or any(ord(c) < 33 or ord(c) > 126 for c in self.token):
                raise AppError('Configure a valid ERP bearer credential', 503)
        elif channel == 'email':
            self.host = os.environ.get('CERTIGRADE_SMTP_HOST', '')
            self.mode = os.environ.get('CERTIGRADE_SMTP_MODE', 'ssl')
            if not re.fullmatch(r'[A-Za-z0-9.-]{1,253}', self.host) or self.mode not in ('ssl', 'starttls'):
                raise AppError('Configure SMTP host and ssl or starttls mode', 503)
            try:
                self.port = int(os.environ.get('CERTIGRADE_SMTP_PORT', '465' if self.mode == 'ssl' else '587'))
                if not 1 <= self.port <= 65535:
                    raise ValueError()
                self.sender = _email(os.environ.get('CERTIGRADE_SMTP_FROM'))
            except (ValueError, AppError) as exc:
                raise AppError('Configure valid SMTP port and sender', 503) from exc
            self.target_hash = _sha(_json({'channel': 'email', 'host': self.host, 'port': self.port, 'mode': self.mode, 'sender': self.sender}))
            self.username = os.environ.get('CERTIGRADE_SMTP_USER', '')
            self.password = os.environ.get('CERTIGRADE_SMTP_PASSWORD', '')
            if not self.username or not self.password or any(c in self.username for c in '\r\n'):
                raise AppError('Configure SMTP authentication credentials', 503)
        else:
            raise AppError('Unknown delivery channel')

    def __call__(self, payload):
        if payload['channel'] != self.channel:
            raise AppError('Transport channel mismatch', 503)
        if self.channel == 'erp':
            body = _json(payload).encode('utf-8')
            if len(body) > MAX_REQUEST:
                raise AppError('ERP request exceeds configured fixed size limit', 413)
            connection = http.client.HTTPSConnection(self.url.hostname, self.url.port or 443, timeout=TIMEOUT, context=self.context)
            try:
                connection.request('POST', self.url.path or '/', body=body, headers={'Content-Type': 'application/json', 'Accept': 'application/json', 'Authorization': 'Bearer ' + self.token, 'Idempotency-Key': payload['idempotency_key'], 'Content-Length': str(len(body))})
                response = connection.getresponse()
                if response.status not in (200, 201) or response.getheader('Content-Type', '').split(';')[0].strip().lower() != 'application/json':
                    raise AppError('ERP did not return a successful JSON acknowledgment', 502)
                chunks, count, deadline = [], 0, time.monotonic() + TIMEOUT
                while count <= MAX_RECEIPT:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise AppError('ERP receipt deadline exceeded', 502)
                    if connection.sock is not None:
                        connection.sock.settimeout(remaining)
                    chunk = response.read1(min(4096, MAX_RECEIPT + 1 - count))
                    if not chunk:
                        break
                    chunks.append(chunk)
                    count += len(chunk)
                raw = b''.join(chunks)
                if len(raw) > MAX_RECEIPT:
                    raise AppError('ERP receipt exceeds limit', 502)
                return _strict_json(raw)
            finally:
                connection.close()
        message = EmailMessage()
        message['From'] = self.sender
        message['To'] = payload['to']
        message['Subject'] = EMAIL_SUBJECT
        message['Message-ID'] = '<' + payload['idempotency_key'] + '@' + self.sender.rsplit('@', 1)[1] + '>'
        message.set_content(EMAIL_BODY)
        client = smtplib.SMTP_SSL(self.host, self.port, timeout=TIMEOUT, context=self.context) if self.mode == 'ssl' else smtplib.SMTP(self.host, self.port, timeout=TIMEOUT)
        try:
            client.ehlo()
            if self.mode == 'starttls':
                client.starttls(context=self.context)
                client.ehlo()
            client.login(self.username, self.password)
            refused = client.send_message(message, from_addr=self.sender, to_addrs=[payload['to']])
            if refused:
                raise AppError('SMTP recipient refused', 502)
            # QUIT failure after DATA acceptance must not erase the acceptance.
            return {'accepted': True, 'idempotency_key': payload['idempotency_key'], 'content_sha256': payload['content_sha256'], 'receipt': 'SMTP accepted; recipient delivery unconfirmed'}
        finally:
            client.close()


def _receipt(value, payload):
    if not isinstance(value, dict) or value.get('accepted') is not True or value.get('idempotency_key') != payload['idempotency_key'] or value.get('content_sha256') != payload['content_sha256']:
        raise AppError('Destination receipt does not match this delivery', 502)
    receipt = value.get('receipt')
    if not isinstance(receipt, str) or not receipt.strip() or len(receipt) > 200 or any(ord(c) < 32 or ord(c) == 127 for c in receipt):
        raise AppError('Destination receipt must be a short nonempty reference', 502)
    for secret_name in ('CERTIGRADE_ERP_BEARER_TOKEN', 'CERTIGRADE_SMTP_PASSWORD'):
        secret = os.environ.get(secret_name)
        if secret and secret in receipt:
            raise AppError('Destination receipt cannot contain configured credentials', 502)
    return receipt.strip()


def worker_once(svc, transport=None):
    """Claim one durable job, transmit outside transaction, fence acknowledgment.

    transport is an internal callable for test harnesses only, not an API input.
    Explicit retries preserve send_key; SMTP has no guaranteed deduplication.
    """
    with svc._tx() as db:
        now = time.time()
        for stale in db.execute("SELECT * FROM delivery_jobs WHERE status='sending' AND lease_until<=?", (now,)).fetchall():
            db.execute("UPDATE delivery_jobs SET status='ambiguous',last_outcome='lease_expired_remote_outcome_unknown',lease_token=NULL,lease_until=NULL,updated_at=? WHERE id=?", (_now(), stale['id']))
            db.execute("UPDATE delivery_attempts SET finished_at=?,outcome='lease_expired_remote_outcome_unknown' WHERE lease_token=? AND finished_at IS NULL", (_now(), stale['lease_token']))
            _event(svc, db, stale, None, 'ambiguous', 'Worker lease expired; reconcile destination before explicit retry')
    # Commit crash recovery independently: a disabled/misconfigured next channel
    # must not roll back recovery and strand an expired job in sending state.
    with svc._tx() as db:
        now = time.time()
        job = db.execute("SELECT * FROM delivery_jobs WHERE status='queued' ORDER BY id LIMIT 1").fetchone()
        if not job:
            return {'processed': False}
        try:
            payload = _sources(svc, db, job)
        except AppError:
            db.execute("UPDATE delivery_jobs SET status='blocked',last_outcome='source_or_authorization_invalid',updated_at=? WHERE id=?", (_now(), job['id']))
            _event(svc, db, job, None, 'blocked', 'Source release, recipient or authorization is no longer valid')
            return {'processed': True, 'id': job['id'], 'status': 'blocked'}
        # Configuration must be valid before a sending claim is committed.
        selected = transport if transport is not None else ConfiguredTransport(job['channel'])
        target_hash = getattr(selected, 'target_hash', 'injected-test-transport')
        if job['target_hash'] and job['target_hash'] != target_hash:
            db.execute("UPDATE delivery_jobs SET status='blocked',last_outcome='configured_destination_changed',updated_at=? WHERE id=?", (_now(), job['id']))
            _event(svc, db, job, None, 'blocked', 'Configured destination changed; reconcile original destination')
            return {'processed': True, 'id': job['id'], 'status': 'blocked'}
        lease = secrets.token_hex(24)
        db.execute("UPDATE delivery_jobs SET status='sending',attempts=attempts+1,lease_token=?,lease_until=?,updated_at=?,target_hash=? WHERE id=?", (lease, now + LEASE_SECONDS, _now(), target_hash, job['id']))
        db.execute('INSERT INTO delivery_attempts(job_id,attempt,lease_token,started_at) VALUES(?,?,?,?)', (job['id'], job['attempts'] + 1, lease, _now()))
        _event(svc, db, job, None, 'sending', 'Durable attempt claimed')
    receipt, failure = '', None
    try:
        receipt = _receipt(selected(payload), payload)
    except Exception:
        # External exception text can contain credentials, content or addresses.
        failure = 'transport_or_receipt_failed_remote_outcome_unknown'
    with svc._tx() as db:
        current = db.execute('SELECT * FROM delivery_jobs WHERE id=?', (job['id'],)).fetchone()
        if current['status'] != 'sending' or current['lease_token'] != lease:
            return {'processed': True, 'id': job['id'], 'status': 'lease_lost', 'remote_outcome': 'unknown'}
        if current['lease_until'] <= time.time():
            target, outcome = 'ambiguous', 'lease_expired_remote_outcome_unknown'
        elif failure:
            target, outcome = 'retryable', failure
        else:
            try:
                _sources(svc, db, current)
            except AppError:
                target, outcome = 'blocked', 'source_changed_after_send_reconcile_destination'
            else:
                target, outcome = 'sent', 'erp_acknowledged' if current['channel'] == 'erp' else 'smtp_accepted_delivery_unconfirmed'
                if current['channel'] == 'erp':
                    db.execute("UPDATE release_export_batches SET status='acknowledged' WHERE id=?", (current['batch_id'],))
                    event_key = 'delivery:' + current['send_key']
                    db.execute("INSERT INTO release_export_events(batch_id,actor_id,action,reason,receipt,idempotency_key,request_hash,created_at) VALUES(?,?,'acknowledged',?,?,?,?,?)", (current['batch_id'], current['created_by'], 'Configured HTTPS adapter returned matching durable acknowledgment', receipt, event_key, _sha(_json({'job_id': current['id'], 'receipt': receipt})), _now()))
        db.execute('UPDATE delivery_jobs SET status=?,last_outcome=?,receipt=?,lease_token=NULL,lease_until=NULL,updated_at=? WHERE id=?', (target, outcome, receipt, _now(), current['id']))
        db.execute('UPDATE delivery_attempts SET finished_at=?,outcome=?,receipt=? WHERE lease_token=? AND finished_at IS NULL', (_now(), outcome, receipt, lease))
        _event(svc, db, current, None, target, outcome)
        return {'processed': True, 'id': current['id'], 'status': target, 'outcome': outcome}
