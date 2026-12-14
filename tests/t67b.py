import os,sys
HERE=os.path.dirname(os.path.abspath(__file__))
APPURL='file://'+os.path.abspath(os.environ.get('APP',os.path.join(HERE,'..','index.html')))
PGARGS=['psql','-h',os.environ.get('PGHOST','/tmp/pg'),'-p',os.environ.get('PGPORT','54329'),'-U',os.environ.get('PGUSER','postgres'),'-d',os.environ.get('PGDB','tj2')]
import json,subprocess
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
def vis(p,s):return p.evaluate("s=>{const e=document.querySelector(s);return !!e&&getComputedStyle(e).display!='none'}",s)
def login(p,em,up=False):
    if up:p.click("text=حساب جديد")
    p.fill('#au_e',em);p.fill('#au_p','Pass1234');p.click('#au_b');p.wait_for_timeout(1000)
def conf(p):
    for _ in range(3):
        p.evaluate("""()=>{for(const id of ['cx','cf','m']){const e=document.getElementById(id);if(e&&getComputedStyle(e).display!='none'&&e.innerHTML){const b=[...e.querySelectorAll('button')].filter(b=>!b.classList.contains('alt'));if(b.length)b[b.length-1].click()}}}""");p.wait_for_timeout(150)
with sync_playwright() as pw:
    br=pw.chromium.launch()
    c1,A=newp(br);A.goto(URL);A.wait_for_timeout(400)
    A.evaluate(JS,7919*11);A.evaluate("S._rev=revNow();save()");fp0=A.evaluate("syFp()")
    A.reload();A.wait_for_timeout(400);login(A,'o@x.com',True);A.fill('#og_n','م');A.fill('#og_w','غيث');A.click('#og_b');A.wait_for_timeout(1500);A.click('#up_b');A.wait_for_timeout(5000);A.click("text=متابعة");A.wait_for_timeout(600)
    # جهاز ثانٍ للمالك
    c2,B=newp(br);B.goto(URL);B.wait_for_timeout(400);login(B,'o@x.com');B.wait_for_timeout(2500)
    ck('الجهاز الثاني يفتح بنفس الأرصدة بدون رفع',(not vis(B,'#au')) and B.evaluate("syFp()")==fp0,B.inner_text('#au')[:80])
    # عمليات متزامنة على جهازين
    A.evaluate("S.exp.push({id:uid(),d:iso(new Date()),t:'fromA',a:11,m:'cash',x:0});save()")
    B.evaluate("S.exp.push({id:uid(),d:iso(new Date()),t:'fromB',a:22,m:'cash',x:0});save()");A.wait_for_timeout(2500)
    A.evaluate("syPull()");B.evaluate("syPull()");A.wait_for_timeout(2500)
    ea=A.evaluate("S.exp.map(e=>e.t).sort().join()");eb=B.evaluate("S.exp.map(e=>e.t).sort().join()")
    ck('كل جهاز استلم عملية الآخر',ea==eb and 'fromA' in ea and 'fromB' in ea,ea+' | '+eb)
    ck('البصمة متطابقة بعد الدمج',A.evaluate("syFp()")==B.evaluate("syFp()"))
    # إلغاء من جهاز يصل للآخر (تحديث updated_at)
    sid=A.evaluate("S.sales.find(r=>!r.x).id");A.evaluate(f"S.sales.find(r=>r.id=={sid}).x=1;save()");A.wait_for_timeout(2200)
    B.evaluate("syPull()");B.wait_for_timeout(2000)
    ck('الإلغاء ينتقل للجهاز الآخر',B.evaluate(f"S.sales.find(r=>r.id=={sid}).x")==1)
    ck('البصمة بعد الإلغاء متطابقة',A.evaluate("syFp()")==B.evaluate("syFp()"))
    # عملية عبر واجهة التطبيق الفعلية: سند صرف
    A.evaluate("go('vs')");A.wait_for_timeout(300)
    nv=A.evaluate("S.vch.length");A.evaluate("S.vch.push({id:uid(),k:'s',no:S.n.s++,d:iso(new Date()),w:S.offs[0],a:1,m:'cash',ref:'',note:'',r:0});save()");A.wait_for_timeout(2200)
    ck('سند عبر التطبيق في القاعدة',int(sql("select count(*) from vouchers"))==nv+1)
    # انتهاء الجلسة: يجدد التوكن
    A.evaluate("SS.exp=Date.now()-1000;localStorage.setItem('tj_sess',JSON.stringify(SS))")
    old=A.evaluate("SS.access");A.evaluate("S.exp.push({id:uid(),d:iso(new Date()),t:'afterRefresh',a:3,m:'cash',x:0});save()");A.wait_for_timeout(2500)
    ck('تجديد الجلسة تلقائياً ثم رفع',sql("select count(*) from expenses where rec->>'t'='afterRefresh'")=='1' and A.evaluate("SS.access")!=old)
    # توكن مرفوض (401) يُجدَّد ويعاد
    A.evaluate("SS.access='bad.token';SS.exp=Date.now()+3600000");A.evaluate("S.exp.push({id:uid(),d:iso(new Date()),t:'after401',a:3,m:'cash',x:0});save()");A.wait_for_timeout(2500)
    ck('توكن تالف: تجديد وإعادة',sql("select count(*) from expenses where rec->>'t'='after401'")=='1')
    # فتح التطبيق بدون إنترنت بجلسة محفوظة + عملية محلية ثم عودة
    c1.set_offline(True);A.reload();A.wait_for_timeout(2500)
    ck('فتح التطبيق بدون إنترنت بجلسة محفوظة',not vis(A,'#au') and A.evaluate("SY.on&&SY.off==1"),A.inner_text('#au')[:80])
    A.evaluate("S.exp.push({id:uid(),d:iso(new Date()),t:'coldoffline',a:4,m:'cash',x:0});save()");A.wait_for_timeout(1500)
    c1.set_offline(False);A.evaluate("syPull()");A.wait_for_timeout(3000)
    ck('عملية بدون إنترنت رُفعت بعد العودة',sql("select count(*) from expenses where rec->>'t'='coldoffline'")=='1')
    # إغلاق التطبيق وفيه عملية غير مرفوعة ثم فتحه بإنترنت
    c1.set_offline(True);A.evaluate("S.exp.push({id:uid(),d:iso(new Date()),t:'closedBeforeSync',a:5,m:'cash',x:0});save()");A.wait_for_timeout(1200)
    c1.set_offline(False);A.reload();A.wait_for_timeout(4000)
    ck('عملية غير مرفوعة قبل الإغلاق تُرفع عند الفتح',sql("select count(*) from expenses where rec->>'t'='closedBeforeSync'")=='1')
    ck('ولا تتكرر العمليات',int(sql("select count(*) from expenses"))==A.evaluate("S.exp.length"),f"{sql('select count(*) from expenses')} {A.evaluate('S.exp.length')}")
    # عملاء/موردون جدد
    A.evaluate("S.shops.push('عميل جديد');save()");A.wait_for_timeout(2000)
    B.evaluate("syPull()");B.wait_for_timeout(1800)
    ck('عميل جديد ينتقل للجهاز الآخر',B.evaluate("S.shops.includes('عميل جديد')"))
    # الإعدادات
    A.evaluate("S.me.name='مؤسسة الاختبار';save()");A.wait_for_timeout(2000);B.evaluate("syPull()");B.wait_for_timeout(1800)
    ck('إعدادات المنشأة تنتقل',B.evaluate("S.me.name")=='مؤسسة الاختبار')
    # تثبيت شهر: الدلال لا يعدّل داخله
    A.evaluate("S.pins.push({m:'2026-12',t:1,net:0});save()");A.wait_for_timeout(2000)
    ck('تثبيت الشهر وصل للقاعدة',sql("select count(*) from pins where month='2026-12'")=='1')
    # فحص شامل: بصمة كل جهاز بعد كل شيء
    A.evaluate("syPull()");B.evaluate("syPull()");A.wait_for_timeout(2500)
    ck('البصمة النهائية متطابقة',A.evaluate("syFp()")==B.evaluate("syFp()"),f"{A.evaluate('syFp()')} {B.evaluate('syFp()')}")
    print('page errors',ERR[:4]);bad=[n for n,k in R if not k];print('RESULT',len(R)-len(bad),'/',len(R),bad);br.close()
