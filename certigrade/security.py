"""Optional encrypted RFC 6238 TOTP; no enrollment secrets in state or audit."""
import base64
import hashlib
import hmac
import os
import re
import secrets
import struct
import time
from urllib.parse import quote, urlencode

ACTIONS={'mfa_enroll','mfa_enable','mfa_disable'}
READ_ACTIONS=set()


def totp(secret,timestamp,digits=6,algorithm='sha1'):
    raw=base64.b32decode(secret.upper(),casefold=True)
    digest=hmac.new(raw,struct.pack('>Q',int(timestamp//30)),getattr(hashlib,algorithm)).digest()
    offset=digest[-1]&15
    value=struct.unpack('>I',digest[offset:offset+4])[0]&0x7fffffff
    return str(value%(10**digits)).zfill(digits)


def _cipher():
    from .service import AppError
    try:
        from cryptography.fernet import Fernet
        return Fernet(os.getenv('CERTIGRADE_MFA_KEY','').encode('ascii'))
    except (ImportError,ValueError,UnicodeError) as exc:
        raise AppError('MFA requires cryptography and a valid CERTIGRADE_MFA_KEY on the server',503) from exc


def _secret(row):
    from .service import AppError
    cipher=_cipher()
    from cryptography.fernet import InvalidToken
    try:return cipher.decrypt(row['secret_ciphertext'].encode()).decode('ascii')
    except (InvalidToken,UnicodeError) as exc:
        raise AppError('MFA cannot decrypt this account; restore the correct server key',503) from exc


def _matching_step(row,code,now):
    if not isinstance(code,str) or not re.fullmatch(r'[0-9]{6}',code):return None
    secret=_secret(row);current=int(now//30)
    for step in (current,current-1,current+1):
        if step>=0 and step>row['last_step'] and hmac.compare_digest(totp(secret,step*30),code):return step
    return None


def login_check(svc,db,user_id,code):
    row=db.execute('SELECT * FROM mfa_credentials WHERE user_id=? AND enabled=1',(user_id,)).fetchone()
    if not row:return True
    step=_matching_step(row,code,time.time())
    if step is None:return False
    db.execute('UPDATE mfa_credentials SET last_step=? WHERE user_id=?',(step,user_id))
    return True


def state(svc,db,user):
    row=db.execute('SELECT enabled FROM mfa_credentials WHERE user_id=?',(user['id'],)).fetchone()
    return {'security':{'mfa_enabled':bool(row and row['enabled']),'mfa_available':bool(os.getenv('CERTIGRADE_MFA_KEY'))}}


def _failure(svc,db,user,row):
    from .service import AppError
    count=(row['failures'] if row['locked_until']==0 else 0)+1
    db.execute('UPDATE mfa_credentials SET failures=?,locked_until=? WHERE user_id=?',(count,time.time()+900 if count>=5 else 0,user['id']))
    svc._audit(db,user['id'],'mfa_verification_failed',user['id'])
    return AppError('Invalid password or verification code',403)


def action(svc,db,user,name,data):
    from .service import AppError,_now,_password_ok
    now=time.time();row=db.execute('SELECT * FROM mfa_credentials WHERE user_id=?',(user['id'],)).fetchone()
    if row and row['locked_until']>now:raise AppError('Too many MFA attempts; try again in 15 minutes',429)
    if name=='mfa_enroll':
        if row and row['enabled']:raise AppError('MFA is already enabled; disable it before replacement',409)
        password=db.execute('SELECT password_hash FROM users WHERE id=?',(user['id'],)).fetchone()[0]
        if not _password_ok(data.get('password'),password):
            if not row:
                db.execute('INSERT INTO mfa_credentials(user_id,secret_ciphertext,expires_at,created_at) VALUES(?,?,?,?)',(user['id'],'',0,_now()))
                row=db.execute('SELECT * FROM mfa_credentials WHERE user_id=?',(user['id'],)).fetchone()
            return _failure(svc,db,user,row)
        secret=base64.b32encode(secrets.token_bytes(20)).decode('ascii')
        encrypted=_cipher().encrypt(secret.encode()).decode('ascii')
        db.execute('INSERT INTO mfa_credentials(user_id,secret_ciphertext,expires_at,created_at) VALUES(?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET secret_ciphertext=excluded.secret_ciphertext,expires_at=excluded.expires_at,last_step=-1,failures=0,locked_until=0',(user['id'],encrypted,now+600,_now()))
        svc._audit(db,user['id'],'mfa_enrollment_started',user['id'])
        uri='otpauth://totp/'+quote('CertiGrade:'+user['username'],safe='')+'?'+urlencode({'secret':secret,'issuer':'CertiGrade','algorithm':'SHA1','digits':6,'period':30})
        return {'secret':secret,'otpauth_uri':uri,'expires_in_seconds':600}
    if not row:raise AppError('Start MFA enrollment first',409)
    if name=='mfa_enable':
        if row['enabled'] or row['expires_at']<=now:raise AppError('Enrollment is enabled or expired',409)
        step=_matching_step(row,data.get('code'),now)
        if step is None:return _failure(svc,db,user,row)
        db.execute('UPDATE mfa_credentials SET enabled=1,last_step=?,failures=0,locked_until=0 WHERE user_id=?',(step,user['id']))
        db.execute('DELETE FROM sessions WHERE user_id=?',(user['id'],))
        svc._audit(db,user['id'],'mfa_enabled',user['id'])
        return {'ok':True,'sign_in_again':True}
    if name=='mfa_disable':
        if not row['enabled']:raise AppError('MFA is not enabled',409)
        password=db.execute('SELECT password_hash FROM users WHERE id=?',(user['id'],)).fetchone()[0]
        step=_matching_step(row,data.get('code'),now) if _password_ok(data.get('password'),password) else None
        if step is None:return _failure(svc,db,user,row)
        db.execute('DELETE FROM mfa_credentials WHERE user_id=?',(user['id'],))
        db.execute('DELETE FROM sessions WHERE user_id=?',(user['id'],))
        svc._audit(db,user['id'],'mfa_disabled',user['id'])
        return {'ok':True,'sign_in_again':True}
    raise AppError('Unknown security action',404)
