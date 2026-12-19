"""v86: تغيير الإيميل.
(1) المالك لنفسه («Secure email change»): الزر للمالك فقط، التحقق (صيغة، تطابق، نفس الإيميل، كلمة المرور الحالية)، الرسالة حرفياً،
«بانتظار التأكيد» والإلغاء، الرابط الأول (نصف) ثم الثاني (اكتمل: الجلسة والعرض و tj_em / tj_me)، الرابط المستعمل والمنتهي،
فتح الرابط على جهاز بلا جلسة، الاكتشاف بعد التأكيد من جهاز آخر، الإيميل المستعمل (نفس الرد)، حد الطلبات، لا مفاتيح في التخزين/العنوان، XSS.
(2) لوحة المنصة + tj-admin set_email: قائمة المالكين، التغيير الفوري والدخول بالجديد، الرد المحايد للإيميل المستعمل، سجل مقنّع،
الرفض (مالك/موظف/محاسب/بلا دخول/مدير منصة آخر/نفس الإيميل/صيغة)، الحد بالساعة.
على محاكي v86 (54413 فوق tj19 + دالة الخادم 54412)."""
import os,subprocess,json,time,urllib.request
from playwright.sync_api import sync_playwright
PG=lambda db:['psql','-h',os.environ.get('PGHOST','/tmp/pg'),'-p',os.environ.get('PGPORT','54329'),'-U',os.environ.get('PGUSER','postgres'),'-d',db]
URL=os.environ.get('URL','http://127.0.0.1:8099/index.html')
SB=os.environ.get('SB19','http://127.0.0.1:54413')
DB='tj19'
def sql(q,db=DB):
    r=subprocess.run([*PG(db),'-Atc',q],capture_output=True,text=True);return r.stdout.strip()+r.stderr.strip()
import re
KEY=re.search(r"key:'([^']+)'",open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'index.html'),encoding='utf-8').read()).group(1)
def mock(path):
    rq=urllib.request.Request(SB+path,headers={'apikey':KEY})
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(rq,timeout=10) as r: return json.loads(r.read() or b'{}')
R=[];ERR=[]
def ck(n,ok,info=''):
    R.append((n,bool(ok)));print(('PASS ' if ok else 'FAIL ')+n,'' if ok else info)
def vis(p,s):return p.evaluate("s=>{const e=document.querySelector(s);return !!e&&getComputedStyle(e).display!='none'}",s)
def txt(p,s):return p.evaluate("s=>{const e=document.querySelector(s);return e?e.textContent:''}",s)
def newp(br,sb=SB,w=390,h=820):
    c=br.new_context(viewport={'width':w,'height':h},device_scale_factor=1,service_workers='block');c.add_init_script(f"window.__SBURL='{sb}'");p=c.new_page()
    p.on('pageerror',lambda e:ERR.append(str(e)[:150]));p.on('dialog',lambda d:d.accept());return c,p
def toast(p):return p.evaluate("(document.getElementById('t')||{}).textContent||''")
def okm(p):p.evaluate("document.getElementById('ok').click()");p.wait_for_timeout(300)
X='<img src=x onerror=window.__x=1>'
EMSENT='أرسلنا رابط تأكيد إلى إيميلك القديم وآخر إلى الجديد، افتح الاثنين (قد تجدهما في الرسائل غير المرغوبة). لا يتغيّر إيميلك قبل التأكيدين.'
UID=lambda em:sql(f"select id from auth.users where email='{em}'")
EMOF=lambda u:sql(f"select email from auth.users where id='{u}'")

with sync_playwright() as pw:
    br=pw.chromium.launch()
    sql("truncate orgs, auth.users, mock.pw, sub_codes, sub_log, invites, pw_temp, platform_admins cascade")
    CA,CB='TJ-AAAA-8686-8888','TJ-BBBB-8686-9999'
    sql(f"insert into sub_codes(hash,hint,kind) values (code_hash('{CA}'),'8888','y1'),(code_hash('{CB}'),'9999','y1')")
    def signup(p,em,pw='Pass1234'):
        p.goto(URL);p.wait_for_timeout(400);p.click("text=حساب جديد");p.fill('#au_e',em);p.fill('#au_p',pw);p.click('#au_b');p.wait_for_timeout(1200)
    def mkorg(p,nm,who,code):p.fill('#og_n',nm);p.fill('#og_w',who);p.fill('#og_c',code);p.click('#og_b');p.wait_for_timeout(2500)
    def login(p,em,pw):
        p.goto(URL);p.wait_for_timeout(500);p.fill('#au_e',em);p.fill('#au_p',pw);p.click('#au_b');p.wait_for_timeout(1800)
    def newpw(p,a):p.fill('#pw_1',a);p.fill('#pw_2',a);p.click('#pw_b');p.wait_for_timeout(1800)
    def add_user(p,em,nm,role,pw):
        p.evaluate("go('sus')");p.wait_for_timeout(700)
        p.fill('#us_e',em);p.fill('#us_n',nm);p.select_option('#us_r',role);p.fill('#us_p',pw);p.click('#us_b');p.wait_for_timeout(1800)
        return p.inner_text('#us_ok') if vis(p,'#us_ok') else 'ERR:'+p.inner_text('#us_x')
    def join(em,tmp,new):
        cx,P=newp(br);login(P,em,tmp);newpw(P,new);P.click("#au button:text-is('قبول')");P.wait_for_timeout(3500);return cx,P
    def adm(p,b,tok=1):
        return p.evaluate("async([b,t])=>{try{const j=t?await sbq('/functions/v1/tj-admin',{m:'POST',b}):await (await fetch(SBC.url+'/functions/v1/tj-admin',{method:'POST',headers:{apikey:SBC.key,'Content-Type':'application/json'},body:JSON.stringify(b)})).json();return {ok:1,j}}catch(e){return {ok:0,st:e.st,msg:e.msg||(e.j&&e.j.msg)}}}",[b,tok])
    def rpc(p,fn,b):return p.evaluate("async([u,b])=>{try{return {ok:1,j:await sbq(u,{m:'POST',b})}}catch(e){return {ok:0,st:e.st,code:e.code,msg:e.msg}}}",['/rest/v1/rpc/'+fn,b])
    def menu(p):p.evaluate("syMenu()");p.wait_for_timeout(250)
    def emform(p,a,b,pw):
        p.evaluate("emOpen()");p.wait_for_timeout(150);p.fill('#em_1',a);p.fill('#em_2',b);p.fill('#em_p',pw);p.click('#em_b');p.wait_for_timeout(1500)
    def err(p):return txt(p,'#aue') if vis(p,'#aue') else ''

    # ---------- التجهيز: مالك + موظف + محاسب، ومدير منصة له منشأته ----------
    oc,O=newp(br);signup(O,'o86@x.com');mkorg(O,'منشأة ٨٦','غيث '+X,CA);ORG=O.evaluate("SY.org")
    ck('0) المالك دخل على خادم v86',bool(ORG) and not vis(O,'#au'),ORG)
    for em,nm,r,pw in(('d86@x.com','دانة','dallal','Temp1234x'),('c86@x.com','كمال','accountant','Temp1234z')):
        m=add_user(O,em,nm,r,pw);ck('0) إضافة '+r,('تم' in m or 'الدعوة' in m),m)
    dc,D=join('d86@x.com','Temp1234x','Dana1234');cc,C=join('c86@x.com','Temp1234z','Kamal123')
    ck('0) الموظف والمحاسب دخلا',D.evaluate("SY.role")=='dallal' and C.evaluate("SY.role")=='accountant')
    pc,PA=newp(br);signup(PA,'pa86@x.com');mkorg(PA,'منشأة المنصة','مدير',CB)
    sql("select platform_grant('pa86@x.com')");PA.evaluate("location.reload()");PA.wait_for_timeout(3000)
    ck('0) مدير المنصة يرى لوحة المنصة',PA.evaluate("SY.pa&&syCan('plt')"))
    OU=UID('o86@x.com')

    # ======================= (1) المالك يغيّر إيميله =======================
    menu(O);ck('1) زر «تغيير الإيميل» في قائمة الحساب للمالك',vis(O,'#sy_em'))
    menu(D);ck('1) لا يظهر للموظف',not vis(D,'#sy_em'))
    menu(C);ck('1) لا يظهر للمحاسب',not vis(C,'#sy_em'))
    D.evaluate("emOpen()");D.wait_for_timeout(150);ck('1) استدعاء النافذة مباشرة من الموظف يُرفض برسالة',not D.evaluate("!!$('em_c')") and 'للمالك فقط' in toast(D))
    for a in(O,D,C):a.evaluate("$('m').style.display='none'")
    O.evaluate("emOpen()");O.wait_for_timeout(150)
    ck('1) النافذة: الإيميل الحالي + خانتان للجديد + كلمة المرور الحالية',txt(O,'#em_cur')=='o86@x.com' and all(vis(O,s) for s in('#em_1','#em_2','#em_p','#em_b')))
    emform(O,'bad-email','bad-email','Pass1234');ck('1) صيغة غير صحيحة مرفوضة',err(O)=='الإيميل الجديد غير صحيح')
    emform(O,'n86@x.com','n87@x.com','Pass1234');ck('1) الإيميلان غير متطابقين',err(O)=='الإيميلان غير متطابقين')
    emform(O,'O86@x.com','o86@x.com','Pass1234');ck('1) نفس الإيميل الحالي مرفوض (بلا حساسية حروف)',err(O)=='هذا هو إيميلك الحالي')
    emform(O,'n86@x.com','n86@x.com','');ck('1) كلمة المرور الحالية إلزامية',err(O)=='اكتب كلمة المرور الحالية')
    emform(O,'n86@x.com','n86@x.com','Wrong999');ck('1) كلمة المرور الحالية الخاطئة مرفوضة ولا يُرسل شيء',err(O)=='كلمة المرور الحالية غير صحيحة' and not mock('/mock/last_emc?uid='+OU))
    emform(O,'N86@x.com ',' n86@x.com','Pass1234')
    ck('1) الإرسال: الرسالة حرفياً',txt(O,'#em_ok')==EMSENT,txt(O,'#em_ok'))
    ck('1) «بانتظار التأكيد» مع الإيميل الجديد وزر الإلغاء',vis(O,'#em_pd') and 'n86@x.com' in txt(O,'#em_pd') and vis(O,'#em_cx'))
    L=mock('/mock/last_emc?uid='+OU)
    ck('1) رابطان (القديم والجديد) والعودة = auBack()',bool(L.get('old')) and bool(L.get('new')) and L.get('redirect_to')==O.evaluate("auBack()"),L)
    ck('1) الإيميل لم يتغيّر قبل التأكيد',EMOF(OU)=='o86@x.com')
    ls=O.evaluate("JSON.stringify(localStorage)")
    ck('1) التخزين المحلي بلا رابط ولا مفتاح تأكيد',('token=' not in ls) and ('/auth/v1/verify' not in ls) and json.loads(O.evaluate("localStorage.getItem('tj_emc')"))['to']=='n86@x.com')
    O.evaluate("$('m').style.display='none'");menu(O);ck('1) قائمة الحساب تُظهر «بانتظار تأكيد الإيميل الجديد»',vis(O,'#sy_emp'))
    O.evaluate("$('m').style.display='none'")
    # الرابط الأول (القديم)
    O.goto(L['old']);O.wait_for_timeout(1500)
    ck('1) الرابط الأول: «تم تأكيد أحد الرابطين ✓» ويطلب فتح الآخر',vis(O,'#au_emh') and 'الرابط الآخر' in txt(O,'#au_emh'))
    ck('1) العنوان نظيف (لا # ولا رسالة)',O.evaluate("location.hash")=='' and 'message' not in O.url)
    ck('1) الإيميل لم يتغيّر بعد رابط واحد',EMOF(OU)=='o86@x.com')
    O.click('#au_emh button');O.wait_for_timeout(2500);ck('1) «متابعة» يفتح التطبيق بنفس الجلسة',O.evaluate("SY.org")==ORG and not vis(O,'#au'))
    O.goto(L['old']);O.wait_for_timeout(1500);ck('1) نفس الرابط مرة ثانية: «منتهٍ أو استُخدم» (لا شاشة استعادة كلمة المرور)',vis(O,'#au_emx') and not O.evaluate("!!$('au_rs')||!!$('au_rx')"))
    # الرابط الثاني (الجديد)
    O.goto(L['new']);O.wait_for_timeout(2500)
    ck('1) الرابط الثاني: «تم تغيير الإيميل ✓» بالإيميل الجديد',vis(O,'#au_emd') and 'تم تغيير الإيميل ✓' in txt(O,'#au_emd') and txt(O,'#au_emn')=='n86@x.com')
    ck('1) الخادم: الإيميل تغيّر',EMOF(OU)=='n86@x.com')
    ck('1) الجلسة والعرض والإيميل المحفوظ لشاشة الدخول ونسخة الأوفلاين تحدّثت، وطلب الانتظار مُسح',O.evaluate("SS.email=='n86@x.com'&&JSON.parse(localStorage.getItem('tj_sess')).email=='n86@x.com'&&localStorage.getItem('tj_em')=='n86@x.com'&&JSON.parse(localStorage.getItem('tj_me')).email=='n86@x.com'&&!localStorage.getItem('tj_emc')"))
    ck('1) لا مفتاح في العنوان ولا رابط في التخزين',O.evaluate("location.hash")=='' and 'type=email_change' not in O.evaluate("JSON.stringify(localStorage)") and 'refresh_token=' not in O.evaluate("JSON.stringify(localStorage)"))
    O.click('#au_emd button');O.wait_for_timeout(2500)
    ck('1) «متابعة» يفتح التطبيق، والقائمة تُظهر الإيميل الجديد',O.evaluate("SY.org")==ORG and O.evaluate("SY.email")=='n86@x.com' and (menu(O) or 'n86@x.com' in txt(O,'#m')))
    O.evaluate("$('m').style.display='none'")
    ck('1) كلمة المرور والدور وبيانات المنشأة لم تتغيّر',sql(f"select role from members where org_id='{ORG}' and user_id='{OU}'")=='owner' and sql(f"select pw from mock.pw where uid='{OU}'")=='Pass1234')
    O.evaluate("syOut(1)");O.wait_for_timeout(2500)
    ck('1) شاشة الدخول بعد الخروج مملوءة بالإيميل الجديد',O.evaluate("($('au_e')||{}).value")=='n86@x.com')
    login(O,'o86@x.com','Pass1234');ck('1) الإيميل القديم لا يدخل',vis(O,'#au') and 'غير صحيحة' in err(O))
    login(O,'n86@x.com','Pass1234');ck('1) الدخول بالإيميل الجديد ونفس كلمة المرور',O.evaluate("SY.org")==ORG)
    # منتهٍ
    mock('/mock/expire_emc?uid='+OU);O.evaluate("localStorage.removeItem('tj_emc_n')")
    emform(O,'m86@x.com','m86@x.com','Pass1234');L2=mock('/mock/last_emc?uid='+OU);mock('/mock/expire_emc?uid='+OU)
    O.goto(L2['new']);O.wait_for_timeout(1500);ck('1) رابط منتهي الصلاحية: رسالة واضحة والإيميل كما هو',vis(O,'#au_emx') and 'منتهٍ' in txt(O,'#au_emx') and EMOF(OU)=='n86@x.com')
    O.click('#au_emx button');O.wait_for_timeout(2500);ck('1) «متابعة» بعد الخطأ يرجع للتطبيق',O.evaluate("SY.org")==ORG)
    # الإلغاء
    O.evaluate("emOpen()");O.wait_for_timeout(150);ck('1) الطلب المعلّق ظاهر في النافذة',vis(O,'#em_pd'))
    O.click('#em_cx');O.wait_for_timeout(200);ck('1) الإلغاء يشرح أن الرابطين لا يُسحبان',vis(O,'#ok') and 'لا يمكن سحب' in txt(O,'#m'))
    okm(O);ck('1) بعد الإلغاء: لا «بانتظار التأكيد»',not O.evaluate("!!localStorage.getItem('tj_emc')") and not vis(O,'#em_pd'))
    O.evaluate("$('m').style.display='none'")
    # إيميل مستعمل لحساب آخر: نفس الرد بلا كشف
    mock('/mock/expire_emc?uid='+OU);emform(O,'d86@x.com','d86@x.com','Pass1234')
    ck('1) إيميل مستعمل لحساب آخر: نفس الرسالة حرفياً (لا كشف) ولا تغيير',txt(O,'#em_ok')==EMSENT and EMOF(OU)=='n86@x.com' and EMOF(UID('d86@x.com'))=='d86@x.com')
    O.evaluate("$('m').style.display='none';localStorage.removeItem('tj_emc')")
    # حد الطلبات: 3 في الساعة على الجهاز + 429 من الخادم
    mock('/mock/expire_emc?uid='+OU);emform(O,'q86@x.com','q86@x.com','Pass1234')
    ck('1) الطلب الثالث في الساعة يُقبل',txt(O,'#em_ok')==EMSENT)
    emform(O,'r86@x.com','r86@x.com','Pass1234');ck('1) الرابع في نفس الساعة مرفوض من الجهاز قبل أي طلب',err(O)=='طلبات كثيرة لتغيير الإيميل، حاول بعد ساعة')
    O.evaluate("localStorage.removeItem('tj_emc_n')");emform(O,'r86@x.com','r86@x.com','Pass1234')
    ck('1) رد الخادم 429 (أقل من دقيقة) رسالة واضحة',err(O)=='طلبات كثيرة، انتظر قليلاً ثم أعد المحاولة',err(O))
    O.evaluate("$('m').style.display='none'")
    # الاكتمال من جهاز آخر: الجهاز الذي طلب يكتشفه عند فتح القائمة
    mock('/mock/expire_emc?uid='+OU);O.evaluate("localStorage.removeItem('tj_emc_n')");emform(O,'s86@x.com','s86@x.com','Pass1234')
    L3=mock('/mock/last_emc?uid='+OU);O.evaluate("$('m').style.display='none'")
    xc,XP=newp(br);XP.goto(L3['old']);XP.wait_for_timeout(1200);XP.goto(L3['new']);XP.wait_for_timeout(2000)
    ck('1) فتح الرابطين على جهاز بلا جلسة: «تم تغيير الإيميل ✓» وزر الدخول، بلا دخول تلقائي',vis(XP,'#au_emd') and XP.evaluate("!SS&&!localStorage.getItem('tj_sess')") and XP.evaluate("localStorage.getItem('tj_em')")=='s86@x.com')
    XP.click('#au_emd button');XP.wait_for_timeout(600);ck('1) زر «الدخول» يفتح شاشة الدخول بالإيميل الجديد',XP.evaluate("($('au_e')||{}).value")=='s86@x.com');xc.close()
    menu(O);O.wait_for_timeout(1500);O.evaluate("$('m').style.display='none'")
    ck('1) الجهاز الأصلي يكتشف التغيير عند فتح القائمة ويحدّث العرض وtj_em',O.evaluate("SY.email")=='s86@x.com' and O.evaluate("localStorage.getItem('tj_em')")=='s86@x.com' and not O.evaluate("!!localStorage.getItem('tj_emc')"))
    # XSS في الإيميل المعروض
    mock('/mock/expire_emc?uid='+OU);O.evaluate("localStorage.removeItem('tj_emc_n')")
    XE='<img/src=x/onerror=window.__x=1>@x.com'
    O.evaluate("emOpen()");O.wait_for_timeout(150);O.fill('#em_1',XE);O.fill('#em_2',XE);O.fill('#em_p','Pass1234');O.click('#em_b');O.wait_for_timeout(1500)
    ck('1) XSS: الإيميل المعروض نص لا ينفّذ',O.evaluate("window.__x")is None and (not vis(O,'#em_pd') or XE.lower() in txt(O,'#em_pd')))
    O.evaluate("localStorage.setItem('tj_emc',JSON.stringify({uid:SY.uid,to:'<img src=x onerror=window.__x=2>@x.com',at:Date.now()}));emOpen()");O.wait_for_timeout(200)
    ck('1) XSS: «بانتظار التأكيد» من التخزين لا ينفّذ',O.evaluate("window.__x")is None and '<img' in txt(O,'#em_pd'))
    O.evaluate("$('m').style.display='none';localStorage.removeItem('tj_emc')")
    # روابط مزوّرة
    O.goto(URL+'#access_token=forged&refresh_token=x&expires_in=3600&type=email_change');O.wait_for_timeout(2000)
    ck('1) رابط email_change بمفتاح مزوّر: «منتهٍ أو استُخدم» والجلسة كما هي',vis(O,'#au_emx') and O.evaluate("SS&&SS.email")=='s86@x.com')
    O.goto(URL+'#message=%3Cimg%20src%3Dx%20onerror%3Dwindow.__x%3D3%3E');O.wait_for_timeout(1200)
    ck('1) #message مزوّر بنص HTML: النص لا يُعرض ولا ينفّذ',O.evaluate("window.__x")is None and '<img' not in txt(O,'#au'))
    O.click('#au button');O.wait_for_timeout(300)
    O.goto(URL);O.wait_for_timeout(2500)

    # ======================= (2) لوحة المنصة + tj-admin set_email =======================
    OE=EMOF(OU)
    PA.evaluate("go('plt')");PA.wait_for_timeout(1500)
    i=PA.evaluate("o=>PLT.orgs.findIndex(x=>x.org_id==o)",ORG);PA.evaluate(f"pltOrg({i})");PA.wait_for_timeout(1200)
    ck('2) لوحة المنصة: قائمة مالكي المنشأة بالإيميل والمؤسس',OE in txt(PA,'#po_ow') and 'المؤسس' in txt(PA,'#po_ow'))
    ck('2) XSS في اسم المالك داخل اللوحة لا ينفّذ',PA.evaluate("window.__x")is None and '<img' in txt(PA,'#po_ow'))
    PA.click('#po_e0');PA.wait_for_timeout(200)
    def pe(a,b):PA.fill('#pe_1',a);PA.fill('#pe_2',b);PA.click('#pe_b');PA.wait_for_timeout(400)
    pe('bad','bad');ck('2) صيغة غير صحيحة',txt(PA,'#pe_x')=='الإيميل الجديد غير صحيح')
    pe('t86@x.com','u86@x.com');ck('2) عدم التطابق',txt(PA,'#pe_x')=='الإيميلان غير متطابقين')
    pe(OE,OE);ck('2) نفس الإيميل الحالي',txt(PA,'#pe_x')=='هذا هو إيميله الحالي')
    pe('T86@x.com','t86@x.com');ck('2) تأكيد قبل التنفيذ',vis(PA,'#ok') and 't86@x.com' in txt(PA,'#m'))
    okm(PA);PA.wait_for_timeout(2500);MSG=txt(PA,'#pe_ok')
    ck('2) رسالة النجاح والإيميل تغيّر فوراً (بلا تأكيد)','تم تنفيذ الطلب' in MSG and EMOF(OU)=='t86@x.com',MSG)
    lg=sql(f"select action||'|'||coalesce(note,'') from sub_log where action like 'set_email%' order by at desc limit 1")
    ck('2) سجل sub_log: set_email بإيميلات مقنّعة (لا الإيميل الكامل)',lg.startswith('set_email|') and 't86@x.com' not in lg and OE not in lg and '*' in lg,lg)
    ck('2) كلمة المرور والدور كما هما',sql(f"select pw from mock.pw where uid='{OU}'")=='Pass1234' and sql(f"select role from members where org_id='{ORG}' and user_id='{OU}'")=='owner')
    lc,LP=newp(br);login(LP,'t86@x.com','Pass1234');ck('2) المالك يدخل بالإيميل الجديد ونفس كلمة المرور',LP.evaluate("SY.org")==ORG);lc.close()
    # الرد المحايد للمستعمل
    PA.click("#pe_res button");PA.wait_for_timeout(1200);PA.click('#po_e0');PA.wait_for_timeout(200);pe('d86@x.com','d86@x.com');okm(PA);PA.wait_for_timeout(2500)
    ck('2) إيميل مستعمل لحساب آخر: نفس الرسالة حرفياً ولا تغيير',txt(PA,'#pe_ok')==MSG and EMOF(OU)=='t86@x.com' and EMOF(UID('d86@x.com'))=='d86@x.com')
    ck('2) المحاولة على إيميل مستعمل تُسجَّل set_email_x مقنّعة',sql("select count(*) from sub_log where action='set_email_x' and note not like '%d86@x.com%'")=='1')
    # الرفض لغير مدير المنصة
    DU,CU,PAU=UID('d86@x.com'),UID('c86@x.com'),UID('pa86@x.com')
    for nm,P,tgt in(('المالك',O,DU),('الموظف',D,OU),('المحاسب',C,OU)):
        r=adm(P,{'action':'set_email','user':tgt,'email':'hack86@x.com'})
        ck(f'2) {nm}: set_email مرفوض 403 ولا تغيير',not r['ok'] and r.get('st')==403 and sql("select count(*) from auth.users where email='hack86@x.com'")=='0',r)
    r=adm(O,{'action':'set_email','user':OU,'email':'self86@x.com'});ck('2) المالك لا يغيّر حتى إيميله هو عبر الدالة (403)',not r['ok'] and r.get('st')==403 and EMOF(OU)=='t86@x.com',r)
    r=adm(O,{'action':'set_email','user':OU,'email':'x'},0);ck('2) بلا دخول: 401',r['ok'] and isinstance(r['j'],dict) and r['j'].get('ok') is False,r)
    st=O.evaluate("async()=>(await fetch(SBC.url+'/functions/v1/tj-admin',{method:'POST',headers:{apikey:SBC.key,'Content-Type':'application/json'},body:JSON.stringify({action:'set_email',user:'"+OU+"',email:'z86@x.com'})})).status")
    ck('2) بلا دخول: رمز 401 ولا تغيير',st==401 and EMOF(OU)=='t86@x.com',st)
    r=rpc(O,'plt_org_owners',{'o':ORG});ck('2) plt_org_owners للمالك مرفوضة (إيميلات المالكين لمدير المنصة فقط)',not r['ok'],r)
    r=rpc(D,'staff_email_check',{'caller':DU,'u':OU,'em':'z@x.com'});ck('2) staff_email_check لا يستدعيها مستخدم مباشرة',not r['ok'],r)
    # مدير منصة آخر
    P2=sql("insert into auth.users(email) values ('platform2@x.com') returning id").split('\n')[0];sql("select platform_grant('platform2@x.com')")
    r=adm(PA,{'action':'set_email','user':P2,'email':'p2new@x.com'});ck('2) لا يغيّر إيميل مدير منصة آخر',not r['ok'] and r.get('st')==403 and EMOF(P2)=='platform2@x.com',r)
    r=adm(PA,{'action':'set_email','user':OU,'email':'platform2@x.com'});ck('2) إيميل مدير منصة آخر كإيميل جديد: الرد المحايد ولا تغيير',r['ok'] and r['j'].get('msg')==MSG and EMOF(OU)=='t86@x.com',r)
    r=adm(PA,{'action':'set_email','user':OU,'email':'bad mail@x'});ck('2) الدالة ترفض الصيغة الخاطئة (400)',not r['ok'] and r.get('st')==400,r)
    r=adm(PA,{'action':'set_email','user':'not-a-uuid','email':'a@x.com'});ck('2) معرّف غير صحيح (400)',not r['ok'] and r.get('st')==400,r)
    # الحد بالساعة (20 لكل مدير منصة)
    n=int(sql(f"select count(*) from sub_log where by_user='{PAU}' and action like 'set_email%' and at>now()-interval '1 hour'") or 0)
    sql(f"insert into sub_log(by_user,action,note) select '{PAU}','set_email','x' from generate_series(1,{max(0,20-n)})")
    r=adm(PA,{'action':'set_email','user':OU,'email':'lim86@x.com'});ck('2) الحد: الطلب الحادي والعشرون في الساعة مرفوض برسالة',not r['ok'] and 'الحد' in (r.get('msg') or '') and EMOF(OU)=='t86@x.com',r)
    sql(f"update sub_log set at=now()-interval '2 hours' where by_user='{PAU}' and note='x'")
    r=adm(PA,{'action':'set_email','user':OU,'email':'n86@x.com'});ck('2) بعد مرور الساعة يُقبل',r['ok'] and EMOF(OU)=='n86@x.com',r)
    # لا نسخة من الإيميل في جداول التطبيق
    cols=sql("select string_agg(table_name||'.'||column_name,',') from information_schema.columns where table_schema='public' and column_name ilike '%mail%'")
    ck('2) لا عمود إيميل في جداول التطبيق (الإيميل في auth.users فقط)',cols in('',None) or all(c.split('.')[0] in('invites',) for c in cols.split(',')),cols)
    src=open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'index.html'),encoding='utf-8').read()
    ck('3) لا أسرار في الواجهة','sb_secret_' not in src and 'service_role' not in src)
    ck('3) VER = 86 أو أحدث',int(re.search(r"const VER='[^']*· (\d+)'",src).group(1))>=86)
    ck('3) بلا أخطاء صفحة',not ERR,ERR[:3])
    br.close()
F=[n for n,o in R if not o];print('RESULT',len(R)-len(F),'/',len(R),F)
