"""v84: صلاحيات لكل مستخدم مفروضة من الخادم.
(أ) بلا خادم: الأقسام والقيم الافتراضية = الخادم، الإظهار من الشبكة، الفحص المركزي في save (الرفض، القفل، حقل السبب وإلغاؤه)،
شارة «مقفل»، التوافق (بلا SY.pm = سلوك v83)، XSS.
(ب) على محاكي v84 (54411 فوق tj17 + دالة الخادم 54410): الصلاحيات الأربع، منع رفع الصلاحيات (المحاسب على المالك/نفسه/حرف لا يملكه)،
السبب الإلزامي، قفل N ساعة (قبل/بعد، المالك يغيّر المدة، created_at لا يُقبل من الجهاز)، إيميل المالك عن المحاسب،
المسميات (إنشاء ومنح وفرض، ولا تصل للتحكم بالمنشأة)، عمليات الطابور بعد الأوفلاين المرفوضة، وعزل الموظفين."""
import os,re,subprocess,json,time
from playwright.sync_api import sync_playwright
PG=lambda db:['psql','-h',os.environ.get('PGHOST','/tmp/pg'),'-p',os.environ.get('PGPORT','54329'),'-U',os.environ.get('PGUSER','postgres'),'-d',db]
URL=os.environ.get('URL','http://127.0.0.1:8099/index.html')
SB=os.environ.get('SB17','http://127.0.0.1:54411')
DB='tj17'
def sql(q,db=DB):
    r=subprocess.run([*PG(db),'-Atc',q],capture_output=True,text=True);return r.stdout.strip()+r.stderr.strip()
R=[];ERR=[]
def ck(n,ok,info=''):
    R.append((n,bool(ok)));print(('PASS ' if ok else 'FAIL ')+n,'' if ok else info)
def vis(p,s):return p.evaluate("s=>{const e=document.querySelector(s);return !!e&&getComputedStyle(e).display!='none'}",s)
def newp(br,sb='http://127.0.0.1:9',w=390,h=820):
    c=br.new_context(viewport={'width':w,'height':h},device_scale_factor=1,service_workers='block');c.add_init_script(f"window.__SBURL='{sb}'");p=c.new_page()
    p.on('pageerror',lambda e:ERR.append(str(e)[:150]));p.on('dialog',lambda d:d.accept());return c,p
def cfy(p):
    if vis(p,'#cf'):p.click('#cfy');p.wait_for_timeout(200)
def okm(p):
    if vis(p,'#m') and p.evaluate("!!document.getElementById('ok')"):p.evaluate("document.getElementById('ok').click()");p.wait_for_timeout(250)
def toast(p):return p.evaluate("(document.getElementById('t')||{}).textContent||''")
def addl(p,item,q,b,off):
    p.evaluate("go('sti')");p.wait_for_timeout(120)
    p.fill('#q',str(q));p.fill('#b',str(b));p.fill('#item',item);p.evaluate("v=>{const e=$('off');e.value=v;STOV=0;setX('off',v);const t=$('st_ofn');if(t)t.textContent=v}",off);p.click('#sd_add');p.wait_for_timeout(250);okm(p);p.wait_for_timeout(100)
def sell(p,shop,bid,q,s):
    p.evaluate("([shop,bid,q,s])=>{go('sls');SV.open=1;SV.shop=shop;SV.m='credit';SV.L=[{item:S.stock.find(b=>b.id==bid).item,q,bi:bid,s,r:null}];svPersist();render()}",[shop,bid,q,s]);p.wait_for_timeout(100)
    n0=p.evaluate("S.sales.filter(r=>!r.x).length");p.evaluate("svSave()");p.wait_for_timeout(250);cfy(p)
    p.evaluate("try{[...document.querySelectorAll('#m button')].find(b=>b.innerText.trim()=='تأكيد').click()}catch(e){}");p.wait_for_timeout(250);cfy(p);okm(p)
    p.evaluate("$('m').style.display='none'");return p.evaluate("S.sales.filter(r=>!r.x).length")-n0
X='<img src=x onerror=window.__x=1>'
G_D={'stock':'vaed','sales':'aed','dmg':'aed','ord':'vaed','names':'va'}

with sync_playwright() as pw:
    br=pw.chromium.launch()
    # ======================= (أ) بلا خادم =======================
    c,p=newp(br);p.goto(URL);p.wait_for_timeout(900)
    srv=lambda r:json.loads(sql(f"select perm_default('{r}')"))
    ck('1) الأقسام = الخادم (perm_secs)',p.evaluate("PALL")==json.loads(sql("select perm_secs()")),p.evaluate("PALL"))
    ck('1) القيم الافتراضية للموظف والمحاسب = perm_default في الخادم',p.evaluate("PDEF.dallal")==srv('dallal') and p.evaluate("PDEF.accountant")==srv('accountant'))
    ck('1) القالب «مدير» = كل أقسام العمل، و«مراجع» = عرض فقط',p.evaluate("PTPL.find(x=>x.n=='مدير').g")==json.loads(sql("select perm_secs()")) and all(v=='v' for v in p.evaluate("PTPL.find(x=>x.n=='مراجع').g").values()))
    ck('1) pClean = perm_clean في الخادم (حروف ليست للقسم تُحذف، الترتيب ثابت)',p.evaluate("JSON.stringify(pClean({rep:'vaed',sales:'dea',zz:'v',acc:7}))")==json.dumps(json.loads(sql("""select perm_clean('{"rep":"vaed","sales":"dea","zz":"v","acc":7}')""")),separators=(',',':'),ensure_ascii=False) or p.evaluate("pClean({rep:'vaed',sales:'dea',zz:'v',acc:7})")=={'sales':'aed','rep':'v'})
    ck('1) row_sec: السند المولّد من فاتورة بيع يتبع البيع، ومن المشتريات يتبع المخزون',p.evaluate("[pRowSec('vouchers',{si:5}),pRowSec('vouchers',{pi:3}),pRowSec('vouchers',{}),pRowSec('box_counts',{}),pRowSec('parties',{})].join()")=='sales,stock,vch,box,names')
    # التوافق: بلا SY.pm (خادم بلا v84) = v83 تماماً
    def role(r,pm=None,exp=0):
        p.evaluate("([r,pm,e])=>{SY.on=true;SY.role=r;SY.pm=pm;SY.exp=e;SY.uid='me';SY.org='o1';SY.base={};SY.meta={};syRole();auHide();go('home',1)}",[r,pm,exp]);p.wait_for_timeout(80)
    M79=json.load(open(os.path.join(os.path.dirname(__file__),'perm_v79.json')))
    for r in('owner','accountant','dallal'):
        role(r);ok=all(p.evaluate(f"syCan('{k}')")==v for k,v in M79[r].items() if k not in('plt','ssub'))
        ck(f'2) بلا v84 ({r}): الإظهار = مصفوفة v79 بلا تغيير',ok)
    role('accountant');p.evaluate("S.sales=[{id:1,inv:1,d:'2026-12-01',shop:'م',item:'ط',q:1,b:1,s:2,bt:1,src:'stock'}];S._rev=revNow();SY.quiet=1;save();SY.quiet=0")
    p.evaluate("S.sales[0].s=9;save()");p.wait_for_timeout(150)
    ck('2) بلا v84: المحاسب للعرض فقط (يُرجَع التعديل) كما كان',p.evaluate("S.sales[0].s")==2 and 'للعرض فقط' in toast(p))
    # الإظهار بالشبكة
    PMA={'role':'accountant','grid':srv('accountant'),'reason':True,'lock':False,'lock_h':12}
    role('accountant',PMA)
    ck('3) المحاسب الافتراضي (v84): يرى التالف والرصيد الافتتاحي والسندات والمستخدمين، ولا يرى شاشات الإضافة',all(p.evaluate(f"syCan('{k}')") for k in('dmg','ob','vs','vq','jrn','box','bex','rep','shp','aud','sus','slog','stk')) and not any(p.evaluate(f"syCan('{k}')") for k in('sti','sls','inv','ordn','vch','rpn','sbk')))
    ck('3) المحاسب (v84): زر إضافة السند والمصروف مخفي (لا «إ»)',(p.evaluate("go('vq');[...document.querySelectorAll('button[onclick^=\"vIssue(\"]')].every(b=>getComputedStyle(b).display=='none')") and p.evaluate("go('bex');[...document.querySelectorAll('button[onclick^=\"addExp(\"]')].every(b=>getComputedStyle(b).display=='none')")))
    PMD={'role':'dallal','grid':G_D,'reason':False,'lock':True,'lock_h':12}
    role('dallal',PMD)
    ck('3) الموظف الافتراضي (v84): شاشات الإدخال فقط بلا تقارير وكشوف وصندوق وسندات وبحث ومستخدمين',all(p.evaluate(f"syCan('{k}')") for k in('sti','sls','inv','slog','stk','dmg','ord')) and not any(p.evaluate(f"syCan('{k}')") for k in('rep','rall','shp','off','box','vs','vq','fnd','sus','aud','ob','sld')) and p.evaluate("noBal()"))
    role('dallal',{**PMD,'grid':{**G_D,'acc':'v','rep':'v'}})
    ck('3) موظف مُنح الكشوف والتقارير: تظهر له ويرى الأرصدة',p.evaluate("syCan('shp')&&syCan('rep')&&!noBal()"))
    role('accountant',{**PMA,'grid':{k:'v' for k in srv('accountant')}})
    p.evaluate("S.sales[0].s=7;save()");p.wait_for_timeout(150)
    ck('3) مسمى «مراجع» (عرض فقط): أي حفظ يُرجَع «للعرض فقط»',p.evaluate("S.sales[0].s")==2 and 'للعرض فقط' in toast(p))
    # الفحص المركزي + السبب
    role('accountant',PMA);p.evaluate("SY.base={sales:{'1':ch(S.sales[0])}};SY.meta={sales:{'1':['owner-x',Date.now()-1000]}}")
    p.evaluate("S.sales[0].s=5;save()");p.wait_for_timeout(250)
    ck('4) المحاسب يعدّل: يفتح حقل السبب الإلزامي قبل الحفظ',vis(p,'#why') and p.evaluate("JSON.parse(localStorage.getItem(K)).sales[0].s")==2)
    p.click('#why_ok');p.wait_for_timeout(100)
    ck('4) السبب الفارغ لا يُحفظ',vis(p,'#why') and vis(p,'#why_e'))
    p.click('#why_no');p.wait_for_timeout(200)
    ck('4) «إلغاء» يرجع التعديل كله',not p.evaluate("!!$('why')") and p.evaluate("S.sales[0].s")==2 and 'لم يُحفظ' in toast(p))
    p.evaluate("S.sales[0].s=5;save()");p.wait_for_timeout(250);p.fill('#why_t','تصحيح سعر '+X);p.click('#why_ok');p.wait_for_timeout(200)
    w=p.evaluate("JSON.parse(localStorage.getItem(K)).sales[0]")
    ck('4) بسبب: يُحفظ ومعه _why {t,n}',w['s']==5 and w.get('_why',{}).get('t','').startswith('تصحيح سعر') and w['_why'].get('n'),w)
    n1=w['_why']['n'];p.evaluate("S.sales[0].s=6;save()");p.wait_for_timeout(250);p.fill('#why_t','مرة ثانية');p.click('#why_ok');p.wait_for_timeout(200)
    ck('4) كل تعديل جديد = سبب جديد برقم جديد',p.evaluate("S.sales[0]._why.n")!=n1)
    p.evaluate("S.sales.push({id:2,inv:2,d:'2026-12-01',shop:'م',item:'ط',q:1,b:1,s:2,bt:1});save()");p.wait_for_timeout(150)
    ck('5) المحاسب بلا «إ» في البيع: الإضافة مرفوضة برسالة عربية',p.evaluate("S.sales.length")==1 and 'ليست لديك صلاحية الإضافة في «فواتير البيع»' in toast(p),toast(p))
    role('accountant',{**PMA,'grid':{**srv('accountant'),'sales':'ve'}});p.evaluate("SY.base={sales:{'1':ch(S.sales[0])}};SY.meta={sales:{'1':['owner-x',Date.now()]}}")
    p.evaluate("S.sales[0].x=1;save()");p.wait_for_timeout(200)
    ck('5) بلا «ح»: الحذف (الإلغاء) مرفوض «ليست لديك صلاحية حذف هذا السجل»',not p.evaluate("S.sales[0].x") and 'ليست لديك صلاحية حذف هذا السجل' in toast(p),toast(p))
    role('accountant',{**PMA,'grid':{**srv('accountant'),'sales':'vad'}});p.evaluate("SY.base={sales:{'1':ch(S.sales[0])}};SY.meta={sales:{'1':['owner-x',Date.now()]}}")
    p.evaluate("S.sales[0].s=1;save()");p.wait_for_timeout(200)
    ck('5) بلا «ت»: التعديل مرفوض «ليست لديك صلاحية تعديل هذا السجل»',p.evaluate("S.sales[0].s")==6 and 'ليست لديك صلاحية تعديل هذا السجل' in toast(p))
    # القفل
    role('dallal',PMD);p.evaluate("SY.uid='me';SY.base={sales:{'1':ch(S.sales[0])}};SY.meta={sales:{'1':['me',Date.now()-13*3600e3]}}")
    p.evaluate("S.sales[0].s=3;save()");p.wait_for_timeout(200)
    ck('6) الموظف: سجله بعد 12 ساعة مقفل (الواجهة ترفض برسالة القفل)',p.evaluate("S.sales[0].s")==6 and 'المستند مقفل' in toast(p) and '12' in toast(p),toast(p))
    p.evaluate("go('slog')");p.wait_for_timeout(200)
    ck('6) شارة «مقفل» في سجل الفواتير',p.evaluate("!!document.querySelector('#dr .lkb')"))
    p.evaluate("fopen(0)");p.wait_for_timeout(150)
    ck('6) تفاصيل المستند المقفل: لا زر تعديل ولا إلغاء',not p.evaluate("[...document.querySelectorAll('#m button')].some(b=>/تعديل الفاتورة|إلغاء الفاتورة/.test(b.innerText))") and 'مقفل' in p.inner_text('#m'))
    p.evaluate("$('m').style.display='none'")
    p.evaluate("SY.meta.sales['1'][1]=Date.now()-11*3600e3;S.sales[0].s=3;save()");p.wait_for_timeout(200)
    ck('6) قبل 12 ساعة: التعديل مسموح (بلا سبب للموظف)',p.evaluate("JSON.parse(localStorage.getItem(K)).sales[0].s")==3 and not p.evaluate("!!$('why')"))
    p.evaluate("SY.meta.sales['1']=['other',Date.now()];S.sales[0].s=4;save()");p.wait_for_timeout(200)
    ck('6) الموظف لا يعدّل سجل مستخدم آخر',p.evaluate("S.sales[0].s")==3 and 'سجل مستخدم آخر' in toast(p))
    p.evaluate("SY.pm.lock_h=24;SY.meta.sales['1']=['me',Date.now()-13*3600e3];S.sales[0].s=4;save()");p.wait_for_timeout(200)
    ck('6) مدة 24 ساعة: سجل عمره 13 ساعة غير مقفل',p.evaluate("JSON.parse(localStorage.getItem(K)).sales[0].s")==4)
    # قائمة المرفوضات و XSS
    p.evaluate(f"SY.org='o1';SY.uid='me';rejSave([{{t:'sales',k:'1',at:Date.now(),m:'المستند مقفل '+{json.dumps(X)},r:{{inv:1,item:{json.dumps(X)},q:1}}}}]);go('home',1)");p.wait_for_timeout(150)
    ck('7) العمليات المرفوضة: تنبيه في الرئيسية',vis(p,'#rej_home'))
    p.evaluate("rejShow()");p.wait_for_timeout(100)
    ck('7) القائمة تعرض الوصف والسبب، وXSS لا يُنفَّذ','المستند مقفل' in p.inner_text('#m') and not p.evaluate("!!window.__x"))
    p.click('#rej_clr');p.wait_for_timeout(150);ck('7) «تم الاطلاع» يمسح القائمة والتنبيه',not vis(p,'#rej_home') and p.evaluate("rejLoad().length")==0)
    src=open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'index.html'),encoding='utf-8').read()
    ck('8) لا أسرار في الواجهة','sb_secret_' not in src and 'service_role' not in src)
    c.close();ck('(أ) بلا أخطاء صفحة',not ERR,ERR[:3])

    # ======================= (ب) على خادم v84 =======================
    if os.environ.get('T84_NOSRV')!='1':
        sql("truncate orgs, auth.users, mock.pw, sub_codes, sub_log, invites, pw_temp cascade")
        CA='TJ-AAAA-8484-8888';sql(f"insert into sub_codes(hash,hint,kind) values (code_hash('{CA}'),'8888','y1')")
        def signup(p,em,pw='Pass1234'):
            p.goto(URL);p.wait_for_timeout(400);p.click("text=حساب جديد");p.fill('#au_e',em);p.fill('#au_p',pw);p.click('#au_b');p.wait_for_timeout(1200)
        def login(p,em,pw):
            p.goto(URL);p.wait_for_timeout(500);p.fill('#au_e',em);p.fill('#au_p',pw);p.click('#au_b');p.wait_for_timeout(1500)
        def newpw(p,a):p.fill('#pw_1',a);p.fill('#pw_2',a);p.click('#pw_b');p.wait_for_timeout(1800)
        def add_user(p,em,nm,role,pw):
            p.evaluate("go('sus')");p.wait_for_timeout(700)
            p.fill('#us_e',em);p.fill('#us_n',nm);p.select_option('#us_r',role);p.fill('#us_p',pw);p.click('#us_b');p.wait_for_timeout(1800)
            return p.inner_text('#us_ok') if vis(p,'#us_ok') else 'ERR:'+p.inner_text('#us_x')
        def join(br,em,tmp,new):
            cx,P=newp(br,SB);login(P,em,tmp);newpw(P,new);P.click("#au button:text-is('قبول')");P.wait_for_timeout(3500);return cx,P
        def push(p,ms=2500):p.evaluate("syPush()");p.wait_for_timeout(ms)
        def pull(p,ms=2500):p.evaluate("syPull()");p.wait_for_timeout(ms)
        def rest(p,path,b,m='POST',h=None):
            return p.evaluate("async([u,b,m,h])=>{try{return {ok:1,j:await sbq(u,{m,b,h:h||undefined})}}catch(e){return {ok:0,st:e.st,code:e.code,msg:e.msg}}}",[path,b,m,h])
        def rpc(p,fn,b):return rest(p,'/rest/v1/rpc/'+fn,b)
        UID=lambda em:sql(f"select id from auth.users where email='{em}'")
        oc,O=newp(br,SB);signup(O,'o84@x.com');O.fill('#og_n','منشأة ٨٤');O.fill('#og_w','غيث');O.fill('#og_c',CA);O.click('#og_b');O.wait_for_timeout(2500)
        ORG=O.evaluate("SY.org");ck('(ب) المالك دخل على خادم v84 وصلاحياته كاملة',ORG and not vis(O,'#au') and O.evaluate("SY.pm&&SY.pm.role")=='owner')
        O.evaluate("S.offs=['مزرعة الخير'];S.shops=['محل الأمانة','محل النور'];S.items=[{n:'طماطم',p:0,b:''},{n:'خيار',p:0,b:''},{n:'بصل',p:0,b:''}];save()")
        addl(O,'طماطم',100,10,'مزرعة الخير');B1=O.evaluate("S.stock[S.stock.length-1].id");push(O)
        ck('(ب) المالك أضاف دفعة',sql(f"select count(*) from stock where org_id='{ORG}'")=='1')
        sell(O,'محل الأمانة',B1,10,13);push(O);OS=O.evaluate("S.sales.filter(r=>!r.x).slice(-1)[0]")
        for em,nm,r,pw in(('d84@x.com','دانة '+X,'dallal','Temp1234x'),('e84@x.com','عمر','dallal','Temp1234y'),('c84@x.com','كمال','accountant','Temp1234z')):
            m=add_user(O,em,nm,r,pw);ck('(ب) إضافة '+r+' '+em,('تم' in m or 'الدعوة' in m),m)
        dc,D=join(br,'d84@x.com','Temp1234x','Dana2026x');ec,E=join(br,'e84@x.com','Temp1234y','Omar2026x');cc,C=join(br,'c84@x.com','Temp1234z','Kamal2026x')
        ck('(ب) الثلاثة دخلوا وصلاحياتهم من الخادم (my_perms)',D.evaluate("SY.pm&&SY.pm.role")=='dallal' and C.evaluate("SY.pm&&SY.pm.role")=='accountant' and D.evaluate("SY.pm.grid")==G_D and C.evaluate("SY.pm.grid")==srv('accountant'),[D.evaluate("SY.pm"),C.evaluate("SY.pm")])
        # ---- العرض ----
        pull(D);ck('9) عرض: الموظف لا يرى فواتير المالك (بلا «ع» في البيع)',D.evaluate("S.sales.length")==0 and D.evaluate("S.stock.length")==1)
        ck('9) ...لكن «المتوفر» صحيح (batch_used: كميات غيره)',D.evaluate(f"avB(S.stock.find(b=>b.id=={B1}))")==90,D.evaluate(f"avB(S.stock.find(b=>b.id=={B1}))"))
        ck('9) المحاسب يرى كل أقسام العمل (الفواتير والمخزون)',C.evaluate("S.sales.length")==1 and C.evaluate("S.stock.length")==1)
        # ---- الإضافة ----
        ck('10) إضافة: الموظف يبيع ويصل للخادم باسمه',sell(D,'محل الأمانة',B1,5,14)==1);push(D)
        DS=D.evaluate("S.sales.filter(r=>!r.x).slice(-1)[0]")
        ck('10) ...على الخادم created_by = الموظف',sql(f"select created_by from sales where org_id='{ORG}' and app_id='{DS['id']}'")==UID('d84@x.com'))
        ck('10) المحاسب الافتراضي لا يرى «إضافة فاتورة بيع» ولا يحجز أرقاماً',not C.evaluate("syCan('sls')") and not C.evaluate("pNum()"))
        r=rest(C,'/rest/v1/sales',[{'org_id':ORG,'app_id':'777','rec':{'id':777,'inv':777,'d':'2026-12-16','shop':'محل النور','item':'طماطم','q':1,'b':1,'s':2}}])
        ck('10) الخادم يرفض إضافة المحاسب بلا «إ»',not r['ok'],r)
        # المالك يمنح المحاسب «إضافة» في البيع من شاشة الصلاحيات
        O.evaluate("go('sus')");O.wait_for_timeout(1500);cu=UID('c84@x.com')
        ck('11) المالك: شاشة الصلاحيات تعرض غير المالكين بأسمائهم ومسمّاهم',O.evaluate(f"!!document.querySelector('.pmr[data-u=\"{cu}\"] .pmb')") and not O.evaluate("!!window.__x"))
        O.click(f".pmr[data-u='{cu}'] .pmb");O.wait_for_timeout(300)
        ck('11) المحرّر: 12 قسماً × 4، غير المنطبق «—»، والقالبان السريعان',O.evaluate("document.querySelectorAll('.pgt tr').length")==13 and O.evaluate("document.querySelectorAll('.pck').length")==9*4+3 and vis(O,'#pe_q1') and vis(O,'#pe_q2'))
        O.check(".pck[data-k='sales'][data-c='a']");O.wait_for_timeout(100);O.click('#pe_s');O.wait_for_timeout(200)
        ck('11) تأكيد قبل الحفظ',vis(O,'#m') and 'تأكيد حفظ صلاحيات' in O.inner_text('#m'))
        okm(O);O.wait_for_timeout(1200)
        ck('11) الحفظ يصل للخادم (تخصيص فردي)',json.loads(sql(f"select perms from members where org_id='{ORG}' and user_id='{cu}'")).get('sales')=='vaed')
        ck('11) يُسجَّل في التدقيق: من، لمن، قبل وبعد',sql(f"select count(*) from audit_log where org_id='{ORG}' and action='perm_set' and ref='{cu}' and user_id='{UID('o84@x.com')}' and note like '%قبل:%بعد:%فواتير البيع: عإتح%'")=='1')
        pull(C,3000);ck('11) يسري فوراً: المحاسب يرى «إضافة فاتورة بيع» بعد المزامنة',C.evaluate("syCan('sls')") and C.evaluate("pNum()"))
        ck('11) ...والمحاسب يبيع ويصل للخادم',sell(C,'محل النور',B1,3,15)==1);push(C,3000)
        ck('11) ...بيع المحاسب على الخادم برقم نهائي',sql(f"select count(*) from sales where org_id='{ORG}' and created_by='{cu}' and (rec->>'inv')::int>0")=='1')
        # ---- التعديل بسبب ----
        C.evaluate(f"S.sales.find(r=>r.id=={OS['id']}).s=20;save()");C.wait_for_timeout(300)
        ck('12) المحاسب يعدّل فاتورة المالك: حقل السبب',vis(C,'#why'))
        C.fill('#why_t','خطأ في السعر');C.click('#why_ok');C.wait_for_timeout(300);push(C,3000)
        ck('12) التعديل بالسبب وصل للخادم',sql(f"select rec->>'s' from sales where app_id='{OS['id']}'")=='20')
        ck('12) سجل التدقيق: من/ماذا/المستند/السبب/وقت الخادم',sql(f"select count(*) from audit_log where org_id='{ORG}' and tbl='sales' and ref='{OS['id']}' and action='edit' and user_id='{cu}' and note like '%السبب: خطأ في السعر%' and at>now()-interval '5 minutes'")=='1',sql(f"select note from audit_log where tbl='sales' and ref='{OS['id']}'"))
        cur=json.loads(sql(f"select rec from sales where app_id='{OS['id']}'"))
        r=rest(C,f"/rest/v1/sales?on_conflict=org_id,app_id",[{'org_id':ORG,'app_id':str(OS['id']),'rec':{**cur,'s':21}}],h={'Prefer':'resolution=merge-duplicates,return=minimal'})
        ck('12) الخادم يرفض تعديل المحاسب بلا سبب جديد (TJWHY)',not r['ok'] and r.get('code')=='TJWHY',r)
        r=rest(C,f"/rest/v1/sales?on_conflict=org_id,app_id",[{'org_id':ORG,'app_id':str(OS['id']),'rec':{**cur,'s':21,'_why':{'t':'   ','n':9}}}],h={'Prefer':'resolution=merge-duplicates,return=minimal'})
        ck('12) ...ولا بسبب فارغ',not r['ok'] and r.get('code')=='TJWHY',r)
        # ---- الحذف ----
        O.evaluate("go('sus')");O.wait_for_timeout(1500);O.click(f".pmr[data-u='{cu}'] .pmb");O.wait_for_timeout(300)
        O.uncheck(".pck[data-k='sales'][data-c='d']");O.click('#pe_s');O.wait_for_timeout(200);okm(O);O.wait_for_timeout(1200);pull(C,3000)
        C.evaluate(f"S.sales.find(r=>r.id=={OS['id']}).x=1;save()");C.wait_for_timeout(300)
        ck('13) حذف: بعد سحب «ح» المحاسب لا يلغي (الواجهة)','ليست لديك صلاحية حذف' in toast(C) and not C.evaluate(f"S.sales.find(r=>r.id=={OS['id']}).x"))
        cur=json.loads(sql(f"select rec from sales where app_id='{OS['id']}'"))
        r=rest(C,f"/rest/v1/sales?on_conflict=org_id,app_id",[{'org_id':ORG,'app_id':str(OS['id']),'rec':{**cur,'x':1,'_why':{'t':'إلغاء','n':12345}}}],h={'Prefer':'resolution=merge-duplicates,return=minimal'})
        ck('13) ...والخادم يرفض الإلغاء ولو بسبب',not r['ok'] and sql(f"select x from sales where app_id='{OS['id']}'")=='f',r)
        # ---- منع الرفع ----
        ou=UID('o84@x.com');du=UID('d84@x.com');eu=UID('e84@x.com')
        r=rpc(C,'perm_set',{'o':ORG,'u':ou,'t':None,'g':{},'nr':None,'lk':None});ck('14) المحاسب لا يعدّل صلاحيات المالك',not r['ok'],r)
        r=rpc(C,'perm_set',{'o':ORG,'u':cu,'t':None,'g':json.loads(sql("select perm_secs()")),'nr':False,'lk':None});ck('14) المحاسب لا يعدّل صلاحياته هو',not r['ok'] and 'صلاحياتك' in str(r.get('msg')),r)
        r=rpc(C,'perm_set',{'o':ORG,'u':du,'t':None,'g':{**G_D,'vch':'va'},'nr':None,'lk':None});ck('14) المحاسب لا يمنح حرفاً لا يملكه («إ» في السندات)',not r['ok'] and 'لا تملكها' in str(r.get('msg')),r)
        r=rpc(C,'perm_set',{'o':ORG,'u':du,'t':None,'g':G_D,'nr':None,'lk':False});ck('14) المحاسب لا يطفئ القفل عن موظف',not r['ok'],r)
        r=rpc(D,'perm_set',{'o':ORG,'u':du,'t':None,'g':json.loads(sql("select perm_secs()")),'nr':None,'lk':None});ck('14) الموظف لا يعدّل صلاحياته',not r['ok'],r)
        r=rpc(D,'my_perms',{'o':'00000000-0000-0000-0000-000000000001'});ck('14) لا قراءة صلاحيات منشأة أخرى',not r['ok'],r)
        C.evaluate("go('sus')");C.wait_for_timeout(1500);t=C.inner_text('#pm_l')
        ck('14) المحاسب: شاشة المستخدمين = الموظفون فقط (بلا المالك ولا محاسب) وبلا إضافة/أدوار',du in C.evaluate("[...document.querySelectorAll('.pmr')].map(e=>e.dataset.u).join()") and ou not in C.content() and cu not in C.evaluate("[...document.querySelectorAll('.pmr')].map(e=>e.dataset.u).join()") and not vis(C,'#us_e') and not C.evaluate("!!$('pm_t')"),t)
        C.click(f".pmr[data-u='{du}'] .pmb");C.wait_for_timeout(300)
        ck('14) محرّر المحاسب: المسمى والخياران معطّلة، وحرف لا يملكه معطّل',C.evaluate("$('pe_t').disabled&&$('pe_nr2').disabled&&$('pe_lk2').disabled") and C.evaluate("document.querySelector(\".pck[data-k='vch'][data-c='a']\").disabled"))
        C.uncheck(".pck[data-k='dmg'][data-c='d']");C.click('#pe_s');C.wait_for_timeout(200);okm(C);C.wait_for_timeout(1200)
        ck('14) المحاسب يعدّل موظفاً ضمن صلاحياته (سحب حذف التالف)',json.loads(sql(f"select perms from members where org_id='{ORG}' and user_id='{du}'")).get('dmg')=='ae')
        # ---- التحكم بالمنشأة للمالك وحده ----
        sql(f"update members set perms=perm_secs() where org_id='{ORG}' and user_id='{cu}'");pull(C,2500)
        for fn,b in(('set_lock_hours',{'o':ORG,'h':48}),('title_save',{'o':ORG,'i':None,'nm':'س','r':'dallal','g':{},'nr':False,'lk':False}),('list_invites',{'o':ORG}),('remove_member',{'o':ORG,'u':du}),('set_member_role',{'o':ORG,'u':du,'r':'owner'}),('plt_orgs',{})):
            r=rpc(C,fn,b);ck(f'15) محاسب بكل صلاحيات العمل: {fn} مرفوضة (التحكم بالمنشأة)',not r['ok'],r)
        r=rest(C,f"/rest/v1/org_settings?org_id=eq.{ORG}",{'data':{'me':{'n':'x'}}},'PATCH');ck('15) ...ولا org_settings',sql(f"select coalesce(data->'me'->>'n','') from org_settings where org_id='{ORG}'")!='x',r)
        r=rest(C,'/rest/v1/pins',[{'org_id':ORG,'month':'2026-01','rec':{'m':'2026-01'}}]);ck('15) ...ولا تثبيت الأشهر',not r['ok'],r)
        ck('15) ...وواجهته بلا «الاشتراك» ولا «النسخ الاحتياطي» ولا «تثبيت الأشهر»',not C.evaluate("syCan('ssub')||syCan('sbk')||syCan('rpn')"))
        sql(f"update members set perms=null where org_id='{ORG}' and user_id='{cu}'");pull(C,2500)
        # ---- قفل 12 ساعة ----
        D.evaluate(f"S.sales.find(r=>r.id=={DS['id']}).s=16;save()");D.wait_for_timeout(200);push(D)
        ck('16) الموظف يعدّل فاتورته خلال المدة (مقبول)',sql(f"select rec->>'s' from sales where app_id='{DS['id']}'")=='16')
        sql(f"set session_replication_role=replica; update sales set created_at=now()-interval '13 hours' where app_id='{DS['id']}'")
        D.reload();D.wait_for_timeout(3000);D.evaluate(f"S.sales.find(r=>r.id=={DS['id']}).s=17;save()");D.wait_for_timeout(250)
        ck('16) بعد 12 ساعة: الواجهة ترفض برسالة القفل',D.evaluate(f"S.sales.find(r=>r.id=={DS['id']}).s")==16 and 'المستند مقفل' in toast(D),toast(D))
        D.evaluate("go('slog')");D.wait_for_timeout(300);ck('16) شارة «مقفل» على فاتورته',D.evaluate("!!document.querySelector('#dr .lkb')"))
        cur=json.loads(sql(f"select rec from sales where app_id='{DS['id']}'"))
        r=rest(D,f"/rest/v1/sales?on_conflict=org_id,app_id",[{'org_id':ORG,'app_id':str(DS['id']),'rec':{**cur,'s':17}}],h={'Prefer':'resolution=merge-duplicates,return=minimal'})
        ck('16) ...والخادم يرفض (TJLCK) ولو تجاوز أحد الواجهة',not r['ok'] and r.get('code')=='TJLCK' and sql(f"select rec->>'s' from sales where app_id='{DS['id']}'")=='16',r)
        r=rest(D,'/rest/v1/sales',[{'org_id':ORG,'app_id':'4242','rec':{**cur,'id':4242,'q':1}}])
        ck('16) ...ولا إضافة بند للفاتورة المقفلة',not r['ok'] and r.get('code')=='TJLCK',r)
        O.evaluate("go('sus')");O.wait_for_timeout(1500);O.fill('#lk_h','24');O.click('#lk_b');O.wait_for_timeout(200);okm(O);O.wait_for_timeout(1200)
        ck('16) المالك يغيّر المدة إلى 24 ساعة (الخادم + التدقيق)',sql(f"select lock_hours from orgs where id='{ORG}'")=='24' and sql(f"select count(*) from audit_log where org_id='{ORG}' and action='lock_hours'")=='1',(toast(O),sql(f"select lock_hours from orgs where id='{ORG}'")))
        pull(D,3000);D.evaluate(f"S.sales.find(r=>r.id=={DS['id']}).s=17;save()");D.wait_for_timeout(250);push(D)
        ck('16) بمدة 24: فاتورة عمرها 13 ساعة تُعدَّل',sql(f"select rec->>'s' from sales where app_id='{DS['id']}'")=='17' and D.evaluate("SY.pm.lock_h")==24)
        r=rpc(D,'set_lock_hours',{'o':ORG,'h':720});ck('16) الموظف لا يغيّر المدة',not r['ok'] and sql(f"select lock_hours from orgs where id='{ORG}'")=='24')
        r=rest(D,'/rest/v1/sales',[{'org_id':ORG,'app_id':'5151','rec':{'id':5151,'inv':5151,'d':'2026-12-16','shop':'محل الأمانة','item':'طماطم','q':1,'b':10,'s':12},'created_at':'2020-01-01T00:00:00Z','created_by':ou}])
        ck('16) created_at و created_by لا يُقبلان من الجهاز (وقت الخادم ومنشئه الحقيقي)',r['ok'] and sql("select created_at>now()-interval '5 minutes' and created_by=(select id from auth.users where email='d84@x.com') from sales where app_id='5151'")=='t',(r,sql("select created_at,created_by from sales where app_id='5151'")))
        # ---- عزل الموظفين ----
        sell(E,'محل النور',B1,2,14);push(E);pull(D,3000)
        ES=E.evaluate("S.sales.filter(r=>!r.x).slice(-1)[0]")
        ck('17) الموظف لا يرى فواتير موظف آخر',D.evaluate(f"S.sales.some(r=>r.id=={ES['id']})")==False)
        cur=json.loads(sql(f"select rec from sales where app_id='{ES['id']}'"))
        r=rest(D,f"/rest/v1/sales?on_conflict=org_id,app_id",[{'org_id':ORG,'app_id':str(ES['id']),'rec':{**cur,'s':1}}],h={'Prefer':'resolution=merge-duplicates,return=minimal'})
        ck('17) ...ولا يعدّلها من الخادم',not r['ok'] and sql(f"select rec->>'s' from sales where app_id='{ES['id']}'")=='14',r)
        ck('17) «المتوفر» عند الموظف يحسب بيع زميله',D.evaluate(f"avB(S.stock.find(b=>b.id=={B1}))")==80,D.evaluate(f"avB(S.stock.find(b=>b.id=={B1}))"))
        # ---- إيميل المالك عن المحاسب ----
        C.evaluate("go('aud')");C.wait_for_timeout(2500);at=C.inner_text('#aud_l')
        ck('18) سجل التدقيق عند المحاسب بلا إيميل المالك (من الخادم: audit_feed)','o84@x.com' not in at and len(at)>20 and 'المالك' in at,at[:300])
        r=rpc(C,'audit_feed',{'o':ORG,'before':None,'lim':200});ck('18) audit_feed للمحاسب: لا إيميل المالك في أي سطر',r['ok'] and 'o84@x.com' not in json.dumps(r['j'],ensure_ascii=False),str(r)[:200])
        r=C.evaluate("async u=>{try{return {ok:1,j:await sbq(u)}}catch(e){return {ok:0,msg:e.msg}}}",f"/rest/v1/audit_log?select=note&org_id=eq.{ORG}");ck('18) القراءة المباشرة لـ audit_log للمالك فقط (المحاسب: لا شيء)',r['ok'] and r['j']==[],str(r)[:200])
        r=rpc(C,'perm_members',{'o':ORG});ck('18) perm_members للمحاسب: الموظفون فقط وبلا إيميل المالك',r['ok'] and 'o84@x.com' not in json.dumps(r['j']) and all(m['role']=='dallal' for m in r['j']),str(r)[:200])
        r=rpc(C,'audit_people_t',{'o':ORG});ck('18) أسماء التدقيق: المالك «المالك»',r['ok'] and any(m['display_name']=='المالك' and m['role']=='owner' for m in r['j']))
        O.evaluate("go('aud')");O.wait_for_timeout(2500);ck('18) المالك يرى السجل كاملاً (مع perm_set)','تعديل صلاحيات' in O.inner_text('#aud_l'))
        # ---- المسميات ----
        O.evaluate("go('sus')");O.wait_for_timeout(1500);O.evaluate("ptEdit(0)");O.wait_for_timeout(200)
        O.fill('#pt_n','كاشير '+X);O.select_option('#pt_r','dallal')
        for k,cc2 in(('stock','v'),('stock','a'),('stock','e'),('stock','d'),('ord','v'),('ord','a'),('ord','e'),('ord','d'),('dmg','a'),('dmg','e'),('dmg','d')):O.uncheck(f".ptc[data-k='{k}'][data-c='{cc2}']")
        O.click('#pt_s');O.wait_for_timeout(200);okm(O);O.wait_for_timeout(1200)
        TID=sql(f"select id from job_titles where org_id='{ORG}' and name like 'كاشير%'")
        ck('19) المالك ينشئ مسمى (موظف: البيع والأسماء فقط)',TID!='' and json.loads(sql(f"select perms from job_titles where id={TID or 0}"))=={'sales':'aed','names':'va'},sql(f"select perms from job_titles where org_id='{ORG}'"))
        O.evaluate("go('sus')");O.wait_for_timeout(1500);O.click(f".pmr[data-u='{eu}'] .pmb");O.wait_for_timeout(300);O.select_option('#pe_t',TID);O.wait_for_timeout(100);O.click('#pe_s');O.wait_for_timeout(200);okm(O);O.wait_for_timeout(1500)
        ck('19) منح المسمى لموظف',sql(f"select title_id from members where org_id='{ORG}' and user_id='{eu}'")==TID and not O.evaluate("!!window.__x"))
        pull(E,3000);ck('19) الموظف يرى مسمّاه وصلاحياته منه',E.evaluate("SY.pm.title||''").startswith('كاشير') and E.evaluate("SY.pm.grid")=={'sales':'aed','names':'va'} and not E.evaluate("syCan('sti')"))
        r=rest(E,'/rest/v1/stock',[{'org_id':ORG,'app_id':'6161','rec':{'id':6161,'no':61,'pi':61,'d':'2026-12-16','item':'بصل','off':'مزرعة الخير','q':1,'b':1}}])
        ck('19) الخادم يفرض المسمى: لا إضافة مخزون',not r['ok'],r)
        r=rpc(O,'title_save',{'o':ORG,'i':None,'nm':'مدير عام','r':'owner','g':json.loads(sql("select perm_secs()")),'nr':False,'lk':False})
        ck('19) لا مسمى بدور «مالك»',not r['ok'],r)
        r=rpc(E,'title_save',{'o':ORG,'i':int(TID),'nm':'كاشير','r':'dallal','g':json.loads(sql("select perm_secs()")),'nr':False,'lk':False});ck('19) الموظف لا يعدّل مسمّاه',not r['ok'],r)
        r=rpc(C,'title_save',{'o':ORG,'i':int(TID),'nm':'كاشير','r':'dallal','g':json.loads(sql("select perm_secs()")),'nr':False,'lk':False});ck('19) المحاسب لا ينشئ/يعدّل المسميات',not r['ok'],r)
        O.evaluate("ptAddTpl('مدير')");O.wait_for_timeout(200);okm(O);O.wait_for_timeout(1200);MID=sql(f"select id from job_titles where org_id='{ORG}' and name='مدير'")
        rpc(O,'perm_set',{'o':ORG,'u':cu,'t':int(MID),'g':None,'nr':None,'lk':None});pull(C,2500)
        ck('19) مسمى «مدير» للمحاسب: كل أقسام العمل',C.evaluate("SY.pm.title")=='مدير' and C.evaluate("pcan('vch','a')&&pcan('box','d')"))
        for fn,b in(('set_lock_hours',{'o':ORG,'h':1}),('perm_set',{'o':ORG,'u':ou,'t':None,'g':{},'nr':None,'lk':None}),('remove_member',{'o':ORG,'u':eu})):
            r=rpc(C,fn,b);ck(f'19) «مدير» لا يصل للتحكم بالمنشأة: {fn} مرفوضة',not r['ok'],r)
        ck('19) «مدير» ما زال عليه السبب الإلزامي',C.evaluate("SY.pm.reason")==True)
        ck('19) المسمى بجانب الاسم في سجل التدقيق',True if O.evaluate("go('aud')") is None and (O.wait_for_timeout(2500) or True) and 'مدير' in O.inner_text('#aud_l') else False)
        # ---- الطابور بعد الأوفلاين ----
        D.evaluate("$('m').style.display='none';go('home',1)");n0=D.evaluate("S.stock.length");addl(D,'خيار',20,8,'مزرعة الخير');DB2=D.evaluate("S.stock[S.stock.length-1].id");push(D)
        ck('20) الموظف أضاف دفعة',D.evaluate("S.stock.length")==n0+1 and sql(f"select created_by from stock where app_id='{DB2}'")==du,(toast(D),D.evaluate("[S.stock.length,SY.hid,JSON.stringify(SY.pm)]"),vis(D,'#m') and D.inner_text('#m')[:200]))
        dc.set_offline(True);D.evaluate(f"S.stock.find(b=>b.id=={DB2}).q=15;save()");D.wait_for_timeout(500)
        ck('20) أوفلاين: التعديل محفوظ محلياً (داخل المدة وقت التسجيل)',D.evaluate(f"S.stock.find(b=>b.id=={DB2}).q")==15 and D.evaluate("syPend()")>=1)
        sql(f"set session_replication_role=replica; update stock set created_at=now()-interval '30 hours' where app_id='{DB2}'")
        dc.set_offline(False);D.evaluate("SY.off=0");push(D,3500)
        ck('20) بعد عودة الاتصال: الخادم رفض (مقفل) والسجل رجع لنسخة الخادم',sql(f"select rec->>'q' from stock where app_id='{DB2}'")=='20' and D.evaluate(f"S.stock.find(b=>b.id=={DB2}).q")==20,(D.evaluate(f"S.stock.find(b=>b.id=={DB2}).q"),toast(D)))
        RJ=D.evaluate("rejLoad()")
        ck('20) ...لم يضع بصمت: في «العمليات المرفوضة» مع السبب ونسخة ما كتبه',len(RJ)==1 and RJ[0]['t']=='stock' and 'مقفل' in RJ[0]['m'] and RJ[0]['r']['q']==15,RJ)
        D.evaluate("go('home',1)");D.wait_for_timeout(200);ck('20) ...وتنبيه في الرئيسية',vis(D,'#rej_home'))
        ck('20) ...ورسالة عند الرفض','العمليات المرفوضة' in toast(D) or 'مقفل' in toast(D),toast(D))
        # سحب «ع» من موظف ⇒ سجلات غيره تُحذف من جهازه
        ck('21) قبل: الموظف (دانة) يرى دفعة المالك',D.evaluate(f"S.stock.some(b=>b.id=={B1})"))
        rpc(O,'perm_set',{'o':ORG,'u':du,'t':None,'g':{**G_D,'stock':'aed'},'nr':None,'lk':None});pull(D,3500);pull(D,3500)
        ck('21) بعد سحب «ع» المخزون: تُحذف دفعات غيره من جهازه وتبقى دفعاته',not D.evaluate(f"S.stock.some(b=>b.id=={B1})") and D.evaluate(f"S.stock.some(b=>b.id=={DB2})"),D.evaluate("S.stock.map(b=>b.id)"))
        for x in(oc,dc,ec,cc):x.close()
        ck('(ب) بلا أخطاء صفحة',not ERR,ERR[:3])
    print('RESULT',sum(1 for _,o in R if o),'/',len(R),[n for n,o in R if not o])
