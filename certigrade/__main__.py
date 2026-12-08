"""Cross-platform setup, serving, worker, verification and recovery commands."""
from __future__ import annotations
import argparse
import getpass
import json
import os
import re
from pathlib import Path
import secrets
import sqlite3
import sys
import time
from .service import Service, _json, _sha, _password_hash


def _verify_connection(connection):
    """Verify a CertiGrade snapshot; never create or repair the source."""
    required = {'metadata','users','sessions','login_limits','courses','course_members',
                'packages','responses','jobs','results','reviews','decisions','appeals',
                'policies','audit'}
    actual = {r[0] for r in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if not required <= actual:
        raise ValueError('Not a complete CertiGrade database; required tables are missing')
    version = connection.execute("SELECT value FROM metadata WHERE key='schema_version'").fetchone()
    if not version or version[0] not in ('1', '2', '3', '4', '5'):
        raise ValueError('Unsupported or missing CertiGrade schema version')
    if version[0] in ('2','3','4','5') and 'response_replacements' not in actual:
        raise ValueError('Incomplete CertiGrade schema version 2')
    if version[0] in ('4','5'):
        from .service import EXTENSIONS, LEGACY_EXTENSIONS
        for name in (LEGACY_EXTENSIONS if version[0]=='4' else EXTENSIONS):
            schema=Path(__file__).with_name(name+'_schema.sql').read_text(encoding='utf-8')
            expected=set(re.findall(r'CREATE TABLE IF NOT EXISTS\s+(\w+)',schema,re.I))
            if not expected<=actual:raise ValueError('Incomplete CertiGrade schema version '+version[0]+': '+name)
    from .db_integrity import verify_schema
    schema_objects = verify_schema(connection, version[0])
    integrity = [r[0] for r in connection.execute('PRAGMA integrity_check')]
    foreign_keys = connection.execute('PRAGMA foreign_key_check').fetchall()
    if integrity != ['ok'] or foreign_keys:
        raise ValueError('Database integrity or foreign-key validation failed')
    previous, count = '0' * 64, 0
    names = ('timestamp','actor_id','action','entity','course_id','payload','prev_hash','event_hash')
    for row in connection.execute('SELECT '+','.join(names)+' FROM audit ORDER BY seq'):
        event = dict(zip(names,row))
        digest = event.pop('event_hash')
        if event['prev_hash'] != previous or _sha(_json(event)) != digest:
            raise ValueError('Database audit-chain verification failed')
        previous, count = digest, count + 1
    return {'integrity':'ok','foreign_key_errors':[], 'schema_version':version[0],
            'audit_valid':True,'audit_events':count,'audit_head_hash':previous,'schema_objects':schema_objects,
            'sqlite_version':sqlite3.sqlite_version,
            'limitation':'Local checks cannot prove academic correctness or detect whole-database replacement without an external checkpoint.'}


def check_database(source):
    path = Path(source).resolve()
    if not path.is_file(): raise ValueError('Source database does not exist')
    connection = sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)
    try:
        connection.execute('BEGIN')
        return _verify_connection(connection)
    finally: connection.close()


def backup_database(source,destination):
    source=Path(source).resolve(); target=Path(destination).resolve()
    if not source.is_file(): raise ValueError('Source database does not exist')
    if source == target: raise ValueError('Source and destination must differ')
    target.parent.mkdir(parents=True,exist_ok=True)
    a=sqlite3.connect(source.as_uri()+'?mode=ro',uri=True)
    b=None; created=False
    try:
        a.execute('BEGIN')
        _verify_connection(a)
        # O_EXCL prevents concurrent backups from overwriting the same path.
        try: fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        except FileExistsError as exc:
            raise ValueError('Backup destination already exists; choose a new filename') from exc
        os.close(fd); created=True
        b=sqlite3.connect(str(target))
        deadline=time.monotonic()+60
        def progress(status,remaining,total):
            if time.monotonic()>deadline: raise TimeoutError('Backup exceeded 60 seconds; retry on an appropriately sized maintenance window')
        a.backup(b,pages=256,progress=progress,sleep=.05)
        _verify_connection(b)
    except Exception:
        if b is not None: b.close(); b=None
        if created:
            for path in (target,Path(str(target)+'-journal'),Path(str(target)+'-wal'),Path(str(target)+'-shm')):
                path.unlink(missing_ok=True)
        raise
    finally:
        a.close()
        if b is not None: b.close()
    return str(target)


def main():
    parser=argparse.ArgumentParser(description='CertiGrade-ZD controlled pilot')
    parser.add_argument('--db',default=os.getenv('CERTIGRADE_DB','data/certigrade.sqlite3'))
    sub=parser.add_subparsers(dest='command',required=True)
    init=sub.add_parser('init'); init.add_argument('--username',default='admin')
    demo=sub.add_parser('demo'); demo.add_argument('--credentials',default='data/demo_credentials.json')
    serve=sub.add_parser('serve'); serve.add_argument('--host',default='127.0.0.1'); serve.add_argument('--port',type=int,default=8080); serve.add_argument('--production',action='store_true')
    worker=sub.add_parser('worker'); worker.add_argument('--once',action='store_true'); worker.add_argument('--interval',type=float,default=1)
    delivery=sub.add_parser('delivery-worker',help='Process explicitly queued outbound jobs; disabled unless deployment enables delivery')
    delivery.add_argument('--once',action='store_true'); delivery.add_argument('--interval',type=float,default=5)
    backup=sub.add_parser('backup'); backup.add_argument('destination')
    restore=sub.add_parser('restore'); restore.add_argument('backup'); restore.add_argument('--confirm-new-database',action='store_true')
    upgrade=sub.add_parser('upgrade'); upgrade.add_argument('--backup',required=True,help='New backup file; stop web/worker first')
    reset=sub.add_parser('mfa-reset',help='Offline server administrator recovery; stop services first')
    reset.add_argument('--username',required=True);reset.add_argument('--reason',required=True)
    password_reset=sub.add_parser('password-reset',help='Offline operating-system administrator recovery; stop services first')
    password_reset.add_argument('--username',required=True);password_reset.add_argument('--reason',required=True)
    research=sub.add_parser('research-worker',help='Execute approved offline research experiments without changing marks')
    research.add_argument('--once',action='store_true');research.add_argument('--interval',type=float,default=5)
    monitor=sub.add_parser('monitor-worker',help='Run independently approved monitoring schedules; failures suspend affected assets')
    monitor.add_argument('--once',action='store_true');monitor.add_argument('--interval',type=float,default=30)
    sub.add_parser('check'); sub.add_parser('schema')
    args=parser.parse_args()
    try:
        if args.command=='backup':
            print(backup_database(args.db,args.destination)); return
        if args.command=='restore':
            if not args.confirm_new_database: raise ValueError('Use --confirm-new-database with a new --db path; original is never overwritten')
            print(backup_database(args.backup,args.db)); return
        if args.command=='upgrade':
            saved=backup_database(args.db,args.backup)
            Service(args.db).initialize()
            print(json.dumps({'backup':saved,'verification':check_database(args.db)})); return
        if args.command=='password-reset':
            from .service import _text
            if check_database(args.db)['schema_version']!='5':raise ValueError('Upgrade before password recovery')
            svc=Service(args.db);username=svc._username(args.username);reason=_text({'reason':args.reason},'reason',2000)
            password=getpass.getpass('New password (minimum 12 characters): ')
            if password!=getpass.getpass('Repeat new password: '):raise ValueError('Passwords differ')
            encoded=_password_hash(password)
            with svc._tx() as db:
                row=db.execute('SELECT id,username FROM users WHERE username=?',(username,)).fetchone()
                if not row:raise ValueError('Account not found')
                db.execute('UPDATE users SET password_hash=? WHERE id=?',(encoded,row['id']))
                db.execute('DELETE FROM sessions WHERE user_id=?',(row['id'],))
                db.execute('DELETE FROM login_limits WHERE username_hash=?',(_sha(row['username'].lower()),))
                svc._audit(db,None,'password_offline_recovery',row['id'],payload={'reason':reason,'authority':'local server administrator'})
            print('Password reset; all sessions revoked. Existing MFA and account status are unchanged.');return
        if args.command=='mfa-reset':
            from .service import _text
            if check_database(args.db)['schema_version']!='5':raise ValueError('Upgrade before MFA recovery')
            svc=Service(args.db);username=svc._username(args.username);reason=_text({'reason':args.reason},'reason',2000)
            with svc._tx() as db:
                row=db.execute('SELECT id FROM users WHERE username=?',(username,)).fetchone()
                if not row:raise ValueError('Account not found')
                if not db.execute('SELECT 1 FROM mfa_credentials WHERE user_id=?',(row[0],)).fetchone():raise ValueError('Account has no MFA enrollment')
                db.execute('DELETE FROM mfa_credentials WHERE user_id=?',(row[0],));db.execute('DELETE FROM sessions WHERE user_id=?',(row[0],))
                svc._audit(db,None,'mfa_offline_recovery',row[0],payload={'reason':reason,'authority':'local server administrator'})
            print('MFA reset and all sessions revoked. Enroll a new authenticator.');return
        service=Service(args.db)
        if args.command in ('init','demo'):
            existing=Path(args.db)
            if existing.exists() and existing.stat().st_size:
                raise ValueError('Initialization requires a new database path. Use upgrade --backup NEWFILE for an existing installation.')
            if args.command=='init':
                service._username(args.username)
                password=getpass.getpass('New administrator password (minimum 12 characters): ')
                if password!=getpass.getpass('Repeat password: '): raise ValueError('Passwords differ')
                _password_hash(password)  # Validate before creating a database.
            elif Path(args.credentials).exists():
                raise ValueError('Credentials destination already exists')
            Path(args.db).parent.mkdir(parents=True,exist_ok=True)
            service.initialize()
        if args.command=='init':
            service.bootstrap_admin(args.username,password)
            print('Administrator created. Run serve and worker in two terminals.'); return
        if args.command=='demo':
            from .demo import seed_demo
            p=Path(args.credentials)
            if p.exists(): raise ValueError('Credentials destination already exists')
            creds=seed_demo(service)
            p.parent.mkdir(parents=True,exist_ok=True)
            fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
            with os.fdopen(fd,'w',encoding='utf-8') as f: json.dump(creds,f,indent=2)
            print(f'Synthetic training environment created. Credentials: {p.resolve()}')
            print('Never use these training accounts with authentic student data.'); return
        if args.command=='check':
            print(json.dumps(check_database(args.db))); return
        if args.command=='schema':
            from .service import EXTENSIONS
            for name in ('schema.sql',*(n+'_schema.sql' for n in EXTENSIONS)):print((Path(__file__).parent/name).read_text())
            return
        if args.command in ('serve','worker','delivery-worker','monitor-worker','research-worker'):
            verification=check_database(args.db)
            if verification['schema_version'] != '5':
                raise ValueError('Database upgrade required. Stop services and run upgrade --backup NEWFILE before version 1.4.')
        if args.command=='research-worker':
            from .research import worker_once
            while True:
                result=worker_once(service)
                if args.once:
                    print(json.dumps(result));break
                if not result.get('worked'):time.sleep(max(.1,min(60,args.interval)))
            return
        if args.command=='monitor-worker':
            from .assurance import run_due
            while True:
                result=run_due(service)
                if args.once:
                    print(json.dumps(result));break
                time.sleep(max(.1,min(60,args.interval)))
            return
        if args.command=='delivery-worker':
            from .delivery import worker_once
            while True:
                result=worker_once(service)
                if args.once:
                    print(json.dumps(result));break
                if not result.get('processed'):time.sleep(max(.1,args.interval))
            return
        if args.command=='worker':
            from .engine import evaluate
            if not args.once:
                print(f"CertiGrade evaluation worker started. Polling '{args.db}' every {args.interval}s... (Press Ctrl+C to stop)", flush=True)
            while True:
                result=service.work_one(evaluate)
                if args.once:
                    print(json.dumps(result,default=str)); break
                if not result or isinstance(result,dict) and not result.get('worked',False): time.sleep(max(.1,args.interval))
            return
        if args.command=='serve':
            from .web import Application
            app=Application(args.db)
            if args.production:
                from waitress import serve as production_serve
                if os.getenv('CERTIGRADE_SECURE_COOKIE')!='1': raise ValueError('Production requires CERTIGRADE_SECURE_COOKIE=1 and TLS reverse proxy')
                production_serve(app,host=args.host,port=args.port,threads=8,max_request_body_size=12_000_000,expose_tracebacks=False,clear_untrusted_proxy_headers=True)
            else:
                if args.host not in ('localhost','127.0.0.1'): raise ValueError('Development server binds to loopback only. Use --production behind TLS for LAN access.')
                from wsgiref.simple_server import make_server,WSGIRequestHandler
                class QuietHandler(WSGIRequestHandler):
                    def log_message(self,*args): pass
                print(f'Open http://{args.host}:{args.port} | Run a worker in a second terminal',flush=True)
                with make_server(args.host,args.port,app,handler_class=QuietHandler) as httpd: httpd.serve_forever()
    except KeyboardInterrupt: pass
    except Exception as e:
        print(f'Error: {e}',file=sys.stderr); sys.exit(1)

if __name__=='__main__': main()
