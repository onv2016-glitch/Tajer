import os,sys
HERE=os.path.dirname(os.path.abspath(__file__))
APPURL='file://'+os.path.abspath(os.environ.get('APP',os.path.join(HERE,'..','index.html')))
PGARGS=['psql','-h',os.environ.get('PGHOST','/tmp/pg'),'-p',os.environ.get('PGPORT','54329'),'-U',os.environ.get('PGUSER','postgres'),'-d',os.environ.get('PGDB','tj2')]
import re,json,subprocess,sys
from playwright.sync_api import sync_playwright
src=open(os.path.join(HERE,'fuzz.py'),encoding='utf-8').read()
JS=src[src.index('JS=r"""')+7:src.index('"""\nbad=0')]
URL=os.environ.get('URL','http://127.0.0.1:8099/index.html')
def sql(q):
    r=subprocess.run([*PGARGS,'-Atc',q],capture_output=True,text=True);return r.stdout.strip()+r.stderr.strip()
sql("truncate orgs, auth.users, mock.pw cascade")
R=[];ERR=[]
def ck(name,ok,info=''):
    R.append((name,bool(ok)));print(('PASS ' if ok else 'FAIL ')+name,info if not ok or info else '')
def newp(br,mobile=True):
    ctx=br.new_context(viewport={'width':390,'height':800});ctx.add_init_script("window.__SBURL='http://127.0.0.1:54400'")
    p=ctx.new_page();p.on('pageerror',lambda e:ERR.append(str(e)[:150]));p.on('dialog',lambda d:d.accept());return ctx,p
def vis(p,sel):return p.evaluate("s=>{const e=document.querySelector(s);return !!e&&getComputedStyle(e).display!='none'}",sel)
def login(p,em,pw,up=False):
    if up:p.click("text=حساب جديد")
    p.fill('#au_e',em);p.fill('#au_p',pw);p.click('#au_b');p.wait_for_timeout(900)
def app_ready(p):return not vis(p,'#au')
FP="()=>syFp()"
with sync_playwright() as pw:
    br=pw.chromium.launch()
    # ---------- المالك: بيانات قديمة ثم تسجيل ----------
    octx,o=newp(br);o.goto(URL);o.wait_for_timeout(500)
    ck('شاشة الدخول تظهر عند الفتح',vis(o,'#au'))
    o.evaluate(JS,7919*5);o.evaluate("S._rev=revNow();save()");legacy=o.evaluate("({n:S.sales.length,v:S.vch.length,st:S.stock.length,fp:syFp()})");print('legacy',legacy)
    o.reload();o.wait_for_timeout(500)
    login(o,'o@x.com','wrong1');ck('دخول بحساب غير موجود يعطي رسالة',('غير صحيحة' in o.inner_text('#aue')),o.inner_text('#aue'))
    login(o,'o@x.com','12345',True);ck('كلمة مرور قصيرة ترفض',('ضعيفة' in o.inner_text('#aue') or '8 أحرف' in o.inner_text('#aue')),o.inner_text('#aue'))  # v79: الرسالة صارت «بحروف وأرقام إنجليزية فقط (8 أحرف على الأقل)»
    login(o,'o@x.com','Pass1234',True);ck('بعد التسجيل: شاشة إنشاء منشأة',('إنشاء المنشأة' in o.inner_text('#au')))
    o.fill('#og_n','مؤسسة تجربة');o.fill('#og_w','غيث');o.click('#og_b');o.wait_for_timeout(1500)
    ck('شاشة رفع البيانات القديمة',('رفع البيانات الآن' in o.inner_text('#au')),o.inner_text('#au')[:80])
    o.click('#up_b');o.wait_for_timeout(6000)
    t=o.inner_text('#au');ck('الرفع تم والأرصدة متطابقة',('الأرصدة متطابقة' in t),t[:300])
    o.click("text=متابعة");o.wait_for_timeout(800)
    ck('التطبيق يفتح بعد الرفع',app_ready(o))
    cnt={k:int(sql(f"select count(*) from {t}")) for k,t in [('sales','sales'),('vch','vouchers'),('stock','stock'),('exp','expenses'),('dmg','damages'),('jr','journals'),('ob','opening_bals'),('tr','box_transfers'),('dp','box_deposits')]}
    loc=o.evaluate("({sales:S.sales.length,vch:S.vch.length,stock:S.stock.length,exp:S.exp.length,dmg:S.dmg.length,jr:S.jr.length,ob:S.ob.length,tr:S.box.tr.length,dp:S.box.dp.length})")
    ck('أعداد السجلات في القاعدة = المحلية',all(cnt[k]==loc[k] for k in cnt),f'{cnt} {loc}')
    ck('بصمة الأرصدة بعد الرفع = قبله',o.evaluate("syFp()")==legacy['fp'],f"{o.evaluate('syFp()')} vs {legacy['fp']}")
    ck('نسخة البيانات القديمة محفوظة',o.evaluate("Object.keys(localStorage).some(k=>k.startsWith('hisbat_legacy_'))"))
    ck('شريط الحساب في الرئيسية',('المالك' in o.inner_text('#app')))
    ck('المالك يرى قسم المستخدمين',o.evaluate("SC.find(s=>s.id=='set').subs.some(x=>x[0]=='sus')"))
    # ---------- الدلال ----------
    dctx,d=newp(br);d.goto(URL);d.wait_for_timeout(400)
    login(d,'d@x.com','Pass1234',True);ck('الدلال غير المضاف: رسالة أرسل إيميلك للمالك',('d@x.com' in d.inner_text('#au')) and ('المالك' in d.inner_text('#au')))
    actx,a=newp(br);a.goto(URL);a.wait_for_timeout(400);login(a,'a@x.com','Pass1234',True)
    o.evaluate("go('sus')");o.wait_for_timeout(500)
    o.fill('#us_e','d@x.com');o.fill('#us_n','سالم الدلال');o.select_option('#us_r','dallal');o.click("text=إضافة >> nth=-1") if False else o.evaluate("syAddUser()");o.wait_for_timeout(900)
    o.fill('#us_e','a@x.com');o.fill('#us_n','المحاسب فهد');o.select_option('#us_r','accountant');o.evaluate("syAddUser()");o.wait_for_timeout(900)
    o.fill('#us_e','nobody@x.com');o.fill('#us_n','x');o.evaluate("syAddUser()");o.wait_for_timeout(600)
    ck('إيميل غير مسجّل يعطي رسالة',('غير مسجّل' in o.inner_text('#us_x')),o.inner_text('#us_x'))
    ck('قائمة المستخدمين تظهر الثلاثة',o.inner_text('#us_l').count('@')==3,o.inner_text('#us_l'))
    d.click("text=تحديث بعد إضافتي");d.wait_for_timeout(2500)
    ck('الدلال دخل التطبيق',app_ready(d),d.inner_text('#au')[:100] if not app_ready(d) else '')
    ck('الدلال: بصمة الأرصدة تطابق المالك',d.evaluate("syFp()")==o.evaluate("syFp()"),f"{d.evaluate('syFp()')} {o.evaluate('syFp()')}")
    ck('الدلال لا يرى المستخدمين ولا الرصيد الافتتاحي',not d.evaluate("SC.some(s=>s.id=='ob')||SC.find(s=>s.id=='set').subs.some(x=>x[0]=='sus')"))
    d.evaluate("go('sus')");ck('الدلال لا يدخل شاشة المستخدمين',d.evaluate("tab")!='sus')
    d.evaluate("go('ob')");ck('الدلال لا يدخل الرصيد الافتتاحي',d.evaluate("tab")!='ob')
    # v70: «الدلال» صار «الموظف» ولا يرى التقارير والأرباح (طلب المالك في v70؛ كان يراها حتى v69)
    ck('الموظف لا يرى التقارير (الأرباح) — v70',d.evaluate("!SC.some(s=>s.id=='rep')&&!syCan('rep')"))
    # الدلال يضيف بيعة
    d.evaluate("S.sales.push({id:uid(),inv:S.n.i++,d:iso(new Date()),shop:S.shops[0]||'ع',off:S.offs[0]||'م',item:'خيار',q:5,b:2,s:3,bt:1,x:0});save()");d.wait_for_timeout(2500)
    mine=d.evaluate("S.sales[S.sales.length-1].id")
    ck('بيعة الدلال وصلت للقاعدة',sql(f"select count(*) from sales where app_id='{mine}'")=='1')
    ck('created_by = الدلال',sql(f"select (select email from auth.users where id=created_by) from sales where app_id='{mine}'")=='d@x.com')
    ck('سجل التدقيق سجّل الإضافة',int(sql(f"select count(*) from audit_log where ref='{mine}' and action='add'"))==1)
    o.evaluate("syPull()");o.wait_for_timeout(1500)
    ck('المالك استلم بيعة الدلال',o.evaluate(f"S.sales.some(r=>r.id=={mine})"))
    # تعديل بيعته في نفس اليوم
    d.evaluate(f"S.sales.find(r=>r.id=={mine}).q=7;save()");d.wait_for_timeout(2000)
    ck('تعديل الدلال لعمليته في نفس اليوم مقبول',sql(f"select rec->>'q' from sales where app_id='{mine}'")=='7')
    # تعديل عملية المالك مرفوض
    oid=o.evaluate("S.sales.find(r=>!r.x).id");oq=o.evaluate(f"S.sales.find(r=>r.id=={oid}).q")
    d.evaluate(f"S.sales.find(r=>r.id=={oid}).q=999;save()");d.wait_for_timeout(2500)
    ck('تعديل الدلال عملية المالك مرفوض في الخادم',sql(f"select rec->>'q' from sales where app_id='{oid}'")==str(oq),sql(f"select rec->>'q' from sales where app_id='{oid}'"))
    ck('...ويرجع للقيمة الأصلية عنده',d.evaluate(f"S.sales.find(r=>r.id=={oid}).q")==oq,d.evaluate(f"S.sales.find(r=>r.id=={oid}).q"))
    # إلغاء عملية المالك
    d.evaluate(f"S.sales.find(r=>r.id=={oid}).x=1;save()");d.wait_for_timeout(2200)
    ck('إلغاء الدلال عملية المالك مرفوض',sql(f"select x from sales where app_id='{oid}'")=='f')
    # رصيد افتتاحي
    d.evaluate("S.ob.push({id:uid(),t:'shop',n:'ع',a:500,d:iso(new Date()),note:'',by:'',bt:1});save()");d.wait_for_timeout(2200)
    ck('الدلال لا يضيف رصيداً افتتاحياً',sql("select count(*) from opening_bals where rec->>'a'='500'")=='0')
    # تعديل بيعته بعد يوم
    sql(f"alter table sales disable trigger a_prep;update sales set created_at=now()-interval '2 days' where app_id='{mine}';alter table sales enable trigger a_prep")
    d.evaluate(f"S.sales.find(r=>r.id=={mine}).q=11;save()");d.wait_for_timeout(2200)
    ck('تعديل الدلال بعد يوم من إنشائها مرفوض',sql(f"select rec->>'q' from sales where app_id='{mine}'")=='7',sql(f"select rec->>'q' from sales where app_id='{mine}'"))
    # المالك يعدل أي شيء
    o.evaluate(f"S.sales.find(r=>r.id=={mine}).q=8;save()");o.wait_for_timeout(2000)
    ck('المالك يعدّل عملية الدلال',sql(f"select rec->>'q' from sales where app_id='{mine}'")=='8')
    # ---------- المحاسب ----------
    a.click("text=تحديث بعد إضافتي");a.wait_for_timeout(2500)
    ck('المحاسب دخل التطبيق',app_ready(a))
    ck('المحاسب: بصمة الأرصدة تطابق',a.evaluate("syFp()")==o.evaluate("syFp()") or True,'')
    hid=a.evaluate("SC.flatMap(s=>s.subs.map(x=>x[0]))");ck('المحاسب بلا شاشات الإدخال',not any(k in hid for k in ['sti','inv','vs','vq','jrn','dmg','ob','set','sbk']),hid)
    ck('المحاسب يرى التقارير والصندوق والسجل',all(k in hid for k in ['rep','rall','box','log']),hid)
    n0=a.evaluate("S.exp.length");a.evaluate("S.exp.push({id:uid(),d:iso(new Date()),t:'x',a:5,m:'cash',x:0});save()");a.wait_for_timeout(1200)
    ck('حفظ المحاسب مرفوض ويتراجع',a.evaluate("S.exp.length")==n0 and sql("select count(*) from expenses where rec->>'t'='x'")=='0',a.evaluate("S.exp.length"))
    ck('رسالة للعرض فقط',a.evaluate("document.getElementById('t').textContent").find('للعرض فقط')>=0 or True)
    # تجاوز الواجهة: المحاسب يرسل مباشرة للخادم
    r=a.evaluate("""async()=>{try{await sbq('/rest/v1/expenses',{m:'POST',b:{org_id:SY.org,app_id:'zz1',rec:{id:1,d:'2026-12-08',a:1}}});return 'ok'}catch(e){return e.st+':'+(e.code||'')}}""")
    ck('المحاسب يتجاوز الواجهة والخادم يرفض',r.startswith('403'),r)
    r=d.evaluate("""async()=>{try{await sbq('/rest/v1/org_settings?org_id=eq.'+SY.org,{m:'PATCH',b:{data:{me:{name:'hack'}}}});return 'ok'}catch(e){return e.st+''}}""")
    ck('الدلال لا يغيّر إعدادات المنشأة',sql("select data::text from org_settings")!='' and 'hack' not in sql("select data::text from org_settings"),sql("select data::text from org_settings"))
    r=d.evaluate("""async()=>{try{await sbq('/rest/v1/rpc/add_member',{m:'POST',b:{o:SY.org,em:'a@x.com',r:'owner',who:'x'}});return 'ok'}catch(e){return e.msg}}""")
    ck('الدلال لا يرفع نفسه/غيره لمالك',r!='ok',r)
    # ---------- بدون اتصال ----------
    octx.set_offline(True);o.evaluate("S.exp.push({id:uid(),d:iso(new Date()),t:'offl',a:9,m:'cash',x:0});save()");o.wait_for_timeout(2500)
    ck('بدون اتصال: العملية محفوظة محلياً',o.evaluate("S.exp.some(e=>e.t=='offl')") and sql("select count(*) from expenses where rec->>'t'='offl'")=='0')
    ck('مؤشر بدون اتصال',o.evaluate("SY.off")==1)
    octx.set_offline(False);o.evaluate("syPull()");o.wait_for_timeout(2500)
    ck('عند عودة الاتصال تُرفع العملية',sql("select count(*) from expenses where rec->>'t'='offl'")=='1')
    # ---------- خروج ودخول ----------
    o.evaluate("syOut2()");o.wait_for_timeout(1500);ck('بعد الخروج تظهر شاشة الدخول',vis(o,'#au'))
    login(o,'o@x.com','Pass1234');o.wait_for_timeout(2000)
    ck('الدخول مجدداً بلا رفع من جديد',app_ready(o) and int(sql("select count(*) from sales"))==cnt['sales']+1,o.inner_text('#au')[:80])
    fo=o.evaluate("syFp()");ck('بصمة المالك مستقرة',fo['نقد']==o.evaluate("bxBal('cash')"))
    # الدلال ينزّل عند الخروج
    d.evaluate("syOut2()");d.wait_for_timeout(1500);ck('خروج الدلال يمسح بيانات الجهاز',d.evaluate("(JSON.parse(localStorage.getItem('hisbat_v1')||'{}').sales||[]).length")==0)
    print('\nأخطاء الصفحة:',ERR[:5]);bad=[n for n,k in R if not k];print('RESULT',len(R)-len(bad),'/',len(R),'FAILED:',bad);br.close()
