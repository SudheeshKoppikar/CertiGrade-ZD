"""Small same-origin WSGI API. Deploy with Waitress behind a TLS reverse proxy."""
from __future__ import annotations
import hashlib
import hmac
import json
import logging
import os
import re
import secrets
import sqlite3
import time
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from .service import Service, AppError
from .reports import export

LOG=logging.getLogger('certigrade')
STATIC=Path(__file__).parent/'static'
MAX_BODY=2_000_000
MAX_UPLOAD_BODY=12_000_000


def _bad_constant(value):
    raise ValueError('Nonfinite numbers are not valid JSON')


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate JSON key')
        result[key] = value
    return result


def _check_json_depth(value):
    pending=[(value,0)]
    while pending:
        item,depth=pending.pop()
        if depth>64:
            raise AppError('JSON nesting exceeds 64 levels',400)
        if isinstance(item,dict):
            pending.extend((child,depth+1) for child in item.values())
            pending.extend((key,depth+1) for key in item)
        elif isinstance(item,list):
            pending.extend((child,depth+1) for child in item)
        elif isinstance(item,str):
            try:
                item.encode('utf-8')
            except UnicodeError:
                raise AppError('JSON contains an invalid Unicode surrogate',400)


class Application:
    def __init__(self, db_path=None, secure=None, allowed_hosts=None):
        self.service=Service(db_path or os.getenv('CERTIGRADE_DB','data/certigrade.sqlite3'))
        self.secure=secure if secure is not None else os.getenv('CERTIGRADE_SECURE_COOKIE','0')=='1'
        self.allowed_hosts={host.strip().lower().strip('[]') for host in (allowed_hosts or os.getenv('CERTIGRADE_ALLOWED_HOSTS','127.0.0.1,localhost').split(',')) if host.strip()}
    def __call__(self,env,start_response):
        request_id=secrets.token_hex(8)
        from .trace_context import correlation_id
        trace_token=correlation_id.set(request_id)
        base=[('X-Content-Type-Options','nosniff'),('X-Frame-Options','DENY'),('Referrer-Policy','same-origin'),('Cache-Control','no-store'),('X-Request-ID',request_id),('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data: blob:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")]
        if self.secure: base.append(('Strict-Transport-Security','max-age=31536000'))
        def respond(status,body,ctype='application/json; charset=utf-8',extra=None):
            if isinstance(body,(dict,list)): body=json.dumps(body,allow_nan=False,ensure_ascii=False).encode()
            if isinstance(body,str): body=body.encode()
            names={200:'OK',400:'Bad Request',401:'Unauthorized',403:'Forbidden',404:'Not Found',405:'Method Not Allowed',409:'Conflict',413:'Payload Too Large',415:'Unsupported Media Type',422:'Unprocessable Entity',429:'Too Many Requests',500:'Internal Server Error',503:'Service Unavailable'}
            start_response(f'{status} {names.get(status,"Error")}',base+[('Content-Type',ctype),('Content-Length',str(len(body)))]+(extra or []))
            correlation_id.reset(trace_token)
            return [body]
        try:
            method=env.get('REQUEST_METHOD','GET'); path=env.get('PATH_INFO','/')
            authority=env.get('HTTP_HOST','localhost')
            try:
                parsed_host=urlsplit('//'+authority)
                host=parsed_host.hostname
                port=parsed_host.port
                if parsed_host.username or parsed_host.password or parsed_host.path or parsed_host.query or parsed_host.fragment:
                    raise ValueError('Invalid authority')
            except ValueError:
                raise AppError('Invalid host',400)
            if not host or host.lower() not in self.allowed_hosts: raise AppError('Unrecognized host',400)
            origin=env.get('HTTP_ORIGIN')
            if origin:
                # Secure-cookie deployments terminate HTTPS at the configured proxy.
                # Do not trust arbitrary forwarded headers for this comparison.
                scheme='https' if self.secure else env.get('wsgi.url_scheme','http')
                try:
                    parsed_origin=urlsplit(origin)
                    default_port=443 if scheme=='https' else 80
                    same_origin=(parsed_origin.scheme==scheme and parsed_origin.hostname==host
                                 and (parsed_origin.port or default_port)==(port or default_port)
                                 and not parsed_origin.username and not parsed_origin.password
                                 and not parsed_origin.path and not parsed_origin.query and not parsed_origin.fragment)
                except ValueError:
                    same_origin=False
                if not same_origin: raise AppError('Cross-origin request refused',403)
            if path=='/healthz' and method=='GET': return respond(200,{'status':'ok','mode':'mandatory_human_review'})
            if path in ('/','/index.html','/app.js','/style.css','/static/app.js','/static/style.css','/extension_ui.js','/static/extension_ui.js','/v13_ui.js','/static/v13_ui.js','/static/curriculum_ui.js','/static/selective_ui.js','/static/study_ui.js','/static/assurance_ui.js','/static/research_ui.js'):
                if method!='GET': raise AppError('Method not allowed',405)
                filename='index.html' if path=='/' else path.rsplit('/',1)[-1]
                ctype={'html':'text/html; charset=utf-8','js':'text/javascript; charset=utf-8','css':'text/css; charset=utf-8'}[filename.rsplit('.',1)[1]]
                return respond(200,(STATIC/filename).read_bytes(),ctype)
            if not path.startswith('/api/'): raise AppError('Not found',404)
            if method not in ('GET','POST'): raise AppError('Method not allowed',405)
            data={}
            if method=='POST':
                if env.get('CONTENT_TYPE','').split(';')[0]!='application/json': raise AppError('Use application/json',415)
                try: length=int(env.get('CONTENT_LENGTH') or '0')
                except ValueError: raise AppError('Invalid content length',400)
                limit=MAX_UPLOAD_BODY if path in ('/api/ingestion_upload','/api/curriculum_upload') else MAX_BODY
                if length<0 or length>limit: raise AppError(f'Request exceeds {limit//1_000_000} MB limit',413)
                try: data=json.loads(env['wsgi.input'].read(length),parse_constant=_bad_constant,object_pairs_hook=_unique_object)
                except (ValueError,UnicodeError,RecursionError): raise AppError('Invalid JSON',400)
                if not isinstance(data,dict): raise AppError('JSON body must be an object',400)
                _check_json_depth(data)
            if path=='/api/login':
                if method!='POST': raise AppError('Use POST',405)
                session=self.service.login(data.get('username',''),data.get('password',''),data.get('otp'))
                cookie=f"cg_session={session['token']}; HttpOnly; SameSite=Strict; Path=/; Max-Age=28800"+('; Secure' if self.secure else '')
                return respond(200,{'user':session['user'],'csrf':session['csrf']},extra=[('Set-Cookie',cookie)])
            if path in ('/api/candidate_access','/api/candidate_appeal_request','/api/candidate_notification_read'):
                if method!='POST': raise AppError('Use POST; access tokens must not appear in URLs',405)
                if env.get('QUERY_STRING'): raise AppError('Public candidate endpoints do not accept URL parameters',400)
                from .integrations import public_action
                return respond(200,public_action(self.service,path.removeprefix('/api/'),data))
            cookies=SimpleCookie()
            try: cookies.load(env.get('HTTP_COOKIE',''))
            except Exception: raise AppError('Invalid session cookie',401)
            token=cookies.get('cg_session').value if cookies.get('cg_session') else ''
            user=self.service.authenticate(token)
            if not user: raise AppError('Sign in required',401)
            csrf=user.get('csrf','')
            if method=='POST':
                supplied_csrf=env.get('HTTP_X_CSRF_TOKEN','')
                if not csrf or not isinstance(supplied_csrf,str) or not supplied_csrf.isascii() or not hmac.compare_digest(csrf,supplied_csrf):
                    raise AppError('Session token mismatch. Refresh and sign in again.',403)
            if path=='/api/logout' and method=='POST':
                self.service.logout(token)
                return respond(200,{'ok':True},extra=[('Set-Cookie','cg_session=; Max-Age=0; HttpOnly; SameSite=Strict; Path=/')])
            if path=='/api/state' and method=='GET':
                try:
                    query=parse_qs(env.get('QUERY_STRING',''),keep_blank_values=True,max_num_fields=16)
                except ValueError:
                    raise AppError('Invalid state filters',400)
                if any(len(values)!=1 for values in query.values()):
                    raise AppError('State filters must not be repeated',400)
                state=self.service.dispatch('state',user,{key:values[0] for key,values in query.items()})
                state['csrf']=csrf
                return respond(200,state)
            if path=='/api/report' and method=='GET':
                try:
                    query=parse_qs(env.get('QUERY_STRING',''),keep_blank_values=True,max_num_fields=32)
                except ValueError:
                    raise AppError('Invalid report query',400)
                if any(len(values)!=1 for values in query.values()):
                    raise AppError('Report filters must not be repeated',400)
                params={key:values[0] for key,values in query.items()}
                fmt=params.pop('format','csv')
                if fmt not in ('pdf','csv','xlsx','json'): raise AppError('Unsupported export format',400)
                report=self.service.dispatch('report',user,params)
                try:
                    body,ctype=export(report,fmt)
                except ValueError as exc:
                    raise AppError(str(exc),400)
                kind=re.sub('[^a-z_]','',params.get('kind','report'))
                return respond(200,body,ctype,[('Content-Disposition',f'attachment; filename="certigrade_{kind}.{fmt}"')])
            if method!='POST': raise AppError('Use POST for this action',405)
            action=path.removeprefix('/api/')
            if not re.fullmatch('[a-z_]+',action): raise AppError('Not found',404)
            return respond(200,self.service.dispatch(action,user,data))
        except AppError as e:
            return respond(getattr(e,'status',400),{'error':str(e),'request_id':request_id})
        except sqlite3.OperationalError:
            LOG.exception('Database operation failed request_id=%s',request_id)
            return respond(503,{'error':'Database temporarily unavailable. No action has been confirmed; refresh before retrying.','request_id':request_id})
        except Exception:
            # Do not log request bodies, passwords, answers or exception representations.
            LOG.error('Unexpected request failure request_id=%s',request_id)
            return respond(500,{'error':'Unexpected server error. Contact the administrator with this request ID.','request_id':request_id})


def create_app():
    return Application()
