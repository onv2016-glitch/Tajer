"""v79: (1) إعادة ترتيب بلاطة «إنشاء فاتورة بيع»: فاتورة بيع مخزون (نموذج فقط) · سجل فواتير المخزون (القائمة بالبحث والفلاتر)
· فاتورة بيع مباشرة (النموذج وتحته سجل الفواتير المباشرة)؛ الروابط القديمة ilog/sls، الأدوار، الرجوع، البحث العام، الأرقام كما هي.
(2) كلمة المرور الجديدة بحروف وأرقام إنجليزية فقط في كل مسار (إنشاء الحساب، الاستعادة، التغيير/الإجباري، كلمة الموظف وإعادة تعيينها)،
والدخول بكلمة عربية قديمة ما زال يعمل.
(أ) بلا خادم · (ب) محاكي v74 + دالة الخادم (54407/tj12) ومحاكي v78 (54409/tj13)."""
import os,re,subprocess,json,urllib.request,urllib.parse
from playwright.sync_api import sync_playwright
PG=lambda db:['psql','-h',os.environ.get('PGHOST','/tmp/pg'),'-p',os.environ.get('PGPORT','54329'),'-U',os.environ.get('PGUSER','postgres'),'-d',db]
URL=os.environ.get('URL','http://127.0.0.1:8099/index.html')
SB14=os.environ.get('SB14','http://127.0.0.1:54407');SB15=os.environ.get('SB15','http://127.0.0.1:54409')
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOSRV=os.environ.get('T79_NOSRV')=='1'
KEY=re.search(r"key:'([^']+)'",open(os.path.join(ROOT,'index.html'),encoding='utf-8').read()).group(1)
def sql(q,db):
    r=subprocess.run([*PG(db),'-Atc',q],capture_output=True,text=True);return r.stdout.strip()+r.stderr.strip()
R=[];ERR=[]
def ck(n,ok,info=''):
    R.append((n,bool(ok)));print(('PASS ' if ok else 'FAIL ')+n,'' if ok else info)
def vis(p,s):return p.evaluate("s=>{const e=document.querySelector(s);return !!e&&getComputedStyle(e).display!='none'}",s)
def newp(br,sb='http://127.0.0.1:9',w=390,h=844):
    c=br.new_context(viewport={'width':w,'height':h},device_scale_factor=1);c.add_init_script(f"window.__SBURL='{sb}'");p=c.new_page();p.on('pageerror',lambda e:ERR.append(str(e)[:150]));p.on('dialog',lambda d:d.accept());return c,p
def au(p):return p.inner_text('#au') if vis(p,'#au') else ''
def tabs(p):return p.evaluate("[...document.querySelectorAll('#nav button:not(.nback)')].map(b=>b.innerText.trim())")
PWM='كلمة المرور بحروف وأرقام إنجليزية فقط (8 أحرف على الأقل)'
BAD=['كلمةسر1234','Pass١٢٣٤٥','Passwordé1','abcdefgh','12345678','Ab12']
SEED="""(()=>{const td=rToday(),T=Date.now();S.shops=['محل الأمانة','بقالة السلام'];S.offs=['مكتب النور'];S.items=[{n:'طماطم',p:0,b:''}];
S.stock.push({id:801,no:11,pi:5,d:td,t:T-9000,item:'طماطم',off:'مكتب النور',q:100,b:10,bt:T,x:0});
S.sales.push({id:901,inv:21,d:td,shop:'محل الأمانة',off:'مكتب النور',item:'طماطم',q:5,b:10,s:13,bt:T,src:'stock',bid:801,x:0});
S.sales.push({id:902,inv:22,d:td,shop:'بقالة السلام',off:'مكتب النور',item:'خيار',q:4,b:7,s:9.5,bt:T+1,x:0});
S.dr=[{id:950,shop:'محل الأمانة',L:[{item:'طماطم',q:1,bi:801,s:13,r:null}],cr:T,up:T}];S.n.i=23;S._rev=revNow();save();go('home')})()"""
ROLE="""([r,ex])=>{SY.on=true;SY.role=r;SY.org='00000000-0000-0000-0000-0000000000aa';SY.uid='u';SY.v70=1;SY.sub=ex?{kind:'y1',active:false,days:0}:null;SY.exp=ex?1:0;syRole();try{auHide()}catch(e){}}"""
with sync_playwright() as pw:
    br=pw.chromium.launch()
    # ================= (أ) 1) البنود الثلاثة =================
    c,p=newp(br);p.goto(URL);p.wait_for_timeout(400);p.evaluate("try{auHide()}catch(e){}");p.evaluate(SEED);p.wait_for_timeout(100)
    sub=p.evaluate("SC.find(s=>s.id=='inv').subs")
    ck('1) بنود البلاطة بالترتيب (v81: «إضافة فاتورة بيع» أولاً): إضافة فاتورة بيع · سجل فواتير المخزون · فاتورة بيع مباشرة',sub==[['sls','إضافة فاتورة بيع'],['slog','سجل فواتير المخزون'],['inv','فاتورة بيع مباشرة']],sub)
    p.click("button.tl >> text=إنشاء فاتورة بيع");p.wait_for_timeout(150)
    rows=p.evaluate("[...document.querySelectorAll('.hrow')].map(b=>b.dataset.k)")
    ck('1) v81: البلاطة تفتح قائمة صفوف بالبنود الثلاثة بالترتيب (بلا شريط تبويبات)',p.evaluate("tab")=='h_inv' and rows==['sls','slog','inv'] and tabs(p)==[],[p.evaluate("tab"),rows,tabs(p)])
    p.click('.hrow[data-k=sls]');p.wait_for_timeout(150)
    ck('1) صف «إضافة فاتورة بيع» يفتح النموذج مفتوحاً (كما v76)، والرجوع «→ إنشاء فاتورة بيع»',p.evaluate("tab")=='sls' and p.evaluate("SV.open")==1 and p.evaluate("!!$('svt')") and 'إنشاء فاتورة بيع' in p.inner_text('#nback'),p.inner_text('#nav'))
    ck('1) «فاتورة بيع مخزون»: نموذج فقط بلا قائمة الفواتير السابقة (لا بحث ولا فلاتر)',not p.evaluate("!!$('dq')") and not p.evaluate("!!$('dr')") and 'فاتورة 21' not in p.inner_text('#app'))
    ck('1) ...والمسودات باقية تحت النموذج، ورابط «سجل فواتير المخزون ›»','محل الأمانة' in p.inner_text('#app') and vis(p,'#sls_log'))
    p.evaluate("go('slog')");p.wait_for_timeout(200)
    ck('1) «سجل فواتير المخزون»: البحث والفلاتر وفواتير المخزون فقط',p.evaluate("tab")=='slog' and p.evaluate("!!$('dq')") and p.evaluate("document.querySelectorAll('.seg button').length")>=6 and '21' in p.inner_text('#dr') and '22' not in p.inner_text('#dr').replace('2026-12','').split('فاتورة')[0] and p.evaluate("FR.every(d=>d.stk)"),p.inner_text('#dr')[:200])
    t0=p.inner_text('#dr').split('\n')[0]
    ck('1) ...نفس العدد والإجمالي (1 فاتورة · 65)','1 فاتورة' in t0 and '65' in t0,t0)
    p.fill('#dq','بقالة');p.wait_for_timeout(120)
    ck('1) ...البحث يعمل (لا نتيجة لعميل الفاتورة المباشرة)','0 فاتورة' in p.inner_text('#dr'))
    p.fill('#dq','');p.wait_for_timeout(100);p.evaluate("fopen(0)");p.wait_for_timeout(120)
    ck('1) ...فتح الفاتورة يعطي أزرارها (PDF/واتساب/إلغاء)',vis(p,'#m') and 'PDF' in p.inner_text('#m'));p.evaluate("$('m').style.display='none'")
    ck('1) ...زر «＋ فاتورة بيع مخزون» ينقل للنموذج',vis(p,'#slog_new'));p.click('#slog_new');p.wait_for_timeout(150)
    ck('1) ...إلى «فاتورة بيع مخزون»',p.evaluate("tab")=='sls')
    p.evaluate("go('inv')");p.wait_for_timeout(200)
    ck('1) «فاتورة بيع مباشرة»: النموذج (العدد/الإجماليان) وتحته «سجل الفواتير المباشرة»',p.evaluate("tab")=='inv' and p.evaluate("!!$('q')&&!!$('tb')&&!!$('ts')") and p.inner_text('#ilg_h')=='سجل الفواتير المباشرة' and p.evaluate("$('ilg').getBoundingClientRect().top>$('q').getBoundingClientRect().top"))
    ck('1) ...السجل فيه الفواتير المباشرة فقط (22) بالبحث والفلاتر',p.evaluate("!!$('dq')") and '22' in p.inner_text('#dr') and p.evaluate("FR.every(d=>!d.stk)") and '1 فاتورة' in p.inner_text('#dr'),p.inner_text('#dr')[:150])
    ck('1) لا بند «سجل الفواتير» منفصل',not any('سجل الفواتير'==x for x in tabs(p)) and not any(x[0]=='ilog' for x in p.evaluate("SC.find(s=>s.id=='inv').subs")))
    p.evaluate("go('home')");p.wait_for_timeout(80);p.evaluate("go('ilog')");p.wait_for_timeout(150)
    ck('1) الرابط القديم go(ilog) ⇒ «فاتورة بيع مباشرة» (بسجلها)',p.evaluate("tab")=='inv' and p.evaluate("!!$('ilg')"))
    p.evaluate("go('sls')");p.wait_for_timeout(100);p.evaluate("go('slog')");p.wait_for_timeout(100);p.evaluate("bk()");p.wait_for_timeout(150)
    ck('1) زر الرجوع بين البنود يعيد الشاشة السابقة',p.evaluate("tab") in ('sls','home','inv'),p.evaluate("tab"))
    p.evaluate("S.ord.push({id:960,d:rToday(),shop:'بقالة السلام',st:'n',L:[{item:'طماطم',q:2}],bt:Date.now(),x:0});save();ordInv(960)");p.wait_for_timeout(200)
    if vis(p,'#m') and p.evaluate("!!$('ok')"):p.click('#ok');p.wait_for_timeout(150)
    ck('1) «تحويل إلى فاتورة بيع» من الطلبات يفتح «فاتورة بيع مخزون» معبّأة',p.evaluate("tab")=='sls' and p.evaluate("SV.L.length")==1)
    p.evaluate("go('fnd')");p.wait_for_timeout(100);p.fill('#fq','21');p.wait_for_timeout(200)
    ck('1) البحث العام ما زال يجد فاتورة المخزون',p.evaluate("FR.some(d=>d.k=='inv'&&d.n==21)"))
    tot=p.evaluate("[acc('shop','محل الأمانة','0','9').rem,acc('shop','بقالة السلام','0','9').rem,raData('0','9').pos]")
    ck('1) الأرصدة كما هي (65 و38)',round(tot[0],2)==65 and round(tot[1],2)==38,tot)
    doc=p.evaluate("invDoc(21,'shop','محل الأمانة').html")
    ck('1) PDF فاتورة المخزون كما هو (65)','65' in re.sub('<[^>]+>',' ',doc))
    bad=[]
    for w in (390,360):
        p.set_viewport_size({'width':w,'height':800})
        for v in ('sls','slog','inv'):
            p.evaluate(f"go('{v}')");p.wait_for_timeout(80)
            m=p.evaluate("(()=>{const n=$('nav');return{ov:n.scrollWidth-n.clientWidth,pg:document.documentElement.scrollWidth-innerWidth}})()")
            if m['ov']>1 or m['pg']>1:bad.append((w,v,m))
    ck('1) لا تجاوز أفقي (الصفحة وشريط البنود) على 390 و360',not bad,bad)
    c.close()
    # الأدوار
    for role,ex,exp_sub in (('owner',0,['sls','slog','inv']),('dallal',0,['sls','slog','inv']),('accountant',0,['slog','ilog']),('owner',1,['slog','ilog']),('dallal',1,['slog','ilog'])):
        c,p=newp(br);p.goto(URL);p.wait_for_timeout(300);p.evaluate("try{auHide()}catch(e){}");p.evaluate(SEED);p.evaluate(ROLE,[role,ex]);p.wait_for_timeout(100)
        sb=p.evaluate("(SC.find(s=>s.id=='inv')||{subs:[]}).subs.map(x=>x[0])");nm=role+('_exp' if ex else '')
        ck(f'1) {nm}: البنود {exp_sub}',sb==exp_sub,sb)
        if 'ilog' in exp_sub:
            p.click("button.tl >> text=إنشاء فاتورة بيع");p.wait_for_timeout(150)
            rows=p.evaluate("[...document.querySelectorAll('.hrow')].map(b=>b.dataset.k)")
            ck(f'1) {nm} (عرض فقط): البلاطة تفتح قائمة بالسجلين فقط بلا «إضافة فاتورة بيع»',p.evaluate("tab")=='h_inv' and rows==['slog','ilog'] and 'إضافة' not in p.inner_text('.hub'),rows)
            p.click('.hrow[data-k=slog]');p.wait_for_timeout(150)
            ck(f'1) {nm}: «سجل فواتير المخزون» ولا نموذج إنشاء',p.evaluate("tab")=='slog' and not p.evaluate("!!$('svt')") and not p.evaluate("!!$('slog_new')"))
            p.evaluate("go('sls')");p.wait_for_timeout(100)
            ck(f'1) {nm}: الرابط القديم go(sls) ⇒ «سجل فواتير المخزون»',p.evaluate("tab")=='slog')
            p.evaluate("go('ilog')");p.wait_for_timeout(120)
            ck(f'1) {nm}: «الفواتير المباشرة» للعرض بسجلها',p.evaluate("tab")=='ilog' and '22' in p.inner_text('#dr') and not p.evaluate("!!$('q')") and tabs(p)==[] and 'الفواتير المباشرة' in p.inner_text('#hd'),p.inner_text('#hd'))
            p.evaluate("go('inv')");p.wait_for_timeout(80)
            ck(f'1) {nm}: «فاتورة بيع مباشرة» (الإنشاء) غير متاحة',p.evaluate("tab")!='inv')
            for w in (390,360):
                p.set_viewport_size({'width':w,'height':800});p.evaluate("go('slog')");p.wait_for_timeout(60)
                ok=p.evaluate("(()=>{const n=$('nav');return n.scrollWidth-n.clientWidth<=1&&document.documentElement.scrollWidth<=innerWidth+1})()")
                if not ok:ck(f'1) {nm}: تجاوز على {w}',False)
        c.close()
    # ================= (أ) 2) قاعدة كلمة المرور =================
    c,p=newp(br);p.goto(URL);p.wait_for_timeout(300)
    res=p.evaluate("b=>b.map(x=>pwBad(x))",BAD)
    ck('2) pwBad يرفض: عربي، أرقام هندية، حرف غير ASCII، بلا رقم، بلا حرف، قصيرة',all(res),list(zip(BAD,res)))
    ok=p.evaluate("['Pass1234','abc12345','Ab1!xyz9','My pass 2026'].map(x=>pwBad(x))")
    ck('2) pwBad يقبل: حروف وأرقام إنجليزية (ورموز ASCII)',not any(ok),ok)
    p.click("text=حساب جديد");p.wait_for_timeout(100)
    ck('2) إنشاء الحساب: الشرح تحت الخانة يطابق القاعدة','حروف وأرقام إنجليزية فقط، 8 أحرف على الأقل' in au(p))
    for pwx in ('كلمةسر1234','Pass١٢٣٤٥'):
        p.fill('#au_e','x@x.com');p.fill('#au_p',pwx);p.click('#au_b');p.wait_for_timeout(200)
        ck(f'2) إنشاء الحساب يرفض «{pwx}» برسالة القاعدة (قبل أي طلب)',p.inner_text('#aue')==PWM,p.inner_text('#aue'))
    p.evaluate("auLogin('in')");p.wait_for_timeout(80)
    ck('2) الدخول: لا شرح ولا قاعدة على الخانة','إنجليزية' not in au(p))
    p.evaluate("auPw(1)");p.wait_for_timeout(100)
    ck('2) تغيير كلمة المرور (الإجباري/الإعدادات): الشرح يطابق القاعدة','حروف وأرقام إنجليزية فقط' in au(p))
    p.fill('#pw_1','كلمةسر1234');p.fill('#pw_2','كلمةسر1234');p.click('#pw_b');p.wait_for_timeout(150)
    ck('2) ...ويرفض العربية برسالة القاعدة',p.inner_text('#aue')==PWM)
    p.evaluate("pwOpen()");p.wait_for_timeout(100)
    ck('2) تغيير الكلمة من الإعدادات: نفس الشرح','حروف وأرقام إنجليزية فقط' in p.inner_text('#m'))
    p.evaluate("$('m').style.display='none';RCV={access:'x',exp:Date.now()+9e5};auReset()");p.wait_for_timeout(100)
    ck('2) الاستعادة: الشرح يطابق القاعدة','حروف وأرقام إنجليزية فقط' in au(p))
    p.fill('#rs_1','Pass١٢٣٤٥');p.fill('#rs_2','Pass١٢٣٤٥');p.click('#rs_b');p.wait_for_timeout(150)
    ck('2) ...ويرفض الأرقام الهندية',p.inner_text('#aue')==PWM)
    c.close()
    # ================= (ب) على الخادم =================
    if not NOSRV:
        # الدخول بكلمة عربية قديمة + الاستعادة (خادم v78)
        sql("truncate orgs, auth.users, mock.pw, sub_codes, sub_log, invites, pw_temp, platform_admins cascade",'tj13')
        uid=sql("insert into auth.users(email,encrypted_password) values ('old79@x.com','x') returning id",'tj13').split('\n')[0]
        sql(f"insert into mock.pw(uid,pw) values ('{uid}','كلمة١٢٣٤')",'tj13')
        c,p=newp(br,SB15);p.goto(URL);p.wait_for_timeout(400);p.fill('#au_e','old79@x.com');p.fill('#au_p','كلمة١٢٣٤');p.click('#au_b');p.wait_for_timeout(1800)
        ck('(ب) حساب بكلمة عربية قديمة ما زال يدخل',('حسابك غير مرتبط بمنشأة' in au(p)) or not vis(p,'#au'),au(p)[:120])
        c.close()
        c,p=newp(br,SB15);p.goto(URL);p.wait_for_timeout(400);p.click("text=حساب جديد");p.fill('#au_e','new79@x.com');p.fill('#au_p','كلمةسر1234');p.click('#au_b');p.wait_for_timeout(600)
        ck('(ب) إنشاء حساب بكلمة عربية: يُرفض ولا يُنشأ حساب',p.inner_text('#aue')==PWM and sql("select count(*) from auth.users where email='new79@x.com'",'tj13')=='0')
        p.fill('#au_p','Pass2026');p.click('#au_b');p.wait_for_timeout(1500)
        ck('(ب) ...وبكلمة إنجليزية يُنشأ',sql("select count(*) from auth.users where email='new79@x.com'",'tj13')=='1' and 'حسابك غير مرتبط بمنشأة' in au(p),au(p)[:100])
        c.close()
        c,p=newp(br,SB15);p.goto(URL);p.wait_for_timeout(400);p.evaluate("localStorage.removeItem('tj_rcv_t')");p.click('#au_fg');p.fill('#rc_e','old79@x.com');p.click('#rc_b');p.wait_for_timeout(900)
        lk=json.loads(urllib.request.urlopen(urllib.request.Request(SB15+'/mock/last_recover?email=old79@x.com',headers={'apikey':KEY})).read())['link']
        p.goto(lk);p.wait_for_timeout(900)
        p.fill('#rs_1','جديدة١٢٣٤٥');p.fill('#rs_2','جديدة١٢٣٤٥');p.click('#rs_b');p.wait_for_timeout(300)
        ck('(ب) الاستعادة: كلمة عربية تُرفض ولا يتغيّر شيء',p.inner_text('#aue')==PWM and sql(f"select pw from mock.pw where uid='{uid}'",'tj13')=='كلمة١٢٣٤')
        p.fill('#rs_1','Fresh2026');p.fill('#rs_2','Fresh2026');p.click('#rs_b');p.wait_for_timeout(1500)
        ck('(ب) ...وإنجليزية تُقبل',sql(f"select pw from mock.pw where uid='{uid}'",'tj13')=='Fresh2026' and 'تم تغيير كلمة المرور' in au(p))
        c.close()
        # الموظف: الإضافة وإعادة التعيين والتغيير الإجباري (خادم v74 + دالة الخادم)
        sql("truncate orgs, auth.users, mock.pw, sub_codes, sub_log, invites, pw_temp cascade",'tj12')
        sql("insert into sub_codes(hash,hint,kind) values (code_hash('TJ-SEVN-7979-7979'),'7979','y1')",'tj12')
        c,O=newp(br,SB14);O.goto(URL);O.wait_for_timeout(400);O.click("text=حساب جديد");O.fill('#au_e','o79@x.com');O.fill('#au_p','Owner2026');O.click('#au_b');O.wait_for_timeout(1300)
        O.fill('#og_n','منشأة 79');O.fill('#og_w','غيث');O.fill('#og_c','TJ-SEVN-7979-7979');O.click('#og_b');O.wait_for_timeout(2600)
        O.evaluate("go('sus')");O.wait_for_timeout(800)
        ck('(ب) شاشة المستخدمين: شرح كلمة الموظف يطابق القاعدة','حروف وأرقام إنجليزية فقط' in O.inner_text('#app'))
        O.fill('#us_e','e79@x.com');O.fill('#us_n','موظف');O.select_option('#us_r','dallal');O.fill('#us_p','موظف١٢٣٤٥');O.click('#us_b');O.wait_for_timeout(1200)
        ck('(ب) كلمة موظف عربية تُرفض قبل الإرسال ولا يُنشأ حساب',O.inner_text('#us_x')==PWM and sql("select count(*) from auth.users where email='e79@x.com'",'tj12')=='0',O.inner_text('#us_x'))
        O.fill('#us_p','Temp2026x');O.click('#us_b');O.wait_for_timeout(2000)
        ck('(ب) ...وإنجليزية تُقبل ويُنشأ الحساب',sql("select count(*) from auth.users where email='e79@x.com'",'tj12')=='1',O.inner_text('#app')[:150])
        # الموظف الجديد «بانتظار القبول» (كل إضافة = دعوة، v70): إعادة التعيين من قائمة الدعوات
        i=-1;inv=0
        for _ in range(20):
            i=O.evaluate("(SY.mem||[]).findIndex(m=>m.email=='e79@x.com')")
            if i>=0:break
            i=O.evaluate("(SY.invs||[]).findIndex(m=>m.email=='e79@x.com')")
            if i>=0:inv=1;break
            O.evaluate("try{syUsersLoad()}catch(e){}");O.wait_for_timeout(500)
        O.evaluate(f"syPwReset({i},{inv})");O.wait_for_timeout(300)
        ck('(ب) إعادة تعيين كلمة الموظف: الشرح يطابق القاعدة','حروف وأرقام إنجليزية فقط' in O.inner_text('#m'))
        O.fill('#rp_p','موقتة١٢٣٤٥');O.click('#rp_b');O.wait_for_timeout(600)
        ck('(ب) ...وكلمة عربية تُرفض',O.inner_text('#rp_x')==PWM)
        O.fill('#rp_p','Reset2026x');O.click('#rp_b');O.wait_for_timeout(1800)
        ck('(ب) ...وإنجليزية تُقبل',vis(O,'#rp_ok'),O.inner_text('#m')[:150])
        c.close()
        c,E=newp(br,SB14);E.goto(URL);E.wait_for_timeout(400);E.fill('#au_e','e79@x.com');E.fill('#au_p','Reset2026x');E.click('#au_b');E.wait_for_timeout(2500)
        ck('(ب) الموظف يدخل بالكلمة المؤقتة ⇒ تغيير إجباري',vis(E,'#pw_1'),au(E)[:120])
        E.fill('#pw_1','عربية1234x');E.fill('#pw_2','عربية1234x');E.click('#pw_b');E.wait_for_timeout(400)
        ck('(ب) التغيير الإجباري يرفض العربية',E.inner_text('#aue')==PWM and vis(E,'#pw_1'))
        E.fill('#pw_1','Mine2026x');E.fill('#pw_2','Mine2026x');E.click('#pw_b');E.wait_for_timeout(3000)
        ck('(ب) ...ويقبل الإنجليزية (ثم الدعوة كما في v70)',not vis(E,'#pw_1') and ('قبول' in au(E) or not vis(E,'#au')),au(E)[:120])
        if E.evaluate("!![...document.querySelectorAll('#au button')].find(b=>b.innerText.trim()=='قبول')"):E.click("#au button:text-is('قبول')");E.wait_for_timeout(3500)
        ck('(ب) ...ويدخل موظفاً',not vis(E,'#au') and E.evaluate("SY.role")=='dallal',au(E)[:120])
        c.close()
    src=open(os.path.join(ROOT,'index.html'),encoding='utf-8').read();sw=open(os.path.join(ROOT,'sw.js'),encoding='utf-8').read()
    swv=int(re.search(r"const V='tajer-v(\d+)'",sw).group(1));vv=float(re.search(r"const VER='[^']*· (\d+(?:\.\d+)?)'",src).group(1))
    ck('VER للإصدار 79 أو أحدث وكاش v17 أو أحدث (الدقيق في اختبار الإصدار الأحدث)',vv>=79 and swv>=17,vv)
    ck('لا يبقى نص الشرح القديم «فيها أرقام وحروف»','فيها أرقام وحروف' not in src and 'وفيها أرقام وحروف' not in src)
    ck('لا أخطاء صفحة',not ERR,ERR)
    br.close()
print('RESULT',sum(1 for _,o in R if o),'/',len(R),[n for n,o in R if not o])
