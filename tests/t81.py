"""v81 (واجهة فقط، بلا SQL): (أ) بلا خادم — «إضافة فاتورة»، حذف «آخر سعر» و«نفس فاتورة آخر مرة» (الشراء والبيع والمباشرة)،
التاريخ على يسار أزرار العملاء (3 فقط)، قوائم صفوف بدل التبويبات في كل الأقسام + الروابط القديمة + قائمة المحاسب والمنتهي،
المقياس الموحّد (خانات ≥52، لمس ≥44، الثانوي أصغر) على 360 و390 بلا تمرير أفقي، مؤشرات الرئيسية و«المؤشرات الظاهرة» (محلي)
وفلترة الصلاحيات، حذف التفاصيل الزائدة مع بقاء التحذيرات والتأكيدات، XSS، VER؛
(ب) دالة الخادم tj-admin (محاكي v74 54407 + الدالة 54406): رفض كلمة المرور المخالفة للقاعدة في الإضافة وإعادة التعيين. T81_NOSRV=1 يتخطى (ب)."""
import os,re,json,subprocess
from playwright.sync_api import sync_playwright
URL=os.environ.get('URL','http://127.0.0.1:8099/index.html')
SB14=os.environ.get('SB14','http://127.0.0.1:54407')
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOSRV=os.environ.get('T81_NOSRV')=='1'
PG=lambda db:['psql','-h',os.environ.get('PGHOST','/tmp/pg'),'-p',os.environ.get('PGPORT','54329'),'-U',os.environ.get('PGUSER','postgres'),'-d',db]
def sql(q,db='tj12'):
    r=subprocess.run([*PG(db),'-Atc',q],capture_output=True,text=True);return r.stdout.strip()+r.stderr.strip()
R=[];ERR=[]
def ck(n,ok,info=''):
    R.append((n,bool(ok)));print(('PASS ' if ok else 'FAIL ')+n,'' if ok else info)
def vis(p,s):return p.evaluate("s=>{const e=document.querySelector(s);return !!e&&getComputedStyle(e).display!='none'&&!!e.offsetParent}",s)
def rect(p,s):return p.evaluate("s=>{const e=document.querySelector(s);if(!e)return null;const r=e.getBoundingClientRect();return{l:r.left,r:r.right,t:r.top,b:r.bottom,w:r.width,h:r.height}}",s)
def tabs(p):return p.evaluate("[...document.querySelectorAll('#nav button:not(.nback)')].length")
def rows(p):return p.evaluate("[...document.querySelectorAll('.hrow')].map(b=>b.dataset.k)")
def titles(p):return p.evaluate("[...document.querySelectorAll('.hrow')].map(b=>b.querySelector('b').innerText.trim())")
def newp(br,w=390,h=844):
    c=br.new_context(viewport={'width':w,'height':h},device_scale_factor=1);c.add_init_script("window.__SBURL='http://127.0.0.1:9'");p=c.new_page();p.on('pageerror',lambda e:ERR.append(str(e)[:150]));p.on('dialog',lambda d:d.accept())
    p.goto(URL);p.wait_for_timeout(400);p.evaluate("try{auHide()}catch(e){}");return c,p
X='<img src=x onerror=window.__x=1>'
SEED="""(()=>{const td=rToday(),T=Date.now();S.offs=['مكتب النور','مزرعة الخير'];S.shops=['محل الأمانة','بقالة السلام','مطعم النخيل','سوبرماركت الريم','مطعم الريف'];
const its=['طماطم','خيار','بصل','بطاطس','جزر','كوسا','فلفل','باذنجان'];S.items=its.map(n=>({n,p:2,b:''}));S.sp=2;
its.forEach((n,i)=>S.stock.push({id:8000+i,no:300+i,pi:80,d:td,t:T-100000+i,item:n,off:'مكتب النور',q:100,b:5+i,bt:T-100000+i,x:0}));
['محل الأمانة','بقالة السلام','مطعم النخيل','سوبرماركت الريم','مطعم الريف'].forEach((sh,k)=>S.sales.push({id:9000+k,inv:40+k,d:td,shop:sh,off:'مكتب النور',item:'خيار',q:1,b:6,s:15,bt:T-50000+k*10,src:'stock',bid:8001,x:0}));
S.n.i=50;S.box.oc=1500;S.box.ob=700;S.box.od=td;
S.sd={d:td,t:td,tm:'',off:'مكتب النور',lines:[],ids:[],P:{}};S._rev=revNow();save();go('home')})()"""
ROLE="""([r,ex])=>{SY.on=true;SY.role=r;SY.org='3f2a9c1b-7777-4444-8888-000000000abc';SY.orgName='م';SY.uid='u';SY.v70=1;SY.email='o@x.com';SY.sub=ex?{kind:'y1',active:false,days:0}:{kind:'m3',active:true,days:40,ends:new Date(Date.now()+40*864e5).toISOString()};SY.exp=ex?1:0;syRole();try{auHide()}catch(e){}}"""
with sync_playwright() as pw:
    br=pw.chromium.launch()
    src=open(os.path.join(ROOT,'index.html'),encoding='utf-8').read()
    # ================= 1) «إضافة فاتورة» =================
    c,p=newp(br);p.evaluate(SEED)
    ck('1) قسم المخزون: الصف الأول sti (v82: «إضافة مخزون»)',p.evaluate("SC.find(s=>s.id=='stk').subs[0]")==['sti','إضافة مخزون'])
    p.click("button.tl >> text=المخزون");p.wait_for_timeout(120)
    r0=p.evaluate("(()=>{const r=document.querySelector('.hrow');return[r.dataset.k,r.querySelector('b').innerText.trim(),r.querySelector('small').innerText.trim()]})()")
    ck('1) قائمة المخزون (v82): «إضافة مخزون» وتحته «فاتورة شراء من المورد»',r0==['sti','إضافة مخزون','فاتورة شراء من المورد'],r0)
    p.click('.hrow[data-k=sti]');p.wait_for_timeout(120)
    ck('1) عنوان الصفحة عند فتحها «إضافة فاتورة» والرجوع «→ المخزون»',p.evaluate("tab")=='sti' and 'إضافة فاتورة' in p.inner_text('#hd') and 'المخزون' in p.inner_text('#nback'),[p.inner_text('#hd'),p.inner_text('#nav')])
    p.evaluate("go('stk')");p.wait_for_timeout(80)
    ck('1) لا «فاتورة مخزون» اسماً لشاشة أو زر تنقل',not re.search(r"\['sti','فاتورة مخزون'\]",src) and 'فاتورة مخزون</button>' not in src and 'من «فاتورة مخزون' not in src)
    c.close()
    # ================= 2) حذف «آخر سعر» =================
    gone=[w for w in ('svSame','sv_same','svLastInv','stLastB','stAuto','svLastP','svLpUpd','svLpUse','st_lp','svlp','آخر سعر','نفس فاتورة آخر مرة') if w in src]
    ck('2) لا كود ولا نص لـ«نفس فاتورة آخر مرة» و«آخر سعر»',not gone,gone)
    c,p=newp(br);p.evaluate(SEED)
    p.evaluate("S.stock.push({id:8100,no:400,pi:81,d:rToday(),t:Date.now(),item:'طماطم',off:'مزرعة الخير',q:10,b:7,bt:Date.now(),x:0});S.items.find(i=>i.n=='طماطم').b=7;save();go('sti')");p.wait_for_timeout(100)
    p.evaluate("[...document.querySelectorAll('#st_rc .chip')].find(b=>b.innerText.trim()=='مزرعة الخير').click()");p.evaluate("[...document.querySelectorAll('#st_ig .icard')].find(b=>b.querySelector('b').innerText.trim()=='طماطم').click()");p.wait_for_timeout(100)
    ck('2) فاتورة الشراء: صنف سبق شراؤه من نفس المورد بـ7 ⇒ السعر فارغ ولا سطر «آخر سعر»',p.input_value('#item')=='طماطم' and p.input_value('#b')=='' and not p.evaluate("!!$('st_lp')"),p.input_value('#b'))
    p.fill('#item','بصل');p.evaluate("pick()");p.wait_for_timeout(60)
    ck('2) ...والكتابة اليدوية للصنف كذلك (pick)',p.input_value('#b')=='')
    p.evaluate("go('sls')");p.wait_for_timeout(100)
    p.evaluate("[...document.querySelectorAll('#sv_rc .chip')].find(b=>b.innerText.trim()=='مطعم الريف').click()");p.evaluate("[...document.querySelectorAll('#sv_ig .icard')].find(b=>b.querySelector('b').innerText.trim()=='خيار').click()");p.wait_for_timeout(100)
    ck('2) فاتورة بيع المخزون: صنف باعه العميل بـ15 ⇒ لا آخر سعر، والربح التلقائي كما هو (6 + 2 = 8)',p.input_value('#svp')=='8',p.input_value('#svp'))
    ck('2) ...ولا زر «نفس فاتورة آخر مرة» ولا سطر آخر سعر',not p.evaluate("!!$('sv_same')||!!$('svlp')") and 'آخر مرة' not in p.inner_text('#app'))
    p.fill('#svq','2');p.press('#svq','Enter');p.wait_for_timeout(150)
    ck('2) الربح التلقائي يبقى (السطر بـ8)',p.evaluate("svPlan().rows.map(r=>r.s)")==[8],p.evaluate("svPlan().rows.map(r=>r.s)"))
    p.evaluate("S.sales.push({id:9100,inv:60,d:rToday(),shop:'محل الأمانة',off:'مكتب النور',item:'جزر',q:1,b:9,s:20,bt:Date.now(),x:0});S.items.find(i=>i.n=='جزر').b=9;save();go('inv')");p.wait_for_timeout(100)
    p.fill('#item','جزر');p.evaluate("pick()");p.wait_for_timeout(60)
    ck('2) الفاتورة المباشرة: صنف سبق بيعه/شراؤه ⇒ سعر الشراء فارغ، والربح الافتراضي للصنف كما هو (2)',p.input_value('#b')=='' and p.input_value('#p')=='2',[p.input_value('#b'),p.input_value('#p')])
    c.close()
    # ================= 3) التاريخ وأزرار العملاء =================
    for w in (390,360):
        c,p=newp(br,w);p.evaluate(SEED);p.evaluate("go('sls')");p.wait_for_timeout(120)
        ch=p.evaluate("[...document.querySelectorAll('#sv_rc .chip')].map(b=>b.innerText.trim())")
        ck(f'3) {w}: أزرار العملاء السريعة 3 فقط (آخر من تعاملت معهم) بلا «المزيد»',ch==['مطعم الريف','سوبرماركت الريم','مطعم النخيل'] and 'المزيد' not in p.inner_text('#sv_qk'),ch)
        d=rect(p,'#svd_b');cs=p.evaluate("[...document.querySelectorAll('#sv_rc .chip')].map(b=>{const r=b.getBoundingClientRect();return{l:r.left,t:r.top,b:r.bottom}})")
        same=p.evaluate("$('svd_b').closest('.svqr')===$('sv_rc').closest('.svqr')")
        ck(f'3) {w}: «التاريخ: اليوم ✎» في نفس سطر الأزرار وعلى يسارها',same and d and d['r']<=min(x['l'] for x in cs)+1 and d['t']<max(x['b'] for x in cs) and d['b']>min(x['t'] for x in cs),[d,cs])
        ck(f'3) {w}: النص مختصر «التاريخ: اليوم ✎»',re.sub(r'\s+',' ',p.inner_text('#svd_b')).strip()=='التاريخ: اليوم ✎',p.inner_text('#svd_b'))
        ck(f'3) {w}: لا تمرير أفقي',p.evaluate("document.documentElement.scrollWidth<=innerWidth+1"))
        c.close()
    c,p=newp(br);p.evaluate(SEED);p.evaluate("go('sls')");p.wait_for_timeout(100)
    p.click('#svd_b');p.wait_for_timeout(100)
    ck('3) الضغط عليه يفتح التقويم',vis(p,'#svd_p') or p.evaluate("!!$('svd_p')&&document.activeElement===$('svd_p')"))
    y=p.evaluate("(()=>{const d=new Date(Date.now()-864e5);return d.toISOString().slice(0,10)})()")
    p.evaluate(f"svDSet('{y}')");p.wait_for_timeout(100)
    ck('3) تاريخ آخر يظهر في نفس المكان',y[5:] in p.inner_text('#svd_b').replace('-','-') or y in p.inner_text('#svd_b') and p.evaluate("$('svd_b').closest('.svqr')===$('sv_rc').closest('.svqr')"),p.inner_text('#svd_b'))
    p.evaluate("svDSet('')");c.close()
    c,p=newp(br);p.evaluate("S.shops=[];S.sales=[];S._rev=revNow();save();go('sls')");p.wait_for_timeout(100)
    ck('3) بلا عملاء سابقين: التاريخ باقٍ في مكانه',p.evaluate("!!$('svd_b')&&!!$('svd_b').closest('.svqr')"))
    c.close()
    # ================= 4) قوائم بدل التبويبات =================
    c,p=newp(br);p.evaluate(SEED)
    secs=p.evaluate("SC.filter(s=>!s.nohome).map(s=>[s.id,s.subs.length])");bad=[]
    for sid,n in secs:
        p.evaluate("go('home')");p.wait_for_timeout(50);p.click(f".tl[data-sec={sid}]");p.wait_for_timeout(100)
        t=p.evaluate("tab")
        if n>1 and (t!='h_'+sid or not rows(p)):bad.append((sid,t))
        if tabs(p):bad.append((sid,'tabs'))
    ck('4) كل خانة في الرئيسية تفتح قائمة صفوف (أو شاشتها الوحيدة) بلا شريط تبويبات',not bad,bad)
    bad=[]
    for k in p.evaluate("Object.keys(viewMap())"):
        p.evaluate(f"try{{$('m').style.display='none'}}catch(e){{}};go('{k}')");p.wait_for_timeout(30)
        if tabs(p):bad.append(k)
    ck('4) لا شريط تبويبات للتنقل في أي شاشة',not bad,bad)
    exp={'stk':('sti','إضافة مخزون'),'inv':('sls','إضافة فاتورة بيع'),'ord':('ordn','إضافة طلب'),'box':('bex','إضافة مصروف')}
    for sid,(k,t) in exp.items():
        p.evaluate(f"go('h_{sid}')");p.wait_for_timeout(60)
        ck(f'4) قائمة {sid}: أول صف «{t}»',rows(p)[0]==k and titles(p)[0]==t,list(zip(rows(p),titles(p))))
    p.evaluate("go('h_inv')");p.wait_for_timeout(60)
    ck('4) المبيعات: إضافة فاتورة بيع ← سجل فواتير المخزون ← فاتورة بيع مباشرة',titles(p)==['إضافة فاتورة بيع','سجل فواتير المخزون','فاتورة بيع مباشرة'],titles(p))
    shape=p.evaluate("[...document.querySelectorAll('.hrow')].every(r=>r.querySelector('.hic svg')&&r.querySelector('b')&&r.querySelector('small')&&r.querySelector('.har'))")
    ck('4) شكل الصف: أيقونة + عنوان + سطر وصف + سهم',shape)
    secs2=p.evaluate("SC.filter(s=>isHub(s)).map(s=>s.id)");bad=[]
    for sid in secs2:
        p.evaluate(f"go('h_{sid}')");p.wait_for_timeout(40)
        sm=p.evaluate("[...document.querySelectorAll('.hrow small')].map(s=>s.innerText)")
        if any(('ر.س' in x or '﷼' in x) for x in sm):bad.append((sid,sm))
    ck('4) سطور الوصف إحصاءات (أعداد) بلا مبالغ',not bad,bad)
    p.evaluate("go('h_stk')");p.wait_for_timeout(60)
    ck('4) إحصاء مثل المخزون («… دفعة متوفرة»)','دفعة' in p.inner_text('#hs_stk'),p.inner_text('#hs_stk'))
    for k,sec in (('slog','إنشاء فاتورة بيع'),('ordt','الطلبات'),('box','الصندوق'),('shp','كشف الحساب'),('vq','السندات')):
        p.evaluate(f"go('{k}')");p.wait_for_timeout(60)
        ck(f'4) الشاشة الفرعية {k}: زر الرجوع «→ {sec}»',vis(p,'#nback') and p.inner_text('#nback').replace('→','').strip()==sec,p.inner_text('#nav'))
    p.click('#nback');p.wait_for_timeout(80)
    ck('4) زر الرجوع يعيد القائمة',p.evaluate("tab")=='h_vch')
    p.evaluate("go('ilog')");p.wait_for_timeout(60);t1=p.evaluate("tab");p.evaluate("SV.open=0;go('sls')");p.wait_for_timeout(60);t2=[p.evaluate("tab"),p.evaluate("SV.open")]
    p.evaluate("go('bnk')");p.wait_for_timeout(60);t3=[p.evaluate("tab"),p.evaluate("BXK")];p.evaluate("go('ordn')");p.wait_for_timeout(150);t4=[p.evaluate("tab"),vis(p,'#of_s')]
    ck('4) الروابط القديمة: ilog→inv · sls→النموذج مفتوح · bnk→الصندوق على البنك · ordn→نموذج الطلب',t1=='inv' and t2==['sls',1] and t3==['box','bank'] and t4==['ord',True],[t1,t2,t3,t4])
    p.evaluate("BXK='cash';go('ord')");p.wait_for_timeout(60)
    c.close()
    for role,ex,nm in (('accountant',0,'المحاسب'),('owner',1,'الاشتراك المنتهي'),('dallal',1,'الموظف المنتهي')):
        c,p=newp(br);p.evaluate(SEED);p.evaluate(ROLE,[role,ex]);bad=[];adds=[]
        for sid in p.evaluate("SC.filter(s=>isHub(s)).map(s=>s.id)"):
            p.evaluate(f"go('h_{sid}')");p.wait_for_timeout(40)
            ks=rows(p);ok=p.evaluate("ks=>ks.every(k=>syCan(k))",ks)
            if not ok:bad.append((sid,ks))
            adds+= [t for t in titles(p) if t.startswith('إضافة')]
        p.evaluate("go('h_inv')");p.wait_for_timeout(40);inv=rows(p)
        p.evaluate("go('h_box')");p.wait_for_timeout(40);bx=titles(p) if p.evaluate("tab")=='h_box' else []
        ck(f'4) {nm}: القائمة فيها الصفوف المسموحة فقط ولا صف «إضافة …»',not bad and not adds and inv==['slog','ilog'] and 'sti' not in str(bad),[bad,adds,inv])
        if role=='accountant':ck(f'4) {nm}: الصندوق «المصاريف» (عرض) و«الكاش والبنك»',bx==['المصاريف','الكاش والبنك'],bx)
        p.evaluate("go('sls')");p.wait_for_timeout(50);t=p.evaluate("tab");p.evaluate("go('ordn')");p.wait_for_timeout(50)
        ck(f'4) {nm}: go(sls)⇒سجل المخزون، و«إضافة طلب» غير متاحة',t=='slog' and not vis(p,'#of_s'),[t,p.evaluate("tab")])
        c.close()
    # ================= 5) المقياس الموحّد =================
    MAIN={'sti':['item','q','b','tt'],'sls':['svt','svq','svp','svtot'],'inv':['trd','item','off','q','b','tb','p','ts'],'vq':['va'],'vs':['va'],'bex':['xa'],'ord':['of_s']}
    for w in (360,390):
        c,p=newp(br,w,800);p.evaluate(SEED);bad=[];small=[];ovf=[];tap=[]
        for v,ids in MAIN.items():
            p.evaluate(f"go('{v}')");p.wait_for_timeout(80)
            if v=='ord':p.evaluate("go('ordn')");p.wait_for_timeout(120)
            if v=='sls':p.evaluate("[...document.querySelectorAll('#sv_ig .icard')][0].click()");p.wait_for_timeout(80)
            for i in ids:
                r=p.evaluate("i=>{const e=document.getElementById(i);if(!e||!e.offsetParent)return null;return[e.getBoundingClientRect().height,parseFloat(getComputedStyle(e).fontSize)]}",i)
                if r is None or r[0]<52 or r[1]<16.5:bad.append((v,i,r))
            for i in ('sd_d','dr_d','vd','xd','svd_p'):
                r=p.evaluate("i=>{const e=document.getElementById(i);return e&&e.offsetParent?e.getBoundingClientRect().height:null}",i)
                if r and r>44:small.append((v,i,r))
        ck(f'5) {w}: خانات الإدخال الرئيسية ≥52 بكسل وخط ≥16.5',not bad,bad)
        ck(f'5) {w}: التاريخ والوقت أصغر (≤44)',not small,small)
        p.evaluate("go('sti')");p.wait_for_timeout(80)
        pl=rect(p,'#sd_add');d=rect(p,'#sd_d');tm=p.evaluate("(()=>{const e=document.querySelector('#sd_card input[type=time]');if(!e)return null;const r=e.getBoundingClientRect();return r.top})()")
        ck(f'5) {w}: زر «+» أكبر (≥56) والتاريخ والوقت سطر واحد',pl and pl['w']>=56 and pl['h']>=56 and d and tm is not None and abs(tm-d['t'])<4,[pl,d and d['t'],tm])
        fs=p.evaluate("[parseFloat(getComputedStyle(document.querySelector('#st_rc .chip')).fontSize),parseFloat(getComputedStyle($('item')).fontSize),document.querySelector('#st_rc .chip').getBoundingClientRect().height]")
        ck(f'5) {w}: أزرار الموردين السريعة أصغر خطاً من الخانات (≤14) وارتفاعها 44',fs[0]<=14 and fs[0]<fs[1] and 43.5<=fs[2]<=50,fs)
        for k in p.evaluate("Object.keys(viewMap())"):
            p.evaluate(f"try{{$('m').style.display='none'}}catch(e){{}};go('{k}')");p.wait_for_timeout(30)
            if p.evaluate("document.documentElement.scrollWidth>innerWidth+1"):ovf.append(k)
            tt=p.evaluate("[...document.querySelectorAll('#app button,#app a[href],#hd button,#nav button')].filter(e=>e.offsetParent&&getComputedStyle(e).visibility!='hidden'&&!e.closest('.xt-w,table,.cpr')).map(e=>{const r=e.getBoundingClientRect();return[e.id||e.className||e.innerText.slice(0,10),Math.round(r.width),Math.round(r.height)]}).filter(x=>x[1]<43.5||x[2]<43.5)")
            if tt:tap.append((k,tt[:3]))
        ck(f'5) {w}: لا تمرير أفقي في أي شاشة',not ovf,ovf)
        ck(f'5) {w}: أهداف اللمس ≥44 في كل الشاشات',not tap,tap[:6])
        c.close()
    for role in ('accountant','dallal'):
        for w in (360,390):
            c,p=newp(br,w,800);p.evaluate(SEED);p.evaluate(ROLE,[role,0]);ovf=[]
            for k in p.evaluate("Object.keys(viewMap()).filter(k=>syCan(k))"):
                p.evaluate(f"try{{$('m').style.display='none'}}catch(e){{}};go('{k}')");p.wait_for_timeout(25)
                if p.evaluate("document.documentElement.scrollWidth>innerWidth+1"):ovf.append(k)
            ck(f'5) {role} {w}: لا تمرير أفقي',not ovf,ovf);c.close()
    # ================= 6) مؤشرات الرئيسية =================
    c,p=newp(br,360);p.evaluate(SEED);p.evaluate("localStorage.removeItem('tj_kpi');go('home')");p.wait_for_timeout(100)
    ks=p.evaluate("[...document.querySelectorAll('#kpis .st')].map(e=>e.dataset.k)")
    ck('6) الافتراضي: العملاء، الموردين، الكاش، البنك',ks==['sh','of','cash','bank'],ks)
    tx=p.inner_text('#kpis')
    ck('6) لا «مبيعات اليوم» ولا «دفعات قاربت الانتهاء» افتراضياً','مبيعات اليوم' not in tx and 'قاربت' not in tx and 'الكاش' in tx and 'البنك' in tx,tx)
    vals=p.evaluate("[...document.querySelectorAll('#kpis .st')].map(e=>e.querySelector('b').innerText.trim())");ex=p.evaluate("[homeStats().sh,homeStats().of,bxBal('cash'),bxBal('bank')].map(v=>{const d=document.createElement('b');d.innerHTML=M(v);return d.innerText.trim()})")
    ck('6) القيم = الكشوف وأرصدة «الكاش والبنك»',vals==ex,[vals,ex])
    hs=p.evaluate("[...document.querySelectorAll('#kpis .st')].map(e=>Math.round(e.getBoundingClientRect().height))")
    ck('6) البطاقات الأربع أصغر ارتفاعاً (≤60)',hs and max(hs)<=60,hs)
    p.click('#kpis .st[data-k=cash]');p.wait_for_timeout(80);t1=p.evaluate("[tab,BXK]");p.evaluate("go('home')");p.click('#kpis .st[data-k=bank]');p.wait_for_timeout(80);t2=p.evaluate("[tab,BXK]")
    ck('6) الضغط على الكاش/البنك يفتح «الكاش والبنك»',t1==['box','cash'] and t2==['box','bank'],[t1,t2])
    p.evaluate("BXK='cash';go('h_set')");p.wait_for_timeout(80)
    ck('6) الإعدادات: صف «المؤشرات الظاهرة»',p.evaluate("!!document.querySelector('.hrow[data-k=skp]')"))
    p.click('.hrow[data-k=skp]');p.wait_for_timeout(100)
    opts=p.evaluate("[...document.querySelectorAll('#kpi_s .tg')].map(e=>e.dataset.k)")
    ck('6) القائمة تشمل: الكاش، البنك، العملاء، الموردين، مبيعات اليوم، الدفعات، أرباح اليوم وغيرها',all(k in opts for k in ['cash','bank','sh','of','today','exp','pft']) and len(opts)>=8,opts)
    p.click('#kpi_s .tg[data-k=today]');p.wait_for_timeout(80)
    ck('6) لا أكثر من 4 (الخامس يُرفض برسالة)',json.loads(p.evaluate("localStorage.getItem('tj_kpi')||'null'") or 'null') in (None,['sh','of','cash','bank']) and p.evaluate("kpiSel().length")==4 and 'واحد' in p.evaluate("$('t').textContent"),p.evaluate("$('t').textContent"))
    p.click('#kpi_s .tg[data-k=bank]');p.wait_for_timeout(60);p.click('#kpi_s .tg[data-k=today]');p.wait_for_timeout(60)
    st=json.loads(p.evaluate("localStorage.getItem('tj_kpi')"))
    ck('6) الاختيار يُحفظ محلياً (localStorage tj_kpi)',sorted(st)==sorted(['sh','of','cash','today']),st)
    p.reload();p.wait_for_timeout(400);p.evaluate("try{auHide()}catch(e){}");p.evaluate("go('home')");p.wait_for_timeout(80)
    ks=p.evaluate("[...document.querySelectorAll('#kpis .st')].map(e=>e.dataset.k)")
    ck('6) يبقى بعد إعادة الفتح (مبيعات اليوم بدل البنك)',sorted(ks)==sorted(['sh','of','cash','today']) and 'مبيعات اليوم' in p.inner_text('#kpis'),ks)
    ck('6) لا يدخل في بيانات المنشأة (S) ولا يُزامَن','tj_kpi' not in p.evaluate("JSON.stringify(S)") and 'kpi' not in p.evaluate("JSON.stringify(S.me||{})+JSON.stringify(S.sp||'')"))
    p.evaluate("go('skp')");p.wait_for_timeout(60);p.click('#kpi_def');p.wait_for_timeout(60);p.evaluate("go('home')");p.wait_for_timeout(60)
    ck('6) «الافتراضي» يعيد العملاء/الموردين/الكاش/البنك',p.evaluate("[...document.querySelectorAll('#kpis .st')].map(e=>e.dataset.k)")==['sh','of','cash','bank'])
    p.evaluate("localStorage.setItem('tj_kpi','[\"zz\",\"<img>\",\"cash\",\"cash\",\"bank\",\"sh\",\"of\",\"today\"]');go('home')");p.wait_for_timeout(60)
    ck('6) قيمة محلية تالفة/مكررة لا تكسر الرئيسية (4 مؤشرات صحيحة)',p.evaluate("[...document.querySelectorAll('#kpis .st')].map(e=>e.dataset.k)")==['cash','bank','sh','of'],p.evaluate("[...document.querySelectorAll('#kpis .st')].map(e=>e.dataset.k)"))
    p.evaluate("localStorage.removeItem('tj_kpi')");c.close()
    c,p=newp(br);p.evaluate(SEED);p.evaluate("localStorage.setItem('tj_kpi',JSON.stringify(['cash','bank','today','exp']))");p.evaluate(ROLE,['dallal',0]);p.evaluate("go('home')");p.wait_for_timeout(80)
    ks=p.evaluate("[...document.querySelectorAll('#kpis .st')].map(e=>e.dataset.k)")
    ck('6) الموظف (لا يرى الصندوق ولا الأرصدة): لا كاش ولا بنك ولا مبيعات في الرئيسية حتى لو اختيرت محلياً',ks==['exp'],ks)
    p.evaluate("go('skp')");p.wait_for_timeout(80);opts=p.evaluate("[...document.querySelectorAll('#kpi_s .tg')].map(e=>e.dataset.k)")
    ck('6) ...ولا تظهر له في قائمة الاختيار',not any(k in opts for k in ['cash','bank','sh','of','today','pft']),opts)
    c.close()
    c,p=newp(br);p.evaluate(SEED);p.evaluate("localStorage.removeItem('tj_kpi')");p.evaluate(ROLE,['accountant',0]);p.evaluate("go('home')");p.wait_for_timeout(80)
    ck('6) المحاسب (يرى الصندوق والكشوف): الافتراضي الأربعة',p.evaluate("[...document.querySelectorAll('#kpis .st')].map(e=>e.dataset.k)")==['sh','of','cash','bank'])
    c.close()
    # ================= 7) حذف التفاصيل الزائدة (مع بقاء التحذيرات والتأكيدات) =================
    REM=['الفاتورة المباشرة</b> للبيع المباشر','الأسطر في المخزون من لحظة إضافتها','كل سطر يدخل المخزون فوراً كدفعة مستقلة','كل ما أدخلته للمخزون في اليوم الواحد','اكتب الإجمالي الذي حاسبك عليه المورد',
         'اترك السعر فارغاً ليُحسب بالربح التلقائي','اختر صنفاً واكتب العدد ثم اضغط','سجّل هنا أرصدة العملاء والموردين السابقة','margin:6px 0">مجمّع: سطر لكل طرف','«المتوفر الإجمالي» اختياري',
         'كل عملية تصل للخادم تُسجَّل هنا','التنقل بالسحب بين التبويبات','كل فاتورة وسند في سطر واحد','مثال: من العميل إلى يحيى','إذا لم يصلك السعر أو العدد اترك الخانة','الوقت (فارغ = الآن)','إغلاق النموذج (ما كتبته محفوظ)']
    left=[x for x in REM if x in src]
    ck('7) النصوص المحذوفة غير موجودة',not left,left)
    KEEP=['ovw','bx_none','هل تريد تأكيد','لا يمكن حذف سطر عليه مبيعات','bxOver','السعر أو العدد الفارغ يُسجَّل «لم يصل»','الإجمالي غير متاح: سعر أو عدد الدفعة لم يصل','لا تُحسب إيراداً ولا مصروفاً']
    miss=[x for x in KEEP if x not in src]
    ck('7) التحذيرات المانعة للخطأ والتأكيدات والمختصرات باقية',not miss,miss)
    c,p=newp(br);p.evaluate(SEED);p.evaluate("go('sui')");p.wait_for_timeout(80)
    ck('7) المظهر: لا خيار «السحب بين التبويبات» (لا تبويبات)','السحب' not in p.inner_text('#app') and '☀️' in p.inner_text('#app'))
    p.evaluate("go('sls')");p.wait_for_timeout(80)
    ck('7) زر «إغلاق النموذج» صغير (لا يأخذ عرض الشاشة)',rect(p,"button[onclick='svTog()']")['w']<200,rect(p,"button[onclick='svTog()']"))
    c.close()
    # ================= XSS + VER =================
    c,p=newp(br);p.evaluate(SEED)
    p.evaluate(f"S.shops.push({X!r});S.items.push({{n:{X!r},p:0,b:''}});S.stock.push({{id:8200,no:500,pi:82,d:rToday(),t:Date.now(),item:{X!r},off:'مكتب النور',q:5,b:1,bt:Date.now(),x:0}});S.sales.push({{id:9200,inv:70,d:rToday(),shop:{X!r},off:'مكتب النور',item:{X!r},q:1,b:1,s:2,bt:Date.now()+9e5,src:'stock',bid:8200,x:0}});save()")
    for v in ('home','sls','h_inv','h_stk','h_ord','h_box','skp','sti','inv','slog'):p.evaluate(f"go('{v}')");p.wait_for_timeout(60)
    ck('XSS: أسماء خبيثة في أزرار العملاء وسطر التاريخ والقوائم والمؤشرات: لا تنفيذ',not p.evaluate("!!window.__x"))
    c.close()
    sw=open(os.path.join(ROOT,'sw.js'),encoding='utf-8').read()
    _v=re.search(r"const VER='[^']*· (\d+)'",src);_c=re.search(r"const V='tajer-v(\d+)'",sw)
    ck('VER للإصدار 81 أو أحدث وكاش sw.js tajer-v19 أو أحدث',_v and int(_v.group(1))>=81 and _c and int(_c.group(1))>=19)
    # ================= 8) tj-admin: الكود =================
    fn=open(os.path.join(ROOT,'supabase/functions/tj-admin/index.ts'),encoding='utf-8').read()
    ck('8) tj-admin: النسخة 81 أو أحدث وقاعدة التطبيق نفسها ورسالتها',int((re.search(r"النسخة (\d+)",fn) or [0,0])[1])>=81 and r"/^[\x20-\x7E]{8,72}$/" in fn and '/[A-Za-z]/' in fn and '/[0-9]/' in fn and 'كلمة المرور بحروف وأرقام إنجليزية فقط (8 أحرف على الأقل)' in fn)
    ck('8) tj-admin: الفحص في الإضافة وإعادة التعيين، والمفتاح الخدمي من البيئة فقط',fn.count('checkPw(pw)')==2 and 'Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")' in fn and 'sb_secret_' not in re.sub(r'//.*','',fn) and not re.search(r'eyJ[A-Za-z0-9_-]{20,}',fn))
    # ================= (ب) 8) tj-admin على المحاكي =================
    if NOSRV:print('SKIP (ب)')
    else:
        PWM='كلمة المرور بحروف وأرقام إنجليزية فقط (8 أحرف على الأقل)'
        sql("truncate orgs, auth.users, mock.pw, sub_codes, sub_log, invites, pw_temp cascade")
        sql("insert into sub_codes(hash,hint,kind) values (code_hash('TJ-EIGH-8181-8181'),'8181','y1')")
        c=br.new_context(viewport={'width':390,'height':844});c.add_init_script(f"window.__SBURL='{SB14}'");O=c.new_page();O.on('pageerror',lambda e:ERR.append(str(e)[:150]))
        O.goto(URL);O.wait_for_timeout(400);O.click("text=حساب جديد");O.fill('#au_e','o81@x.com');O.fill('#au_p','Owner2026');O.click('#au_b');O.wait_for_timeout(1300)
        O.fill('#og_n','منشأة 81');O.fill('#og_w','غيث');O.fill('#og_c','TJ-EIGH-8181-8181');O.click('#og_b');O.wait_for_timeout(2600)
        org=O.evaluate("SY.org")
        adm=lambda b:O.evaluate("async b=>{try{return {ok:1,j:await sbq('/functions/v1/tj-admin',{m:'POST',b})}}catch(e){return {ok:0,st:e.st,j:e.j,msg:e.msg||e.message}}}",b)
        def emsg(r):return (r.get('j') or {}).get('msg') if isinstance(r.get('j'),dict) else r.get('msg')
        bad=[]
        for i,pw_ in enumerate(['موظف١٢٣٤٥','كلمةسر1234','Pass١٢٣٤٥','Passwordé1','abcdefgh','12345678','Ab12','Ab12345​','A'*70+'123']):
            r=adm({'action':'add','org':org,'email':f'bad{i}@x.com','name':'م','role':'dallal','password':pw_})
            n=sql(f"select count(*) from auth.users where email='bad{i}@x.com'")
            if r['ok'] or r.get('st')!=400 or n!='0' or PWM not in json.dumps(r,ensure_ascii=False):bad.append((pw_,r,n))
        ck('(ب) 8) إضافة موظف من الخادم مباشرة بكلمة مخالفة (عربية/أرقام هندية/غير ASCII/بلا رقم/بلا حرف/قصيرة/طويلة): 400 برسالة التطبيق ولا يُنشأ حساب',not bad,bad[:3])
        r=adm({'action':'add','org':org,'email':'good81@x.com','name':'م','role':'dallal','password':'Temp2026x'})
        ck('(ب) 8) ...وكلمة إنجليزية صحيحة تُقبل ويُنشأ الحساب',r['ok'] and sql("select count(*) from auth.users where email='good81@x.com'")=='1',r)
        uid=sql("select id from auth.users where email='good81@x.com'")
        r=adm({'action':'reset','org':org,'user':uid,'password':'جديدة١٢٣٤٥'})
        r2=adm({'action':'reset','org':org,'user':uid,'password':'abcdefgh'})
        ck('(ب) 8) إعادة تعيين بكلمة مخالفة: 400 برسالة التطبيق',not r['ok'] and r.get('st')==400 and PWM in json.dumps(r,ensure_ascii=False) and not r2['ok'] and PWM in json.dumps(r2,ensure_ascii=False),[r,r2])
        r=adm({'action':'reset','org':org,'user':uid,'password':'Reset2026x'})
        ck('(ب) 8) ...وإنجليزية صحيحة تُقبل',r['ok'],r)
        c.close()
        # الدخول لا يمر بالدالة: كلمة عربية قديمة تبقى تعمل
        u2=sql("insert into auth.users(email,encrypted_password) values ('old81@x.com','x') returning id").split('\n')[0]
        sql(f"insert into mock.pw(uid,pw) values ('{u2}','كلمة١٢٣٤')")
        c=br.new_context(viewport={'width':390,'height':844});c.add_init_script(f"window.__SBURL='{SB14}'");E=c.new_page()
        E.goto(URL);E.wait_for_timeout(400);E.fill('#au_e','old81@x.com');E.fill('#au_p','كلمة١٢٣٤');E.click('#au_b');E.wait_for_timeout(2000)
        ck('(ب) 8) الدخول بكلمة عربية قديمة ما زال يعمل',E.evaluate("!!SS&&!!SS.access_token") or 'حسابك غير مرتبط بمنشأة' in E.inner_text('body'),E.inner_text('body')[:150])
        c.close()
    ck('لا أخطاء صفحة',not ERR,ERR[:5])
    br.close()
print('RESULT',sum(1 for _,o in R if o),'/',len(R),[n for n,o in R if not o])
