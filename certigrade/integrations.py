"""Local candidate portal, appeal intake, notifications and immutable ERP exports.

No credentials, marks, or messages are transmitted to an external service.
Export acknowledgment is an accountable human confirmation of an external import.
"""
from __future__ import annotations

import hashlib
import json
import secrets
import time

from .service import AppError, _bool, _id, _json, _now, _number, _sha, _text
from .reports import export

ACTIONS = {'candidate_token_issue', 'candidate_token_revoke', 'candidate_appeal_decide',
           'release_export_create', 'release_export_fetch', 'release_export_status', 'notification_read'}
READ_ACTIONS = set()
PUBLIC_ACTIONS = {'candidate_access', 'candidate_appeal_request', 'candidate_notification_read'}
REPORT_ROLES = {'integration_outbox': {'release', 'auditor'}, 'candidate_requests': {'operator', 'release', 'auditor'}}
REPORT_KINDS = tuple(REPORT_ROLES)
STAFF_ROLES = {'operator', 'release', 'auditor'}


def _notify(db, course_id, candidate_code, audience, kind, entity_id, message):
    return db.execute('INSERT INTO integration_notifications(course_id,candidate_code,audience,kind,entity_id,message,created_at) VALUES(?,?,?,?,?,?,?)',
                      (course_id, candidate_code, audience, kind, entity_id, message, _now())).lastrowid


def _scope(svc, db, user, course_id, *roles):
    svc._role(user, *roles)
    return svc._course(db, user, course_id)


def _safe_token(row):
    return {k: row[k] for k in ('id', 'course_id', 'candidate_code', 'issued_by', 'created_at', 'expires_at', 'revoked_at', 'revoke_reason')}


def _token(svc, db, data):
    token = data.get('token')
    if not isinstance(token, str) or not 40 <= len(token) <= 200:
        raise AppError('Candidate access token is invalid or expired', 401)
    row = db.execute('SELECT t.* FROM candidate_tokens t JOIN users u ON u.id=t.issued_by '
                     'JOIN course_members m ON m.course_id=t.course_id AND m.user_id=t.issued_by '
                     'WHERE t.token_hash=? AND t.expires_at>? AND t.revoked_at IS NULL AND u.active=1 AND u.role IN(\'operator\',\'release\')',
                     (_sha(token), time.time())).fetchone()
    if not row:
        raise AppError('Candidate access token is invalid or expired', 401)
    return row


def _notifications(db, course_id, candidate_code=None, user_id=None):
    audience = 'staff' if user_id is not None else 'candidate'
    key = f'user:{user_id}' if user_id is not None else f'candidate:{course_id}:{candidate_code}'
    sql = 'SELECT n.*,r.read_at FROM integration_notifications n LEFT JOIN integration_notification_reads r ON r.notification_id=n.id AND r.reader_key=? WHERE n.course_id=? AND n.audience=?'
    params = [key, course_id, audience]
    if audience == 'candidate':
        sql += ' AND n.candidate_code=?'
        params.append(candidate_code)
    return [dict(row) for row in db.execute(sql + ' ORDER BY n.id DESC LIMIT 500', params)]


def _read_notification(svc, db, actor_id, scope, notification_id, audience, reader_key, candidate_code=None):
    row = db.execute('SELECT * FROM integration_notifications WHERE id=?', (_id(notification_id, 'notification_id'),)).fetchone()
    if not row or row['course_id'] != scope or row['audience'] != audience or (audience == 'candidate' and row['candidate_code'] != candidate_code):
        raise AppError('Notification not found in this scope', 404)
    db.execute('INSERT OR IGNORE INTO integration_notification_reads(notification_id,reader_key,read_at) VALUES(?,?,?)', (row['id'], reader_key, _now()))
    receipt = db.execute('SELECT read_at FROM integration_notification_reads WHERE notification_id=? AND reader_key=?', (row['id'], reader_key)).fetchone()[0]
    return {'id': row['id'], 'read_at': receipt}


def _release_fingerprint(row):
    return _sha(_json({k: row[k] for k in ('id', 'course_id', 'package_id', 'candidate_code', 'cycle', 'final_mark', 'released_at', 'feedback')}))


def _validate_batch(db, row):
    if hashlib.sha256(row['content'].encode('utf-8')).hexdigest() != row['content_sha256']:
        raise AppError('Export content integrity check failed', 409)
    try:
        manifest = json.loads(row['manifest'])
        sources = manifest['source_releases']
        if len(sources) != row['row_count'] or manifest['content_sha256'] != row['content_sha256'] or len({s['response_id'] for s in sources}) != len(sources):
            raise ValueError('manifest mismatch')
        for source in sources:
            current = db.execute('SELECT * FROM responses WHERE id=?', (source['response_id'],)).fetchone()
            if not current or current['status'] != 'released' or current['course_id'] != row['course_id'] or current['cycle'] != source['cycle'] or current['released_at'] != source['released_at'] or _release_fingerprint(current) != source['release_fingerprint']:
                raise AppError('Export contains a superseded or appealed release; create a new batch', 409)
    except (ValueError, TypeError, KeyError) as exc:
        raise AppError('Export manifest integrity check failed', 409) from exc
    return manifest


def _batch_summary(db, row):
    result = {k: row[k] for k in ('id', 'course_id', 'package_id', 'format', 'destination', 'row_count', 'created_by', 'created_at', 'status', 'content_sha256')}
    try:
        _validate_batch(db, row)
        result['current'] = True
    except AppError:
        result['current'] = False
    result['events'] = [dict(r) for r in db.execute('SELECT id,actor_id,action,reason,receipt,created_at FROM release_export_events WHERE batch_id=? ORDER BY id', (row['id'],))]
    return result


def _batch(svc, db, user, data):
    svc._role(user, 'release')
    row = db.execute('SELECT * FROM release_export_batches WHERE id=?', (_id(data.get('batch_id'), 'batch_id'),)).fetchone()
    if not row:
        raise AppError('Export batch not found', 404)
    svc._course(db, user, row['course_id'])
    return row


def action(svc, db, user, name, data):
    if name not in ACTIONS:
        raise AppError('Unknown integration action', 404)
    if name == 'candidate_token_issue':
        cid = _scope(svc, db, user, data.get('course_id'), 'operator', 'release')
        candidate = _text(data, 'candidate_code', 100)
        hours = _number(data.get('expires_hours', 24), 'expires_hours', 1, 720)
        if not db.execute('SELECT 1 FROM responses WHERE course_id=? AND candidate_code=?', (cid, candidate)).fetchone():
            raise AppError('Candidate has no response in this course', 404)
        raw = secrets.token_urlsafe(32)
        expiry = time.time() + hours * 3600
        tid = db.execute('INSERT INTO candidate_tokens(course_id,candidate_code,token_hash,issued_by,created_at,expires_at) VALUES(?,?,?,?,?,?)',
                         (cid, candidate, _sha(raw), user['id'], _now(), expiry)).lastrowid
        svc._audit(db, user['id'], name, tid, cid, {'candidate_code': candidate, 'expires_at': expiry})
        return {'id': tid, 'token': raw, 'expires_at': expiry, 'course_id': cid, 'candidate_code': candidate}
    if name == 'candidate_token_revoke':
        svc._role(user, 'operator', 'release')
        row = db.execute('SELECT * FROM candidate_tokens WHERE id=?', (_id(data.get('token_id'), 'token_id'),)).fetchone()
        if not row:
            raise AppError('Candidate token not found', 404)
        svc._course(db, user, row['course_id'])
        reason = _text(data, 'reason', 2000)
        if row['revoked_at']:
            return {'id': row['id'], 'revoked': True}
        db.execute('UPDATE candidate_tokens SET revoked_at=?,revoked_by=?,revoke_reason=? WHERE id=?', (_now(), user['id'], reason, row['id']))
        svc._audit(db, user['id'], name, row['id'], row['course_id'], {'reason': reason})
        return {'id': row['id'], 'revoked': True}
    if name == 'candidate_appeal_decide':
        svc._role(user, 'operator')
        req = db.execute('SELECT * FROM candidate_requests WHERE id=?', (_id(data.get('request_id'), 'request_id'),)).fetchone()
        if not req:
            raise AppError('Candidate appeal request not found', 404)
        svc._course(db, user, req['course_id'])
        decision = data.get('decision')
        if decision not in ('accepted', 'rejected'):
            raise AppError('decision must be accepted or rejected')
        reason = _text(data, 'reason', 10000)
        if decision == 'accepted' and not _bool(data, 'identity_confirmed'):
            raise AppError('Confirm candidate identity before accepting an appeal')
        if req['status'] != 'pending':
            if req['status'] == decision and req['decision_reason'] == reason and req['decided_by'] == user['id']:
                return {'id': req['id'], 'status': req['status'], 'appeal_id': req['appeal_id']}
            raise AppError('This candidate request has already been decided', 409)
        aid = None
        if decision == 'accepted':
            current = db.execute('SELECT * FROM responses WHERE id=?', (req['response_id'],)).fetchone()
            if current['status'] != 'released' or current['cycle'] != req['cycle'] or current['released_at'] != req['source_released_at']:
                raise AppError('This request concerns a superseded release; reject it and request a new appeal', 409)
            aid = svc._action_appeal(db, user, {'response_id': req['response_id'], 'reason': req['reason']})['appeal_id']
        db.execute('UPDATE candidate_requests SET status=?,decision_reason=?,decided_by=?,decided_at=?,appeal_id=? WHERE id=?',
                   (decision, reason, user['id'], _now(), aid, req['id']))
        _notify(db, req['course_id'], req['candidate_code'], 'candidate', 'appeal_decision', req['id'], f'Appeal request {req["id"]} {decision}. {reason}')
        svc._audit(db, user['id'], name, req['id'], req['course_id'], {'decision': decision, 'appeal_id': aid, 'identity_confirmed': decision == 'accepted'})
        return {'id': req['id'], 'status': decision, 'appeal_id': aid}
    if name == 'release_export_create':
        cid = _scope(svc, db, user, data.get('course_id'), 'release')
        fmt = data.get('format', 'csv')
        if fmt not in ('csv', 'json'):
            raise AppError('Integration exports support csv or json')
        destination = _text(data, 'destination', 200)
        key = _text(data, 'idempotency_key', 200)
        pid = _id(data['package_id'], 'package_id') if data.get('package_id') not in (None, '') else None
        if pid and svc._package(db, user, pid)['course_id'] != cid:
            raise AppError('Package belongs to another course', 400)
        digest = _sha(_json({'course_id': cid, 'package_id': pid, 'format': fmt, 'destination': destination}))
        existing = db.execute('SELECT * FROM release_export_batches WHERE created_by=? AND idempotency_key=?', (user['id'], key)).fetchone()
        if existing:
            if existing['request_hash'] != digest:
                raise AppError('Idempotency key has different export parameters', 409)
            return _batch_summary(db, existing)
        sql = "SELECT * FROM responses WHERE course_id=? AND status='released'"
        params = [cid]
        if pid:
            sql += ' AND package_id=?'
            params.append(pid)
        records = list(db.execute(sql + ' ORDER BY package_id,candidate_code,id', params))
        if not records:
            raise AppError('No current released results in this scope', 409)
        created = _now()
        columns = ['course_id', 'package_id', 'response_id', 'candidate_code', 'mark', 'max_mark', 'cycle', 'released_at', 'feedback']
        rows = []
        for r in records:
            package = json.loads(db.execute('SELECT data FROM packages WHERE id=?', (r['package_id'],)).fetchone()[0])
            rows.append({'course_id': cid, 'package_id': r['package_id'], 'response_id': r['id'], 'candidate_code': r['candidate_code'], 'mark': r['final_mark'], 'max_mark': package['max_mark'], 'cycle': r['cycle'], 'released_at': r['released_at'], 'feedback': r['feedback']})
        report_data = {'title': 'CertiGrade released-results integration export', 'columns': columns, 'rows': rows,
                       'metadata': {'generated_at': created, 'status': 'Current released results at snapshot time; validate again before import', 'destination': destination, 'row_count': len(rows)}}
        content, _ = export(report_data, fmt)
        content_hash = hashlib.sha256(content).hexdigest()
        manifest = {'version': 1, 'course_id': cid, 'package_id': pid, 'format': fmt, 'destination': destination, 'created_at': created,
                    'content_sha256': content_hash, 'row_count': len(rows), 'source_releases': [
                        {'response_id': r['id'], 'cycle': r['cycle'], 'released_at': r['released_at'], 'release_fingerprint': _release_fingerprint(r)} for r in records]}
        bid = db.execute('INSERT INTO release_export_batches(course_id,package_id,format,destination,content,content_sha256,manifest,row_count,created_by,created_at,idempotency_key,request_hash) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
                         (cid, pid, fmt, destination, content.decode('utf-8'), content_hash, _json(manifest), len(rows), user['id'], created, key, digest)).lastrowid
        db.execute('INSERT INTO release_export_events(batch_id,actor_id,action,reason,idempotency_key,request_hash,created_at) VALUES(?,?,?,?,?,?,?)',
                   (bid, user['id'], 'created', 'Immutable release snapshot created', '__created__', digest, created))
        svc._audit(db, user['id'], name, bid, cid, {'destination': destination, 'format': fmt, 'row_count': len(rows), 'content_sha256': content_hash})
        return _batch_summary(db, db.execute('SELECT * FROM release_export_batches WHERE id=?', (bid,)).fetchone())
    if name == 'release_export_fetch':
        row = _batch(svc, db, user, data)
        manifest = _validate_batch(db, row)
        svc._audit(db, user['id'], name, row['id'], row['course_id'], {'content_sha256': row['content_sha256']})
        return {'id': row['id'], 'filename': f'certigrade_release_{row["id"]}.{row["format"]}', 'content': row['content'],
                'content_type': 'text/csv; charset=utf-8' if row['format'] == 'csv' else 'application/json; charset=utf-8', 'manifest': manifest, 'status': row['status']}
    if name == 'release_export_status':
        row = _batch(svc, db, user, data)
        target = data.get('status')
        if target not in ('failed', 'retry', 'acknowledged'):
            raise AppError('status must be failed, retry, or acknowledged')
        reason = _text(data, 'reason', 2000)
        receipt = _text(data, 'receipt', 2000, target == 'acknowledged')
        key = _text(data, 'idempotency_key', 200)
        if key == '__created__':
            raise AppError('Reserved idempotency key')
        digest = _sha(_json({'status': target, 'reason': reason, 'receipt': receipt, 'actor_id': user['id']}))
        prior = db.execute('SELECT * FROM release_export_events WHERE batch_id=? AND idempotency_key=?', (row['id'], key)).fetchone()
        # Even an idempotent ACK must never validate a now superseded snapshot.
        if target in ('acknowledged', 'retry'):
            _validate_batch(db, row)
        if prior:
            if prior['request_hash'] != digest:
                raise AppError('Idempotency key has different event parameters', 409)
            return _batch_summary(db, row)
        if target == 'retry' and row['status'] != 'failed' or target in ('failed', 'acknowledged') and row['status'] != 'pending':
            raise AppError('Invalid export status transition', 409)
        next_status = 'pending' if target == 'retry' else target
        db.execute('UPDATE release_export_batches SET status=? WHERE id=?', (next_status, row['id']))
        eid = db.execute('INSERT INTO release_export_events(batch_id,actor_id,action,reason,receipt,idempotency_key,request_hash,created_at) VALUES(?,?,?,?,?,?,?,?)',
                         (row['id'], user['id'], target, reason, receipt, key, digest, _now())).lastrowid
        svc._audit(db, user['id'], name, row['id'], row['course_id'], {'event_id': eid, 'status': next_status, 'receipt': receipt})
        _notify(db, row['course_id'], None, 'staff', 'export_status', row['id'], f'Export batch {row["id"]}: {next_status}.')
        return _batch_summary(db, db.execute('SELECT * FROM release_export_batches WHERE id=?', (row['id'],)).fetchone())
    if name == 'notification_read':
        svc._role(user, *STAFF_ROLES)
        nid = _id(data.get('notification_id'), 'notification_id')
        note = db.execute('SELECT course_id FROM integration_notifications WHERE id=?', (nid,)).fetchone()
        if not note:
            raise AppError('Notification not found', 404)
        cid = svc._course(db, user, note['course_id'])
        return _read_notification(svc, db, user['id'], cid, nid, 'staff', f'user:{user["id"]}')


def public_action(svc, name, data):
    if name not in PUBLIC_ACTIONS:
        raise AppError('Unknown candidate action', 404)
    if not isinstance(data, dict):
        raise AppError('Request data must be an object')
    _json(data)
    with svc._tx(read_only=name == 'candidate_access') as db:
        token = _token(svc, db, data)
        cid, candidate = token['course_id'], token['candidate_code']
        if name == 'candidate_access':
            results = []
            for row in db.execute("SELECT r.id,r.package_id,r.cycle,r.final_mark,r.feedback,r.released_at,p.title,p.version_label,p.data FROM responses r JOIN packages p ON p.id=r.package_id WHERE r.course_id=? AND r.candidate_code=? AND r.status='released' ORDER BY r.package_id,r.id", (cid, candidate)):
                results.append({'response_id': row['id'], 'package_id': row['package_id'], 'title': row['title'], 'version_label': row['version_label'], 'mark': row['final_mark'], 'max_mark': json.loads(row['data'])['max_mark'], 'feedback': row['feedback'], 'cycle': row['cycle'], 'released_at': row['released_at']})
            requests = [dict(r) for r in db.execute('SELECT id,response_id,cycle,reason,status,decision_reason,created_at,decided_at FROM candidate_requests WHERE course_id=? AND candidate_code=? ORDER BY id DESC', (cid, candidate))]
            return {'course_id': cid, 'candidate_code': candidate, 'expires_at': token['expires_at'], 'results': results, 'requests': requests, 'notifications': _notifications(db, cid, candidate_code=candidate)}
        if name == 'candidate_notification_read':
            return _read_notification(svc, db, None, cid, data.get('notification_id'), 'candidate', f'candidate:{cid}:{candidate}', candidate)
        rid = _id(data.get('response_id'), 'response_id')
        reason = _text(data, 'reason', 8000)
        key = _text(data, 'idempotency_key', 200)
        digest = _sha(_json({'response_id': rid, 'reason': reason}))
        existing = db.execute('SELECT * FROM candidate_requests WHERE course_id=? AND candidate_code=? AND idempotency_key=?', (cid, candidate, key)).fetchone()
        if existing:
            if existing['request_hash'] != digest:
                raise AppError('Idempotency key has different appeal parameters', 409)
            return {'id': existing['id'], 'status': existing['status']}
        row = db.execute('SELECT * FROM responses WHERE id=? AND course_id=? AND candidate_code=?', (rid, cid, candidate)).fetchone()
        if not row:
            raise AppError('Released result not found', 404)
        if row['status'] != 'released':
            raise AppError('Only a current released result can be appealed', 409)
        prior = db.execute('SELECT * FROM candidate_requests WHERE response_id=? AND cycle=?', (rid, row['cycle'])).fetchone()
        if prior:
            raise AppError('An appeal request already exists for this release cycle', 409)
        reqid = db.execute('INSERT INTO candidate_requests(course_id,candidate_code,response_id,cycle,source_released_at,reason,token_id,idempotency_key,request_hash,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)',
                           (cid, candidate, rid, row['cycle'], row['released_at'], reason, token['id'], key, digest, _now())).lastrowid
        _notify(db, cid, candidate, 'staff', 'appeal_request', reqid, f'Candidate appeal request {reqid} awaits operator identity verification.')
        _notify(db, cid, candidate, 'candidate', 'appeal_request', reqid, f'Appeal request {reqid} received; awaiting identity verification and acceptance.')
        svc._audit(db, None, name, reqid, cid, {'candidate_code': candidate, 'response_id': rid, 'cycle': row['cycle'], 'token_id': token['id']})
        return {'id': reqid, 'status': 'pending'}


def state(svc, db, user):
    result = {'tokens': [], 'requests': [], 'batches': [], 'notifications': []}
    if user['role'] not in STAFF_ROLES:
        return {'integrations': result}
    course_ids = [r[0] for r in db.execute('SELECT course_id FROM course_members WHERE user_id=?', (user['id'],))]
    for cid in course_ids:
        result['tokens'].extend(_safe_token(r) for r in db.execute('SELECT * FROM candidate_tokens WHERE course_id=? ORDER BY id DESC', (cid,)))
        result['requests'].extend(dict(r) for r in db.execute('SELECT id,course_id,candidate_code,response_id,cycle,reason,status,decision_reason,decided_by,decided_at,appeal_id,created_at FROM candidate_requests WHERE course_id=? ORDER BY id DESC', (cid,)))
        if user['role'] in {'release', 'auditor'}:
            result['batches'].extend(_batch_summary(db, r) for r in db.execute('SELECT * FROM release_export_batches WHERE course_id=? ORDER BY id DESC', (cid,)))
        result['notifications'].extend(_notifications(db, cid, user_id=user['id']))
    return {'integrations': result}


def report(svc, db, user, data):
    kind = data.get('kind')
    if not isinstance(kind, str) or kind not in REPORT_ROLES:
        raise AppError('Unknown integration report', 400)
    svc._role(user, *REPORT_ROLES[kind])
    requested = data.get('course_id')
    if requested not in (None, ''):
        scope = [svc._course(db, user, requested)]
    else:
        scope = [row[0] for row in db.execute('SELECT course_id FROM course_members WHERE user_id=? ORDER BY course_id', (user['id'],))]
    info = state(svc, db, user)['integrations']
    if kind == 'integration_outbox':
        columns = ['course_id', 'batch_id', 'destination', 'format', 'row_count', 'status', 'current', 'content_sha256', 'created_at']
        rows = [{'batch_id': r['id'], **{k: r[k] for k in columns if k != 'batch_id'}} for r in info['batches'] if r['course_id'] in scope]
    else:
        columns = ['course_id', 'request_id', 'candidate_code', 'response_id', 'cycle', 'status', 'reason', 'decision_reason', 'created_at', 'decided_at']
        rows = [{'request_id': r['id'], **{k: r[k] for k in columns if k != 'request_id'}} for r in info['requests'] if r['course_id'] in scope]
    for cid in scope or [None]:
        svc._audit(db, user['id'], 'report_requested', kind, cid, {'kind': kind, 'course_ids': [cid] if cid is not None else [], 'row_count': sum(r['course_id'] == cid for r in rows)})
    return {'title': 'CertiGrade ' + kind.replace('_', ' ').title(), 'columns': columns, 'rows': rows,
            'metadata': {'kind': kind, 'course_ids': scope, 'generated_at': _now(), 'generated_by': user['id'], 'row_count': len(rows), 'status': 'Operational records; acknowledgment records a human-confirmed import, not automatic delivery'}}
