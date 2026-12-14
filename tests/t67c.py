import os,sys
HERE=os.path.dirname(os.path.abspath(__file__))
APPURL='file://'+os.path.abspath(os.environ.get('APP',os.path.join(HERE,'..','index.html')))
PGARGS=['psql','-h',os.environ.get('PGHOST','/tmp/pg'),'-p',os.environ.get('PGPORT','54329'),'-U',os.environ.get('PGUSER','postgres'),'-d',os.environ.get('PGDB','tj2')]
import subprocess
from playwright.sync_api import sync_playwright
src=open(os.path.join(HERE,'fuzz.py'),encoding='utf-8').read();JS=src[src.index('JS=r"""')+7:src.index('"""\nbad=0')]
URL=os.environ.get('URL','http://127.0.0.1:8099/index.html')
def sql(q):
    r=subprocess.run([*PGARGS,'-Atc',q],capture_output=True,text=True);return r.stdout.strip()+r.stderr.strip()
sql("truncate orgs, auth.users, mock.pw cascade")
R=[];ERR=[]
def ck(n,ok,info=''):
    R.append((n,bool(ok)));print(('PASS ' if ok else 'FAIL ')+n,info if not ok else '')
def newp(br):
    c=br.new_context(viewport={'width':390,'height':800});c.add_init_script("window.__SBURL='http://127.0.0.1:54400'");p=c.new_page();p.on('pageerror',lambda e:ERR.append(str(e)[:150]));p.on('dialog',lambda d:d.accept());return c,p
def login(p,em,up=False):
    if up:p.click("text=حساب جديد")
    p.fill('#au_e',em);p.fill('#au_p','Pass1234');p.click('#au_b');p.wait_for_timeout(1000)
with sync_playwright() as pw:
    br=pw.chromium.launch()
    c1,A=newp(br);A.goto(URL);A.wait_for_timeout(400);A.screenshot(path='/tmp/s_login.png')
    A.evaluate(JS,7919*3);A.evaluate("S._rev=revNow();save()");fp0=A.evaluate("syFp()");A.reload();A.wait_for_timeout(400)
    login(A,'o@x.com',True);A.screenshot(path='/tmp/s_noorg.png');A.fill('#og_n','م');A.fill('#og_w','غيث');A.click('#og_b');A.wait_for_timeout(1500);A.screenshot(path='/tmp/s_upload.png');A.click('#up_b');A.wait_for_timeout(4500);A.screenshot(path='/tmp/s_recon.png');A.click("text=متابعة");A.wait_for_timeout(600);A.screenshot(path='/tmp/s_home_owner.png')
    c2,B=newp(br);B.goto(URL);B.wait_for_timeout(300);login(B,'a@x.com',True)
    c3,C=newp(br);C.goto(URL);C.wait_for_timeout(300);login(C,'d@x.com',True)
    A.evaluate("go('sus')");A.wait_for_timeout(400)
    for em,nm,r in [('a@x.com','فهد المحاسب','accountant'),('d@x.com','سالم الدلال','dallal')]:
        A.fill('#us_e',em);A.fill('#us_n',nm);A.select_option('#us_r',r);A.evaluate("syAddUser()");A.wait_for_timeout(900)
    A.screenshot(path='/tmp/s_users.png',full_page=True)
    # تغيير دور عبر القائمة
    idx=A.evaluate("SY.mem.findIndex(m=>m.email=='d@x.com')")
    A.evaluate(f"(()=>{{const s=document.querySelectorAll('#us_l select')[{idx}];s.value='accountant';s.dispatchEvent(new Event('change'))}})()");A.wait_for_timeout(1000)
    ck('تغيير الدور من القائمة',sql("select role from members where user_id=(select id from auth.users where email='d@x.com')")=='accountant')
    A.evaluate(f"(()=>{{const s=document.querySelectorAll('#us_l select')[{idx}];s.value='dallal';s.dispatchEvent(new Event('change'))}})()");A.wait_for_timeout(1000)
    ck('الرجوع لدلال',sql("select role from members where user_id=(select id from auth.users where email='d@x.com')")=='dallal')
    B.click("text=تحديث بعد إضافتي");B.wait_for_timeout(2500);C.click("text=تحديث بعد إضافتي");C.wait_for_timeout(2500)
    ck('بصمة المحاسب = المالك',B.evaluate("syFp()")==A.evaluate("syFp()")==fp0,B.evaluate("syFp()"))
    ck('بصمة الدلال = المالك',C.evaluate("syFp()")==fp0)
    B.evaluate("S.exp.push({id:uid(),d:iso(new Date()),t:'x',a:5,m:'cash',x:0});save()");B.wait_for_timeout(300)
    ck('رسالة للعرض فقط للمحاسب',('للعرض فقط' in B.evaluate("document.getElementById('t').textContent")),B.evaluate("document.getElementById('t').textContent"))
    B.screenshot(path='/tmp/s_home_acc.png');C.screenshot(path='/tmp/s_home_dal.png')
    # مالك واحد على الأقل
    r=A.evaluate("""async()=>{try{await sbq('/rest/v1/rpc/add_member',{m:'POST',b:{o:SY.org,em:'o@x.com',r:'dallal',who:'x'}});return 'ok'}catch(e){return e.msg}}""")
    ck('لا يمكن تنزيل آخر مالك',r!='ok',r)
    # إزالة عضو
    idx=A.evaluate("SY.mem.findIndex(m=>m.email=='d@x.com')");A.evaluate(f"syDelUser({idx})");A.wait_for_timeout(300);A.evaluate("document.getElementById('ok').click()");A.wait_for_timeout(1000)
    ck('إزالة الدلال',sql("select count(*) from members")=='2')
    C.evaluate("syPull()");C.wait_for_timeout(1500)
    r=C.evaluate("""async()=>{try{const j=await sbq('/rest/v1/sales?select=app_id&org_id=eq.'+SY.org);return 'n='+j.length}catch(e){return 'err'}}""")
    ck('الدلال المُزال لا يقرأ شيئاً',r=='n=0',r)
    print('errors',ERR[:3]);bad=[n for n,k in R if not k];print('RESULT',len(R)-len(bad),'/',len(R),bad);br.close()
