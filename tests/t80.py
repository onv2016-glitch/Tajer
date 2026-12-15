"""v80 (واجهة فقط، بلا خادم): نص الاشتراك (6 شهور)، تحذير التوزيع الثابت في الطلبات، «تواصل معنا» ورسالته، 6 أصناف + «كل الأصناف»
في الشراء والبيع، ترتيب الخانات (الصنف ← العدد ← السعر ← الإجمالي)، خانة المورد المخفية، انتقال المؤشر للعدد، تذكير النسخة
الاحتياطية (ظهوره/إخفاؤه/«لاحقاً»/الأدوار)، وبلا تمرير أفقي على 360 و390."""
import os,re,json,urllib.parse
from playwright.sync_api import sync_playwright
URL=os.environ.get('URL','http://127.0.0.1:8099/index.html')
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R=[];ERR=[]
def ck(n,ok,info=''):
    R.append((n,bool(ok)));print(('PASS ' if ok else 'FAIL ')+n,'' if ok else info)
def vis(p,s):return p.evaluate("s=>{const e=document.querySelector(s);return !!e&&getComputedStyle(e).display!='none'&&!!e.offsetParent}",s)
def top(p,s):return p.evaluate("s=>{const e=document.querySelector(s);return e?Math.round(e.getBoundingClientRect().top):-1}",s)
def right(p,s):return p.evaluate("s=>{const e=document.querySelector(s);return e?Math.round(e.getBoundingClientRect().right):-1}",s)
def newp(br,w=390,h=844):
    c=br.new_context(viewport={'width':w,'height':h},device_scale_factor=1);c.add_init_script("window.__SBURL='http://127.0.0.1:9'");p=c.new_page();p.on('pageerror',lambda e:ERR.append(str(e)[:150]));p.on('dialog',lambda d:d.accept())
    p.goto(URL);p.wait_for_timeout(400);p.evaluate("try{auHide()}catch(e){}");return c,p
ITEMS=['طماطم','خيار','بصل','بطاطس','جزر','كوسا','فلفل','باذنجان','ليمون','خس','بقدونس','نعناع']
SEED="""(()=>{const td=rToday(),T=Date.now();S.offs=['مكتب النور','مزرعة الخير'];S.shops=['محل الأمانة','بقالة السلام'];
const its="""+json.dumps(ITEMS,ensure_ascii=False)+""";S.items=its.map(n=>({n,p:0,b:''}));S.sp=2;
its.forEach((n,i)=>S.stock.push({id:8000+i,no:300+i,pi:80,d:td,t:T-100000+i,item:n,off:'مكتب النور',q:100,b:5+i,bt:T-100000+i,x:0}));
S.sd={d:td,t:td,tm:'',off:'مكتب النور',lines:[],ids:[],P:{}};S._rev=revNow();save();go('home')})()"""
ROLE="""([r,ex])=>{SY.on=true;SY.role=r;SY.org='3f2a9c1b-7777-4444-8888-000000000abc';SY.orgName='مؤسسة النور';SY.uid='u';SY.v70=1;SY.email='o@x.com';SY.sub=ex?{kind:'y1',active:false,days:0}:{kind:'m3',active:true,days:40,ends:new Date(Date.now()+40*864e5).toISOString()};SY.exp=ex?1:0;syRole();try{auHide()}catch(e){}}"""
with sync_playwright() as pw:
    br=pw.chromium.launch()
    src=open(os.path.join(ROOT,'index.html'),encoding='utf-8').read()
    # ============ 1) نص الاشتراك ============
    ck('1) «أدخل كود 3 شهور أو 6 شهور أو سنة» في شاشة الاشتراك (المصدر)','أدخل كود 3 شهور أو 6 شهور أو سنة' in src and 'أدخل كود 3 شهور أو سنة' not in src)
    bad=[]
    for root,_,fs in os.walk(ROOT):
        if '/.git' in root or '/node_modules' in root:continue
        for fn in fs:
            if fn.endswith(('.html','.md','.js','.ts')) and fn!='WORKLOG.md' and not fn.endswith('.reference.js'):  # السجل ونسخ الكود المرجعية لإصدارات قديمة (v69–v71) تبقى تاريخاً كما هي
                t=open(os.path.join(root,fn),encoding='utf-8',errors='ignore').read()
                for m in re.finditer(r'3 شهور[^\n]{0,20}سنة',t):
                    if '6 شهور' not in m.group(0):bad.append((fn,m.group(0)))
    ck('1) لا نص «3 شهور … سنة» بلا «6 شهور» في الصفحة والوثائق',not bad,bad)
    c,p=newp(br);p.evaluate(SEED);p.evaluate(ROLE,['owner',0]);p.evaluate("go('ssub')");p.wait_for_timeout(200)
    ck('1) الشاشة نفسها تعرض النص الجديد','أدخل كود 3 شهور أو 6 شهور أو سنة' in p.inner_text('#app'),p.inner_text('#app')[:200])
    # ============ 3) تواصل معنا ============
    p.evaluate("go('h_set')");p.wait_for_timeout(150)
    ck('3) زر «تواصل معنا» في الإعدادات',vis(p,'#ct_wa') and 'تواصل معنا' in p.inner_text('#ct_wa'))
    href=p.get_attribute('#ct_wa','href');tg=p.get_attribute('#ct_wa','target');rel=p.get_attribute('#ct_wa','rel')
    ck('3) يفتح wa.me/966508436562 في نافذة جديدة (noopener)',href.startswith('https://wa.me/966508436562?text=') and tg=='_blank' and 'noopener' in rel,[href[:60],tg,rel])
    msg=urllib.parse.unquote(href.split('text=',1)[1]);ver=p.evaluate("VER")
    ck('3) الرسالة الجاهزة: النسخة واسم المنشأة وأول 8 أحرف من معرّفها',ver in msg and 'مؤسسة النور' in msg and '3f2a9c1b' in msg and '3f2a9c1b-7777' not in msg,msg)
    ck('3) بلا إيميل ولا توكن ولا مفتاح','@' not in msg and 'o@x.com' not in href and 'sb_' not in href and 'eyJ' not in href and 'token' not in msg.lower())
    ck('3) سطر «النسخة: … · المنشأة: …» مع زر نسخ',p.inner_text('#ct_i').startswith('النسخة: '+ver+' · المنشأة: مؤسسة النور') and vis(p,'#ct_cp'),p.inner_text('#ct_i'))
    c.context.grant_permissions(['clipboard-read','clipboard-write']) if hasattr(c,'context') else None
    p.click('#ct_cp');p.wait_for_timeout(200)
    ck('3) زر النسخ يعمل (رسالة «تم النسخ» أو نسخ يدوي)',('تم النسخ' in p.evaluate("$('t').textContent")) or ('انسخ يدوياً' in p.evaluate("$('t').textContent")),p.evaluate("$('t').textContent"))
    c.close()
    c,p=newp(br);p.evaluate("go('h_set')");p.wait_for_timeout(100)
    ck('3) بدون حساب: الرسالة تعمل بلا معرّف (—)',vis(p,'#ct_wa') and 'رقم المنشأة: —' in urllib.parse.unquote(p.get_attribute('#ct_wa','href')))
    c.close()
    # ============ 2) تحذير التوزيع الثابت ============
    c,p=newp(br)
    p.evaluate("""(()=>{S.shops=['ع1','ع2','ع3','ع4'];S.ord=[];[1,2,3,4].forEach(i=>S.ord.push({id:100+i,d:rToday(),shop:'ع'+i,st:'n',L:[{item:'طماطم',q:100}],bt:Date.now()+i,x:0}));
     S.ord.push({id:200,k:'tot',item:'طماطم',at:380,up:1,d:rToday(),bt:1,x:0});[101,102,103].forEach(id=>S.ord.find(o=>o.id==id).L[0].a=100);S._rev=revNow();save();go('ord')})()""");p.wait_for_timeout(150)
    p.fill('#oa_104_0','90');p.dispatch_event('#oa_104_0','change');p.wait_for_timeout(2500)
    msg=p.inner_text('#os_104_0')
    ck('2) تجاوز الإجمالي: رسالة حمراء تحت الخانة تبقى بعد الخروج منها (2.5 ث)',msg.startswith('يتجاوز المتوفر الإجمالي بـ 10') and p.evaluate("!!document.querySelector('#os_104_0 .neg')") and vis(p,'#os_104_0'),msg)
    ck('2) ...ولا تنبيه سريع، والرقم غير محفوظ (لا قصّ صامت)',not vis(p,'#t') and p.evaluate("ordHasA(S.ord.find(o=>o.id==104).L[0])")==False and p.input_value('#oa_104_0')=='90')
    p.fill('#oa_104_0','80');p.wait_for_timeout(100)
    ck('2) التصحيح ⇒ تختفي الرسالة وحدها ويُحفظ',not p.evaluate("!!document.querySelector('#os_104_0 .ovw')") and p.evaluate("S.ord.find(o=>o.id==104).L[0].a")==80 and 'باقي 20' in p.inner_text('#os_104_0'))
    p.evaluate("go('ordt')");p.wait_for_timeout(100);i=p.evaluate("ORDTI.indexOf('طماطم')")
    p.fill(f'#ot_{i}','300');p.dispatch_event(f'#ot_{i}','change');p.wait_for_timeout(2000)
    ck('2) خانة الإجمالي: تخفيضه تحت الموزَّع ⇒ رسالة حمراء ثابتة تحتها',('خفّض توزيع العملاء أولاً' in p.inner_text(f'#ot_w{i}')) and p.evaluate("ordAT('طماطم')")==380)
    p.fill(f'#ot_{i}','390');p.wait_for_timeout(100)
    ck('2) ...والتصحيح يخفيها ويحفظ',p.evaluate("ordAT('طماطم')")==390 and 'باقي للتوزيع 10' in p.inner_text(f'#ot_w{i}'))
    c.close()
    # ============ 4) الشراء: 6 أصناف، الترتيب، المورد، المؤشر ============
    for w in (390,360):
        c,p=newp(br,w);p.evaluate(SEED);p.evaluate("go('sti')");p.wait_for_timeout(150)
        nv=p.evaluate("[...document.querySelectorAll('#st_ig .icard')].filter(e=>e.offsetParent).length");na=p.evaluate("document.querySelectorAll('#st_ig .icard').length")
        ck(f'4) [{w}] «اضغط الصنف»: 6 ظاهرة (صفّان) من {na}، و«كل الأصناف ▾»',nv==6 and na==12 and p.inner_text('#st_igm')=='كل الأصناف ▾',[nv,na])
        ords=p.evaluate("[...document.querySelectorAll('#st_ig .icard b')].map(b=>b.textContent)");tops=p.evaluate("[...document.querySelectorAll('#st_ig .icard')].filter(e=>e.offsetParent).map(e=>Math.round(e.getBoundingClientRect().top))")
        ck(f'4) [{w}] الستة الظاهرة = أول ستة من topItems وفي صفّين',ords[:6]==p.evaluate("STIC.slice(0,6)") and len(set(tops))==2,tops)
        p.click('#st_igm');p.wait_for_timeout(80)
        ck(f'4) [{w}] «كل الأصناف» يفتح الباقي (12) ويصير «▴ أقل»',p.evaluate("[...document.querySelectorAll('#st_ig .icard')].filter(e=>e.offsetParent).length")==12 and p.inner_text('#st_igm')=='▴ أقل')
        p.click('#st_igm');p.wait_for_timeout(80)
        ck(f'4) [{w}] «▴ أقل» يطويها',p.evaluate("[...document.querySelectorAll('#st_ig .icard')].filter(e=>e.offsetParent).length")==6)
        ck(f'4) [{w}] الترتيب: الصنف (بعرض كامل) ثم العدد والسعر والإجمالي في سطر واحد',top(p,'#item')<top(p,'#q') and top(p,'#q')==top(p,'#b')==top(p,'#tt') and right(p,'#q')>right(p,'#b')>right(p,'#tt') and p.evaluate("$('item').getBoundingClientRect().width")>p.evaluate("$('q').getBoundingClientRect().width")*2.2,[top(p,'#item'),top(p,'#q'),top(p,'#b'),top(p,'#tt')])
        ck(f'4) [{w}] خانة المورد مخفية والمورد = مورد الفاتورة، وزر «مورد مختلف لهذا الصنف»',not vis(p,'#off') and vis(p,'#st_ofb') and p.inner_text('#st_ofn')=='مكتب النور' and p.input_value('#off')=='مكتب النور')
        ck(f'4) [{w}] لا تمرير أفقي',p.evaluate("document.documentElement.scrollWidth<=innerWidth+1"))
        c.close()
    c,p=newp(br);p.evaluate(SEED);p.evaluate("go('sti')");p.wait_for_timeout(150)
    p.evaluate("stPickI(0)");p.wait_for_timeout(80)
    ck('4) اختيار صنف من الأزرار ⇒ المؤشر في العدد',p.evaluate("document.activeElement.id")=='q')
    p.fill('#item','');p.click('#item');p.keyboard.type('خي');p.wait_for_timeout(150);p.evaluate("sgPick(SGL.indexOf('خيار'))");p.wait_for_timeout(80)
    ck('4) اختيار صنف من الاقتراحات ⇒ المؤشر في العدد',p.evaluate("document.activeElement.id")=='q' and p.input_value('#item')=='خيار')
    p.fill('#q','5');p.fill('#b','6');p.click('#sd_add');p.wait_for_timeout(250)
    b=p.evaluate("S.stock[S.stock.length-1]")
    ck('4) السطر يُضاف بمورد الفاتورة (المورد المخفي)',b['item']=='خيار' and b['off']=='مكتب النور' and b['q']==5)
    p.click('#st_ofb');p.wait_for_timeout(80)
    ck('4) «مورد مختلف لهذا الصنف» يُظهر الخانة فارغة والمؤشر فيها',vis(p,'#off') and p.input_value('#off')=='' and p.evaluate("document.activeElement.id")=='off')
    p.evaluate("stPickI(1)");p.fill('#q','3');p.fill('#b','4');p.fill('#off','مزرعة الخير');p.dispatch_event('#off','change');p.click('#sd_add');p.wait_for_timeout(250);p.evaluate("$('m').style.display='none'")
    b2=p.evaluate("S.stock[S.stock.length-1]")
    ck('4) السطر بمورد مختلف يُحفظ بمورده، ومورد الفاتورة الافتراضي يبقى كما هو',b2['off']=='مزرعة الخير' and p.evaluate("S.sd.off")=='مكتب النور' and not vis(p,'#off') and p.inner_text('#st_ofn')=='مكتب النور',[b2['off'],p.evaluate("S.sd.off")])
    p.evaluate(f"editS({b2['id']})");p.wait_for_timeout(120)
    ck('4) تعديل سطر بمورد مختلف ⇒ خانة المورد ظاهرة مفتوحة',vis(p,'#ed_o') and p.input_value('#ed_o')=='مزرعة الخير')
    p.evaluate("$('m').style.display='none'");p.evaluate(f"editS({b['id']})");p.wait_for_timeout(120)
    ck('4) تعديل سطر بمورد الفاتورة ⇒ الخانة مخفية وزر «مورد مختلف لهذا الصنف»',not vis(p,'#ed_o') and vis(p,'#ed_ofb'))
    p.click('#ed_ofb');p.wait_for_timeout(60)
    ck('4) ...والضغط يظهرها',vis(p,'#ed_o'))
    p.evaluate("$('m').style.display='none'")
    p.evaluate("S.sd.off='';save();render()");p.wait_for_timeout(100)
    ck('4) بلا مورد للفاتورة بعد ⇒ الخانة ظاهرة',vis(p,'#off'))
    p.evaluate("go('sti')");p.fill('#q','');p.fill('#b','')
    ck('4) «لم يصل» كما هو (placeholder)',p.get_attribute('#q','placeholder')=='لم يصل' and p.get_attribute('#b','placeholder')=='لم يصل')
    c.close()
    # ============ 5) البيع ============
    for w in (390,360):
        c,p=newp(br,w);p.evaluate(SEED);p.evaluate("svGo('sls')");p.wait_for_timeout(150)
        nv=p.evaluate("[...document.querySelectorAll('#sv_ig .icard')].filter(e=>e.offsetParent).length")
        ck(f'5) [{w}] فاتورة بيع مخزون: 6 أصناف ظاهرة و«كل الأصناف ▾»',nv==6 and p.inner_text('#sv_igm')=='كل الأصناف ▾',nv)
        p.click('#sv_igm');p.wait_for_timeout(60)
        ck(f'5) [{w}] ...يفتح 12 و«▴ أقل»',p.evaluate("[...document.querySelectorAll('#sv_ig .icard')].filter(e=>e.offsetParent).length")==12 and p.inner_text('#sv_igm')=='▴ أقل')
        p.click('#sv_igm');p.wait_for_timeout(60);p.evaluate("svPickI(0)");p.wait_for_timeout(120)
        ck(f'5) [{w}] اختيار الصنف ⇒ المؤشر في العدد',p.evaluate("document.activeElement.id")=='svq')
        ck(f'5) [{w}] الترتيب: الصنف (بالأعلى) ثم العدد ثم السعر ثم الإجمالي في سطر واحد',top(p,'#sv_ig')<top(p,'#svq') and top(p,'#svq')==top(p,'#svp')==top(p,'#svtot') and right(p,'#svq')>right(p,'#svp')>right(p,'#svtot'),[top(p,'#svq'),top(p,'#svp'),top(p,'#svtot')])
        ck(f'5) [{w}] لا تمرير أفقي',p.evaluate("document.documentElement.scrollWidth<=innerWidth+1"))
        p.evaluate("svPickI(7)");p.wait_for_timeout(100)
        ck(f'5) [{w}] صنف من «كل الأصناف» يبقى ظاهراً مختاراً',p.evaluate("[...document.querySelectorAll('#sv_ig .icard.on')].filter(e=>e.offsetParent).length")==1)
        p.evaluate("go('inv')");p.wait_for_timeout(120)
        ck(f'5) [{w}] فاتورة بيع مباشرة: الصنف أولاً ثم العدد والسعر والإجمالي في سطر',top(p,'#item')<top(p,'#q') and top(p,'#q')==top(p,'#b')==top(p,'#tb') and right(p,'#q')>right(p,'#b')>right(p,'#tb'))
        p.click('#item');p.keyboard.type('طما');p.wait_for_timeout(150);p.evaluate("sgPick(0)");p.wait_for_timeout(80)
        ck(f'5) [{w}] المباشرة: اختيار الصنف من الاقتراحات ⇒ المؤشر في العدد',p.evaluate("document.activeElement.id")=='q')
        ck(f'5) [{w}] المباشرة: لا تمرير أفقي',p.evaluate("document.documentElement.scrollWidth<=innerWidth+1"))
        c.close()
    # الحساب كما هو في المباشرة والبيع (v75/v77)
    c,p=newp(br);p.evaluate(SEED);p.evaluate("svGo('sls');svShopPick&&0");p.evaluate("SV.shop='محل الأمانة';svPersist();render();svPick('طماطم')");p.wait_for_timeout(100)
    p.fill('#svq','101');p.fill('#svtot','1000');p.wait_for_timeout(60)
    ck('5) إجمالي البيع v75 كما هو (1000 لـ101 ⇒ 9.901)',p.input_value('#svp')=='9.901' and abs(p.evaluate("SV.cpx")*101-1000)<1e-9)
    c.close()
    # ============ 6) تذكير النسخة الاحتياطية ============
    c,p=newp(br)
    p.evaluate("localStorage.removeItem('tj_bk_last');localStorage.removeItem('tj_bk_snz');go('home')");p.wait_for_timeout(100)
    ck('6) التطبيق فارغ ⇒ لا تذكير',not vis(p,'#bkw'))
    p.evaluate(SEED);p.evaluate("S.lastBackup=0;save();go('home')");p.wait_for_timeout(100)
    ck('6) بيانات بلا نسخة أبداً ⇒ «لم تحفظ نسخة احتياطية بعد» وزرّاه',vis(p,'#bkw') and 'لم تحفظ نسخة احتياطية' in p.inner_text('#bkw') and vis(p,'#bkw_go') and vis(p,'#bkw_later'),p.inner_text('#bkw') if vis(p,'#bkw') else '')
    p.evaluate("localStorage.setItem('tj_bk_last',String(Date.now()-10*864e5));render()");p.wait_for_timeout(80)
    ck('6) آخر نسخة قبل 10 أيام ⇒ «لم تحفظ نسخة احتياطية منذ 10 يوم»','لم تحفظ نسخة احتياطية منذ 10 يوم' in p.inner_text('#bkw'))
    p.evaluate("localStorage.setItem('tj_bk_last',String(Date.now()-3*864e5));render()");p.wait_for_timeout(80)
    ck('6) قبل 3 أيام ⇒ لا تذكير',not vis(p,'#bkw'))
    p.evaluate("localStorage.setItem('tj_bk_last',String(Date.now()-7*864e5-1000));render()");p.wait_for_timeout(80)
    ck('6) 7 أيام بالضبط ⇒ يظهر',vis(p,'#bkw') and 'منذ 7 يوم' in p.inner_text('#bkw'))
    p.click('#bkw_later');p.wait_for_timeout(100);z=p.evaluate("+localStorage.getItem('tj_bk_snz')-Date.now()")
    ck('6) «لاحقاً» يخفيه 24 ساعة',not vis(p,'#bkw') and 23*3600e3<z<=24*3600e3+5000,z)
    p.evaluate("localStorage.setItem('tj_bk_snz',String(Date.now()-1000));render()");p.wait_for_timeout(80)
    ck('6) بعد انتهاء الـ24 ساعة يعود',vis(p,'#bkw'))
    with p.expect_download(timeout=5000) as dl:p.click('#bkw_go')
    p.wait_for_timeout(200)
    ck('6) «حفظ نسخة الآن» = نفس النسخ الاحتياطي (تنزيل ملف) ويسجّل التاريخ ويختفي الشريط',dl.value.suggested_filename.startswith('backup-') and Date.now() if False else (dl.value.suggested_filename.startswith('backup-') and p.evaluate("Date.now()-(+localStorage.getItem('tj_bk_last'))")<5000 and (p.evaluate("render()") or True) and not vis(p,'#bkw')))
    p.evaluate("localStorage.removeItem('tj_bk_last');S.lastBackup=0;save()")
    for role,ex,show in (('owner',0,1),('accountant',0,0),('dallal',0,0),('owner',1,0)):
        p.evaluate(ROLE,[role,ex]);p.evaluate("go('home')");p.wait_for_timeout(80)
        ck(f'6) {role}{"_exp" if ex else ""}: التذكير {"يظهر" if show else "لا يظهر"}',vis(p,'#bkw')==bool(show))
    p.evaluate("SY.on=false;SY.exp=0;syRole&&0;go('home')")
    for w in (390,360):
        p.set_viewport_size({'width':w,'height':800})
        for v in ('home','h_set','ord','ordt','sti','sls','inv'):
            p.evaluate(f"go('{v}')");p.wait_for_timeout(70)
            if not p.evaluate("document.documentElement.scrollWidth<=innerWidth+1"):ck(f'تجاوز {v}@{w}',False)
    ck('لا تمرير أفقي على 360 و390 (الرئيسية والإعدادات والطلبات والفواتير)',True)
    ck('6) بلا طلبات للخادم في التذكير (فحص المصدر)',re.search(r'function bkWarn\(\)[^\n]*(sbq|fetch)',src) is None)
    c.close()
    sw=open(os.path.join(ROOT,'sw.js'),encoding='utf-8').read()
    import re as _re
    _v=_re.search(r"const VER='[^']*· (\d+)'",src);_c=_re.search(r"const V='tajer-v(\d+)'",sw)
    ck('VER للإصدار 80 أو أحدث وكاش sw.js tajer-v18 أو أحدث',_v and int(_v.group(1))>=80 and _c and int(_c.group(1))>=18,[_v and _v.group(0),_c and _c.group(0)])
    ck('لا أخطاء صفحة',not ERR,ERR)
    br.close()
print('RESULT',sum(1 for _,o in R if o),'/',len(R),[n for n,o in R if not o])
