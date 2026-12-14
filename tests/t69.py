"""v69: الاشتراكات بالأكواد — التسجيل بكود، لوحة المنصة، الانتهاء (قراءة وتصدير فقط)، التجديد، عدم ضياع البيانات المحلية،
والتوافق مع خادم بدون تحديث v69.
يحتاج: محاكي v69 على 54401 (قاعدة tj5 فيها كل التحديثات) ومحاكي v68 على 54400 (tj2) — يشغّلهما run_all.sh."""
import os,json,subprocess
HERE=os.path.dirname(os.path.abspath(__file__))
PG=lambda db:['psql','-h',os.environ.get('PGHOST','/tmp/pg'),'-p',os.environ.get('PGPORT','54329'),'-U',os.environ.get('PGUSER','postgres'),'-d',db]
from playwright.sync_api import sync_playwright
URL=os.environ.get('URL','http://127.0.0.1:8099/index.html')
SB9=os.environ.get('SB9','http://127.0.0.1:54401');SB8=os.environ.get('SB8','http://127.0.0.1:54400')
def sql(q,db='tj5'):
    r=subprocess.run([*PG(db),'-Atc',q],capture_output=True,text=True);return r.stdout.strip()+r.stderr.strip()
sql("truncate orgs, auth.users, mock.pw, sub_codes, sub_log cascade")
# كود البداية (مدير المنصة يحتاج منشأة ليدخل التطبيق): يُدرج بالهاش فقط كما يفعل الخادم
BOOT='TJ-BQQT-AAAA-2222';sql(f"insert into sub_codes(hash,hint,kind) values (code_hash('{BOOT}'),'2222','y1')")
R=[];ERR=[]
def ck(n,ok,info=''):
    R.append((n,bool(ok)));print(('PASS ' if ok else 'FAIL ')+n,'' if ok else info)
def newp(br,sb=SB9):
    c=br.new_context(viewport={'width':390,'height':800});c.add_init_script(f"window.__SBURL='{sb}'");p=c.new_page();p.on('pageerror',lambda e:ERR.append(str(e)[:150]));p.on('dialog',lambda d:d.accept());return c,p
def vis(p,s):return p.evaluate("s=>{const e=document.querySelector(s);return !!e&&getComputedStyle(e).display!='none'}",s)
def signup(p,em):
    p.goto(URL);p.wait_for_timeout(400);p.click("text=حساب جديد");p.fill('#au_e',em);p.fill('#au_p','Pass1234');p.click('#au_b');p.wait_for_timeout(1200)
def mkorg(p,nm,who,code):
    p.fill('#og_n',nm);p.fill('#og_w',who)
    if code is not None:p.fill('#og_c',code)
    p.click('#og_b');p.wait_for_timeout(2500)
def toasts(p):return p.evaluate("()=>(document.getElementById('t')||{}).textContent||''")
MKINV="""([k,shop])=>{const out=[];for(let i=0;i<k;i++){const n=takeNo('i');S.sales.push({id:uid(),inv:n,d:iso(new Date()),shop,off:'م69',item:'خيار',q:1,b:1,s:2,bt:Date.now(),x:0});out.push(n)}save();return out}"""
SRVN=lambda shop:sql(f"select count(*) from sales where rec->>'shop'='{shop}'")
with sync_playwright() as pw:
    br=pw.chromium.launch()
    # ================= 1) التسجيل يحتاج كوداً =================
    pc,P=newp(br);signup(P,'p@x.com')
    ck('شاشة إنشاء المنشأة فيها خانة كود الاشتراك',vis(P,'#og_c'))
    mkorg(P,'المنصة','غيث',None)
    ck('بدون كود: رسالة واضحة ولا منشأة',vis(P,'#og_c') and 'أدخل كود الاشتراك' in P.inner_text('#aue') and sql("select count(*) from orgs")=='0',P.inner_text('#aue'))
    mkorg(P,'المنصة','غيث','TJ-AAAA-BBBB-CCCC')
    ck('كود خاطئ: رسالة واضحة ولا منشأة','غير صالح' in P.inner_text('#aue') and sql("select count(*) from orgs")=='0',P.inner_text('#aue'))
    mkorg(P,'المنصة','غيث',' tj bqqt aaaa ٢٢٢٢ ')
    ck('الكود الصحيح (أحرف صغيرة/مسافات/أرقام عربية) ينشئ المنشأة ويدخل',not vis(P,'#au') and sql("select kind from org_subs s join orgs o on o.id=s.org_id where o.name='المنصة'")=='y1')
    ck('اشتراك سنة: لا تنبيه انتهاء في الرئيسية',P.evaluate("SY.sub&&SY.sub.kind")=='y1' and not P.evaluate("!!document.getElementById('sub_bn')"))
    ck('غير مدير المنصة: لا لوحة منصة',P.evaluate("!syCan('plt')&&!SC.some(s=>s.subs.some(x=>x[0]=='plt'))"))
    # ================= 2) مدير المنصة يولّد الأكواد =================
    ck('platform_grant من SQL',sql("select platform_grant('p@x.com')").startswith('تم'))
    P.reload();P.wait_for_timeout(3500)
    ck('مدير المنصة يرى «لوحة المنصة» تحت الإعدادات',P.evaluate("syCan('plt')&&SC.find(s=>s.id=='set').subs.some(x=>x[0]=='plt')"))
    P.evaluate("go('plt')");P.wait_for_timeout(1200)
    def make(kind,n,note=''):
        P.select_option('#pl_k',kind);P.fill('#pl_n',str(n));P.fill('#pl_t',note);P.click('#pl_b');P.wait_for_timeout(1200)
        return [x.strip() for x in P.inner_text('#pl_codes').split('\n') if x.strip()]
    TR=make('trial',2,'عميل <img src=x onerror=window.__z=1>');M3=make('m3',2);Y1=make('y1',1)
    import re
    ck('توليد الأكواد يظهرها مرة واحدة بالشكل الصحيح',len(TR)==2 and len(M3)==2 and len(Y1)==1 and all(re.fullmatch(r'TJ-[A-HJKMNP-Z2-9]{4}-[A-HJKMNP-Z2-9]{4}-[A-HJKMNP-Z2-9]{4}',c) for c in TR+M3+Y1),[TR,M3,Y1])
    P.wait_for_timeout(800);lst=P.inner_html('#pl_c')
    ck('قائمة الأكواد تعرض آخر 4 أحرف فقط لا الكود كاملاً',all(c not in lst and c[-4:] in lst for c in TR+M3+Y1),lst[:300])
    ck('الخادم لا يحفظ الكود نصاً',sql("select count(*) from sub_codes where hash like 'TJ%' or hint like 'TJ%'")=='0')
    ck('XSS في ملاحظة الكود لا يُنفَّذ',P.evaluate("window.__z")is None and P.evaluate("document.querySelectorAll('#pl_c img').length")==0)
    # ================= 3) مالك جديد بكود تجريبي + دلال =================
    tc,T=newp(br);signup(T,'t@x.com');mkorg(T,'التجريبية <img src=x onerror=window.__z=1>','تامر',TR[0])
    ck('مالك جديد يسجّل بكود تجريبي',not vis(T,'#au') and T.evaluate("SY.sub.kind")=='trial' and T.evaluate("subDays()")==7)
    ck('تنبيه «يتبقى 7 أيام» في الرئيسية مع زر تجديد',T.evaluate("(document.getElementById('sub_bn')||{}).textContent||''").startswith('يتبقى على انتهاء الاشتراك 7'),T.evaluate("(document.getElementById('sub_bn')||{}).textContent"))
    ck('المالك يرى «الاشتراك» ولا يرى «لوحة المنصة»',T.evaluate("syCan('ssub')&&!syCan('plt')"))
    T.evaluate("go('plt')");T.wait_for_timeout(300);ck('فتح لوحة المنصة لغير المدير يُمنع',T.evaluate("tab")!='plt')
    r=T.evaluate("async()=>{const o={};for(const [f,b] of [['plt_make_codes',{kind:'y1',n:5}],['plt_orgs',{}],['plt_codes',{}],['plt_set_sub',{o:SY.org,act:'lifetime'}]]){try{await sbq('/rest/v1/rpc/'+f,{m:'POST',b});o[f]='ok'}catch(e){o[f]=e.st}}return o}")
    ck('تجاوز الواجهة: الخادم يرفض كل دوال المنصة لغير المدير',all(v==403 for v in r.values()),r)
    ck('الكود المستخدم لا يُعاد استخدامه',sql(f"select used_at is not null from sub_codes where hash=code_hash('{TR[0]}')")=='t')
    T.evaluate("go('sus')");T.wait_for_timeout(500)
    dc,D=newp(br);signup(D,'d@x.com')
    T.fill('#us_e','d@x.com');T.fill('#us_n','سالم');T.select_option('#us_r','dallal');T.evaluate("syAddUser()");T.wait_for_timeout(900)
    D.click("text=تحديث بعد إضافتي");D.wait_for_timeout(3500)
    ck('الدلال دخل ويرى حالة الاشتراك',not vis(D,'#au') and D.evaluate("SY.sub&&SY.sub.kind")=='trial' and not D.evaluate("syCan('ssub')"))
    T.evaluate("go('home')");na=T.evaluate(MKINV,[3,'عميل69']);T.wait_for_timeout(2500)
    ck('قبل الانتهاء: الفواتير تُرفع',SRVN('عميل69')=='3')
    # ================= 4) عمليات بدون اتصال ثم انتهاء الاشتراك =================
    tc.set_offline(True);T.wait_for_timeout(300)
    off=T.evaluate(MKINV,[2,'عميل69-بدون'])
    ck('بدون اتصال: العمليات تُحفظ محلياً',T.evaluate("S.sales.filter(r=>r.shop=='عميل69-بدون').length")==2)
    # مدير المنصة يوقف الاشتراك من اللوحة
    P.evaluate("go('plt')");P.wait_for_timeout(1500)
    i=P.evaluate("PLT.orgs.findIndex(o=>o.name.startsWith('التجريبية'))")
    ck('XSS في اسم المنشأة لا يُنفَّذ في لوحة المنصة',P.evaluate("window.__z")is None and P.evaluate("document.querySelectorAll('#pl_g img').length")==0 and i>=0)
    P.evaluate(f"pltOrg({i})");P.wait_for_timeout(300);P.click("text=إيقاف الآن (قراءة فقط)");P.wait_for_timeout(300);P.click('#ok');P.wait_for_timeout(1500)
    ck('مدير المنصة أوقف الاشتراك',sql("select ends<=now() from org_subs s join orgs o on o.id=s.org_id where o.name like 'التجريبية%'")=='t')
    tc.set_offline(False);T.evaluate("syPull()");T.wait_for_timeout(3000)
    ck('عند العودة: الواجهة عرفت أن الاشتراك انتهى',T.evaluate("SY.exp")==1)
    ck('العمليات المحلية لم تُرفع ولم تُحذف',SRVN('عميل69-بدون')=='0' and T.evaluate("S.sales.filter(r=>r.shop=='عميل69-بدون').length")==2)
    bn=T.evaluate("(document.getElementById('sub_bn')||{}).textContent||''")
    ck('تنبيه الانتهاء: للعرض والتصدير + عدد العمليات المحفوظة + زر تجديد','انتهى الاشتراك' in bn and '2 عملية محفوظة' in bn and 'تجديد بكود' in bn,bn)
    ck('شاشات الإدخال مخفية',T.evaluate("['inv','sti','vs','vq','jrn','dmg','ob'].every(t=>!syCan(t))"))
    ck('التقارير والسجل والتصدير متاحة',T.evaluate("['rep','rall','shp','off','box','log','aud','ssub'].every(t=>syCan(t))"))
    T.evaluate("go('rall')");T.wait_for_timeout(400);ck('التقرير الشامل يعمل في وضع الانتهاء',T.evaluate("tab")=='rall' and len(T.inner_text('#app'))>50)
    n0=T.evaluate("S.sales.length");T.evaluate("go('home')")
    T.evaluate("S.sales.push({id:uid(),inv:999999,d:iso(new Date()),shop:'محاولة',item:'خيار',q:1,b:1,s:1,x:0});save()");T.wait_for_timeout(600)
    ck('الحفظ ممنوع في الواجهة ويرجع التغيير مع رسالة',T.evaluate("S.sales.length")==n0 and 'انتهى الاشتراك' in toasts(T),toasts(T))
    # الواجهة تظن الاشتراك سارياً والخادم يرفض (TJEXP): لا إرجاع ولا حذف
    T.evaluate("SY.exp=0;SY.sub=Object.assign({},SY.sub,{active:true,ends:null})");rej=T.evaluate("syPush().then(r=>r.length)");T.wait_for_timeout(1200)
    ck('رفض الخادم TJEXP: لا يُعتبر رفض صلاحية ولا يُرجع السجلات',rej==0 and T.evaluate("SY.exp")==1 and T.evaluate("S.sales.filter(r=>r.shop=='عميل69-بدون').length")==2 and SRVN('عميل69-بدون')=='0')
    r=T.evaluate("async()=>{try{await sbq('/rest/v1/sales?on_conflict=org_id,app_id',{m:'POST',h:{Prefer:'resolution=merge-duplicates'},b:[{org_id:SY.org,app_id:'hack',rec:{id:1}}]});return 'ok'}catch(e){return e.code}}")
    ck('تجاوز الواجهة: الخادم يرفض الكتابة المباشرة (TJEXP)',r=='TJEXP',r)
    ck('الدلال: تنبيه الانتهاء بدون زر تجديد',(D.evaluate("SY.subAt=0;syPull()") or True) and D.wait_for_timeout(2500) is None and D.evaluate("SY.exp")==1 and 'تواصل مع مالك المنشأة' in D.evaluate("(go('home'),(document.getElementById('sub_bn')||{}).textContent||'')"))
    # فتح التطبيق بدون اتصال وهو منتهي: الحالة من الذاكرة المحلية
    tc.set_offline(True);T.reload();T.wait_for_timeout(2500)
    ck('فتح التطبيق بدون اتصال: يبقى للعرض فقط والعمليات المحلية باقية',T.evaluate("SY.off&&SY.exp")==1 and T.evaluate("S.sales.filter(r=>r.shop=='عميل69-بدون').length")==2)
    tc.set_offline(False);T.reload();T.wait_for_timeout(3500)
    # ================= 5) التجديد =================
    T.evaluate("go('ssub')");T.wait_for_timeout(800)
    ck('شاشة الاشتراك: منتهي',('منتهي' in T.inner_text('#sb_st')),T.inner_text('#sb_st'))
    T.fill('#sb_c',TR[1]);T.click('#sb_b');T.wait_for_timeout(1000)
    ck('الكود التجريبي لا يجدّد','لتسجيل منشأة جديدة' in T.inner_text('#sb_x'),T.inner_text('#sb_x'))
    T.fill('#sb_c',TR[0]);T.click('#sb_b');T.wait_for_timeout(1000)
    ck('الكود المستخدم لا يجدّد','غير صالح' in T.inner_text('#sb_x'),T.inner_text('#sb_x'))
    r=D.evaluate(f"async()=>{{try{{await sbq('/rest/v1/rpc/redeem_code',{{m:'POST',b:{{o:SY.org,code:'{M3[1]}'}}}});return 'ok'}}catch(e){{return e.st}}}}")
    ck('الدلال لا يجدّد (الخادم يرفض)',r==403,r)
    T.fill('#sb_c',M3[0].lower());T.click('#sb_b');T.wait_for_timeout(3500)
    ck('التجديد بكود 3 شهور يفتح البرنامج',T.evaluate("SY.exp")==0 and T.evaluate("SY.sub.kind")=='m3' and 80<=T.evaluate("subDays()")<=93,T.evaluate("SY.sub"))
    T.evaluate("syPull()");T.wait_for_timeout(3000)
    ck('بعد التجديد: العمليات المحفوظة على الجهاز رُفعت',SRVN('عميل69-بدون')=='2',SRVN('عميل69-بدون'))
    ck('لا أرقام مؤقتة باقية',T.evaluate("tmpScan()")=={})
    ck('شاشات الإدخال رجعت',T.evaluate("['inv','sti','vs','vq','jrn'].every(t=>syCan(t))"))
    T.evaluate(MKINV,[1,'عميل69-بعد']);T.wait_for_timeout(2000);ck('الإدخال يعمل بعد التجديد',SRVN('عميل69-بعد')=='1')
    D.evaluate("SY.subAt=0;syPull()");D.wait_for_timeout(3000);ck('الدلال رجع للعمل بعد تجديد المالك',D.evaluate("SY.exp")==0)
    # سجل التدقيق
    T.evaluate("go('aud')");T.wait_for_timeout(1500);au=T.inner_text('#aud_l')
    ck('سجل التدقيق: أحداث الاشتراك وإجراء «إدارة المنصة»','اشتراك' in au and 'إدارة المنصة' in au and 'تجديد بكود' in au,au[:400])
    # مدير المنصة يجعلها دائمة
    P.evaluate("go('plt')");P.wait_for_timeout(1500);i=P.evaluate("PLT.orgs.findIndex(o=>o.name.startsWith('التجريبية'))")
    P.evaluate(f"pltOrg({i})");P.wait_for_timeout(300);P.click("text=اجعله دائماً");P.wait_for_timeout(1500)
    T.evaluate("SY.subAt=0;syPull()");T.wait_for_timeout(2500);T.evaluate("go('ssub')");T.wait_for_timeout(800)
    ck('اشتراك دائم: لا خانة كود',T.evaluate("SY.sub.kind")=='lifetime' and not T.evaluate("!!document.getElementById('sb_c')") and 'دائم' in T.inner_text('#app'))
    # تمديد بعدد أيام لمنشأة مدير المنصة نفسه
    j=P.evaluate("PLT.orgs.findIndex(o=>o.name=='المنصة')");P.evaluate(f"pltOrg({j})");P.wait_for_timeout(300);P.fill('#po_d','10');P.click("#m button:text-is('تمديد')");P.wait_for_timeout(1500)
    ck('تمديد 10 أيام يضاف على المتبقي',sql("select abs(extract(epoch from ends-(now()+interval '1 year'+interval '10 days')))<120 from org_subs s join orgs o on o.id=s.org_id where o.name='المنصة'")=='t')
    # ================= 6) خادم بدون تحديث v69: كل شيء كما كان =================
    sql("delete from orgs where id in (select org_id from members m join auth.users u on u.id=m.user_id where u.email='v68only@x.com'); delete from mock.pw where uid in (select id from auth.users where email='v68only@x.com'); delete from auth.users where email='v68only@x.com'",'tj2')
    oc,O=newp(br,SB8);signup(O,'v68only@x.com');mkorg(O,'منشأة قديمة','قديم',None)
    ck('خادم v68: التسجيل بلا كود يعمل (رجوع للطريقة القديمة)',not vis(O,'#au'),O.inner_text('#au')[:200] if vis(O,'#au') else '')
    ck('خادم v68: لا اشتراك ولا تنبيه ولا قيود',O.evaluate("SY.nsub==1&&!SY.exp&&!SY.sub&&!syCan('ssub')&&!syCan('plt')&&syCan('inv')"))
    O.evaluate(MKINV,[1,'عميل68ق']);O.wait_for_timeout(2000);ck('خادم v68: الإدخال والرفع يعملان',sql("select count(*) from sales where rec->>'shop'='عميل68ق'",'tj2')=='1')
    # الوضع المحلي بلا حساب
    lc,L=newp(br);L.goto(URL);L.wait_for_timeout(500)
    ck('بدون حساب: لا تنبيه اشتراك والحفظ يعمل',L.evaluate("(S.sales.push({id:uid(),inv:S.n.i++,d:iso(new Date()),shop:'م',item:'خ',q:1,b:1,s:1,x:0}),save(),JSON.parse(localStorage.getItem('hisbat_v1')).sales.length)")>=1 and not L.evaluate("SY.exp"))
    ck('عرض 390px: لا تمرير أفقي في شاشات الاشتراك واللوحة',all(pg.evaluate("document.documentElement.scrollWidth<=392") for pg in (T,P)) and (P.evaluate("go('plt')") or True) and P.wait_for_timeout(800) is None and P.evaluate("document.documentElement.scrollWidth<=392"))
    ck('لا أخطاء JavaScript',not ERR,ERR)
    br.close()
bad=[n for n,ok in R if not ok]
print('RESULT',len(R)-len(bad),'/',len(R),bad)
