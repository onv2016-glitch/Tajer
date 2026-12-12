#!/usr/bin/env python3
"""محاكي بسيط لـ Supabase (Auth + PostgREST) فوق Postgres محلي — للاختبار فقط."""
import json, re, sys, subprocess, base64, time, uuid, urllib.parse
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
PORT=int(sys.argv[1]) if len(sys.argv)>1 else 54400
DB=sys.argv[2] if len(sys.argv)>2 else 'tj2'
KEY='sb_publishable_VvQQXVnEvpzF3fIr8IuTNw_8bazDvrE'
import os
PSQL=['psql','-h',os.environ.get('PGHOST','/tmp/pg'),'-p',os.environ.get('PGPORT','54329'),'-U',os.environ.get('PGUSER','postgres'),'-d',DB,'-X','-q','-At','-v','ON_ERROR_STOP=1','-v','VERBOSITY=verbose']
def q(v):
    if v is None: return 'NULL'
    return "'"+str(v).replace("'","''")+"'"
def ident(s):
    if not re.fullmatch(r'[a-z_][a-z0-9_]*',s): raise ValueError('bad ident '+s)
    return '"'+s+'"'
class PgErr(Exception):
    def __init__(s,code,msg): s.code=code;s.msg=msg
def run(sql,uid=None,role='authenticated'):
    pre='begin;\n'
    if role: pre+='set local role %s;\n'%role
    if uid: pre+="set local request.jwt.claim.sub = %s;\n"%q(uid)
    script=pre+sql.rstrip().rstrip(';')+';\ncommit;\n'
    p=subprocess.run(PSQL,input=script,capture_output=True,text=True)
    if p.returncode!=0:
        m=re.search(r'ERROR:\s+(\w{5}):\s+(.*)',p.stderr)
        raise PgErr(m.group(1) if m else 'XX000',(m.group(2) if m else p.stderr).strip())
    return p.stdout.strip()
def b64(d): return base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip('=')
def unb64(s):
    s+='='*(-len(s)%4); return json.loads(base64.urlsafe_b64decode(s))
def session(uid,email):
    return {'access_token':b64({'sub':uid,'email':email,'exp':time.time()+3600}),'refresh_token':'r.'+uid+'.'+uuid.uuid4().hex,'expires_in':3600,'token_type':'bearer','user':{'id':uid,'email':email}}
def filt(params):
    w=[]
    ops={'eq':'=','neq':'<>','gt':'>','gte':'>=','lt':'<','lte':'<='}
    for k,v in params:
        if k in('select','order','limit','offset','on_conflict','columns'): continue
        if k=='or':
            inner=v.strip()[1:-1]; parts=[]
            for it in inner.split(','):
                c,o,val=it.split('.',2); parts.append('%s %s %s'%(ident(c),ops[o],q(val)))
            w.append('('+' or '.join(parts)+')'); continue
        o,val=v.split('.',1); w.append('%s %s %s'%(ident(k),ops[o],q(val)))
    return ' where '+' and '.join(w) if w else ''
class H(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def log_message(self,*a): pass
    def out(self,code,body=None,extra=None):
        b=b'' if body is None else (body if isinstance(body,bytes) else json.dumps(body,ensure_ascii=False).encode())
        self.send_response(code)
        self.send_header('Access-Control-Allow-Origin','*');self.send_header('Access-Control-Allow-Headers','*');self.send_header('Access-Control-Allow-Methods','GET,POST,PATCH,DELETE,OPTIONS');self.send_header('Access-Control-Expose-Headers','Content-Range')
        self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(b)))
        for k,v in (extra or {}).items(): self.send_header(k,v)
        self.end_headers(); self.wfile.write(b)
    def body(self):
        return self._b
    def do_OPTIONS(self): self.out(204)
    def do_GET(self): self.h('GET')
    def do_POST(self): self.h('POST')
    def do_PATCH(self): self.h('PATCH')
    def do_DELETE(self): self.h('DELETE')
    def h(self,m):
        n=int(self.headers.get('Content-Length') or 0)
        raw=self.rfile.read(n).decode() if n else ''
        try: self._b=json.loads(raw) if raw else None
        except Exception: self._b=None
        try:
            u=urllib.parse.urlsplit(self.path); params=urllib.parse.parse_qsl(u.query,keep_blank_values=True)
            if self.headers.get('apikey')!=KEY: return self.out(401,{'message':'Invalid API key'})
            if u.path.startswith('/auth/v1/'): return self.auth(m,u.path[9:],dict(params))
            if u.path.startswith('/rest/v1/'): return self.rest(m,u.path[9:],params)
            self.out(404,{'message':'not found'})
        except PgErr as e:
            st=403 if e.code=='42501' else 409 if e.code=='23505' else 400
            self.out(st,{'code':e.code,'message':e.msg,'details':None,'hint':None})
        except Exception as e:
            self.out(500,{'message':'mock error: %r'%e})
    def auth(self,m,p,qs):
        if p=='logout': return self.out(204)
        b=self.body() or {}
        if p=='signup':
            em=(b.get('email') or '').strip().lower();pw=b.get('password') or ''
            if '@' not in em: return self.out(422,{'code':'email_address_invalid','msg':'Email address is invalid'})
            if len(pw)<6: return self.out(422,{'code':'weak_password','msg':'Password should be at least 6 characters.'})
            ex=run("select id from auth.users where lower(email)=%s"%q(em),role=None)
            if ex: return self.out(422,{'code':'user_already_exists','msg':'User already registered'})
            uid=run("insert into auth.users(email) values (%s) returning id;"%q(em),role=None).split('\n')[0]
            run("insert into mock.pw(uid,pw) values (%s,%s)"%(q(uid),q(pw)),role=None)
            return self.out(200,session(uid,em))
        if p=='token':
            g=qs.get('grant_type')
            if g=='password':
                em=(b.get('email') or '').strip().lower()
                r=run("select u.id from auth.users u join mock.pw w on w.uid=u.id where lower(u.email)=%s and w.pw=%s"%(q(em),q(b.get('password') or '')),role=None)
                if not r: return self.out(400,{'error':'invalid_grant','error_code':'invalid_credentials','error_description':'Invalid login credentials','msg':'Invalid login credentials'})
                return self.out(200,session(r.split('\n')[0],em))
            if g=='refresh_token':
                t=b.get('refresh_token') or ''
                mm=re.match(r'r\.([0-9a-f-]{36})\.',t)
                if not mm: return self.out(400,{'error':'invalid_grant','error_description':'Invalid Refresh Token','code':400})
                em=run("select email from auth.users where id=%s"%q(mm.group(1)),role=None)
                return self.out(200,session(mm.group(1),em))
        self.out(404,{'msg':'nope'})
    def who(self):
        a=self.headers.get('Authorization','')
        if a.startswith('Bearer '):
            try:
                t=unb64(a[7:])
                if t['exp']<time.time(): return 'expired',None
                return 'authenticated',t['sub']
            except Exception: return 'expired',None
        return 'anon',None
    def rest(self,m,p,params):
        role,uid=self.who()
        if role=='expired': return self.out(401,{'code':'PGRST303','message':'JWT expired'})
        pref=self.headers.get('Prefer','')
        if p.startswith('rpc/'):
            fn=ident(p[4:]); b=self.body() or {}
            def arg(v):
                # مصفوفة أرقام → مصفوفة Postgres (كما يفعل PostgREST)، وغيرها JSON
                if isinstance(v,list) and all(isinstance(x,(int,float)) and not isinstance(x,bool) for x in v): return q('{'+','.join(str(int(x)) for x in v)+'}')
                return q(v if not isinstance(v,(dict,list)) else json.dumps(v))
            args=', '.join('%s => %s'%(ident(k),arg(v)) for k,v in b.items())
            if fn in('"list_members"','"audit_people"','"plt_orgs"','"plt_codes"'):
                r=run("select coalesce(json_agg(t),'[]'::json) from %s(%s) t;"%(fn,args),uid,role); return self.out(200,r.encode())
            try: r=run("select %s(%s);"%(fn,args),uid,role)
            except PgErr as e:
                if e.code=='42883': return self.out(404,{'code':'PGRST202','message':'Could not find the function '+p[4:],'details':None,'hint':None})
                raise
            if re.fullmatch(r'[0-9a-f-]{36}',r): return self.out(200,json.dumps(r).encode())
            if re.fullmatch(r'-?\d+',r): return self.out(200,r.encode())
            if r in('t','f'): return self.out(200,b'true' if r=='t' else b'false')
            if r[:1] in('{','['): return self.out(200,r.encode())
            return self.out(204)
        t=ident(p)
        if m=='GET':
            sel=dict(params).get('select','*'); cols='*' if sel=='*' else ','.join(ident(c) for c in sel.split(','))
            order=dict(params).get('order'); ob=''
            if order: ob=' order by '+', '.join('%s %s'%(ident(x.split('.')[0]),'desc' if x.endswith('.desc') else 'asc') for x in order.split(','))
            lim=''
            rg=self.headers.get('Range')
            if rg:
                a,z=rg.split('-'); lim=' limit %d offset %d'%(int(z)-int(a)+1,int(a))
            r=run("select coalesce(json_agg(x),'[]'::json) from (select %s from %s%s%s%s) x;"%(cols,t,filt(params),ob,lim),uid,role)
            return self.out(200,r.encode())
        if m=='POST':
            b=self.body(); b=b if isinstance(b,list) else [b]
            cols=[]
            for o in b:
                for k in o:
                    if k not in cols: cols.append(k)
            cl=','.join(ident(c) for c in cols)
            oc=dict(params).get('on_conflict'); tail=''
            if oc:
                occ=','.join(ident(c) for c in oc.split(','))
                if 'ignore-duplicates' in pref: tail=' on conflict (%s) do nothing'%occ
                else:
                    sets=[c for c in cols if c not in oc.split(',')]
                    tail=' on conflict (%s) do update set %s'%(occ,', '.join('%s = excluded.%s'%(ident(c),ident(c)) for c in sets)) if sets else ' on conflict (%s) do nothing'%occ
            run("insert into %s(%s) select %s from json_populate_recordset(null::%s,%s)%s;"%(t,cl,cl,t,q(json.dumps(b)),tail),uid,role)
            return self.out(201)
        if m=='PATCH':
            b=self.body()
            sets=', '.join('%s = (json_populate_record(null::%s,%s)).%s'%(ident(k),t,q(json.dumps(b)),ident(k)) for k in b)
            run("update %s set %s%s;"%(t,sets,filt(params)),uid,role); return self.out(204)
        if m=='DELETE':
            run("delete from %s%s;"%(t,filt(params)),uid,role); return self.out(204)
if __name__=='__main__':
    subprocess.run(PSQL+['-c','create schema if not exists mock; create table if not exists mock.pw(uid uuid primary key, pw text)'])
    print('mock on',PORT,flush=True)
    ThreadingHTTPServer(('127.0.0.1',PORT),H).serve_forever()
