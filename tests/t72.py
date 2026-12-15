"""v72: تنظيف الواجهة وترتيبها — اختبارات المتصفح (واجهة فقط، بلا خادم: الأدوار تُحاكى بـ SY.on مع خادم وهمي ميت).
(أ) لا تجاوز أفقي لأي شريط تبويبات بعرض 390px في كل شاشة ولكل دور، والحد 3 تبويبات، والأقسام الكبيرة شاشات بطاقات.
(ب) مسار الطلبات: صنف+عدد فقط، سؤال «عميل جديد»، الانتقال التلقائي للعدد، منع السطر الفاضي، الإجمالي، التحويل.
(ج) جدول الفاتورة (البيع من المخزون، المباشرة، المخزون): الأعمدة، القلم، «لم تُحفظ بعد»، بلا رقم دفعة، صف الإجمالي، التاريخ.
(د) الصلاحيات كما هي: مصفوفة syCan لكل دور (ومع الانتهاء) = مصفوفة v71 المحفوظة في perm_v71.json.
+ الإعدادات المجمّعة، شريط المحاسب، تحذير النسخة الاحتياطية في مكان واحد. لقطات في $SHOTS."""
import os,json
from playwright.sync_api import sync_playwright
URL=os.environ.get('URL','http://127.0.0.1:8099/index.html');SHOT=os.environ.get('SHOTS','/tmp')
HERE=os.path.dirname(os.path.abspath(__file__))
R=[];ERR=[]
def ck(n,ok,info=''):
    R.append((n,bool(ok)));print(('PASS ' if ok else 'FAIL ')+n,'' if ok else info)
def vis(p,s):return p.evaluate("s=>{const e=document.querySelector(s);return !!e&&getComputedStyle(e).display!='none'&&e.getClientRects().length>0}",s)
def cfy(p):
    if vis(p,'#cf'):p.click('#cfy');p.wait_for_timeout(200)
def newp(br,w=390,h=820):
    c=br.new_context(viewport={'width':w,'height':h},device_scale_factor=1);c.add_init_script("window.__SBURL='http://127.0.0.1:9'")
    p=c.new_page();p.on('pageerror',lambda e:ERR.append(str(e)[:150]));p.on('dialog',lambda d:d.accept());p.goto(URL);p.wait_for_timeout(600);p.evaluate("try{auHide()}catch(e){}");return c,p
SEED="""(()=>{const t=iso(new Date());S.shops=['محل الأمانة'];S.offs=['مزرعة الخير','مكتب النور'];S.items=[{n:'طماطم',p:0,b:''},{n:'خيار',p:0,b:''},{n:'بصل',p:0,b:''}];
S.stock.push({id:uid(),no:takeNo('d'),d:t,t:Date.now(),item:'طماطم',off:'مزرعة الخير',q:100,b:10,pi:takeNo('p'),bt:Date.now(),x:0});
S.stock.push({id:uid(),no:takeNo('d'),d:t,t:Date.now(),item:'خيار',off:'مكتب النور',q:60,b:8,pi:takeNo('p'),bt:Date.now(),x:0});
S.sales.push({id:uid(),inv:takeNo('i'),d:t,shop:'محل الأمانة',off:'مزرعة الخير',item:'طماطم',q:5,b:10,s:13,bt:Date.now(),src:'stock',bid:S.stock[0].id,x:0});
S.vch.push({id:uid(),k:'q',no:takeNo('q'),d:t,w:'محل الأمانة',a:10,m:'cash',r:0});S.lastBackup=0;S._rev=revNow();save()})()"""
ROLE="""([r,ex])=>{if(r=='local')return;SY.on=true;SY.role=r;SY.org='00000000-0000-0000-0000-0000000000aa';SY.uid='u';SY.name='تجربة';SY.v70=1;SY.pa=0;
 SY.sub=ex?{kind:'y1',active:false,days:0}:null;SY.exp=ex?1:0;syRole();try{auHide()}catch(e){}}"""
NAVM="(()=>{const n=$('nav');return{ov:Math.max(0,n.scrollWidth-n.clientWidth),tabs:n.querySelectorAll('button:not(.nback)').length,page:Math.max(0,document.documentElement.scrollWidth-innerWidth)}})()"
with sync_playwright() as pw:
    br=pw.chromium.launch()
    # ================= (أ) + (د): لكل دور — شريط التبويبات والصلاحيات =================
    P71=json.load(open(os.path.join(HERE,'perm_v79.json')))  # v79: = perm_v71 + slog، و«فاتورة بيع مخزون» (نموذج إنشاء) مخفية عن المحاسب والمنتهية
    for role,ex in [('local',0),('owner',0),('owner',1),('dallal',0),('dallal',1),('accountant',0)]:
        nm=role+('_exp' if ex else '');c,p=newp(br);p.evaluate(SEED);p.evaluate(ROLE,[role,ex]);p.wait_for_timeout(150)
        if nm in P71:
            cur=p.evaluate("ks=>Object.fromEntries(ks.map(k=>[k,syCan(k)]))",list(P71[nm].keys()))
            diff={k:(P71[nm][k],cur[k]) for k in P71[nm] if P71[nm][k]!=cur[k]}
            ck(f'(د) {nm}: صلاحيات كل الشاشات مطابقة لـ v71 ({len(cur)} شاشة)',not diff,diff)
        keys=p.evaluate("['home'].concat(Object.keys(viewMap()).filter(k=>k!='home'&&k!='fnd'&&syCan(k)))")
        bad={}
        for k in keys:
            p.evaluate(f"try{{$('m').style.display='none'}}catch(e){{}};go('{k}')");p.wait_for_timeout(60)
            m=p.evaluate(NAVM)
            if m['ov']>0 or m['tabs']>3 or m['page']>0:bad[k]=m
        ck(f'(أ) {nm}: لا تجاوز أفقي لشريط التبويبات ولا للصفحة بعرض 390، وأقصى 3 تبويبات ({len(keys)} شاشة)',not bad,bad)
        p.set_viewport_size({'width':360,'height':800});bad={}
        for k in keys:
            p.evaluate(f"go('{k}')");p.wait_for_timeout(30);m=p.evaluate(NAVM)
            if m['ov']>0:bad[k]=m
        ck(f'(أ) {nm}: ولا بعرض 360',not bad,bad);p.set_viewport_size({'width':390,'height':820})
        hid=p.evaluate("SC.filter(s=>s.subs.length>1).map(s=>s.id+(isHub(s)?'':'!'))")  # v81: كل قسم فيه أكثر من شاشة = قائمة صفوف
        ck(f'{nm}: كل قسم فيه أكثر من شاشة صار قائمة صفوف (v81)',all(not x.endswith('!') for x in hid),hid)
        if role=='dallal' and not ex:
            ck('الموظف: الأقسام كما في v71 (مخزون، بيع، طلبات، سجل، الإعدادات للمظهر فقط)',p.evaluate("SC.map(s=>s.id).join(',')")=='stk,inv,ord,log,set',p.evaluate("SC.map(s=>s.id).join(',')"))
            p.evaluate("go('h_set')");t=p.inner_text('#app')
            ck('الموظف: الإعدادات = بيانات المنشأة (قراءة) والمظهر فقط',p.evaluate("[...document.querySelectorAll('.hrow')].map(b=>b.dataset.k).join()")=='sme,sui,skp',p.evaluate("[...document.querySelectorAll('.hrow')].map(b=>b.dataset.k).join()"))
            p.evaluate("go('h_stk')");ks=p.evaluate("[...document.querySelectorAll('.hrow')].map(b=>b.dataset.k).join()")
            ck('الموظف: بطاقات المخزون بلا «الدفعات المباعة»',ks=='sti,stk,sdy,dmg',ks)
            sm=p.inner_text('.hub');ck('الموظف: ملخصات البطاقات بلا مبالغ',not any(w in sm for w in['ر.س','ربح','رصيد']),sm)
            p.evaluate("go('home')");ck('الموظف: لا تحذير نسخة احتياطية (ليست من صلاحياته)',not vis(p,'#bkw'))
            p.screenshot(path=f'{SHOT}/t72_home_dallal.png')
        if role=='accountant':
            p.evaluate("go('h_set')");p.wait_for_timeout(100)
            ck('المحاسب: شريط أصفر أعلى الإعدادات',vis(p,'#cfg_ro') and p.inner_text('#cfg_ro')=='تقدر تشوف الإعدادات، تغييرها للمالك' and p.evaluate("$('app').querySelector('.ybar')===$('app').querySelector('#cfg_ro')"))
            ks=p.evaluate("[...document.querySelectorAll('.hrow')].map(b=>b.dataset.k).join()")
            ck('المحاسب: الإعدادات بلا ما لا يراه (الأصناف، العملاء والموردين، المستخدمين، النسخ) — كما v71',ks=='sme,sui,skp,aud',ks)
            p.screenshot(path=f'{SHOT}/t72_cfg_accountant.png')
        if role=='owner' and not ex:
            p.evaluate("go('h_set')");p.wait_for_timeout(100)
            ck('المالك: الإعدادات مجمّعة بعناوين (الحساب، المنشأة، القوائم، للمدير فقط)',p.evaluate("[...document.querySelectorAll('.hgh')].map(x=>x.innerText).join('|')")=='الحساب|المنشأة|القوائم|للمدير فقط|الدعم')
            ks=p.evaluate("[...document.querySelectorAll('.hrow')].map(b=>b.dataset.k).join()")
            ck('المالك: كل سطور الإعدادات (مدير المنصة فقط يرى لوحة المنصة)',ks=='sus,sbk,sme,sui,skp,set,sct,aud',ks)
            ck('المالك: لا شريط المحاسب',not vis(p,'#cfg_ro'))
            r=p.evaluate("(()=>{const b=document.querySelector('.hrow');return{ic:!!b.querySelector('.hic svg'),t:b.querySelector('b').innerText,s:b.querySelector('small').innerText,a:b.querySelector('.har').innerText}})()")
            ck('سطر الإعدادات: أيقونة + عنوان + ملخص + سهم',r['ic'] and r['t'] and r['a']=='‹',r)
            ck('ملخص «الأصناف» = العدد',p.inner_text('#hs_set')=='3 صنف',p.inner_text('#hs_set'))
            p.screenshot(path=f'{SHOT}/t72_cfg_owner.png')
            p.click(".hrow[data-k='sui']");p.wait_for_timeout(150)
            ck('بطاقة → شاشة مركّزة بزر رجوع للقسم',p.evaluate("tab")=='sui' and vis(p,'#nback') and 'الإعدادات' in p.inner_text('#nback'))
            p.click('#nback');p.wait_for_timeout(150);ck('زر الرجوع يعيد لقائمة الإعدادات',p.evaluate("tab")=='h_set')
            p.evaluate("go('sui')");p.go_back();p.wait_for_timeout(250);ck('رجوع المتصفح من الشاشة المركّزة يعود للقائمة',p.evaluate("tab")=='h_set',p.evaluate("tab"))
    # ================= الرئيسية والأقسام (محلي) =================
    c,p=newp(br);p.evaluate(SEED);p.evaluate("go('home')");p.wait_for_timeout(150)
    ck('الرئيسية: بطاقة «الأصناف» تفتح شاشة الأصناف مباشرة',(p.click(".tl[data-sec='itm']"),p.wait_for_timeout(150),p.evaluate("tab"))[2]=='set')
    p.evaluate("go('home')");ck('الرئيسية: لا بطاقة «الإعدادات» (الترس فقط)',not p.evaluate("!!document.querySelector(\".tl[data-sec='set']\")"))
    p.click("#hd [aria-label='الإعدادات']");p.wait_for_timeout(150);ck('الترس يفتح قائمة الإعدادات',p.evaluate("tab")=='h_set')
    p.evaluate("go('home')");p.click(".tl[data-sec='stk']");p.wait_for_timeout(150)
    ks=p.evaluate("[...document.querySelectorAll('.hrow')].map(b=>b.dataset.k).join()")
    ck('المخزون: شاشة بطاقات (إدخال، المتوفر، اليومية، المباعة، التالف) بلا تبويبات',p.evaluate("tab")=='h_stk' and ks=='sti,stk,sdy,sld,dmg' and p.evaluate(NAVM)['tabs']==0,ks)
    ck('ملخص «المخزون المتوفر» = عدد الدفعات',p.inner_text('#hs_stk').startswith('2'),p.inner_text('#hs_stk'))
    p.screenshot(path=f'{SHOT}/t72_hub_stk.png')
    for sec,exp in [('rep','rep,rall,rmv,rpn'),('vch','vs,vq,jrn,cus')]:
        p.evaluate(f"go('h_{sec}')");ks=p.evaluate("[...document.querySelectorAll('.hrow')].map(b=>b.dataset.k).join()")
        ck(f'قسم {sec}: شاشة بطاقات',ks==exp,ks)
    # v80: التحذير صار شريطاً خفيفاً بزرين («حفظ نسخة الآن» و«لاحقاً») — الفحوص التفصيلية في t80
    p.evaluate("go('home')");ck('تحذير النسخة الاحتياطية: شريط خفيف في الرئيسية',vis(p,'#bkw') and p.evaluate("$('bkw').getBoundingClientRect().height")<110)
    cnt={t:p.evaluate(f"go('{t}'),document.querySelectorAll('#bkw,.bkw').length") for t in['sti','inv','sls','stk','h_stk','sdy']}
    ck('تحذير النسخة لا يتكرر فوق الشاشات',not any(cnt.values()),cnt)
    p.evaluate("go('home')");p.click('#bkw_later');p.wait_for_timeout(150);ck('«لاحقاً» يخفي التحذير',not vis(p,'#bkw'));p.evaluate("localStorage.removeItem('tj_bk_snz')")
    # ================= (ب) الطلبات =================
    p.evaluate("OD.ed=null;go('ord')");p.wait_for_timeout(150);p.click('#od_new');p.wait_for_timeout(150)
    ck('(ب) نموذج الطلب: الصنف والعدد فقط (بلا وحدة ولا سعر)',p.evaluate("!document.querySelector('[id^=of_u],[id^=of_p]')") and 'الوحدة' not in p.inner_text('#of') and 'السعر' not in p.inner_text('#of'))
    p.click('#of_add');p.wait_for_timeout(100)
    ck('(ب) «＋ صنف» والسطر فاضٍ: تنبيه ولا سطر جديد',vis(p,'#of_lw') and p.inner_text('#of_lw')=='أكمل الصنف والعدد أولاً' and p.evaluate("OD.ed.L.length")==1)
    p.evaluate("(()=>{const e=$('of_i0');e.focus();e.value='طماطم';e.dispatchEvent(new InputEvent('input',{inputType:'insertReplacementText',bubbles:true}))})()");p.wait_for_timeout(100)
    ck('(ب) اختيار الصنف من الاقتراحات ينقل المؤشر لخانة العدد',p.evaluate("document.activeElement.id")=='of_q0',p.evaluate("document.activeElement.id"))
    p.click('#of_add');p.wait_for_timeout(100);ck('(ب) صنف بلا عدد: «＋ صنف» يرفض ويركّز على العدد',p.evaluate("OD.ed.L.length")==1 and p.evaluate("document.activeElement.id")=='of_q0')
    p.fill('#of_i0','طماطم');p.press('#of_i0','Enter');ck('(ب) Enter على الصنف ينقل للعدد',p.evaluate("document.activeElement.id")=='of_q0')
    p.fill('#of_q0','40');p.press('#of_q0','Enter');p.wait_for_timeout(100)
    ck('(ب) Enter على العدد يفتح سطراً جديداً جاهزاً (المؤشر في الصنف)',p.evaluate("OD.ed.L.length")==2 and p.evaluate("document.activeElement.id")=='of_i1')
    p.press('#of_q1','Enter');p.click('#of_add');p.wait_for_timeout(100);ck('(ب) لا سطور فاضية متراكمة',p.evaluate("OD.ed.L.length")==2)
    p.fill('#of_i1','بصل');p.fill('#of_q1','');p.fill('#of_s','محل الأمانة');p.click('#of_b');p.wait_for_timeout(150)
    ck('(ب) العدد إلزامي',vis(p,'#of_x') and 'العدد' in p.inner_text('#of_x'),p.inner_text('#of_x') if vis(p,'#of_x') else '')
    p.fill('#of_q1','15');p.fill('#of_s','مطعم الريم');p.click('#of_b');p.wait_for_timeout(200)
    ck('(ب) عميل غير موجود: سؤال «عميل جديد: [الاسم]، تضيفه لقائمة العملاء؟»',vis(p,'#onc_y') and 'عميل جديد: مطعم الريم، تضيفه لقائمة العملاء؟' in p.inner_text('#m'))
    p.screenshot(path=f'{SHOT}/t72_ord_newcus.png');p.click('#onc_n');p.wait_for_timeout(200)
    o=p.evaluate("S.ord.find(o=>o.shop=='مطعم الريم')")
    ck('(ب) «لا»: الطلب محفوظ والاسم في الطلب فقط',o and not p.evaluate("S.shops.includes('مطعم الريم')") and [(l['item'],l['q']) for l in o['L']]==[('طماطم',40),('بصل',15)] and all(set(l)=={'item','q'} for l in o['L']),o)
    p.evaluate(f"ordEdit({o['id']})");p.wait_for_timeout(100);p.click('#of_b');p.wait_for_timeout(200)
    ck('(ب) تعديل طلب بنفس العميل لا يكرّر السؤال',not vis(p,'#onc_y') and p.evaluate("OD.ed")is None)
    p.click('#od_new');p.wait_for_timeout(100);p.fill('#of_s','فندق النخيل');p.fill('#of_i0','خيار');p.fill('#of_q0','30');p.click('#of_b');p.wait_for_timeout(150);p.click('#onc_y');p.wait_for_timeout(200)
    ck('(ب) «نعم»: يُضاف لقائمة العملاء',p.evaluate("S.shops.includes('فندق النخيل')") and p.evaluate("S.ord.some(o=>o.shop=='فندق النخيل')"))
    p.click('#od_new');p.wait_for_timeout(100)
    ck('(ب) العميل الجديد يظهر في اقتراحات الطلبات',p.evaluate("[...document.querySelectorAll('#of_shops option')].some(o=>o.value=='فندق النخيل')"))
    p.evaluate("OD.ed=null;go('inv')");p.wait_for_timeout(100)
    ck('(ب) ويظهر في اقتراحات الفواتير',p.evaluate("[...document.querySelectorAll('datalist option')].some(o=>o.value=='فندق النخيل')"))
    # طلب قديم من v71 بوحدة وسعر: يبقى مخزناً ولا يُعرض
    p.evaluate("S.ord.push({id:777,d:ordTom(),shop:'محل الأمانة',st:'n',L:[{item:'خيار',q:20,u:'كرتون',p:9}],note:'',bt:Date.now()});save();go('ord')");p.wait_for_timeout(100)
    t=p.inner_text('#app');ck('(ب) طلب قديم بوحدة وسعر: لا تُعرض الوحدة ولا السعر','كرتون' not in t and 'خيار' in t)
    p.evaluate("ordEdit(777)");p.wait_for_timeout(100);p.fill('#of_q0','25');p.click('#of_b');p.wait_for_timeout(150)
    ck('(ب) تعديل الطلب القديم يُبقي الوحدة والسعر المخزنة (بلا ترحيل)',p.evaluate("JSON.stringify(S.ord.find(o=>o.id==777).L[0])")=='{"item":"خيار","q":25,"u":"كرتون","p":9}',p.evaluate("JSON.stringify(S.ord.find(o=>o.id==777).L[0])"))
    p.evaluate("go('ordt')");p.wait_for_timeout(150)
    T={g['item']:(g['q'],len({c['s'] for c in g['c']})) for g in p.evaluate("ordTot()")}  # v73: c قائمة (عميل، مطلوب، متوفر)
    ck('(ب) الإجمالي لكل صنف على كل العملاء مع عدد العملاء',T=={'طماطم':(40,1),'بصل':(15,1),'خيار':(55,2)},T)
    hd=p.evaluate("[...document.querySelectorAll('#ord_tot thead th')].map(x=>x.innerText.trim())")
    ck('(ب) جدول الإجمالي (v77): الصنف | مطلوب | متوفر | باقي',hd==['الصنف','مطلوب','متوفر','باقي'],hd)
    ck('(ب) جدول الإجمالي بخطوط واضحة',p.evaluate("(td=>parseFloat(getComputedStyle(td).borderBottomWidth)>0&&parseFloat(getComputedStyle(td).borderLeftWidth)>0)(document.querySelector('#ord_tot tbody td'))"))
    ft=p.inner_text('#ord_tot tfoot');ck('(ب) صف إجمالي أسفل الجدول (3 صنف · 110)','3 صنف' in ft and '110' in ft,ft)
    ck('(ب) الإجمالي بلا وحدة ولا سعر','كرتون' not in p.inner_text('#ord_tot'))
    p.screenshot(path=f'{SHOT}/t72_ord_totals.png')
    p.evaluate("SV.L=[];svPersist();ordInv(777)");p.wait_for_timeout(200);p.evaluate("$('m').style.display='none'")
    sv=p.evaluate("SV.L");ck('(ب) التحويل لفاتورة: الصنف والعدد فقط والسعر بمنطق الفاتورة',[(l['item'],l['q'],l['s']) for l in sv]==[('خيار',25,None)],sv)
    p.evaluate("svReset();svPersist()")
    # ================= (ج) فاتورة البيع من المخزون =================
    p.evaluate("go('sls');SV.open=1;SV.shop='محل الأمانة';SV.L=[{item:'طماطم',q:10,bi:S.stock[0].id,s:null,r:3},{item:'خيار',q:5,bi:S.stock[1].id,s:12,r:null}];svPersist();render()");p.wait_for_timeout(150)
    hd=p.evaluate("[...document.querySelectorAll('#sv_tbl thead th')].map(x=>x.innerText.trim())")
    ck('(ج) جدول الفاتورة: # | الصنف | العدد | سعر الوحدة | الإجمالي | إجراءات',hd==['#','الصنف','العدد','سعر الوحدة','الإجمالي','إجراءات'],hd)
    rows=p.evaluate("[...document.querySelectorAll('#sv_tbl tbody tr')].map(r=>[...r.cells].map(c=>c.innerText.trim()))")
    ck('(ج) الأسطر: الرقم والصنف والعدد وسعر الوحدة والإجمالي',[r[0] for r in rows]==['1','2'] and rows[0][1].startswith('طماطم') and rows[0][2]=='10' and rows[0][3]=='13' and rows[0][4]=='130' and rows[1][3]=='12' and rows[1][4]=='60',rows)
    ck('(ج) لا رقم دفعة (د-) في جدول الفاتورة','د-' not in p.inner_text('#sv_tbl'))
    ck('(ج) سطور غير محفوظة: علامة «لم تُحفظ بعد» ولون مختلف',p.evaluate("[...document.querySelectorAll('#sv_tbl tbody tr')].every(r=>r.classList.contains('uns')&&r.innerText.includes('لم تُحفظ بعد'))") and p.evaluate("getComputedStyle(document.querySelector('#sv_tbl tr.uns td')).backgroundColor!=getComputedStyle(document.querySelector('#sv_tbl tfoot td')).backgroundColor"))
    ft=p.evaluate("[...document.querySelectorAll('#sv_tbl tfoot td')].map(c=>c.innerText.trim())")
    ck('(ج) صف الإجمالي: عدد الأصناف ومجموع العدد ومجموع المبلغ',ft[1]=='2 صنف' and ft[2]=='15' and ft[4]=='190',ft)
    ck('(ج) رأس الجدول وصف الإجمالي ثابتان',p.evaluate("getComputedStyle(document.querySelector('#sv_tbl thead th')).position")=='sticky' and p.evaluate("getComputedStyle(document.querySelector('#sv_tbl tfoot td')).position")=='sticky')
    ck('(ج) القلم بجانب علامة الحذف',p.evaluate("[...document.querySelectorAll('#sv_tbl tbody .ia')].every(a=>a.querySelector('.ie')&&a.querySelector('.id'))"))
    p.screenshot(path=f'{SHOT}/t72_sls_table.png')
    p.click("#sv_tbl tbody tr:nth-child(1) .ie");p.wait_for_timeout(150)
    ck('(ج) القلم يفتح تعديل العدد والسعر',vis(p,'#sve_q') and p.input_value('#sve_q')=='10' and p.input_value('#sve_s')=='')
    p.fill('#sve_q','12');p.fill('#sve_s','15');p.click('#sve_b');p.wait_for_timeout(150)
    ck('(ج) التعديل يغيّر السطر نفسه (لا حذف وإعادة)',p.evaluate("JSON.stringify(SV.L.map(l=>[l.item,l.q,l.s]))")=='[["طماطم",12,15],["خيار",5,12]]' and p.evaluate("[...document.querySelectorAll('#sv_tbl tbody tr')][0].cells[4].innerText.trim()")=='180')
    p.click("#sv_tbl tbody tr:nth-child(2) .ie");p.wait_for_timeout(150);p.fill('#sve_q','999');p.click('#sve_b');p.wait_for_timeout(150)
    ck('(ج) تعديل يتجاوز المتوفر يُرفض ويبقى السطر كما هو',vis(p,'#sve_x') and 'فقط' in p.inner_text('#sve_x') and p.evaluate("SV.L[1].q")==5)
    p.fill('#sve_q','abc');p.click('#sve_b');ck('(ج) عدد غير صحيح يُرفض',p.evaluate("SV.L[1].q")==5);p.evaluate("$('m').style.display='none'")
    p.click("#sv_tbl tbody tr:nth-child(2) .ie");p.wait_for_timeout(100);p.fill('#sve_s','');p.click('#sve_b');p.wait_for_timeout(100)
    ck('(ج) سعر فارغ = الربح التلقائي',p.evaluate("SV.L[1].s")is None and p.evaluate("SV.L[1].r")is not None)
    p.click("#sv_tbl tbody tr:nth-child(2) .id");p.wait_for_timeout(100);ck('(ج) علامة الحذف تحذف السطر',p.evaluate("SV.L.length")==1)
    p.set_viewport_size({'width':320,'height':820});p.evaluate("render()");p.wait_for_timeout(100)
    m=p.evaluate("""(()=>{const w=document.querySelector('#sv_tbl').parentElement;w.scrollLeft=-9999;const W=w.getBoundingClientRect(),I=document.querySelector('#sv_tbl tbody .c-i').getBoundingClientRect(),T=document.querySelector('#sv_tbl tbody .c-t').getBoundingClientRect();
      return{scroll:w.scrollWidth>w.clientWidth,inI:I.left>=W.left-1&&I.right<=W.right+1,inT:T.left>=W.left-1&&T.right<=W.right+1,page:document.documentElement.scrollWidth-innerWidth}})()""")
    ck('(ج) جوال ضيق: تمرير أفقي داخل الجدول والصنف والإجمالي ظاهران دائماً',m['scroll'] and m['inI'] and m['inT'] and m['page']<=0,m)
    p.set_viewport_size({'width':390,'height':820});p.evaluate("render()")
    n0=p.evaluate("S.n.i");p.evaluate("svSave()");p.wait_for_timeout(300);p.evaluate("try{$('cfy').click()}catch(e){}");p.wait_for_timeout(300)
    inv=p.evaluate("S.sales.filter(s=>s.inv==S.n.i-1&&!s.x).map(s=>[s.item,s.q,s.s,s.bid==S.stock[0].id])")
    ck('(ج) «حفظ وإصدار»: الأسطر صارت فاتورة مثبتة برقمها (ورقم الدفعة مخزن فيها)',p.evaluate("S.n.i")==n0+1 and inv==[['طماطم',12,15,True]] and 'فاتورة '+str(p.evaluate("ni(S.n.i-1)")) in p.inner_text('#m'),[inv,p.inner_text('#m')[:120]])
    p.evaluate("$('m').style.display='none';render()");ck('(ج) بعد الحفظ لا أسطر «لم تُحفظ بعد»',not p.evaluate("!!document.querySelector('#sv_tbl')"))
    # ================= (ج) الفاتورة المباشرة =================
    p.evaluate("S.draft.mode='direct';S.draft.lines=[{shop:'محل الأمانة',off:'مزرعة الخير',item:'طماطم',q:10,b:5,s:7},{shop:'فندق النخيل',off:'مكتب النور',item:'بصل',q:8,b:2,s:3}];save();go('inv')");p.wait_for_timeout(150)
    hd=p.evaluate("[...document.querySelectorAll('#dl_tbl thead th')].map(x=>x.innerText.trim())")
    ck('(ج) المباشرة: نفس أعمدة الجدول',hd==['#','الصنف','العدد','سعر الوحدة','الإجمالي','إجراءات'],hd)
    ck('(ج) المباشرة: صفوف العملاء + «لم تُحفظ بعد»',p.evaluate("document.querySelectorAll('#dl_tbl tr.grp').length")==2 and p.evaluate("document.querySelectorAll('#dl_tbl tr.uns').length")==2)
    ft=p.evaluate("[...document.querySelectorAll('#dl_tbl tfoot td')].map(c=>c.innerText.trim())");ck('(ج) المباشرة: صف الإجمالي',ft[1]=='2 صنف' and ft[2]=='18' and ft[4]=='94',ft)
    p.click("#dl_tbl tr.uns .ie");p.wait_for_timeout(150);p.fill('#ed_q','11');p.fill('#ed_s','8');p.evaluate("document.querySelector('#m button:not(.alt)').click()");p.wait_for_timeout(150);cfy(p)
    ck('(ج) المباشرة: القلم يعدّل العدد والسعر',p.evaluate("[S.draft.lines[0].q,S.draft.lines[0].s]")==[11,8])
    p.evaluate("S.draft.d='2026-11-23';DCH.draft=0;render()");ck('(ج) المباشرة: تاريخ مسودة قديم يرجع لليوم',p.evaluate("S.draft.d==rToday()"))
    p.screenshot(path=f'{SHOT}/t72_inv_table.png')
    # ================= (ج) فاتورة المخزون (الشراء) + التاريخ =================
    p.evaluate("S.draft.lines=[];S.draft.mode='stock';S.sd.d='2026-11-23';S.sd.lines=[{off:'مزرعة الخير',item:'طماطم',q:100,b:10},{off:'مكتب النور',item:'خيار',q:40,b:0,pp:1}];save();go('sti')");p.wait_for_timeout(150)
    ck('(ج) المخزون: التاريخ يبدأ بتاريخ اليوم (الرياض) لا تاريخ المسودة القديم',p.evaluate("S.sd.d==rToday()") and p.input_value('#sd_d')==p.evaluate("rToday()"),p.evaluate("S.sd.d"))
    p.fill('#sd_d','2026-12-01');p.evaluate("$('sd_d').dispatchEvent(new Event('change'))");p.evaluate("go('home');go('sti')")
    ck('(ج) المخزون: تاريخ غيّره المستخدم عمداً في الجلسة يبقى',p.evaluate("S.sd.d")=='2026-12-01')
    p.reload();p.wait_for_timeout(600);p.evaluate("try{auHide()}catch(e){};go('sti')");p.wait_for_timeout(150)
    ck('(ج) المخزون: بعد إعادة الفتح يرجع لتاريخ اليوم',p.evaluate("S.sd.d==rToday()"))
    # v74: أسطر المسودة القديمة (S.sd.lines) لا تظهر في الجدول بل في بطاقة «أسطر من نسخة سابقة»، وتُدخل للمخزون بزرها؛
    # بعدها يصير الجدول من دفعات المخزون الفعلية (نفس الأعمدة) — تُفحص هنا بعد الإدخال
    ck('(ج) المخزون v74: أسطر النسخة السابقة في بطاقة مستقلة (لا تضيع)',vis(p,'#sd_leg') and p.evaluate("S.sd.lines.length")==2)
    p.evaluate("sdLegacy()");p.wait_for_timeout(150)
    hd=p.evaluate("[...document.querySelectorAll('#sl_tbl thead th')].map(x=>x.innerText.trim())")
    ck('(ج) المخزون: نفس أعمدة الجدول',hd==['#','الصنف','العدد','سعر الوحدة','الإجمالي','إجراءات'],hd)
    rows=p.evaluate("[...document.querySelectorAll('#sl_tbl tbody tr:not(.grp)')].map(r=>[...r.cells].map(c=>c.innerText.trim()))")
    ck('(ج) المخزون: السعر غير الواصل «لم يصل» والإجمالي «—»','لم يصل' in rows[1][3] and rows[1][4]=='—' and rows[0][4]=='1,000',rows)
    p.click("#sl_tbl tbody tr:not(.grp) .ie");p.wait_for_timeout(150);p.fill('#ed_q','120');p.evaluate("$('ed_ok').click()");p.wait_for_timeout(150);cfy(p)
    B0=p.evaluate("S.sd.ids[0]")
    ck('(ج) المخزون: القلم يعدّل العدد (v74: الدفعة نفسها في المخزون)',p.evaluate("id=>S.stock.find(b=>b.id==id).q",B0)==120)
    # v74: السطر صار دفعة محفوظة فوراً، فلا علامة «لم تُحفظ بعد» بل «في المخزون ✓» (تغيّر السلوك بطلب المالك)
    ck('(ج) المخزون v74: لا «لم تُحفظ بعد» — كل سطر «في المخزون ✓»',p.evaluate("[...document.querySelectorAll('#sl_tbl tbody tr:not(.grp)')].every(r=>!r.classList.contains('uns')&&r.innerText.includes('في المخزون'))"))
    p.screenshot(path=f'{SHOT}/t72_sti_table.png')
    # إرجاع الحالة كما كانت لبقية الاختبارات: إلغاء الدفعتين وإغلاق الفاتورة المفتوحة
    p.evaluate("S.sd.ids.forEach(id=>{const b=S.stock.find(x=>x.id==id);if(b)b.x=1});S.sd.ids=[];S.sd.P={};S.sd.lines=[];save()")
    # ================= XSS في الجداول والطلبات =================
    X='<img src=x onerror=window.__x=1>'
    p.evaluate("x=>{S.draft.mode='direct';S.draft.lines=[{shop:x,off:x,item:x,q:1,b:1,s:2}];S.ord.push({id:778,d:ordTom(),shop:x,st:'n',L:[{item:x,q:1}],note:x,bt:Date.now()});SV.open=1;SV.L=[{item:x,q:1,bi:S.stock[1].id,s:9,r:null}];save();svPersist()}",X)
    for t in['inv','sls','ord','ordt','h_stk','h_set','home']:p.evaluate(f"go('{t}')");p.wait_for_timeout(80)
    p.evaluate("svEd(0)");p.wait_for_timeout(100)
    ck('XSS: أسماء خبيثة في الجداول والطلبات لا تُنفَّذ',not p.evaluate("!!window.__x"))
    c.close()
    ck('بلا أخطاء صفحة',not ERR,ERR)
    br.close()
bad=[n for n,o in R if not o]
print('RESULT',len(R)-len(bad),'/',len(R),bad)
