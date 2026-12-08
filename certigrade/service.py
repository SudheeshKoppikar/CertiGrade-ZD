"""Transactional, course-scoped human-reviewed assessment workflow.

All SQL uses bound parameters. Each public mutation and its audit event share
one immediate transaction. AI recommendations never publish marks.
"""
from __future__ import annotations

import csv
import hashlib
import hmac
import io
import importlib
import json
import math
import os
from pathlib import Path
import re
import secrets
import sqlite3
import time
from contextlib import contextmanager
from datetime import date, datetime, timezone


class AppError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


ROLES = {'admin', 'owner', 'operator', 'reviewer', 'moderator', 'release', 'analyst', 'auditor'}
REPORT_KINDS = ['marks', 'provisional', 'feedback', 'moderation', 'appeals', 'evidence',
                'workload', 'audit', 'package', 'research', 'errors', 'summary', 'criterion', 'release_history']
REPORT_ROLES = {
    'marks': ROLES - {'admin'}, 'feedback': ROLES - {'admin'},
    'provisional': {'moderator', 'release', 'analyst'},
    'moderation': {'moderator', 'release', 'auditor'},
    'appeals': {'operator', 'moderator', 'release', 'auditor'},
    'evidence': {'owner', 'reviewer', 'moderator', 'release', 'analyst', 'auditor'},
    'workload': ROLES - {'admin'}, 'audit': {'admin', 'auditor'},
    'package': {'owner', 'reviewer', 'moderator', 'release', 'analyst', 'auditor'},
    'research': {'analyst'}, 'errors': {'operator', 'moderator', 'analyst', 'auditor'},
    'summary': ROLES - {'admin'},
    'criterion': {'reviewer', 'moderator', 'release', 'analyst', 'auditor'},
    'release_history': {'owner', 'operator', 'moderator', 'release', 'analyst', 'auditor'},
}

LEGACY_EXTENSIONS = ('academic', 'ingestion', 'integrations', 'security', 'workflow', 'delivery', 'governance')
EXTENSIONS = LEGACY_EXTENSIONS + ('curriculum', 'selective', 'study', 'assurance', 'research')


def extension_modules():
    return [importlib.import_module('.' + name, __package__) for name in EXTENSIONS]


def _now():
    return datetime.now(timezone.utc).isoformat(timespec='microseconds')


def _json(value):
    try:
        encoded = json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
        # JSON escapes can represent lone surrogates, which SQLite/UTF-8 cannot.
        encoded.encode('utf-8')
        return encoded
    except (ValueError, TypeError, OverflowError, UnicodeError, RecursionError) as exc:
        raise AppError('Data must contain valid JSON values and finite numbers') from exc


def _sha(value):
    return hashlib.sha256(value.encode('utf-8')).hexdigest()


def _text(data, key, limit=10000, required=True):
    value = data.get(key, '')
    if not isinstance(value, str) or len(value) > limit or '\x00' in value:
        raise AppError(f'{key}: expected text of at most {limit} characters')
    value = value.strip()
    if required and not value:
        raise AppError(f'{key} is required')
    return value


def _id(value, name='id'):
    if isinstance(value, bool) or not (isinstance(value, int) or isinstance(value, str) and re.fullmatch(r'[1-9][0-9]{0,15}', value)):
        raise AppError(f'{name} must be a positive integer')
    number = int(value)
    if number < 1 or number > 2**53 - 1:
        raise AppError(f'{name} must be a positive integer')
    return number


def _number(value, name, low=0, high=100000):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high or not math.isfinite(value):
        raise AppError(f'{name} must be a finite number between {low} and {high}')
    return float(value)


def _bool(data, name):
    value = data.get(name)
    if not isinstance(value, bool):
        raise AppError(f'{name} must be true or false')
    return value


def _password_hash(password):
    if not isinstance(password, str) or not 12 <= len(password) <= 256:
        raise AppError('Password must contain 12–256 characters')
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=16384, r=8, p=1, dklen=32)
    return 'scrypt$16384$8$1$' + salt.hex() + '$' + digest.hex()


def _password_ok(password, encoded):
    if not isinstance(password, str) or len(password) > 256:
        return False
    try:
        algorithm, n, r, p, salt, expected = encoded.split('$')
        if algorithm != 'scrypt':
            return False
        actual = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=int(n), r=int(r), p=int(p), dklen=32)
        return hmac.compare_digest(actual.hex(), expected)
    except (ValueError, TypeError):
        return False


class Service:
    SESSION_SECONDS = 8 * 60 * 60
    LEASE_SECONDS = 15 * 60

    def __init__(self, db_path):
        self.db_path = str(db_path)

    def connect(self):
        db = sqlite3.connect(self.db_path, timeout=30, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        db.execute('PRAGMA busy_timeout=30000')
        db.execute('PRAGMA synchronous=FULL')
        return db

    @contextmanager
    def _tx(self, read_only=False):
        db = self.connect()
        try:
            if read_only:
                db.execute('PRAGMA query_only=ON')
            db.execute('BEGIN' if read_only else 'BEGIN IMMEDIATE')
            yield db
            db.commit()
        except sqlite3.IntegrityError as exc:
            db.rollback()
            raise AppError('Conflict: duplicate record or invalid state; refresh and try again', 409) from exc
        except sqlite3.OperationalError as exc:
            db.rollback()
            raise AppError('Database operation unavailable; retry after refreshing', 503) from exc
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    @staticmethod
    def _schema_statements(schema):
        def uncomment_prefix(text):
            return re.sub(r'\A(?:\s|--[^\n]*(?:\n|$)|/\*[\s\S]*?\*/)*', '', text, count=1)
        pending = ''
        for line in schema.splitlines(keepends=True):
            pending += line
            if sqlite3.complete_statement(pending):
                command = uncomment_prefix(pending)
                if re.match(r'(?:BEGIN|COMMIT|END|ROLLBACK|SAVEPOINT|RELEASE)\b', command, re.I):
                    raise AppError('Schema files must not control the upgrade transaction', 503)
                yield pending
                pending = ''
        if uncomment_prefix(pending).strip():
            raise AppError('Incomplete database schema', 503)

    def initialize(self):
        """Create v5 or atomically upgrade a known v1–v4 schema. Back up first."""
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        db = self.connect()
        try:
            existing = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='metadata'").fetchone()
            current = None
            if not existing and db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' LIMIT 1").fetchone():
                raise AppError('Existing database is not a recognized CertiGrade database; choose a new path', 409)
            if existing:
                entry = db.execute("SELECT value FROM metadata WHERE key='schema_version'").fetchone()
                current = entry[0] if entry else None
                if current not in {'1', '2', '3', '4', '5'}:
                    raise AppError('Unsupported database schema; use a compatible application version', 503)
            schema = Path(__file__).with_name('schema.sql').read_text(encoding='utf-8')
            version = sqlite3.sqlite_version_info
            patched = version >= (3, 51, 3) or (3, 50, 7) <= version < (3, 51, 0) or (3, 44, 6) <= version < (3, 45, 0)
            db.execute('PRAGMA journal_mode=' + ('WAL' if patched else 'DELETE'))
            # SQLite's documented rebuild order preserves referencing child tables:
            # create new, copy, drop old, rename new (never rename the old table).
            if current == '1':
                db.execute('PRAGMA foreign_keys=OFF')
            db.execute('BEGIN IMMEDIATE')
            try:
                if current == '1':
                    definition = re.search(r'CREATE TABLE IF NOT EXISTS responses\(.*?\);', schema, re.S).group(0)
                    db.execute(definition.replace('IF NOT EXISTS responses(', 'responses_v2('))
                    columns = ','.join(row[1] for row in db.execute('PRAGMA table_info(responses)'))
                    db.execute(f'INSERT INTO responses_v2({columns}) SELECT {columns} FROM responses')
                    db.execute('DROP TABLE responses')
                    db.execute('ALTER TABLE responses_v2 RENAME TO responses')
                for statement in self._schema_statements(schema):
                    db.execute(statement)
                for name in EXTENSIONS:
                    extension_schema = Path(__file__).with_name(name + '_schema.sql').read_text(encoding='utf-8')
                    for statement in self._schema_statements(extension_schema):
                        db.execute(statement)
                db.execute("UPDATE metadata SET value='5' WHERE key='schema_version'")
                if db.execute('PRAGMA foreign_key_check').fetchone():
                    raise AppError('Database upgrade failed foreign-key verification; transaction rolled back', 503)
                db.commit()
            except BaseException:
                db.rollback()
                raise
            finally:
                db.execute('PRAGMA foreign_keys=ON')
        finally:
            db.close()
        try:
            os.chmod(self.db_path, 0o600)
        except OSError:
            pass

    def _audit(self, db, actor, action, entity, course_id=None, payload=None):
        from .trace_context import correlation_id
        payload = dict(payload or {})
        if correlation_id.get():
            payload.setdefault('correlation_id', correlation_id.get())
        previous = db.execute('SELECT event_hash FROM audit ORDER BY seq DESC LIMIT 1').fetchone()
        event = {'timestamp': _now(), 'actor_id': actor, 'action': action, 'entity': str(entity),
                 'course_id': course_id, 'payload': _json(payload or {}),
                 'prev_hash': previous[0] if previous else '0' * 64}
        event_hash = _sha(_json(event))
        db.execute('INSERT INTO audit(timestamp,actor_id,action,entity,course_id,payload,prev_hash,event_hash) VALUES(?,?,?,?,?,?,?,?)',
                   (*event.values(), event_hash))

    def _user(self, db, user):
        if not isinstance(user, dict):
            raise AppError('Authentication required', 401)
        uid = _id(user.get('id'), 'user id')
        row = db.execute('SELECT id,username,role,active FROM users WHERE id=?', (uid,)).fetchone()
        if not row or not row['active']:
            raise AppError('Account is inactive or unavailable', 401)
        return dict(row)

    def _role(self, user, *roles):
        if user['role'] not in roles:
            raise AppError('This action is not permitted for your role', 403)

    def _course(self, db, user, course_id, live=False):
        cid = _id(course_id, 'course_id')
        if not db.execute('SELECT 1 FROM courses WHERE id=?', (cid,)).fetchone():
            raise AppError('Course not found', 404)
        if user['role'] == 'admin' or not db.execute('SELECT 1 FROM course_members WHERE course_id=? AND user_id=?', (cid, user['id'])).fetchone():
            raise AppError('Course access is not permitted', 403)
        if live:
            policy = db.execute('SELECT paused FROM policies WHERE course_id=?', (cid,)).fetchone()
            if policy and policy[0]:
                raise AppError('This course is paused by its policy owner', 409)
        return cid

    def _package(self, db, user, package_id, live=False):
        row = db.execute('SELECT * FROM packages WHERE id=?', (_id(package_id, 'package_id'),)).fetchone()
        if not row:
            raise AppError('Package not found', 404)
        self._course(db, user, row['course_id'], live)
        return row

    def _response(self, db, user, data, live=False):
        row = db.execute('SELECT * FROM responses WHERE id=?', (_id(data.get('response_id'), 'response_id'),)).fetchone()
        if not row:
            raise AppError('Response not found', 404)
        self._course(db, user, row['course_id'], live)
        if 'revision' in data and _id(data['revision'], 'revision') != row['revision']:
            raise AppError('This response changed; refresh before continuing', 409)
        return row

    def _change_response(self, db, row, status, **changes):
        changes.update(status=status, revision=row['revision'] + 1, updated_at=_now())
        assignments = ','.join(f'{key}=?' for key in changes)
        changed = db.execute(f'UPDATE responses SET {assignments} WHERE id=? AND revision=?', (*changes.values(), row['id'], row['revision']))
        if changed.rowcount != 1:
            raise AppError('This response changed; refresh before continuing', 409)

    def bootstrap_admin(self, username, password):
        username = self._username(username)
        password_hash = _password_hash(password)
        with self._tx() as db:
            if db.execute('SELECT 1 FROM users LIMIT 1').fetchone():
                raise AppError('Bootstrap is allowed only on an empty user database', 409)
            uid = db.execute('INSERT INTO users(username,password_hash,role,created_at) VALUES(?,?,?,?)',
                             (username, password_hash, 'admin', _now())).lastrowid
            self._audit(db, uid, 'bootstrap_admin', uid)
            return {'id': uid, 'username': username, 'role': 'admin'}

    @staticmethod
    def _username(value):
        if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_.-]{2,63}', value):
            raise AppError('Username must contain 3–64 letters, digits, dots, underscores or hyphens and start with a letter')
        return value.lower()

    def login(self, username, password, otp=None):
        username = username.lower().strip() if isinstance(username, str) else ''
        key = _sha(username)
        result = None
        failure = None
        with self._tx() as db:
            limit = db.execute('SELECT * FROM login_limits WHERE username_hash=?', (key,)).fetchone()
            if limit and limit['locked_until'] > time.time():
                failure = AppError('Too many failed login attempts; try again in 15 minutes', 429)
            else:
                row = db.execute('SELECT * FROM users WHERE username=?', (username,)).fetchone()
                # Always perform a password derivation, including unknown usernames.
                encoded = row['password_hash'] if row else 'scrypt$16384$8$1$' + '00' * 16 + '$' + '00' * 32
                valid = _password_ok(password, encoded)
                if row and valid and row['active']:
                    from .security import login_check
                    valid = login_check(self, db, row['id'], otp)
                if not row or not valid or not row['active']:
                    count = (limit['failures'] if limit and limit['locked_until'] == 0 else 0) + 1
                    db.execute('INSERT INTO login_limits VALUES(?,?,?) ON CONFLICT(username_hash) DO UPDATE SET failures=excluded.failures,locked_until=excluded.locked_until',
                               (key, count, time.time() + 900 if count >= 5 else 0))
                    self._audit(db, None, 'login_failed', 'authentication', payload={'username_hash': key})
                    failure = AppError('Invalid username, password or verification code', 401)
                else:
                    db.execute('DELETE FROM login_limits WHERE username_hash=?', (key,))
                    token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
                    db.execute('INSERT INTO sessions VALUES(?,?,?,?)', (_sha(token), row['id'], csrf, time.time() + self.SESSION_SECONDS))
                    self._audit(db, row['id'], 'login', row['id'])
                    result = {'token': token, 'csrf': csrf, 'user': {'id': row['id'], 'username': row['username'], 'role': row['role']}}
        if failure:
            raise failure
        return result

    def authenticate(self, token):
        if not isinstance(token, str) or not 20 <= len(token) <= 200:
            raise AppError('Authentication required', 401)
        db = self.connect()
        try:
            row = db.execute('SELECT u.id,u.username,u.role,s.csrf FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token_hash=? AND s.expires_at>? AND u.active=1', (_sha(token), time.time())).fetchone()
            if not row:
                raise AppError('Session expired; sign in again', 401)
            return dict(row)
        finally:
            db.close()

    def logout(self, token):
        if not isinstance(token, str):
            return
        with self._tx() as db:
            row = db.execute('SELECT user_id FROM sessions WHERE token_hash=?', (_sha(token),)).fetchone()
            if row:
                db.execute('DELETE FROM sessions WHERE token_hash=?', (_sha(token),))
                self._audit(db, row[0], 'logout', row[0])

    def dispatch(self, action, user, data):
        if not isinstance(data, dict):
            raise AppError('Request data must be an object')
        if not isinstance(action, str):
            raise AppError('Unknown action', 404)
        extension = next((module for module in extension_modules() if action in module.ACTIONS), None)
        if extension is None and action not in {'state', 'user_create', 'user_update', 'course_create', 'member_add', 'member_remove', 'password_change',
                          'package_save', 'package_approve', 'package_reject', 'package_archive', 'submit', 'response_replace', 'import_csv', 'enqueue', 'retry',
                          'recover', 'review', 'adjudicate', 'release', 'appeal', 'resolve_appeal', 'withdraw', 'replay',
                          'policy', 'audit_verify', 'report'}:
            raise AppError('Unknown action', 404)
        _json(data)
        if extension is not None and action in getattr(extension, 'LONG_ACTIONS', ()):
            return extension.execute(self, user, action, data)
        with self._tx(read_only=action == 'state' or extension is not None and action in extension.READ_ACTIONS) as db:
            actor = self._user(db, user)
            result = extension.action(self, db, actor, action, data) if extension is not None else getattr(self, '_action_' + action)(db, actor, data)
        if isinstance(result, AppError):
            raise result  # Commit security attempt counters before returning errors.
        return result

    def _action_user_create(self, db, user, data):
        self._role(user, 'admin')
        username = self._username(data.get('username'))
        role = data.get('role')
        if not isinstance(role, str) or role not in ROLES:
            raise AppError('Unknown role')
        uid = db.execute('INSERT INTO users(username,password_hash,role,created_at) VALUES(?,?,?,?)',
                         (username, _password_hash(data.get('password')), role, _now())).lastrowid
        self._audit(db, user['id'], 'user_create', uid, payload={'username': username, 'role': role})
        return {'id': uid}

    def _action_user_update(self, db, user, data):
        self._role(user, 'admin')
        uid = _id(data.get('user_id'), 'user_id')
        active = _bool(data, 'active')
        row = db.execute('SELECT * FROM users WHERE id=?', (uid,)).fetchone()
        if not row:
            raise AppError('User not found', 404)
        if not active and row['role'] == 'admin' and db.execute("SELECT COUNT(*) FROM users WHERE role='admin' AND active=1").fetchone()[0] <= 1:
            raise AppError('The last active administrator cannot be disabled', 409)
        db.execute('UPDATE users SET active=? WHERE id=?', (int(active), uid))
        if 'password' in data:
            db.execute('UPDATE users SET password_hash=? WHERE id=?', (_password_hash(data['password']), uid))
        db.execute('DELETE FROM sessions WHERE user_id=?', (uid,))
        self._audit(db, user['id'], 'user_update', uid, payload={'active': active, 'password_reset': 'password' in data})
        return {'id': uid}

    def _action_password_change(self, db, user, data):
        row = db.execute('SELECT password_hash FROM users WHERE id=?', (user['id'],)).fetchone()
        if not _password_ok(data.get('old_password'), row[0]):
            raise AppError('Current password is incorrect', 403)
        if data.get('old_password') == data.get('new_password'):
            raise AppError('Choose a different new password')
        db.execute('UPDATE users SET password_hash=? WHERE id=?', (_password_hash(data.get('new_password')), user['id']))
        db.execute('DELETE FROM sessions WHERE user_id=?', (user['id'],))
        self._audit(db, user['id'], 'password_change', user['id'])
        return {'ok': True, 'sign_in_again': True}

    def _action_course_create(self, db, user, data):
        self._role(user, 'admin')
        code = _text(data, 'code', 64)
        if not re.fullmatch(r'[A-Za-z0-9_. /-]+', code):
            raise AppError('Course code contains unsupported characters')
        cid = db.execute('INSERT INTO courses(code,title,created_at) VALUES(?,?,?)', (code, _text(data, 'title', 200), _now())).lastrowid
        self._audit(db, user['id'], 'course_create', cid, cid, {'code': code})
        return {'id': cid}

    def _action_member_add(self, db, user, data):
        self._role(user, 'admin')
        cid, uid = _id(data.get('course_id'), 'course_id'), _id(data.get('user_id'), 'user_id')
        row = db.execute('SELECT role,active FROM users WHERE id=?', (uid,)).fetchone()
        if not row or not row['active'] or row['role'] == 'admin':
            raise AppError('Only active non-administrator accounts can join courses')
        if not db.execute('SELECT 1 FROM courses WHERE id=?', (cid,)).fetchone():
            raise AppError('Course not found', 404)
        from .study import guard_membership
        guard_membership(db, uid, cid)
        db.execute('INSERT OR IGNORE INTO course_members VALUES(?,?)', (cid, uid))
        self._audit(db, user['id'], 'member_add', uid, cid)
        return {'ok': True}

    def _action_member_remove(self, db, user, data):
        self._role(user, 'admin')
        cid, uid = _id(data.get('course_id'), 'course_id'), _id(data.get('user_id'), 'user_id')
        if not db.execute('SELECT 1 FROM course_members WHERE course_id=? AND user_id=?', (cid, uid)).fetchone():
            raise AppError('Membership not found', 404)
        db.execute('DELETE FROM course_members WHERE course_id=? AND user_id=?', (cid, uid))
        self._audit(db, user['id'], 'member_remove', uid, cid)
        return {'ok': True}

    def _validate_package(self, data):
        result = {key: _text(data, key, limit) for key, limit in [('title', 200), ('question', 10000), ('version_label', 100), ('co', 100), ('bloom', 100)]}
        result['max_mark'] = _number(data.get('max_mark'), 'max_mark', .001, 1000)
        try:
            exam_date = date.fromisoformat(data.get('exam_date', ''))
        except (ValueError, TypeError):
            raise AppError('exam_date must be an ISO date YYYY-MM-DD')
        result['exam_date'] = exam_date.isoformat()
        criteria = data.get('criteria')
        if not isinstance(criteria, list) or not 1 <= len(criteria) <= 32:
            raise AppError('Provide 1–32 rubric criteria')
        result['criteria'], ids = [], set()
        for item in criteria:
            if not isinstance(item, dict):
                raise AppError('Each criterion must be an object')
            cid = _text(item, 'id', 64)
            if cid in ids or not re.fullmatch(r'[A-Za-z0-9_.-]+', cid):
                raise AppError('Rubric criterion IDs must be unique and contain letters, digits, dots, underscores or hyphens')
            ids.add(cid)
            concepts = item.get('concepts')
            if not isinstance(concepts, list) or not 1 <= len(concepts) <= 40 or any(not isinstance(c, str) or not c.strip() or len(c) > 200 for c in concepts):
                raise AppError('Each criterion needs 1–40 nonempty concepts of at most 200 characters')
            result['criteria'].append({'id': cid, 'label': _text(item, 'label', 500), 'max_mark': _number(item.get('max_mark'), 'criterion max_mark', .001, 1000),
                                       'concepts': [c.strip() for c in concepts], 'dimension': _text(item, 'dimension', 100)})
            for key in ('level_descriptors', 'acceptable_alternatives', 'critical_errors', 'misconception_ids', 'criticality', 'source_anchors'):
                if key in item:
                    result['criteria'][-1][key] = item[key]
        if not math.isclose(sum(c['max_mark'] for c in result['criteria']), result['max_mark'], abs_tol=1e-8, rel_tol=0):
            raise AppError('Criterion maxima must sum exactly to the question maximum')
        evidence = data.get('evidence')
        if not isinstance(evidence, list) or not 1 <= len(evidence) <= 100:
            raise AppError('Provide 1–100 dated evidence passages')
        result['evidence'], ids = [], set()
        for item in evidence:
            if not isinstance(item, dict):
                raise AppError('Evidence must be an object')
            eid = _text(item, 'id', 64)
            if eid in ids or not re.fullmatch(r'[A-Za-z0-9_.-]+', eid):
                raise AppError('Evidence IDs must be unique letters, digits, dots, underscores or hyphens')
            ids.add(eid)
            try:
                effective_date = date.fromisoformat(item.get('effective_date', ''))
            except (TypeError, ValueError):
                raise AppError('Evidence effective_date must be YYYY-MM-DD')
            if effective_date > exam_date:
                raise AppError('Evidence cannot post-date the examination')
            result['evidence'].append({'id': eid, 'title': _text(item, 'title', 500), 'text': _text(item, 'text', 20000), 'effective_date': effective_date.isoformat()})
            if data.get('curriculum'):
                result['evidence'][-1]['text'] = item['text']  # exact immutable source offsets
            if 'effective_until' in item:
                result['evidence'][-1]['effective_until'] = item['effective_until']
            if 'citation_metadata' in item:
                result['evidence'][-1]['citation_metadata'] = item['citation_metadata']
        for key in ('retrieval', 'semantic_verification', 'evaluation', 'curriculum', 'diagnostic_reference'):
            if key in data:
                result[key] = data[key]
        from .engine import validate_package
        from .fuzzy import DEFAULT_RULE_TABLE, LINGUISTIC_SETS, default_hierarchy, DM_DEFINITION
        fuzzy = data.get('fuzzy', {})
        if not isinstance(fuzzy, dict):
            raise AppError('fuzzy must be a JSON object')
        if set(fuzzy) - {'sets', 'rule_table', 'hierarchy', 'n_boot', 'teacher_approved', 'dm_definition', 'rule_schema_version', 'node_rules', 'dm_variant', 'cnfn_method'}:
            raise AppError('Unknown fuzzy configuration field')
        hierarchy = fuzzy.get('hierarchy')
        if hierarchy is None:
            hierarchy = default_hierarchy({c['dimension'] for c in result['criteria']})
        result['fuzzy'] = {'sets': fuzzy.get('sets', LINGUISTIC_SETS), 'rule_table': fuzzy.get('rule_table', DEFAULT_RULE_TABLE),
                           'hierarchy': hierarchy,
                           'n_boot': fuzzy.get('n_boot', 1000), 'teacher_approved': False, 'dm_definition': DM_DEFINITION}
        for key in ('rule_schema_version', 'node_rules', 'dm_variant', 'cnfn_method'):
            if key in fuzzy:
                result['fuzzy'][key] = fuzzy[key]
        try:
            validate_package(result)
        except (ValueError, TypeError, KeyError, AttributeError, RecursionError) as exc:
            raise AppError('Invalid numerical package configuration: ' + str(exc)) from exc
        if len(_json(result)) > 2000000:
            raise AppError('Package is too large; use evidence passages totalling under 2 MB')
        return result

    def _action_package_save(self, db, user, data):
        self._role(user, 'owner')
        cid = self._course(db, user, data.get('course_id'))
        from .curriculum import prepare_bound_package, validate_package_sources
        data = prepare_bound_package(self, db, user, data, cid)
        package = self._validate_package(data)
        validate_package_sources(self, db, user, package, cid)
        pid = db.execute('INSERT INTO packages(course_id,title,version_label,data,status,author_id,created_at) VALUES(?,?,?,?,?,?,?)',
                         (cid, package['title'], package['version_label'], _json(package), 'draft', user['id'], _now())).lastrowid
        self._audit(db, user['id'], 'package_save', pid, cid, {'content_hash': _sha(_json(package)), 'version': package['version_label']})
        return {'id': pid}

    def _action_package_approve(self, db, user, data):
        self._role(user, 'moderator')
        package = self._package(db, user, data.get('package_id'), True)
        if package['author_id'] == user['id'] or package['status'] != 'draft':
            raise AppError('Only another person can approve an unapproved draft', 409)
        approved_data = self._validate_package(json.loads(package['data']))
        from .curriculum import validate_package_sources
        validate_package_sources(self, db, user, approved_data, package['course_id'])
        db.execute("UPDATE packages SET status='approved',approved_by=?,approved_at=? WHERE id=?", (user['id'], _now(), package['id']))
        self._record_package_review(db, user, package, 'approved', _text(data, 'reason', 10000, False) or 'Independent package approval')
        self._audit(db, user['id'], 'package_approve', package['id'], package['course_id'])
        return {'id': package['id']}

    def _record_package_review(self, db, user, package, outcome, reason):
        db.execute('INSERT INTO package_review_events(package_id,actor_id,outcome,reason,created_at) VALUES(?,?,?,?,?)',
                   (package['id'], user['id'], outcome, reason, _now()))

    def _action_package_reject(self, db, user, data):
        self._role(user, 'moderator')
        package = self._package(db, user, data.get('package_id'), True)
        if package['author_id'] == user['id'] or package['status'] != 'draft':
            raise AppError('Only an independent moderator may reject a pending draft', 409)
        reason = _text(data, 'reason', 10000)
        db.execute("UPDATE packages SET status='archived' WHERE id=?", (package['id'],))
        self._record_package_review(db, user, package, 'rejected', reason)
        self._audit(db, user['id'], 'package_reject', package['id'], package['course_id'], {'reason': reason})
        return {'id': package['id'], 'status': 'archived', 'approval_outcome': 'rejected'}

    def _action_package_archive(self, db, user, data):
        self._role(user, 'owner')
        package = self._package(db, user, data.get('package_id'))
        if package['author_id'] != user['id'] or package['status'] == 'archived':
            raise AppError('Only the author may archive an active package', 409)
        db.execute("UPDATE packages SET status='archived' WHERE id=?", (package['id'],))
        self._audit(db, user['id'], 'package_archive', package['id'], package['course_id'])
        return {'id': package['id']}

    def _submit(self, db, user, data, replaces=None):
        self._role(user, 'operator')
        package = self._package(db, user, data.get('package_id'), True)
        if package['status'] != 'approved':
            raise AppError('Only an approved package can receive responses', 409)
        from .workflow import guard_package
        from .curriculum import guard_active_package
        guard_active_package(self, db, package)
        guard_package(self, db, package['id'])
        candidate = _text(data, 'candidate_code', 100)
        if not re.fullmatch(r'[A-Za-z0-9_.-]{1,100}', candidate):
            raise AppError('Use a pseudonymous candidate code containing letters, digits, dots, underscores or hyphens')
        answer = data.get('answer', '')
        if not isinstance(answer, str) or len(answer) > 20000 or '\x00' in answer:
            raise AppError('answer must be text of at most 20000 characters')
        source_type = data.get('source_type', 'typed')
        if not isinstance(source_type, str) or source_type not in {'typed', 'verified_transcription'}:
            raise AppError('source_type must be typed or verified_transcription')
        confirmed = data.get('transcription_confirmed', False)
        if not isinstance(confirmed, bool):
            raise AppError('transcription_confirmed must be true or false')
        if source_type == 'verified_transcription' and not confirmed:
            raise AppError('A human must verify a transcription against the original before submission')
        key = _text(data, 'idempotency_key', 200)
        request_hash = _sha(_json({'package_id': package['id'], 'candidate_code': candidate, 'answer': answer, 'source_type': source_type, 'confirmed': confirmed}))
        previous = db.execute('SELECT id,request_hash,status,revision FROM responses WHERE submitted_by=? AND idempotency_key=?', (user['id'], key)).fetchone()
        if previous:
            if previous['request_hash'] != request_hash:
                raise AppError('This idempotency key was already used for different content', 409)
            return {'id': previous['id'], 'status': previous['status'], 'revision': previous['revision'], 'duplicate': True}
        existing = db.execute('SELECT id,status FROM responses WHERE package_id=? AND candidate_code=? ORDER BY id DESC', (package['id'], candidate)).fetchall()
        if replaces is None and existing:
            raise AppError('This candidate already has a response; withdraw and use Replace response for a correction', 409)
        if replaces is not None and any(item['status'] != 'withdrawn' for item in existing):
            raise AppError('This candidate already has an active replacement', 409)
        now = _now()
        rid = db.execute('INSERT INTO responses(package_id,course_id,candidate_code,answer,answer_hash,source_type,transcription_confirmed,submitted_by,idempotency_key,request_hash,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',
                         (package['id'], package['course_id'], candidate, answer, _sha(answer), source_type, int(confirmed), user['id'], key, request_hash, 'submitted', now, now)).lastrowid
        self._audit(db, user['id'], 'submit', rid, package['course_id'], {'package_id': package['id'], 'answer_hash': _sha(answer), 'source_type': source_type})
        return {'id': rid, 'status': 'submitted', 'revision': 1, 'duplicate': False}

    def _action_submit(self, db, user, data):
        return self._submit(db, user, data)

    def _action_response_replace(self, db, user, data):
        self._role(user, 'operator')
        original = self._response(db, user, data, True)
        from .ingestion import has_original
        if has_original(db, original['id']):
            raise AppError('An answer with an original document must be replaced by uploading and verifying a new original', 409)
        if original['status'] != 'withdrawn':
            raise AppError('Withdraw the incorrect response before creating a replacement', 409)
        reason = _text(data, 'reason', 10000)
        for name in ('package_id', 'candidate_code'):
            if name in data and data[name] != original[name]:
                raise AppError('A replacement must keep the original package and candidate', 409)
        existing = db.execute('SELECT replacement_id FROM response_replacements WHERE original_id=?', (original['id'],)).fetchone()
        submitted = self._submit(db, user, {**data, 'package_id': original['package_id'], 'candidate_code': original['candidate_code']}, replaces=original['id'])
        if existing:
            if existing['replacement_id'] != submitted['id']:
                raise AppError('This response already has a replacement', 409)
        else:
            if submitted['duplicate']:
                raise AppError('Idempotency key belongs to another submission', 409)
            db.execute('INSERT INTO response_replacements VALUES(?,?,?,?,?)', (original['id'], submitted['id'], reason, user['id'], _now()))
            self._audit(db, user['id'], 'response_replace', original['id'], original['course_id'],
                        {'replacement_id': submitted['id'], 'reason': reason, 'answer_hash': _sha(data.get('answer', ''))})
        return {**submitted, 'replaces_response_id': original['id']}

    def _action_import_csv(self, db, user, data):
        self._role(user, 'operator')
        package = self._package(db, user, data.get('package_id'), True)
        raw = _text(data, 'csv_text', 2000000)
        try:
            reader = csv.DictReader(io.StringIO(raw.lstrip('\ufeff')), strict=True)
            required = {'candidate_code', 'answer', 'source_type', 'transcription_confirmed', 'idempotency_key'}
            if not reader.fieldnames or set(reader.fieldnames) != required or len(reader.fieldnames) != len(required):
                raise AppError('CSV header must contain exactly candidate_code,answer,source_type,transcription_confirmed,idempotency_key')
            rows = list(reader)
        except csv.Error as exc:
            raise AppError('Malformed CSV: ' + str(exc)) from exc
        if not rows or len(rows) > 1000:
            raise AppError('Import 1–1000 rows at a time')
        ids, candidates, keys = [], set(), set()
        for line, row in enumerate(rows, start=2):
            if None in row or any(v is None for v in row.values()):
                raise AppError(f'CSV row {line}: incorrect number of fields; entire import cancelled')
            if row['candidate_code'] in candidates or row['idempotency_key'] in keys:
                raise AppError(f'CSV row {line}: repeated candidate or idempotency key; entire import cancelled')
            candidates.add(row['candidate_code'])
            keys.add(row['idempotency_key'])
            flag = row['transcription_confirmed'].strip().lower()
            if flag not in {'true', 'false'}:
                raise AppError(f'CSV row {line}: transcription_confirmed must be true or false')
            try:
                ids.append(self._submit(db, user, {**row, 'package_id': package['id'], 'transcription_confirmed': flag == 'true'}))
            except AppError as exc:
                raise AppError(f'CSV row {line}: {exc}; entire import cancelled', exc.status) from exc
        self._audit(db, user['id'], 'import_csv', package['id'], package['course_id'], {'row_count': len(ids), 'new_count': sum(not x['duplicate'] for x in ids)})
        return {'ids': [row['id'] for row in ids], 'count': len(ids), 'new_count': sum(not x['duplicate'] for x in ids)}

    def _guard_machine_context(self, db, row):
        """Recheck mutable authorization at each evaluation boundary."""
        package = db.execute('SELECT * FROM packages WHERE id=?', (row['package_id'],)).fetchone()
        if not package or package['status'] != 'approved':
            raise AppError('Machine evaluation requires a currently approved package', 409)
        policy = db.execute('SELECT paused FROM policies WHERE course_id=?', (row['course_id'],)).fetchone()
        if policy and policy['paused']:
            raise AppError('Course is paused; machine evaluation is withheld', 409)
        from .workflow import guard_package
        guard_package(self, db, row['package_id'], row['id'])
        from .curriculum import guard_active_package
        guard_active_package(self, db, package)

    def _enqueue(self, db, user, data, retry=False):
        self._role(user, 'operator', 'moderator')
        row = self._response(db, user, data, True)
        self._guard_machine_context(db, row)
        from .ingestion import requires_human_review
        if requires_human_review(db, row['id']):
            raise AppError('Diagram and mixed submissions require faculty review of the original; text-only machine grading is disabled', 409)
        wanted = 'failed' if retry else 'submitted'
        if row['status'] != wanted:
            raise AppError(f'Only {wanted} responses can be {"retried" if retry else "queued"}', 409)
        if db.execute('SELECT 1 FROM reviews WHERE response_id=?', (row['id'],)).fetchone():
            raise AppError('Machine evaluation cannot run after human marking begins', 409)
        attempt = db.execute('SELECT COALESCE(MAX(attempt),0)+1 FROM jobs WHERE response_id=?', (row['id'],)).fetchone()[0]
        jid = db.execute('INSERT INTO jobs(response_id,attempt,status,created_at) VALUES(?,?,?,?)', (row['id'], attempt, 'queued', _now())).lastrowid
        self._change_response(db, row, 'queued')
        self._audit(db, user['id'], 'retry' if retry else 'enqueue', row['id'], row['course_id'], {'job_id': jid, 'attempt': attempt})
        return {'id': row['id'], 'job_id': jid, 'status': 'queued', 'revision': row['revision'] + 1}

    def _action_enqueue(self, db, user, data):
        return self._enqueue(db, user, data)

    def _action_retry(self, db, user, data):
        return self._enqueue(db, user, data, True)

    def _action_recover(self, db, user, data):
        self._role(user, 'operator', 'moderator')
        row = self._response(db, user, data)
        job = db.execute("SELECT * FROM jobs WHERE response_id=? AND status='running'", (row['id'],)).fetchone()
        if not job or job['lease_until'] > time.time():
            raise AppError('Only an expired running job can be recovered', 409)
        db.execute("UPDATE jobs SET status='recovered',finished_at=?,error=? WHERE id=?", (_now(), 'Worker lease expired; recovery requested', job['id']))
        db.execute('INSERT INTO results(response_id,job_id,error,created_at) VALUES(?,?,?,?)', (row['id'], job['id'], 'Worker lease expired; recovery requested', _now()))
        self._change_response(db, row, 'failed')
        self._audit(db, user['id'], 'recover', row['id'], row['course_id'], {'job_id': job['id']})
        return {'id': row['id'], 'status': 'failed', 'revision': row['revision'] + 1}

    def work_one(self, engine):
        """Run at most one persisted job. A fencing token rejects stale workers."""
        with self._tx() as db:
            job = db.execute("SELECT j.*,r.answer,r.course_id,p.data AS package_data,p.id AS package_id,p.approved_by,p.approved_at FROM jobs j JOIN responses r ON r.id=j.response_id JOIN packages p ON p.id=r.package_id LEFT JOIN policies po ON po.course_id=r.course_id WHERE j.status='queued' AND r.status='queued' AND COALESCE(po.paused,0)=0 ORDER BY j.id LIMIT 1").fetchone()
            if not job:
                return {'worked': False}
            token = secrets.token_urlsafe(32)
            db.execute("UPDATE jobs SET status='running',lease_token=?,lease_until=?,started_at=? WHERE id=?", (token, time.time() + self.LEASE_SECONDS, _now(), job['id']))
            response = db.execute('SELECT * FROM responses WHERE id=?', (job['response_id'],)).fetchone()
            self._change_response(db, response, 'running')
            self._audit(db, None, 'job_claim', response['id'], response['course_id'], {'job_id': job['id'], 'attempt': job['attempt']})
        result, error = None, None
        try:
            package_data = json.loads(job['package_data'])
            package_data['approval'] = {'package_id': job['package_id'], 'approved_by': job['approved_by'], 'approved_at': job['approved_at'], 'content_sha256': _sha(job['package_data'])}
            package_data['execution_context'] = {'correlation_id': f"job-{job['id']}-attempt-{job['attempt']}",
                                                 'job_id': job['id'], 'response_id': job['response_id'], 'attempt': job['attempt']}
            with self._tx(read_only=True) as read_db:
                self._guard_machine_context(read_db, read_db.execute('SELECT * FROM responses WHERE id=?', (job['response_id'],)).fetchone())
            value = engine(package_data, job['answer'])
            if not isinstance(value, dict):
                raise ValueError('Engine must return an object')
            maximum = json.loads(job['package_data'])['max_mark']
            for key in ('analytic_mark', 'fuzzy_mark'):
                if value.get(key) is not None:
                    _number(value[key], 'engine ' + key, 0, maximum)
            if value.get('route') != 'full_review':
                raise ValueError('Engine result must require full_review')
            if not isinstance(value.get('criteria'), list) or not isinstance(value.get('manifest'), dict):
                raise ValueError('Engine result requires criteria and a provenance manifest')
            if value.get('calibrated_probability') is not None:
                raise ValueError('Online calibrated acceptance probabilities are disabled in v1')
            result = _json(value)
            if len(result) > 4000000:
                raise ValueError('Engine result exceeds the 4 MB limit')
            if value.get('analytic_mark') is None or value.get('fuzzy_mark') is None:
                error = 'Evaluation abstained: inspect the stored diagnostic flags and trace; human marking remains available'
        except Exception as exc:
            # A serialized but subsequently rejected output is not a valid result.
            result = None
            # Never store exception bodies that may contain credentials or provider URLs.
            error = f'{type(exc).__name__}: evaluation failed; inspect redacted worker logs and provider configuration'
        with self._tx() as db:
            current = db.execute('SELECT * FROM jobs WHERE id=?', (job['id'],)).fetchone()
            if current['status'] != 'running' or current['lease_until'] <= time.time() or not hmac.compare_digest(current['lease_token'] or '', token):
                return {'worked': True, 'job_id': job['id'], 'stale': True}
            response = db.execute('SELECT * FROM responses WHERE id=?', (job['response_id'],)).fetchone()
            if result and not error:
                try:
                    self._guard_machine_context(db, response)
                except AppError:
                    result = None
                    error = 'Assessment package, course hold, issue hold or source activation changed during processing; faculty review is required'
            db.execute('INSERT INTO results(response_id,job_id,result_json,error,created_at) VALUES(?,?,?,?,?)', (response['id'], job['id'], result, error, _now()))
            db.execute('UPDATE jobs SET status=?,finished_at=?,error=? WHERE id=?', ('failed' if error else 'done', _now(), error, job['id']))
            status = 'failed' if error else 'awaiting_review'
            self._change_response(db, response, status)
            self._audit(db, None, 'job_failed' if error else 'job_completed', response['id'], response['course_id'], {'job_id': job['id'], 'correlation_id': f"job-{job['id']}-attempt-{job['attempt']}", 'result_hash': _sha(result) if result else None, 'error': error})
            if result and not error:
                from .selective import route_result
                refreshed = db.execute('SELECT * FROM responses WHERE id=?', (response['id'],)).fetchone()
                route_result(self, db, refreshed, json.loads(result))
            return {'worked': True, 'job_id': job['id'], 'response_id': response['id'], 'status': status}

    def _review_marks(self, package, data):
        mark = _number(data.get('mark'), 'mark', 0, package['max_mark'])
        values = data.get('criterion_marks')
        if not isinstance(values, list) or len(values) != len(package['criteria']):
            raise AppError('Provide exactly one mark for each rubric criterion')
        maxima = {c['id']: c['max_mark'] for c in package['criteria']}
        seen, validated = set(), []
        for item in values:
            if not isinstance(item, dict) or not isinstance(item.get('id'), str) or item['id'] not in maxima or item['id'] in seen:
                raise AppError('Unknown or duplicate criterion mark')
            seen.add(item['id'])
            validated.append({'id': item['id'], 'mark': _number(item.get('mark'), 'criterion mark', 0, maxima[item['id']])})
        if not math.isclose(sum(i['mark'] for i in validated), mark, abs_tol=1e-8, rel_tol=0):
            raise AppError('Criterion marks must sum to the review total')
        return mark, validated

    def _action_review(self, db, user, data):
        self._role(user, 'reviewer', 'moderator')
        row = self._response(db, user, data, True)
        from .workflow import guard
        guard(self, db, user, row, 'review')
        self._guard_blind_participant(db, user, row)
        if row['status'] not in {'submitted', 'awaiting_review', 'failed', 'reviewed', 'appeal_open'}:
            raise AppError('Reviews are allowed only before adjudication; queued or running evaluation must finish first', 409)
        if db.execute('SELECT COUNT(*) FROM reviews WHERE response_id=? AND cycle=?', (row['id'], row['cycle'])).fetchone()[0] >= 2:
            raise AppError('This cycle already has two reviews; it now requires adjudication', 409)
        package = json.loads(db.execute('SELECT data FROM packages WHERE id=?', (row['package_id'],)).fetchone()[0])
        mark, criterion_marks = self._review_marks(package, data)
        if row['cycle'] and db.execute('SELECT 1 FROM decisions WHERE response_id=? AND actor_id=?', (row['id'], user['id'])).fetchone():
            raise AppError('A previous adjudicator cannot provide an independent appeal review', 409)
        rid = db.execute('INSERT INTO reviews(response_id,cycle,reviewer_id,mark,reason,criterion_marks,feedback,created_at) VALUES(?,?,?,?,?,?,?,?)',
                         (row['id'], row['cycle'], user['id'], mark, _text(data, 'reason', 10000), _json(criterion_marks), _text(data, 'feedback', 20000, False), _now())).lastrowid
        from .assurance import seal_review
        seal_review(db, rid, data)
        count = db.execute('SELECT COUNT(*) FROM reviews WHERE response_id=? AND cycle=?', (row['id'], row['cycle'])).fetchone()[0]
        status = 'appeal_open' if row['status'] == 'appeal_open' else ('reviewed' if count >= 2 else 'awaiting_review')
        self._change_response(db, row, status)
        self._audit(db, user['id'], 'review', row['id'], row['course_id'], {'review_id': rid, 'cycle': row['cycle'], 'mark': mark})
        return {'id': row['id'], 'review_id': rid, 'status': status, 'revision': row['revision'] + 1}

    def _adjudicate(self, db, user, data, appeal=False):
        self._role(user, 'moderator')
        row = self._response(db, user, data, True)
        from .workflow import guard
        guard(self, db, user, row, 'moderator')
        self._guard_blind_participant(db, user, row)
        if row['status'] != ('appeal_open' if appeal else 'reviewed'):
            raise AppError('This response is not ready for this adjudication', 409)
        if not appeal and row['cycle']:
            raise AppError('Use resolve_appeal for an appeal cycle', 409)
        if db.execute('SELECT COUNT(*) FROM reviews WHERE response_id=? AND cycle=?', (row['id'], row['cycle'])).fetchone()[0] < 2:
            raise AppError('Two independent human reviews are required for this cycle', 409)
        if db.execute('SELECT 1 FROM reviews WHERE response_id=? AND reviewer_id=?', (row['id'], user['id'])).fetchone():
            raise AppError('An adjudicator cannot have reviewed this response', 409)
        if appeal and db.execute('SELECT 1 FROM decisions WHERE response_id=? AND actor_id=?', (row['id'], user['id'])).fetchone():
            raise AppError('An appeal requires a new independent moderator', 409)
        maximum = json.loads(db.execute('SELECT data FROM packages WHERE id=?', (row['package_id'],)).fetchone()[0])['max_mark']
        mark = _number(data.get('mark'), 'mark', 0, maximum)
        reason, feedback = _text(data, 'reason', 10000), _text(data, 'feedback', 20000)
        did = db.execute('INSERT INTO decisions(response_id,cycle,actor_id,mark,reason,feedback,kind,created_at) VALUES(?,?,?,?,?,?,?,?)',
                         (row['id'], row['cycle'], user['id'], mark, reason, feedback, 'appeal' if appeal else 'adjudicate', _now())).lastrowid
        if appeal:
            db.execute("UPDATE appeals SET status='resolved',resolved_at=? WHERE response_id=? AND cycle=?", (_now(), row['id'], row['cycle']))
        self._change_response(db, row, 'adjudicated', final_mark=mark, feedback=feedback)
        self._audit(db, user['id'], 'resolve_appeal' if appeal else 'adjudicate', row['id'], row['course_id'], {'decision_id': did, 'cycle': row['cycle'], 'mark': mark})
        return {'id': row['id'], 'status': 'adjudicated', 'revision': row['revision'] + 1}

    def _action_adjudicate(self, db, user, data):
        return self._adjudicate(db, user, data)

    def _action_resolve_appeal(self, db, user, data):
        return self._adjudicate(db, user, data, True)

    def _action_release(self, db, user, data):
        self._role(user, 'release')
        row = self._response(db, user, data, True)
        from .workflow import guard
        guard(self, db, user, row, 'release')
        self._guard_blind_participant(db, user, row)
        if row['status'] != 'adjudicated':
            raise AppError('A human adjudication is required before release', 409)
        if db.execute('SELECT 1 FROM decisions WHERE response_id=? AND actor_id=?', (row['id'], user['id'])).fetchone() or db.execute('SELECT 1 FROM reviews WHERE response_id=? AND reviewer_id=?', (row['id'], user['id'])).fetchone():
            raise AppError('A release officer cannot release their own marking or decision', 409)
        decision = db.execute('SELECT id FROM decisions WHERE response_id=? AND cycle=?', (row['id'], row['cycle'])).fetchone()
        if not decision:
            raise AppError('Current-cycle adjudication is missing', 409)
        self._change_response(db, row, 'released', released_at=_now())
        self._audit(db, user['id'], 'release', row['id'], row['course_id'], {'decision_id': decision['id'], 'cycle': row['cycle'], 'mark': row['final_mark']})
        from .integrations import _notify
        _notify(db, row['course_id'], row['candidate_code'], 'candidate', 'result_released', row['id'], 'A faculty-approved result is available in your candidate portal.')
        return {'id': row['id'], 'status': 'released', 'revision': row['revision'] + 1}

    def _guard_blind_participant(self, db, user, row):
        from .selective import guard_official_participant
        guard_official_participant(db, row, user)
        if db.execute('SELECT 1 FROM governance_quick_assignments WHERE response_id=? AND assigned_to=? LIMIT 1', (row['id'], user['id'])).fetchone():
            raise AppError('A research quick-check participant cannot independently mark, adjudicate or release this response', 409)

    def _action_appeal(self, db, user, data):
        self._role(user, 'operator')
        row = self._response(db, user, data)
        if row['status'] != 'released':
            raise AppError('Only a released result can be appealed', 409)
        cycle = row['cycle'] + 1
        aid = db.execute('INSERT INTO appeals(response_id,cycle,opened_by,reason,status,created_at) VALUES(?,?,?,?,?,?)',
                         (row['id'], cycle, user['id'], _text(data, 'reason', 10000), 'open', _now())).lastrowid
        self._change_response(db, row, 'appeal_open', cycle=cycle, final_mark=None, feedback='', released_at=None)
        self._audit(db, user['id'], 'appeal', row['id'], row['course_id'], {'appeal_id': aid, 'cycle': cycle})
        from .integrations import _notify
        _notify(db, row['course_id'], row['candidate_code'], 'candidate', 'assessment_withheld', row['id'], 'A result is under review and will be available after the review and release process is complete.')
        return {'id': row['id'], 'appeal_id': aid, 'status': 'appeal_open', 'revision': row['revision'] + 1}

    def _action_withdraw(self, db, user, data):
        self._role(user, 'operator', 'moderator')
        row = self._response(db, user, data)
        reason = _text(data, 'reason', 10000)
        if row['status'] in {'released', 'appeal_open', 'adjudicated', 'withdrawn'}:
            raise AppError('Adjudicated or released records require an appeal; a withdrawal cannot erase a decision', 409)
        db.execute("UPDATE jobs SET status='cancelled',finished_at=?,error='Response withdrawn' WHERE response_id=? AND status IN('queued','running')", (_now(), row['id']))
        self._change_response(db, row, 'withdrawn')
        self._audit(db, user['id'], 'withdraw', row['id'], row['course_id'], {'reason': reason})
        return {'id': row['id'], 'status': 'withdrawn', 'revision': row['revision'] + 1}

    def _action_policy(self, db, user, data):
        self._role(user, 'owner', 'moderator')
        cid = self._course(db, user, data.get('course_id'))
        paused, reason = _bool(data, 'paused'), _text(data, 'reason', 10000)
        db.execute('INSERT INTO policies VALUES(?,?,?,?,?) ON CONFLICT(course_id) DO UPDATE SET paused=excluded.paused,reason=excluded.reason,updated_by=excluded.updated_by,updated_at=excluded.updated_at',
                   (cid, int(paused), reason, user['id'], _now()))
        self._audit(db, user['id'], 'policy', cid, cid, {'paused': paused, 'reason': reason})
        return {'ok': True, 'paused': paused}

    def _action_replay(self, db, user, data):
        self._role(user, 'moderator', 'release', 'analyst', 'auditor')
        row = self._response(db, user, data)
        if user['role'] == 'moderator' and not self._visible_results(db, row, user):
            raise AppError('Replay is unavailable while independent reviews are pending', 403)
        attempts = [dict(x) for x in db.execute('SELECT r.*,j.attempt FROM results r JOIN jobs j ON j.id=r.job_id WHERE r.response_id=? ORDER BY j.attempt', (row['id'],))]
        for attempt in attempts:
            raw = attempt.pop('result_json')
            attempt['result'] = json.loads(raw) if raw else None
            if attempt['result']:
                from .engine import replay
                try:
                    attempt['replay_check'] = replay(attempt['result'])
                except (ValueError, TypeError, KeyError) as exc:
                    attempt['replay_check'] = {'verified': False, 'reason': str(exc)}
        package = db.execute('SELECT data FROM packages WHERE id=?', (row['package_id'],)).fetchone()[0]
        self._audit(db, user['id'], 'replay', row['id'], row['course_id'], {'attempts': len(attempts)})
        if user['role'] == 'auditor':
            for attempt in attempts:
                attempt.pop('result', None)
                if isinstance(attempt.get('replay_check'), dict):
                    attempt['replay_check'] = {k: v for k, v in attempt['replay_check'].items()
                                               if k in {'verified', 'replayable', 'matches', 'checked_fields', 'reason'}}
            return {'response_id': row['id'], 'answer_hash': row['answer_hash'], 'attempts': attempts,
                    'mode': 'stored_numerical_replay', 'redacted': True,
                    'note': 'Auditor receives numerical verification outcomes only; package/model traces and answer excerpts are withheld.'}
        return {'response_id': row['id'], 'package': json.loads(package), 'answer_hash': row['answer_hash'], 'attempts': attempts,
                'mode': 'stored_numerical_replay', 'note': 'Numerical replay from immutable stored model output; no new model call. Stochastic external-provider reruns are not claimed identical.'}

    @staticmethod
    def _has_review(db, response, user):
        return bool(db.execute('SELECT 1 FROM reviews WHERE response_id=? AND cycle=? AND reviewer_id=?', (response['id'], response['cycle'], user['id'])).fetchone())

    def _visible_results(self, db, response, user):
        if user['role'] in {'operator', 'owner', 'auditor'}:
            return response['status'] == 'released'
        if user['role'] == 'reviewer':
            return self._has_review(db, response, user) and db.execute('SELECT COUNT(*) FROM reviews WHERE response_id=? AND cycle=?', (response['id'], response['cycle'])).fetchone()[0] >= 2
        if user['role'] == 'moderator':
            return db.execute('SELECT COUNT(*) FROM reviews WHERE response_id=? AND cycle=?', (response['id'], response['cycle'])).fetchone()[0] >= 2
        return user['role'] in {'release', 'analyst'}

    def _state(self, db, user, filters=None):
        # Validate syntax before role/course early returns. A malformed request
        # has the same response regardless of whether the user has any records.
        if filters is not None:
            if not isinstance(filters, dict) or set(filters) - {'page', 'page_size', 'course_id', 'status', 'candidate', 'response_id'}:
                raise AppError('Unknown state filter')
            page = _id(filters.get('page', 1), 'page')
            page_size = _id(filters.get('page_size', 100), 'page_size')
            if page_size > 200 or page > 1000000:
                raise AppError('page_size must be 1–200 and page at most 1000000')
            for field in ('course_id', 'response_id'):
                if filters.get(field) not in (None, ''):
                    _id(filters[field], field)
            if filters.get('status') not in (None, '') and (not isinstance(filters['status'], str) or filters['status'] not in {'submitted','queued','running','awaiting_review','failed','reviewed','adjudicated','released','appeal_open','withdrawn'}):
                raise AppError('Unknown response status filter')
            if filters.get('candidate') not in (None, ''):
                _text(filters, 'candidate', 100)
        clean_user = {key: user[key] for key in ('id', 'username', 'role')}
        state = {'user': clean_user, 'users': [], 'courses': [], 'members': [], 'packages': [], 'responses': [], 'reviews': [],
                 'appeals': [], 'decisions': [], 'jobs': [], 'policies': [], 'audit': [], 'replacements': [], 'report_kinds': [kind for kind in REPORT_KINDS if user['role'] in REPORT_ROLES[kind]]}
        if filters is not None:
            state['pagination'] = {'page': page, 'page_size': page_size, 'total': 0, 'pages': 1, 'summary': {}}
        if user['role'] == 'admin':
            state['users'] = [dict(r) for r in db.execute('SELECT id,username,role,active,created_at FROM users ORDER BY id')]
            state['courses'] = [dict(r) for r in db.execute('SELECT * FROM courses ORDER BY code')]
            state['members'] = [dict(r) for r in db.execute('SELECT * FROM course_members ORDER BY course_id,user_id')]
            # Administration audit deliberately excludes marking and student content.
            state['audit'] = [dict(r) for r in db.execute("SELECT * FROM audit WHERE action IN('bootstrap_admin','user_create','user_update','course_create','member_add','member_remove','login','logout','password_change','login_failed','audit_verify','mfa_enrollment_started','mfa_enabled','mfa_disabled','mfa_verification_failed','mfa_offline_recovery','password_offline_recovery') ORDER BY seq DESC LIMIT 500")]
            return state
        courses = [dict(r) for r in db.execute('SELECT c.* FROM courses c JOIN course_members m ON m.course_id=c.id WHERE m.user_id=? ORDER BY c.code', (user['id'],))]
        state['courses'] = courses
        if filters is not None and filters.get('course_id') not in (None, ''):
            self._course(db, user, filters['course_id'])
        if not courses:
            return state
        ids = [c['id'] for c in courses]
        slots = ','.join('?' * len(ids))
        state['users'] = [dict(r) for r in db.execute(f'SELECT DISTINCT u.id,u.username,u.role,u.active FROM users u JOIN course_members m ON m.user_id=u.id WHERE m.course_id IN({slots}) ORDER BY u.id', ids)]
        state['members'] = [dict(r) for r in db.execute(f'SELECT * FROM course_members WHERE course_id IN({slots}) ORDER BY course_id,user_id', ids)]
        state['packages'] = [dict(r) for r in db.execute(f'SELECT * FROM packages WHERE course_id IN({slots}) ORDER BY id DESC', ids)]
        for package in state['packages']:
            approval = db.execute('SELECT actor_id,outcome,reason,created_at FROM package_review_events WHERE package_id=?', (package['id'],)).fetchone()
            package.update(approval_outcome=approval['outcome'] if approval else ('approved' if package['approved_by'] else None), approval_reason=approval['reason'] if approval else '', approval_reviewed_by=approval['actor_id'] if approval else package['approved_by'], approval_reviewed_at=approval['created_at'] if approval else package['approved_at'])
            package['data'] = json.loads(package['data'])
            package['max_mark'] = package['data']['max_mark']
        state['replacements'] = [dict(r) for r in db.execute(f'SELECT x.* FROM response_replacements x JOIN responses r ON r.id=x.original_id WHERE r.course_id IN({slots}) ORDER BY x.original_id', ids)]
        replacement_of = {r['replacement_id']: r['original_id'] for r in state['replacements']}
        replaced_by = {r['original_id']: r['replacement_id'] for r in state['replacements']}
        query = f'SELECT * FROM responses WHERE course_id IN({slots})'
        parameters = list(ids)
        if filters is not None:
            if filters.get('course_id') not in (None, ''):
                selected = self._course(db, user, filters['course_id'])
                query += ' AND course_id=?'
                parameters.append(selected)
            if filters.get('status') not in (None, ''):
                if not isinstance(filters['status'], str) or filters['status'] not in {'submitted','queued','running','awaiting_review','failed','reviewed','adjudicated','released','appeal_open','withdrawn'}:
                    raise AppError('Unknown response status filter')
                query += ' AND status=?'
                parameters.append(filters['status'])
            if filters.get('response_id') not in (None, ''):
                query += ' AND id=?'
                parameters.append(_id(filters['response_id'], 'response_id'))
            if filters.get('candidate') not in (None, ''):
                query += ' AND instr(lower(candidate_code),lower(?))>0'
                parameters.append(_text(filters, 'candidate', 100))
            summary = {r['status']: r['n'] for r in db.execute('SELECT status,COUNT(*) n FROM (' + query + ') GROUP BY status', parameters)}
            total = sum(summary.values())
            state['pagination'] = {'page': page, 'page_size': page_size, 'total': total, 'pages': max(1, math.ceil(total / page_size)), 'summary': summary}
            query += ' ORDER BY id DESC LIMIT ? OFFSET ?'
            parameters.extend((page_size, (page - 1) * page_size))
        else:
            query += ' ORDER BY id DESC'
        rows = db.execute(query, parameters).fetchall()
        visible, response_map = {}, {}
        for row in rows:
            response = dict(row)
            response['replacement_of'] = replacement_of.get(row['id'])
            response['replaced_by'] = replaced_by.get(row['id'])
            visible[row['id']] = self._visible_results(db, row, user)
            response_map[row['id']] = row
            machine = db.execute('SELECT result_json FROM results WHERE response_id=? ORDER BY id DESC LIMIT 1', (row['id'],)).fetchone()
            response['result'] = json.loads(machine[0]) if machine and machine[0] and visible[row['id']] else None
            response['result_blinded'] = bool(machine and machine[0] and not visible[row['id']])
            response['review_count'] = db.execute('SELECT COUNT(*) FROM reviews WHERE response_id=? AND cycle=?', (row['id'], row['cycle'])).fetchone()[0]
            response['own_review_submitted'] = self._has_review(db, row, user)
            if not visible[row['id']] and row['status'] != 'released':
                response['final_mark'], response['feedback'] = None, ''
            if user['role'] == 'auditor':
                response['answer'] = ''
                response['result'] = None
            for field in ('request_hash', 'idempotency_key'):
                response.pop(field, None)
            state['responses'].append(response)
        if rows:
            response_ids = list(response_map)
            rslots = ','.join('?' * len(response_ids))
            for review in db.execute(f'SELECT * FROM reviews WHERE response_id IN({rslots}) ORDER BY id', response_ids):
                response = response_map[review['response_id']]
                if user['role'] in {'operator', 'owner'}:
                    continue
                if visible[review['response_id']] or user['role'] == 'auditor' or (review['reviewer_id']==user['id'] and review['cycle']==response['cycle']):
                    # Current-cycle blindness also hides historical marks during an appeal.
                    from .assurance import effective_review
                    entry = effective_review(db, review)
                    entry['criterion_marks'] = json.loads(entry['criterion_marks'])
                    state['reviews'].append(entry)
            for appeal in db.execute(f'SELECT * FROM appeals WHERE response_id IN({rslots}) ORDER BY id', response_ids):
                entry = dict(appeal)
                # Free-text candidate reasons may reveal historical marks. Keep
                # workflow metadata visible while preserving current-cycle blindness.
                if user['role'] in {'reviewer', 'moderator'} and not visible[appeal['response_id']]:
                    entry['reason'] = ''
                    entry['reason_blinded'] = True
                state['appeals'].append(entry)
            state['jobs'] = [dict(r) for r in db.execute(f'SELECT id,response_id,attempt,status,lease_until,created_at,started_at,finished_at,error FROM jobs WHERE response_id IN({rslots}) ORDER BY id', response_ids)]
            for job in state['jobs']:
                job['course_id'] = response_map[job['response_id']]['course_id']
                job['package_id'] = response_map[job['response_id']]['package_id']
            for decision in db.execute(f'SELECT * FROM decisions WHERE response_id IN({rslots}) ORDER BY id', response_ids):
                if visible[decision['response_id']] or user['role'] == 'auditor':
                    state['decisions'].append({**dict(decision), 'course_id': response_map[decision['response_id']]['course_id']})
        state['policies'] = [dict(r) for r in db.execute(f'SELECT * FROM policies WHERE course_id IN({slots}) ORDER BY course_id', ids)]
        if user['role'] == 'auditor':
            state['audit'] = [dict(r) for r in db.execute(f'SELECT * FROM audit WHERE course_id IN({slots}) ORDER BY seq DESC LIMIT 500', ids)]
        return state

    def _action_state(self, db, user, data):
        result = self._state(db, user, data)
        result.setdefault('pagination', {'page': 1, 'page_size': 100, 'total': 0, 'pages': 1, 'summary': {}})
        for module in extension_modules():
            result.update(module.state(self, db, user))
            for kind in getattr(module, 'REPORT_KINDS', ()):
                if user['role'] in getattr(module, 'REPORT_ROLES', {}).get(kind, ROLES - {'admin'}):
                    result['report_kinds'].append(kind)
        return result

    def _action_audit_verify(self, db, user, data):
        self._role(user, 'admin', 'auditor')
        previous, count, first_error = '0' * 64, 0, None
        for row in db.execute('SELECT * FROM audit ORDER BY seq'):
            event = {key: row[key] for key in ('timestamp', 'actor_id', 'action', 'entity', 'course_id', 'payload', 'prev_hash')}
            if row['prev_hash'] != previous or _sha(_json(event)) != row['event_hash']:
                first_error = row['seq']
                break
            previous, count = row['event_hash'], count + 1
        # Do not append onto a known-invalid log; preserve it for investigation.
        result = {'valid': first_error is None, 'verified_events': count, 'head_hash': previous, 'first_invalid_seq': first_error,
                  'limitation': 'Local hash-chain verification cannot detect replacement of the entire database or truncation without an independently retained checkpoint.'}
        if first_error is None:
            self._audit(db, user['id'], 'audit_verify', 'audit', payload={'verified_events': count, 'verified_head_hash': previous})
        return result

    def _action_report(self, db, user, data):
        kind = data.get('kind')
        for module in extension_modules():
            if isinstance(kind, str) and kind in getattr(module, 'REPORT_KINDS', ()):
                return module.report(self, db, user, data)
        if not isinstance(kind, str) or kind not in REPORT_KINDS:
            raise AppError('Unknown report kind')
        self._role(user, *REPORT_ROLES[kind])
        state = self._state(db, user)
        requested = data.get('course_id')
        if requested not in (None, ''):
            if user['role'] == 'admin':
                cid = _id(requested, 'course_id')
                if cid not in {c['id'] for c in state['courses']}:
                    raise AppError('Course not found', 404)
            else:
                cid = self._course(db, user, requested)
            scope = [cid]
        else:
            cid, scope = None, [c['id'] for c in state['courses']]
        packages = {p['id']: p for p in state['packages'] if p['course_id'] in scope}
        responses = [r for r in state['responses'] if r['course_id'] in scope]
        response_ids = {r['id'] for r in responses}
        response_map = {r['id']: r for r in responses}
        rows = []
        if kind == 'marks':
            columns = ['course_id', 'package_id', 'version', 'response_id', 'candidate_code', 'mark', 'max_mark', 'co', 'bloom', 'cycle', 'released_at']
            for r in responses:
                if r['status'] == 'released':
                    p = packages[r['package_id']]
                    rows.append({'course_id': r['course_id'], 'package_id': p['id'], 'version': p['version_label'], 'response_id': r['id'], 'candidate_code': r['candidate_code'],
                                 'mark': r['final_mark'], 'max_mark': p['data']['max_mark'], 'co': p['data']['co'], 'bloom': p['data']['bloom'], 'cycle': r['cycle'], 'released_at': r['released_at']})
        elif kind == 'feedback':
            columns = ['course_id', 'response_id', 'candidate_code', 'mark', 'feedback', 'cycle', 'released_at']
            rows = [{'course_id': r['course_id'], 'response_id': r['id'], 'candidate_code': r['candidate_code'], 'mark': r['final_mark'], 'feedback': r['feedback'], 'cycle': r['cycle'], 'released_at': r['released_at']} for r in responses if r['status'] == 'released']
        elif kind == 'provisional':
            columns = ['course_id', 'response_id', 'candidate_code', 'status', 'review_count', 'analytic_mark', 'fuzzy_mark', 'adjudicated_mark', 'route', 'flags']
            for r in responses:
                result = r['result'] or {}
                rows.append({'course_id': r['course_id'], 'response_id': r['id'], 'candidate_code': r['candidate_code'], 'status': r['status'], 'review_count': r['review_count'],
                             'analytic_mark': result.get('analytic_mark'), 'fuzzy_mark': result.get('fuzzy_mark'), 'adjudicated_mark': r['final_mark'], 'route': result.get('route', 'full_review'), 'flags': _json(result.get('flags', []))})
        elif kind == 'moderation':
            columns = ['course_id', 'response_id', 'cycle', 'record_type', 'actor_id', 'mark', 'reason', 'feedback', 'criterion_marks', 'created_at']
            for review in state['reviews']:
                if review['response_id'] in response_ids:
                    rows.append({'course_id': response_map[review['response_id']]['course_id'], 'response_id': review['response_id'], 'cycle': review['cycle'], 'record_type': 'review', 'actor_id': review['reviewer_id'], 'mark': review['mark'], 'reason': review['reason'], 'feedback': review['feedback'], 'criterion_marks': _json(review['criterion_marks']), 'created_at': review['created_at']})
            for r in responses:
                if self._visible_results(db, r, user) or user['role'] == 'auditor':
                    for decision in db.execute('SELECT * FROM decisions WHERE response_id=? ORDER BY id', (r['id'],)):
                        rows.append({'course_id': r['course_id'], 'response_id': r['id'], 'cycle': decision['cycle'], 'record_type': decision['kind'], 'actor_id': decision['actor_id'], 'mark': decision['mark'], 'reason': decision['reason'], 'feedback': decision['feedback'], 'criterion_marks': '', 'created_at': decision['created_at']})
        elif kind == 'appeals':
            columns = ['course_id', 'response_id', 'cycle', 'opened_by', 'reason', 'status', 'created_at', 'resolved_at']
            rows = [{**{key: a[key] for key in columns if key != 'course_id'}, 'course_id': response_map[a['response_id']]['course_id']} for a in state['appeals'] if a['response_id'] in response_ids]
        elif kind == 'evidence':
            columns = ['course_id', 'package_id', 'version', 'evidence_id', 'title', 'effective_date', 'exam_date', 'text', 'content_hash']
            for p in packages.values():
                for e in p['data']['evidence']:
                    rows.append({'course_id': p['course_id'], 'package_id': p['id'], 'version': p['version_label'], 'evidence_id': e['id'], 'title': e['title'], 'effective_date': e['effective_date'], 'exam_date': p['data']['exam_date'], 'text': e['text'], 'content_hash': _sha(e['text'])})
        elif kind == 'package':
            columns = ['course_id', 'package_id', 'title', 'version', 'status', 'author_id', 'approved_by', 'approval_outcome', 'approval_reason', 'approval_reviewed_by', 'approval_reviewed_at', 'max_mark', 'co', 'bloom', 'content_hash', 'package_json']
            rows = [{'course_id': p['course_id'], 'package_id': p['id'], 'title': p['title'], 'version': p['version_label'], 'status': p['status'], 'author_id': p['author_id'], 'approved_by': p['approved_by'], 'approval_outcome': p['approval_outcome'], 'approval_reason': p['approval_reason'], 'approval_reviewed_by': p['approval_reviewed_by'], 'approval_reviewed_at': p['approval_reviewed_at'], 'max_mark': p['data']['max_mark'], 'co': p['data']['co'], 'bloom': p['data']['bloom'], 'content_hash': _sha(_json(p['data'])), 'package_json': _json(p['data'])} for p in packages.values()]
        elif kind == 'workload':
            columns = ['course_id', 'package_id', 'status', 'response_count', 'pending_reviews', 'failed_jobs']
            groups = {}
            for r in responses:
                key = (r['course_id'], r['package_id'], r['status'])
                group = groups.setdefault(key, {'course_id': key[0], 'package_id': key[1], 'status': key[2], 'response_count': 0, 'pending_reviews': 0, 'failed_jobs': 0})
                group['response_count'] += 1
                if r['status'] in {'submitted', 'failed', 'awaiting_review', 'appeal_open'}:
                    group['pending_reviews'] += max(0, 2 - r['review_count'])
                group['failed_jobs'] += sum(j['response_id'] == r['id'] and j['status'] in {'failed', 'recovered'} for j in state['jobs'])
            rows = list(groups.values())
        elif kind == 'audit':
            columns = ['seq', 'timestamp', 'actor_id', 'action', 'entity', 'course_id', 'payload', 'prev_hash', 'event_hash']
            # Exports are not limited to the GUI's recent 500 events.
            if user['role'] == 'admin':
                query = "SELECT * FROM audit WHERE action IN('bootstrap_admin','user_create','user_update','course_create','member_add','member_remove','login','logout','password_change','login_failed','audit_verify','mfa_enrollment_started','mfa_enabled','mfa_disabled','mfa_verification_failed','mfa_offline_recovery','password_offline_recovery')"
                rows = [dict(r) for r in db.execute(query + ' ORDER BY seq') if r['course_id'] is None or r['course_id'] in scope]
            elif scope:
                slots = ','.join('?' * len(scope))
                rows = [dict(r) for r in db.execute(f'SELECT * FROM audit WHERE course_id IN({slots}) ORDER BY seq', scope)]
        elif kind == 'research':
            columns = ['course_id', 'package_id', 'response_id', 'candidate_code', 'status', 'max_mark', 'analytic_mark', 'fuzzy_mark', 'raw_dc', 'calibrated_probability', 'human_mark', 'reviewer_marks', 'co', 'bloom', 'provider', 'model', 'flags', 'manifest_json']
            for r in responses:
                p, result = packages[r['package_id']], r['result'] or {}
                marks = [v['mark'] for v in state['reviews'] if v['response_id'] == r['id'] and v['cycle'] == r['cycle']]
                manifest = result.get('manifest') or {}
                provider = manifest.get('provider') or {}
                rows.append({'course_id': r['course_id'], 'package_id': p['id'], 'response_id': r['id'], 'candidate_code': r['candidate_code'], 'status': r['status'], 'max_mark': p['data']['max_mark'],
                             'analytic_mark': result.get('analytic_mark'), 'fuzzy_mark': result.get('fuzzy_mark'), 'raw_dc': result.get('raw_dc'), 'calibrated_probability': result.get('calibrated_probability'),
                             'human_mark': r['final_mark'] if r['status'] == 'released' else None, 'reviewer_marks': _json(marks), 'co': p['data']['co'], 'bloom': p['data']['bloom'],
                             'provider': provider.get('name') if isinstance(provider, dict) else str(provider), 'model': provider.get('model') if isinstance(provider, dict) else manifest.get('model'), 'flags': _json(result.get('flags', [])), 'manifest_json': _json(manifest)})
        elif kind == 'summary':
            columns = ['course_id', 'package_id', 'title', 'version', 'max_mark', 'response_count', 'released_count',
                       'pending_count', 'withdrawn_count', 'minimum_mark', 'maximum_mark', 'mean_mark', 'population_stddev_mark']
            for p in packages.values():
                records = [r for r in responses if r['package_id'] == p['id']]
                released = [r['final_mark'] for r in records if r['status'] == 'released']
                withdrawn = sum(r['status'] == 'withdrawn' for r in records)
                mean = math.fsum(released) / len(released) if released else None
                stddev = math.sqrt(math.fsum((mark - mean) ** 2 for mark in released) / len(released)) if released else None
                rows.append({'course_id': p['course_id'], 'package_id': p['id'], 'title': p['title'], 'version': p['version_label'],
                             'max_mark': p['data']['max_mark'], 'response_count': len(records), 'released_count': len(released),
                             'pending_count': len(records) - len(released) - withdrawn, 'withdrawn_count': withdrawn,
                             'minimum_mark': min(released) if released else None, 'maximum_mark': max(released) if released else None,
                             'mean_mark': mean, 'population_stddev_mark': stddev})
        elif kind == 'criterion':
            columns = ['course_id', 'package_id', 'response_id', 'candidate_code', 'cycle', 'reviewer_id', 'criterion_id',
                       'criterion_label', 'criterion_max_mark', 'criterion_mark', 'review_total', 'created_at']
            for review in state['reviews']:
                response = response_map.get(review['response_id'])
                if response is None:
                    continue
                package = packages[response['package_id']]
                criteria = {c['id']: c for c in package['data']['criteria']}
                for criterion in review['criterion_marks']:
                    spec = criteria[criterion['id']]
                    rows.append({'course_id': response['course_id'], 'package_id': package['id'], 'response_id': response['id'],
                                 'candidate_code': response['candidate_code'], 'cycle': review['cycle'], 'reviewer_id': review['reviewer_id'],
                                 'criterion_id': criterion['id'], 'criterion_label': spec['label'], 'criterion_max_mark': spec['max_mark'],
                                 'criterion_mark': criterion['mark'], 'review_total': review['mark'], 'created_at': review['created_at']})
        elif kind == 'release_history':
            columns = ['course_id', 'package_id', 'response_id', 'candidate_code', 'cycle', 'mark', 'max_mark',
                       'decision_id', 'released_by', 'released_at', 'release_state']
            events = []
            for event in db.execute("SELECT * FROM audit WHERE action='release' ORDER BY seq"):
                response = response_map.get(int(event['entity']))
                if response is None or (user['role'] == 'moderator' and not self._visible_results(db, response, user)):
                    continue
                payload = json.loads(event['payload'])
                events.append((response, event, payload))
            last_cycles = {}
            for response, event, payload in events:
                last_cycles[response['id']] = max(last_cycles.get(response['id'], -1), payload['cycle'])
            for response, event, payload in events:
                latest = payload['cycle'] == last_cycles[response['id']]
                release_state = 'superseded' if not latest else ('under_appeal' if response['cycle'] > payload['cycle'] else 'current')
                rows.append({'course_id': response['course_id'], 'package_id': response['package_id'], 'response_id': response['id'],
                             'candidate_code': response['candidate_code'], 'cycle': payload['cycle'], 'mark': payload['mark'],
                             'max_mark': packages[response['package_id']]['data']['max_mark'], 'decision_id': payload['decision_id'],
                             'released_by': event['actor_id'], 'released_at': event['timestamp'], 'release_state': release_state})
        else:  # errors
            columns = ['course_id', 'response_id', 'job_id', 'attempt', 'status', 'error', 'created_at', 'finished_at']
            rows = [{'course_id': response_map[j['response_id']]['course_id'], 'response_id': j['response_id'], 'job_id': j['id'], 'attempt': j['attempt'], 'status': j['status'], 'error': j['error'], 'created_at': j['created_at'], 'finished_at': j['finished_at']} for j in state['jobs'] if j['response_id'] in response_ids and j['status'] in {'failed', 'recovered', 'cancelled'}]
        metadata = {'generated_at': _now(), 'generated_by': user['id'], 'course_ids': scope, 'row_count': len(rows), 'kind': kind,
                    'status': 'Released results only' if kind in {'marks', 'feedback'} else ('Historical releases; consult release_state before use' if kind == 'release_history' else 'Operational / provisional; not an official marksheet'),
                    'unit': 'One question-package response; no implicit examination total or CO-attainment computation',
                    'data_classification': 'Confidential pseudonymous educational records',
                    'audit_scope': 'Filtered audit records retain original global hashes; use audit_verify for full local chain verification' if kind == 'audit' else ''}
        # Retain a course-visible event even when the export spans several courses.
        for audit_course in scope or [None]:
            self._audit(db, user['id'], 'report_requested', kind, audit_course,
                        {'kind': kind, 'course_ids': [audit_course] if audit_course is not None else [],
                         'row_count': sum(row.get('course_id') == audit_course for row in rows) if audit_course is not None else len(rows)})
        return {'title': 'CertiGrade ' + kind.replace('_', ' ').title() + ' Report', 'columns': columns, 'rows': rows, 'metadata': metadata}
