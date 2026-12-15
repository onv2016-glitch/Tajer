"""v73: واجهة وتقارير فقط — اختبارات المتصفح (بلا خادم: الأدوار تُحاكى بـ SY.on مع خادم وهمي ميت، مثل t72).
1) المستودع: لا صور مرفوعة غير أيقونات التطبيق، و.gitignore يمنع اللقطات، والاختبارات تكتب لقطاتها في /tmp.
2) منع تحديد النص بالضغط الطويل (الصفحة كلها) مع بقاء الحقول قابلة للكتابة والنسخ واللصق، والـ PDF كما هو.
3) حذف زري «½» ودوالهما.
4) الطلبات: مطلوب ومتوفر بلا تاريخ ولا حالة، «مسح الكل»، الإجمالي (مطلوب|متوفر|ناقص)، التحويل بالمتوفر.
5) فاتورة البيع: التاريخ تلقائي (اليوم) مع «✎»، والربح التلقائي بجانب العميل.
6) ترتيب الرئيسية: الطلبات ثم المخزون ثم إنشاء فاتورة بيع (والصلاحيات = perm_v71.json).
7) الصندوق: الكاش والبنك جنب بعض، تبويبان فقط، كل المعلومات باقية، bnk يفتح نفس الشاشة.
8) كشف PDF لجميع العملاء/الموردين: الأرقام من acc/ledger وتطابق الرئيسية والكشف الفردي، قراءة فقط، لا يظهر للموظف.
+ لا تجاوز أفقي بعرض 390 و360 للشاشات المتغيرة لكل دور، XSS، بلا أخطاء صفحة. لقطات في $SHOTS (/tmp افتراضياً)."""
import os,re,json,subprocess
from playwright.sync_api import sync_playwright
URL=os.environ.get('URL','http://127.0.0.1:8099/index.html');SHOT=os.environ.get('SHOTS','/tmp')
HERE=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.dirname(HERE)
R=[];ERR=[]
def ck(n,ok,info=''):
    R.append((n,bool(ok)));print(('PASS ' if ok else 'FAIL ')+n,'' if ok else info)
def vis(p,s):return p.evaluate("s=>{const e=document.querySelector(s);return !!e&&getComputedStyle(e).display!='none'&&e.getClientRects().length>0}",s)
def cfy(p):
    if vis(p,'#cf'):p.click('#cfy');p.wait_for_timeout(200)
def hide(p):p.evaluate("try{$('m').style.display='none';$('cf').style.display='none'}catch(e){}")
def newp(br,w=390,h=820):
    c=br.new_context(viewport={'width':w,'height':h},device_scale_factor=1);c.add_init_script("window.__SBURL='http://127.0.0.1:9'")
    p=c.new_page();p.on('pageerror',lambda e:ERR.append(str(e)[:150]));p.on('dialog',lambda d:d.accept());p.goto(URL);p.wait_for_timeout(600);p.evaluate("try{auHide()}catch(e){}");return c,p
# بيانات: عملاء وموردون بحركات، طرف صفري بلا حركات (يُحذف من الكشف الجماعي)، وطرف حركاته تتقابل لصفر (يبقى لأن له حركات)
SEED="""(()=>{const t=rToday(),m=t.slice(0,8)+'05'<t?t.slice(0,8)+'05':t,o='2026-01-10';S.shops=['محل الأمانة','بقالة السلام','عميل صفري','مطعم مسدد'];S.offs=['مزرعة الخير','مكتب النور','مورد صفري'];
S.items=[{n:'طماطم',p:0,b:''},{n:'خيار',p:0,b:''},{n:'بصل',p:0,b:''}];
S.stock.push({id:uid(),no:takeNo('d'),d:o,t:Date.now(),item:'طماطم',off:'مزرعة الخير',q:300,b:10,pi:takeNo('p'),bt:Date.now(),x:0});
S.stock.push({id:uid(),no:takeNo('d'),d:o,t:Date.now(),item:'خيار',off:'مكتب النور',q:200,b:8,pi:takeNo('p'),bt:Date.now(),x:0});
const b0=S.stock[0],b1=S.stock[1],sl=(d,shop,b,q,s)=>S.sales.push({id:uid(),inv:takeNo('i'),d,shop,off:b.off,item:b.item,q,b:b.b,s,bt:Date.now(),src:'stock',bid:b.id,x:0});
sl(o,'محل الأمانة',b0,10,13);sl(t,'محل الأمانة',b1,5,12);sl(m,'بقالة السلام',b0,20,12);sl(o,'مطعم مسدد',b1,4,10);
S.sales.push({id:uid(),inv:takeNo('i'),d:t,shop:'بقالة السلام',off:'مكتب النور',item:'بصل',q:30,b:2,s:3,bt:Date.now(),x:0});
S.vch.push({id:uid(),k:'q',no:takeNo('q'),d:t,w:'محل الأمانة',a:50,m:'cash',r:0});S.vch.push({id:uid(),k:'q',no:takeNo('q'),d:o,w:'مطعم مسدد',a:40,m:'bank',r:0});
S.vch.push({id:uid(),k:'s',no:takeNo('s'),d:m,w:'مزرعة الخير',a:500,m:'cash',r:0});
S.box.dp.push({id:uid(),k:'cash',a:1000,d:o,note:'رأس مال'});S.box.tr.push({id:uid(),d:m,from:'cash',to:'bank',a:200});
S.lastBackup=Date.now();S._rev=revNow();save()})()"""
ROLE="""([r,ex])=>{if(r=='local')return;SY.on=true;SY.role=r;SY.org='00000000-0000-0000-0000-0000000000aa';SY.uid='u';SY.name='تجربة';SY.v70=1;SY.pa=0;
 SY.sub=ex?{kind:'y1',active:false,days:0}:null;SY.exp=ex?1:0;syRole();try{auHide()}catch(e){}}"""
NAVM="(()=>{const n=$('nav');return{ov:Math.max(0,n.scrollWidth-n.clientWidth),tabs:n.querySelectorAll('button:not(.nback)').length,page:Math.max(0,document.documentElement.scrollWidth-innerWidth)}})()"

# ================= 1) المستودع =================
tr=subprocess.run(['git','ls-files'],cwd=ROOT,capture_output=True,text=True).stdout.split()
img=[f for f in tr if f.lower().endswith(('.png','.jpg','.jpeg','.webp','.gif'))]
ck('1) لا صور في المستودع غير أيقونات التطبيق',set(img)<={'icon-192.png','icon-512.png'},img)
ck('1) مجلد docs/v72-shots حُذف',not os.path.exists(os.path.join(ROOT,'docs','v72-shots')) and not [f for f in tr if 'shots/' in f])
gi=open(os.path.join(ROOT,'.gitignore'),encoding='utf-8').read()
ck('1) .gitignore يمنع مجلدات اللقطات وصور الاختبارات','*-shots/' in gi and 'tests/**/*.png' in gi)
ig=subprocess.run(['git','check-ignore','-q','docs/v99-shots/a.png'],cwd=ROOT).returncode==0 and subprocess.run(['git','check-ignore','-q','tests/x.png'],cwd=ROOT).returncode==0 and subprocess.run(['git','check-ignore','-q','icon-192.png'],cwd=ROOT).returncode!=0
ck('1) git يتجاهل لقطة جديدة ولا يتجاهل الأيقونة',ig)
src={f:open(os.path.join(HERE,f),encoding='utf-8').read() for f in ['t70.py','t71.py','t72.py','t73.py','shots_v72.py','ux.py']}
ck('1) الاختبارات تكتب لقطاتها في /tmp افتراضياً',all("'SHOTS','/tmp')" in src[f] for f in ['t70.py','t71.py','t72.py','t73.py']) and "'/tmp/tajer_shots'" in src['shots_v72.py'] and "/tmp/ux_" in src['ux.py'])
r=subprocess.run(['python3',os.path.join(HERE,'shots_v72.py'),URL,os.path.join(ROOT,'docs','zz-shots')],capture_output=True,text=True,timeout=60)
ck('1) shots_v72.py يرفض الكتابة داخل المستودع',r.returncode!=0 and not os.path.exists(os.path.join(ROOT,'docs','zz-shots')),r.stdout[-200:]+r.stderr[-200:])

with sync_playwright() as pw:
    br=pw.chromium.launch()
    c,p=newp(br);p.evaluate(SEED);p.evaluate("go('home')");p.wait_for_timeout(150)
    # ================= 2) منع التحديد =================
    us=p.evaluate("(()=>{const g=e=>getComputedStyle(e).userSelect||getComputedStyle(e).webkitUserSelect;return{body:g(document.body),h:g(document.querySelector('#app')),tc:getComputedStyle(document.body).webkitTouchCallout}})()")
    ck('2) الصفحة: user-select:none و-webkit-touch-callout:none',us['body']=='none' and us['h']=='none' and us['tc'] in ('none',None),us)
    p.evaluate("go('rall')");p.wait_for_timeout(120)
    TXT="(()=>{const e=[...document.querySelectorAll('#app h1,#app h2,#app td,#app small,#app span')].find(x=>x.innerText.trim().length>3&&!x.closest('button,input,a')&&x.getBoundingClientRect().width>20);e.id=e.id||'__t';return '#'+e.id})()"
    tsel=p.evaluate(TXT);p.dblclick(tsel);p.wait_for_timeout(80);sel=p.evaluate("String(getSelection())")
    ck('2) النقر المزدوج/الضغط على نص عادي لا يحدده',sel=='',sel)
    p.mouse.move(5,5);bb=p.query_selector(tsel).bounding_box()
    p.mouse.move(bb['x']+bb['width']-2,bb['y']+bb['height']/2);p.mouse.down();p.wait_for_timeout(700);p.mouse.move(bb['x']+2,bb['y']+bb['height']/2);p.mouse.up()
    ck('2) الضغط الطويل مع السحب على نص لا يحدده',p.evaluate("String(getSelection())")=='')
    p.evaluate("go('sbk')");p.wait_for_timeout(150)
    ck('2) خانة لصق النسخة الاحتياطية قابلة للتحديد',p.evaluate("getComputedStyle($('bk')).userSelect")=='text')
    p.fill('#bk','نص {"a":1} للتجربة');p.evaluate("$('bk').select()")
    ck('2) الكتابة والتحديد داخل textarea يعملان',p.input_value('#bk')=='نص {"a":1} للتجربة' and p.evaluate("$('bk').selectionEnd-$('bk').selectionStart")==len('نص {"a":1} للتجربة'))
    p.evaluate("$('bk').value=''");p.focus('#bk');p.evaluate("""(()=>{const t=$('bk'),d=new DataTransfer();d.setData('text/plain','{"lx":2}');const e=new ClipboardEvent('paste',{clipboardData:d,bubbles:true,cancelable:true});
      if(t.dispatchEvent(e)){t.setRangeText('{"lx":2}',t.selectionStart,t.selectionEnd,'end');t.dispatchEvent(new Event('input',{bubbles:true}))}})()""")
    ck('2) اللصق في خانة النسخة الاحتياطية لا يُمنع',p.input_value('#bk')=='{"lx":2}',p.input_value('#bk'))
    p.evaluate("$('bk').value=''")
    p.evaluate("go('sls');SV.open=1;render()");p.wait_for_timeout(100);p.fill('#svt','عميل نسخ');p.evaluate("$('svt').select()")
    ck('2) حقل input عادي: كتابة وتحديد',p.input_value('#svt')=='عميل نسخ' and p.evaluate("getComputedStyle($('svt')).userSelect")=='text' and p.evaluate("$('svt').selectionEnd")==8)
    ck('2) select قابل للاستخدام',p.evaluate("getComputedStyle(document.querySelector('select')||document.createElement('select')).userSelect")!='none' if p.query_selector('select') else True)
    ck('2) رسائل «انسخ يدوياً» (كلمة المؤقتة والأكواد) قابلة للتحديد',p.evaluate("(()=>{const a=document.createElement('div');a.id='us_ok';const b=document.createElement('div');b.id='pl_codes';document.body.append(a,b);const r=[a,b].map(e=>getComputedStyle(e).userSelect);a.remove();b.remove();return r})()")==['text','text'])
    pd=p.evaluate("(()=>{const h=mkDoc('اختبار','',rToday(),'<table><tr><td>1</td></tr></table>',null,{});return{u:/user-select/.test(h),t:h.includes('<table>')}})()")
    ck('2) مستند PDF/الطباعة بلا user-select ومحتواه كما هو',not pd['u'] and pd['t'],pd)
    pc=p.evaluate("[...document.styleSheets].flatMap(s=>{try{return[...s.cssRules]}catch(e){return[]}}).filter(r=>r.media&&/print/.test(r.media.mediaText)).map(r=>r.cssText).join('').includes('user-select')")
    ck('2) قواعد الطباعة لم تُمس',not pc)
    # ================= 3) ½ =================
    p.evaluate("go('sls');SV.open=1;SV.shop='محل الأمانة';SV.L=[{item:'طماطم',q:5,bi:S.stock[0].id,s:null,r:3}];svPersist();render()");p.wait_for_timeout(100)
    t=p.inner_text('#app')
    ck('3) لا زري «½» في فاتورة البيع','½' not in t and 'نصف المتوفر' not in t,t[:200])
    ck('3) الدوال svHalf/svHalfGo محذوفة',p.evaluate("typeof svHalf=='undefined'&&typeof svHalfGo=='undefined'"))
    ck('3) «مسح الأصناف» باقٍ',p.evaluate("[...document.querySelectorAll('#app button')].some(b=>b.innerText.trim()=='مسح الأصناف')"))
    html=open(os.path.join(ROOT,'index.html'),encoding='utf-8').read()
    ck('3) لا أثر لـ svHalf في الكود',('svHalf' not in html),'')
    p.evaluate("svReset();svPersist()")
    # ================= 5) فاتورة البيع: التاريخ والربح =================
    TD=p.evaluate("rToday()")
    p.evaluate("go('sls');SV.open=1;render()");p.wait_for_timeout(100)
    ck('5) لا حقل تاريخ ظاهر في شاشة التسجيل (svd)',not p.query_selector('#svd') and not vis(p,'#svd_p'))
    ck('5) سطر «التاريخ: اليوم ✎»',vis(p,'#svd_b') and p.inner_text('#svd_b').strip()=='التاريخ: اليوم ✎' and p.evaluate("SV.d")==TD,p.inner_text('#svd_b'))
    g=p.evaluate("(()=>{const r=e=>e.getBoundingClientRect(),a=r($('svt')),b=r($('svpr'));return{top:Math.abs(a.top-b.top)<4,right:a.left>b.right-1,wid:a.width>b.width*1.5,lbl:$('svpr').closest('div').querySelector('label').innerText.trim()}})()")
    ck('5) الربح التلقائي في صف العميل (العميل يمين وأعرض) بعنوان قصير',g['top'] and g['right'] and g['wid'] and g['lbl']=='الربح التلقائي',g)
    p.click('#svd_b');p.wait_for_timeout(100);ck('5) ✎ يفتح اختيار التاريخ',vis(p,'#svd_p'))
    p.fill('#svd_p','2026-12-01');p.evaluate("$('svd_p').dispatchEvent(new Event('change'))");p.wait_for_timeout(100)
    ck('5) التاريخ المختار يظهر في السطر مع «↩ اليوم»','2026-12-01' in p.inner_text('#svd_b') and vis(p,'#svd_t') and p.evaluate("SV.d")=='2026-12-01')
    p.evaluate("go('home')");p.evaluate("go('sls')");p.wait_for_timeout(80)
    ck('5) المختار يبقى في هذه الجلسة بعد التنقل',p.evaluate("SV.d")=='2026-12-01' and '2026-12-01' in p.inner_text('#svd_b'))
    p.evaluate("SV.shop='محل الأمانة';SV.L=[{item:'طماطم',q:2,bi:S.stock[0].id,s:15,r:null}];svPersist();render()");n0=p.evaluate("S.n.i")
    p.evaluate("svSave()");p.wait_for_timeout(250);cfy(p);p.evaluate("try{[...document.querySelectorAll('#m button')].find(b=>b.innerText.trim()=='تأكيد').click()}catch(e){}");p.wait_for_timeout(250);cfy(p)
    d=p.evaluate(f"S.sales.filter(s=>s.inv=={n0}).map(s=>s.d)")
    ck('5) التاريخ المحفوظ في الفاتورة = المختار',d==['2026-12-01'],d);hide(p)
    p.evaluate("SV.shop='بقالة السلام';SV.open=1;SV.L=[{item:'خيار',q:3,bi:S.stock[1].id,s:12,r:null}];svPersist();render()")
    ck('5) المسودة: حفظها يعمل والتاريخ لا يُخزَّن فيها',p.evaluate("(()=>{svDraft();const d=S.dr[S.dr.length-1];return !!d&&d.shop=='بقالة السلام'&&!('d' in d)})()"))
    did=p.evaluate("S.dr[S.dr.length-1].id");p.evaluate(f"svOpenDraft({did})");p.wait_for_timeout(100)
    ck('5) فتح المسودة يبقي التاريخ المختار في الجلسة',p.evaluate("SV.dr")==did and p.evaluate("SV.d")=='2026-12-01')
    p.evaluate("svDSet('')");p.wait_for_timeout(80)
    ck('5) «↩ اليوم» يرجع لليوم',p.evaluate("SV.d")==TD and p.inner_text('#svd_b').strip()=='التاريخ: اليوم ✎')
    n1=p.evaluate("S.n.i");p.evaluate("svSave()");p.wait_for_timeout(250);cfy(p)
    ck('5) إصدار المسودة: فاتورة بتاريخ اليوم والمسودة حُذفت',p.evaluate(f"S.sales.filter(s=>s.inv=={n1}).map(s=>s.d+s.shop)")==[TD+'بقالة السلام'] and not p.evaluate(f"S.dr.some(d=>d.id=={did})"));hide(p)
    p.evaluate("svDSet('2026-11-30')");p.reload();p.wait_for_timeout(600);p.evaluate("try{auHide()}catch(e){}")
    p.evaluate("go('sls');SV.open=1;render()");p.wait_for_timeout(100)
    ck('5) عند فتح التطبيق من جديد يرجع التاريخ لليوم',p.evaluate("SV.d")==TD and p.inner_text('#svd_b').strip()=='التاريخ: اليوم ✎',p.evaluate("SV.d"))
    p.evaluate("svDSet('2026-13-45x')");ck('5) تاريخ غير صحيح لا يُقبل',p.evaluate("SV.d")==TD)
    ck('5) الفاتورة المباشرة وفاتورة المخزون ما زال فيهما حقل التاريخ',p.evaluate("(()=>{go('inv');const a=!!document.querySelector('#app input[type=date]');go('sti');const b=!!document.querySelector('#app input[type=date]');return a&&b})()"))
    p.screenshot(path=f'{SHOT}/t73_sls.png')
    # ================= 6) ترتيب الرئيسية =================
    p.evaluate("go('home')");p.wait_for_timeout(100)
    ids=p.evaluate("[...document.querySelectorAll('.tl[data-sec]')].map(b=>b.dataset.sec)")
    ck('6) الصف الأول: الطلبات ثم المخزون ثم إنشاء فاتورة بيع',ids[:3]==['ord','stk','inv'],ids)
    exp=p.evaluate("SC.filter(s=>!s.nohome&&!['ord','stk','inv'].includes(s.id)).map(s=>s.id)")
    ck('6) بقية البطاقات بترتيبها السابق',ids[3:]==exp,[ids,exp])
    xs=p.evaluate("[...document.querySelectorAll('.tl[data-sec]')].slice(0,3).map(b=>b.getBoundingClientRect().left)")
    ck('6) من اليمين لليسار (RTL)',xs[0]>xs[1]>xs[2],xs)
    ck('6) ترتيب SC نفسه لم يتغير (المخزون أولاً)',p.evaluate("SC[0].id")=='stk')
    # ================= 7) الصندوق =================
    p.evaluate("go('h_box')");p.wait_for_timeout(150)  # v81: قائمة صفوف بدل التبويبين
    tabs=p.evaluate("[...document.querySelectorAll('.hrow')].map(b=>b.dataset.k)")
    ck('7) قائمة الصندوق: «إضافة مصروف» و«الكاش والبنك» (v81: بلا تبويبات)',tabs==['bex','box'] and p.evaluate("document.querySelectorAll('#nav button:not(.nback)').length")==0,tabs)
    p.evaluate("go('box')");p.wait_for_timeout(150)
    b=p.evaluate("(()=>{const c=$('bx_c').getBoundingClientRect(),k=$('bx_b').getBoundingClientRect();return{side:Math.abs(c.top-k.top)<3,cr:c.left>k.left,pg:document.documentElement.scrollWidth-innerWidth}})()")
    ck('7) بطاقتان متجاورتان: الكاش يمين والبنك يسار',b['side'] and b['cr'] and b['pg']<=0,b)
    for k,kind,nm in [('c','cash','الكاش'),('b','bank','البنك')]:
        bt=p.evaluate(f"[...document.querySelectorAll('#bx_{k} .bxb button')].map(b=>b.id.split('_').pop())")
        ck(f'7) بطاقة {nm}: الاسم والرصيد الكبير وأزرارها الخمسة',bt==['tr','cn','dp','ob','pdf'] and nm in p.inner_text(f'#bx_{k}') and p.inner_text(f'#bx_{k}_v').strip()==p.evaluate(f"f(bxBal('{kind}'))"),bt)
        col=p.evaluate(f"(()=>{{const B=[...document.querySelectorAll('#bx_{k} .bxb button')].map(b=>b.getBoundingClientRect());return B.every((r,i)=>!i||r.top>=B[i-1].bottom-1)}})()")
        ck(f'7) أزرار {nm} مرصوصة عمودياً',col)
    ck('7) الرصيدان = bxBal بلا تغيير في الحساب',p.evaluate("bxBal('cash')")==1000-500-200+50 and p.evaluate("bxBal('bank')")==200+40,[p.evaluate("bxBal('cash')"),p.evaluate("bxBal('bank')")])
    ck('7) تنبيه الرصيد الافتتاحي مرة واحدة فوق البطاقتين',p.evaluate("document.querySelectorAll('#bx_none').length")==1 and p.evaluate("!$('bx_c').contains($('bx_none'))&&$('bx_none').getBoundingClientRect().bottom<=$('bx_c').getBoundingClientRect().top+1"))
    p.evaluate("S.box.oc=100;S.box.od='2026-01-01';save();render()");ck('7) بعد تحديد الافتتاحي يختفي التنبيه',not p.query_selector('#bx_none'))
    p.evaluate("S.box.oc=0;S.box.od='';save();render()")
    ck('7) المقارنة مع المبيعات وقائمة الحركات باقيتان',p.evaluate("(()=>{const h=bxCmp();return h.length>0})()") and vis(p,'#bx_mv') and 'رأس مال' in p.inner_text('#bx_mv'))
    p.click('#bx_seg button:nth-child(2)');p.wait_for_timeout(80)
    ck('7) مفتاح «الكاش | البنك» للحركات',p.evaluate("BXK")=='bank' and 'البنك' in p.inner_text('#bx_mv') and 'رأس مال' not in p.inner_text('#bx_mv'))
    p.click('#bx_c_cn');p.wait_for_timeout(100);mt=p.inner_text('#m') if vis(p,'#m') else ''
    ck('7) زر «جرد» في بطاقة الكاش يخص الكاش',('الكاش' in mt or 'النقد' in mt) and 'البنك' not in mt.split('\n')[0],mt[:120]);hide(p)
    p.click('#bx_b_cn');p.wait_for_timeout(100);mt=p.inner_text('#m') if vis(p,'#m') else ''
    ck('7) زر «جرد» في بطاقة البنك يخص البنك','البنك' in mt,mt[:120]);hide(p)
    p.evaluate("go('home');BXK='cash';go('bnk')");p.wait_for_timeout(80)
    ck('7) bnk يفتح الشاشة المدمجة على البنك',p.evaluate("tab")=='box' and p.evaluate("BXK")=='bank' and vis(p,'#bx_c') and vis(p,'#bx_b'))
    ck('7) المفاتيح box/bnk/bex باقية في viewMap والصلاحيات',p.evaluate("['box','bnk','bex'].every(k=>k in viewMap()&&syCan(k))"))
    p.screenshot(path=f'{SHOT}/t73_box.png')
    # ================= 8) كشف جماعي =================
    for t,tb,k in [('shop','shp','sh'),('off','off','of')]:
        p.evaluate(f"sel=null;go('{tb}')");p.wait_for_timeout(100)
        ck(f'8) {tb}: زر «كشف PDF لجميع ...»',vis(p,'#st_all') and 'جميع' in p.inner_text('#st_all'))
        D=p.evaluate(f"stAllData('{t}','0','9')");hs=p.evaluate(f"homeStats().{k}")
        ck(f'8) {tb}: مجموع الأرصدة الختامية = إجمالي الرئيسية',abs(D['T']['rem']-hs)<0.005,(D['T'],hs))
        ck(f'8) {tb}: مجموع الأرصدة = الإجمالي في رأس شاشة الكشوف',p.evaluate(f"f(raNames('{t}').reduce((s,n)=>s+acc('{t}',n,'0','9').rem,0))") in p.inner_text('#app') and abs(p.evaluate(f"raNames('{t}').reduce((s,n)=>s+acc('{t}',n,'0','9').rem,0)")-D['T']['rem'])<0.005)
        bad=p.evaluate(f"""(()=>{{const b=[];for(const[a,z]of[['0','9'],[rToday().slice(0,8)+'01',rToday()],['2026-01-01','2026-06-30']]){{const D=stAllData('{t}',a,z);D.P.forEach(x=>{{const c=acc('{t}',x.n,a,z);if(Math.abs(c.rem-x.rem)>0.005||Math.abs(c.open-x.open)>0.005)b.push([a,x.n,c.rem,x.rem])}})}}return b}})()""")
        ck(f'8) {tb}: رصيد كل طرف (السابق والختامي) = acc لنفس الفترة (3 فترات)',not bad,bad)
        nm=D['P'][0]['n'];[a,z]=p.evaluate("RNG()");x=p.evaluate(f"stAllData('{t}','{a}','{z}').P.find(x=>x.n=={json.dumps(nm)})")
        p.evaluate(f"sel={json.dumps(nm)};render()");pt=p.inner_text('#app')
        ck(f'8) {tb}: رصيد «{nm}» في الكشف الجماعي = ما يعرضه كشفه الفردي',x is None or p.evaluate(f"f({x['rem']})" if x['rem']>=-0.005 else f"'زيادة '+f({-x['rem']})") in pt and x['rem']!=0,pt[:200])
        p.evaluate("sel=null")
        zn='عميل صفري' if t=='shop' else 'مورد صفري';ns=[x['n'] for x in D['P']]
        ck(f'8) {tb}: الطرف الصفري بلا حركات محذوف، وذو الحركات باقٍ',zn not in ns and (t!='shop' or 'مطعم مسدد' in ns),ns)
    ck('8) «مطعم مسدد» رصيده صفر وله حركات',abs(p.evaluate("acc('shop','مطعم مسدد','0','9').rem"))<0.005)
    p.evaluate("sel=null;go('shp')");p.click('#st_all');p.wait_for_timeout(100)
    ck('8) النافذة: الفترة (الكل/هذا الشهر/الشهر الماضي/من-إلى) والنوع وزر «إنشاء PDF»',p.evaluate("[...$('sta_p').options].map(o=>o.value).join()")=='all,m,pm,c' and p.evaluate("[...document.querySelectorAll('#sta_k button')].map(b=>b.innerText.trim()).join()")=='مجمّع,تفصيلي' and vis(p,'#sta_go'))
    p.select_option('#sta_p','c');ck('8) «من تاريخ إلى تاريخ» يُظهر الحقلين',vis(p,'#sta_a') and vis(p,'#sta_z'))
    rg=p.evaluate("(()=>{const o=Object.assign({},STA),r={};for(const k of['all','m','pm']){STA.p=k;r[k]=stAllRng()}STA.p='c';STA.a='2026-12-09';STA.z='2026-12-01';r.c=stAllRng();Object.assign(STA,o);return r})()")
    td=TD;pm=rg['pm']
    ck('8) حساب الفترات',rg['all']==['0','9'] and rg['m']==[td[:8]+'01',td] and pm[0][8:]=='01' and pm[1]<td[:8]+'01' and pm[0][:7]!=td[:7] and rg['c']==['2026-12-01','2026-12-09'],rg)
    hide(p)
    before=p.evaluate("JSON.stringify(S)")+p.evaluate("localStorage.getItem('hisbat_v1')")
    p.evaluate("window.__pdf=[];window.makePdf=(h,n,d,c)=>window.__pdf.push({h,n,c});0")
    for t in ['shop','off']:
        for kk in ['sum','det']:
            p.evaluate(f"STA.p='all';STA.k='{kk}';stAllAsk('{t}')");p.wait_for_timeout(60);p.click('#sta_go');p.wait_for_timeout(60)
    P=p.evaluate("__pdf")
    ck('8) «إنشاء PDF» يمرّر المستند لنفس آلية makePdf (واتساب/تنزيل) لأربعة أنواع',len(P)==4 and all('جميع' in x['c'] for x in P) and P[0]['n'].startswith('statement-all-customers-sum'),[x['n'] for x in P])
    sm=P[0]['h']
    ck('8) المجمّع: رأس الأعمدة + سطر لكل طرف + الإجمالي',all(w in sm for w in['الرصيد قبل الفترة','مدين','دائن','الرصيد الختامي','إجمالي الرصيد الختامي']) and sm.count('data-n=')==len(p.evaluate("stAllData('shop','0','9').P")),sm[:300])
    ref=p.evaluate("mkDoc('كشف حساب','',rToday(),'',null,{}).slice(0,200)")
    ck('8) المستند بنفس قالب الكشوف (mkDoc) ويُرسم RTL بنفس buildPdf',sm[:40]==ref[:40] and p.evaluate("buildPdf.toString().includes('direction:rtl')"),[sm[:80],ref[:80]])
    dt=P[1]['h'];np=len(p.evaluate("stAllData('shop','0','9').P"))
    ck('8) التفصيلي: لكل طرف عنوان + رصيد سابق + حركات + رصيد ختامي',dt.count('class="sta_h"')==np and dt.count('sta_e')>=np and 'الرصيد السابق' in dt and 'التاريخ' in dt and 'البيان' in dt,dt[:300])
    ck('8) التفصيلي: عنوان الطرف وسطر رصيده السابق لا يُقطعان عن حركاته (data-kn) وbuildPdf يستثنيهما من نقاط القطع','data-kn' in dt and "tr:not([data-kn])" in html)
    after=p.evaluate("JSON.stringify(S)")+p.evaluate("localStorage.getItem('hisbat_v1')")
    ck('8) الكشف الجماعي قراءة فقط: لا يتغير S ولا التخزين',before==after)
    ck('8) Excel الحالي باقٍ',p.evaluate("(()=>{sel=null;go('shp');return [...document.querySelectorAll('#app button')].some(b=>b.innerText.includes('Excel'))})()"))
    p.screenshot(path=f'{SHOT}/t73_st_all.png')
    # كسر الصفحات: محاكاة buildPdf بارتفاع صغير — لا قطع عند عنوان طرف أو سطر رصيد سابق
    cut=p.evaluate("""(()=>{const w=document.createElement('div');w.style.cssText='position:absolute;left:-9999px;width:780px';w.innerHTML=stAllHtml('shop','0','9','det').html;document.body.append(w);
      const B=[...w.querySelectorAll('tr:not([data-kn])')].map(r=>r.getAttribute('class')||'');const K=w.querySelectorAll('tr[data-kn]').length;w.remove();return{n:B.length,k:K,anyH:B.includes('sta_h')}})()""")
    ck('8) نقاط القطع لا تشمل عناوين الأطراف',cut['k']>0 and not cut['anyH'],cut)
    c.close()
    # ================= 4) الطلبات =================
    c,p=newp(br);p.evaluate(SEED);TD=p.evaluate("rToday()")
    p.evaluate("""(()=>{S.ord=[{id:9001,d:'2026-11-01',shop:'مطعم قديم',st:'s',L:[{item:'طماطم',q:10,u:'كرتون',p:5}],bt:1,x:0},
      {id:9002,d:'2026-12-20',shop:'بقالة السلام',st:'r',L:[{item:'خيار',q:30}],bt:2,x:0},{id:9003,d:'2026-12-20',shop:'مطعم قديم',st:'n',L:[{item:'خيار',q:5}],bt:3,x:0},
      {id:9004,d:'2026-12-20',shop:'ملغي',st:'n',L:[{item:'بصل',q:5}],bt:4,x:1}];S._rev=revNow();save();go('ord')})()""");p.wait_for_timeout(150)
    t=p.inner_text('#app')
    ck('4) لا تاريخ تسليم ولا شريط أيام ولا حالة ولا فلترها',not p.query_selector('#od_d,#od_st,.ost-sel') and not any(w in t for w in['غداً','جُهّز','سُلّم','تاريخ التسليم','الحالة']),t[:300])
    ck('4) الطلبات القديمة (فيها d وst) تظهر في نفس القائمة بلا ترحيل','مطعم قديم' in t and 'ملغي' not in t and p.evaluate("S.ord.find(o=>o.id==9001).st=='s'&&S.ord.find(o=>o.id==9001).d=='2026-11-01'&&S.ord[0].L[0].u=='كرتون'"))
    gh=p.evaluate("[...document.querySelectorAll('.ogh')].map(e=>e.innerText.replace('👤','').trim())")
    ck('4) قائمة واحدة مجمّعة بالعميل (كل عميل مرة)',gh==['بقالة السلام','مطعم قديم'],gh)
    ck('4) ملخص أعلى القائمة','3 طلب' in p.inner_text('#od_sum') and '2 عميل' in p.inner_text('#od_sum'),p.inner_text('#od_sum'))
    ck('4) كل سطر: المطلوب بجانبه خانة «المتوفر»',vis(p,'#oa_9001_0') and p.evaluate("$('oa_9001_0').closest('.oln').innerText").find('مطلوب 10')>=0)
    ck('4) «المتوفر» فارغ حتى يُكتب',p.input_value('#oa_9001_0')=='' and 'a' not in p.evaluate("S.ord.find(o=>o.id==9001).L[0]"))
    p.fill('#oa_9001_0','8');p.wait_for_timeout(80)
    l=p.evaluate("S.ord.find(o=>o.id==9001).L[0]");st=p.inner_text('#os_9001_0')
    ck('4) الكتابة تُحفظ فوراً (بلا زر) في S والتخزين',l.get('a')==8 and json.loads(p.evaluate("localStorage.getItem('hisbat_v1')"))['ord'][0]['L'][0].get('a')==8,l)
    ck('4) «مطلوب 10 · متوفر 8 · باقي 2» (v77: كان ناقص) والباقي أحمر','مطلوب 10' in st and 'متوفر 8' in st and 'باقي 2' in st and p.evaluate("getComputedStyle(document.querySelector('#os_9001_0 .neg')).color")==p.evaluate("getComputedStyle(document.querySelector('.neg')).color"),st)
    p.fill('#oa_9001_0','10');p.wait_for_timeout(60);st=p.inner_text('#os_9001_0')
    ck('4) عند التطابق علامة ✓ بلا باقي','✓' in st and 'باقي' not in st,st)
    p.fill('#oa_9001_0','0');p.wait_for_timeout(60);st=p.inner_text('#os_9001_0')
    ck('4) 0 = غير متوفر (يختلف عن الفارغ)',p.evaluate("S.ord.find(o=>o.id==9001).L[0].a")==0 and 'باقي 10' in st,st)
    p.fill('#oa_9001_0','');p.wait_for_timeout(60)
    ck('4) مسح الخانة = فارغ (يُحذف a)','a' not in p.evaluate("S.ord.find(o=>o.id==9001).L[0]") and 'متوفر' not in p.inner_text('#os_9001_0'))
    p.fill('#oa_9001_0','-3');p.wait_for_timeout(60)
    ck('4) قيمة سالبة/غير صحيحة لا تُحفظ وتُعلَّم',p.evaluate("$('oa_9001_0').classList.contains('bad')") and 'a' not in p.evaluate("S.ord.find(o=>o.id==9001).L[0]"))
    p.fill('#oa_9001_0','٧');p.wait_for_timeout(60);ck('4) الأرقام العربية مقبولة',p.evaluate("S.ord.find(o=>o.id==9001).L[0].a")==7)
    p.evaluate("$('oa_9001_0').dispatchEvent(new Event('change'))")
    le=p.evaluate("LOGS[LOGS.length-1]")
    ck('4) تغيير «المتوفر» يُسجَّل في السجل (تعديل)',le['k']=='edit' and 'المتوفر 7' in le['m'] and 'مطعم قديم' in le['m'],le)
    p.evaluate("go('home')");p.wait_for_timeout(50)
    ck('4) الخروج من الشاشة بعد الكتابة بلا سؤال «لم تحفظ»',p.evaluate("tab")=='home' and not vis(p,'#cf'))
    # النموذج كما في v72
    p.evaluate("go('ord');ordNew()");p.wait_for_timeout(100)
    ck('4) النموذج: العميل والصنف والعدد المطلوب فقط',not p.query_selector('#of_d,#of_st,#of_u0,#of_p0') and vis(p,'#of_s') and vis(p,'#of_i0') and vis(p,'#of_q0') and 'العدد المطلوب' in p.inner_text('#app'))
    p.fill('#of_i0','بصل');p.evaluate("$('of_i0').dispatchEvent(new Event('change'))");p.wait_for_timeout(80)
    ck('4) اختيار الصنف ينقل للعدد',p.evaluate("document.activeElement.id")=='of_q0')
    p.fill('#of_q0','12');p.press('#of_q0','Enter');p.wait_for_timeout(80)
    ck('4) Enter على العدد يفتح سطراً جديداً',p.query_selector('#of_i1') is not None and p.evaluate("document.activeElement.id")=='of_i1')
    p.fill('#of_s','زبون جديد');p.click('#of_b');p.wait_for_timeout(150)
    ck('4) سؤال «تضيف العميل الجديد؟» باقٍ',vis(p,'#onc_y') and 'عميل جديد: زبون جديد' in p.inner_text('#m'))
    p.click('#onc_n');p.wait_for_timeout(150)
    o=p.evaluate("S.ord.find(o=>o.shop=='زبون جديد')")
    ck('4) السطر الفاضي لا يُحفظ، والطلب الجديد: d=اليوم (الرياض) وst=n داخلياً، وأسطر {item,q} بلا a',o and o['d']==TD and o['st']=='n' and o['L']==[{'item':'بصل','q':12}],o)
    p.evaluate(f"ordEdit({o['id']})");p.fill('#of_q0','');p.click('#of_b');p.wait_for_timeout(80)
    ck('4) منع سطر بلا عدد',vis(p,'#of_x') and p.evaluate(f"S.ord.find(z=>z.id=={o['id']}).L[0].q")==12)
    p.evaluate("OD.ed=null;render()")
    p.evaluate("S.ord.find(o=>o.id==9002).L[0].a=25;save();ordEdit(9002)");p.fill('#of_q0','40');p.click('#of_b');p.wait_for_timeout(100)
    o2=p.evaluate("S.ord.find(o=>o.id==9002)")
    ck('4) تعديل الطلب يحافظ على «المتوفر» وd وst القديمة',o2['L'][0]=={'item':'خيار','q':40,'a':25} and o2['d']=='2026-12-20' and o2['st']=='r',o2)
    # الإجمالي
    p.evaluate("go('ordt')");p.wait_for_timeout(100)
    hd=p.evaluate("[...document.querySelectorAll('#ord_tot thead th')].map(x=>x.innerText.trim())")
    ck('4) الإجمالي: الصنف | مطلوب | متوفر | باقي (v77)',hd==['الصنف','مطلوب','متوفر','باقي'],hd)
    T={g['item']:g for g in p.evaluate("ordTot()")}
    ck('4) خيار: مطلوب 45 (40+5) ومتوفر 25 من سطر واحد وناقص 15',T['خيار']['q']==45 and T['خيار']['a']==25 and T['خيار']['na']==1 and T['خيار']['sh']==15,T['خيار'])
    ck('4) تحت كل صنف سطر صغير بالعملاء وكمياتهم',p.evaluate("[...document.querySelectorAll('#ord_tot tbody tr')].some(r=>/بقالة السلام/.test(r.innerText)&&/مطعم قديم/.test(r.innerText))"))
    ck('4) الصف الإجمالي ثابت أسفل الجدول',p.evaluate("getComputedStyle(document.querySelector('#ord_tot tfoot td')).position")=='sticky' and p.evaluate("getComputedStyle(document.querySelector('#ord_tot tfoot td')).bottom")=='0px')
    p.screenshot(path=f'{SHOT}/t73_ordt.png',full_page=True)
    # التحويل
    p.evaluate("S.ord.push({id:9100,shop:'محل الأمانة',d:rToday(),st:'n',L:[{item:'طماطم',q:50,a:30},{item:'خيار',q:20,a:0},{item:'طماطم',q:5}],bt:9,x:0});save();SV.L=[];svPersist();ordInv(9100)");p.wait_for_timeout(150)
    sv=p.evaluate("SV.L.map(l=>[l.item,l.q])");w=p.inner_text('#oi_w') if vis(p,'#oi_w') else ''
    ck('4) التحويل: المتوفر إن كُتب وإلا المطلوب، و0 لا يُضاف مع تنبيه',sv==[['طماطم',30],['طماطم',5]] and 'خيار' in w and 'المتوفر 0' in w,[sv,w])
    ck('4) التحويل لا يحفظ شيئاً ولا يغيّر الطلب',p.evaluate("S.ord.find(o=>o.id==9100).L[0].a")==30 and p.evaluate("tab")=='sls');hide(p);p.evaluate("svReset();svPersist()")
    p.evaluate("S.ord.push({id:9101,shop:'محل الأمانة',d:rToday(),st:'n',L:[{item:'طماطم',q:500,a:400}],bt:9,x:0});save();ordInv(9101)");p.wait_for_timeout(150)
    sv=p.evaluate("SV.L.map(l=>[l.item,l.q])");w=p.inner_text('#oi_w') if vis(p,'#oi_w') else ''
    ck('4) مقارنة المخزون كما هي: المتوفر المكتوب يُقصّ بحد المخزون مع تنبيه',sv[0][0]=='طماطم' and sv[0][1]<400 and 'المتوفر في المخزون' in w,[sv,w]);hide(p);p.evaluate("svReset();svPersist()")
    # مسح الكل
    p.evaluate("go('ord')");p.wait_for_timeout(80);n=p.evaluate("ordLive().length");L0=p.evaluate("LOGS.length")
    p.click('#od_clr');p.wait_for_timeout(100)
    # v74-fix: نص التأكيد الموحّد القصير (بلا «لا يمكن التراجع») — يبقى فحص السؤال بعدد الطلبات
    ck('4) «مسح الكل» يسأل بعدد الطلبات',vis(p,'#ok') and f'هل تريد تأكيد مسح كل الطلبات ({n})؟' in p.inner_text('#m'),p.inner_text('#m'))
    p.click("#m button.alt");p.wait_for_timeout(80)
    ck('4) الإلغاء لا يمسح شيئاً',p.evaluate("ordLive().length")==n)
    p.click('#od_clr');p.wait_for_timeout(80);p.click('#ok');p.wait_for_timeout(120)
    # v77: «مسح الكل» = أرشفة (ar داخل rec و x يبقى 0) وتنتقل الشاشة إلى «طلباتك السابقة»؛ المحذوف سابقاً يبقى x=1
    ck('4) بعد التأكيد: كل الطلبات مؤرشفة (ar، x=0) ولا شيء يُحذف فعلياً',p.evaluate("ordLive().length")==0 and p.evaluate("S.ord.filter(o=>o.ar&&!o.x).length")==n and p.evaluate("S.ord.filter(o=>o.x==1).length")==1 and p.evaluate("S.ord.length")==n+1)
    lg2=p.evaluate("LOGS.slice(%d).map(e=>e.k+':'+e.m)"%L0)
    ck('4) قيد واحد في السجل «مسح كل الطلبات · N»',lg2==[f'cancel:مسح كل الطلبات · {n}'],lg2)
    ck('4) القائمة فارغة بعد المسح ولا زر «مسح الكل»',not p.query_selector('#od_clr') or not vis(p,'#od_clr') or p.evaluate("ordLive().length")==0)
    c.close()
    # ================= الأدوار: المالك/الموظف/المحاسب/المنتهي =================
    for role,ex in [('owner',0),('dallal',0),('accountant',0),('owner',1),('local',0)]:
        nm=role+('_exp' if ex else '');c,p=newp(br);p.evaluate(SEED)
        p.evaluate("S.ord.push({id:9200,shop:'محل <img src=x onerror=window.__x=1>',d:rToday(),st:'n',L:[{item:'طماطم<svg onload=window.__x=1>',q:10,a:4}],bt:1,x:0});S._rev=revNow();save()")
        p.evaluate(ROLE,[role,ex]);p.evaluate("go('ord')");p.wait_for_timeout(120)
        can=role in('owner','dallal','local') and not ex
        ck(f'{nm}: «المتوفر» {"قابل للكتابة" if can else "للقراءة فقط"} و«مسح الكل» {"ظاهر" if can else "مخفي"}',(p.query_selector('#oa_9200_0') is not None)==can and (p.query_selector('#od_clr') is not None)==can and 'باقي 6' in p.inner_text('#app'))
        if not can:
            p.evaluate("ordA(9200,0,{value:'9',classList:{add(){},remove(){}}});ordClr()");p.wait_for_timeout(80)
            ck(f'{nm}: ordA/ordClr مرفوضتان',p.evaluate("S.ord.find(o=>o.id==9200).L[0].a")==4 and p.evaluate("!S.ord.find(o=>o.id==9200).x") and not vis(p,'#ok'))
        p.evaluate("go('ordt')");p.wait_for_timeout(60)
        ck(f'{nm}: XSS في الطلبات والإجمالي لا يُنفَّذ',not p.evaluate("!!window.__x"))
        p.evaluate("go('home')");ids=p.evaluate("[...document.querySelectorAll('.tl[data-sec]')].map(b=>b.dataset.sec)")
        exp=[i for i in ['ord','stk','inv'] if p.evaluate(f"SC.some(s=>s.id=='{i}'&&!s.nohome)")]
        ck(f'{nm}: الرئيسية تبدأ بالطلبات ثم المخزون ثم البيع (المتاح منها)',ids[:len(exp)]==exp,ids)
        seeSt=p.evaluate("syCan('shp')")
        if seeSt:
            p.evaluate("sel=null;go('shp')");p.wait_for_timeout(60);ck(f'{nm}: زر الكشف الجماعي ظاهر لمن يرى الكشوف',vis(p,'#st_all'))
        else:
            ck(f'{nm}: الموظف لا يرى الكشف الجماعي (ولا الدالة تفتح نافذة)',role=='dallal' and (p.evaluate("stAllAsk('shop')") or True) and not vis(p,'#sta_go'))
        if p.evaluate("syCan('box')"):
            p.evaluate("go('box')");p.wait_for_timeout(60);ck(f'{nm}: الصندوق بالبطاقتين',vis(p,'#bx_c') and vis(p,'#bx_b'))
        # لا تجاوز أفقي للشاشات المتغيرة في v73
        bad={}
        for w in [390,360]:
            p.set_viewport_size({'width':w,'height':800})
            for k in ['home','sls','ord','ordt','box','bnk','bex','shp','off']:
                if not p.evaluate(f"syCan('{k}')"):continue
                p.evaluate(f"sel=null;go('{k}');if('{k}'=='sls'){{SV.open=1;render()}}");p.wait_for_timeout(40);m=p.evaluate(NAVM)
                if m['ov']>0 or m['page']>0 or m['tabs']>3:bad[f'{k}@{w}']=m
        ck(f'{nm}: لا تجاوز لشريط التبويبات ولا للصفحة بعرض 390 و360',not bad,bad)
        if role=='accountant':
            p.set_viewport_size({'width':390,'height':820});p.evaluate("go('ord')");p.screenshot(path=f'{SHOT}/t73_ord_acc.png')
        c.close()
    # XSS في الكشف الجماعي
    c,p=newp(br);p.evaluate(SEED)
    p.evaluate("S.shops.push('<img src=x onerror=window.__x=1>');S.sales.push({id:uid(),inv:takeNo('i'),d:rToday(),shop:'<img src=x onerror=window.__x=1>',off:'مزرعة الخير',item:'طماطم',q:1,b:1,s:2,bt:Date.now(),src:'stock',bid:S.stock[0].id,x:0});S._rev=revNow();save()")
    h=p.evaluate("stAllHtml('shop','0','9','det').html+stAllHtml('shop','0','9','sum').html")
    p.evaluate("h=>{const d=document.createElement('div');d.innerHTML=h;document.body.append(d)}",h);p.wait_for_timeout(100)
    ck('XSS: أسماء خبيثة في الكشف الجماعي لا تُنفَّذ','<img src=x' not in h and not p.evaluate("!!window.__x"))
    P71=json.load(open(os.path.join(HERE,'perm_v79.json')))  # v79: = perm_v71 + slog، و«فاتورة بيع مخزون» (نموذج إنشاء) مخفية عن المحاسب والمنتهية
    diffs={}
    for role,ex in [('local',0),('owner',0),('owner',1),('dallal',0),('dallal',1),('accountant',0)]:
        nm=role+('_exp' if ex else '');cc,q=newp(br);q.evaluate(ROLE,[role,ex])
        if nm in P71:
            cur=q.evaluate("ks=>Object.fromEntries(ks.map(k=>[k,syCan(k)]))",list(P71[nm].keys()));d={k:(P71[nm][k],cur[k]) for k in P71[nm] if P71[nm][k]!=cur[k]}
            if d:diffs[nm]=d
        cc.close()
    ck('6) مصفوفة الصلاحيات = perm_v71.json لكل الأدوار',not diffs,diffs)
    # v74: الرقم الدقيق يُفحص في t74 (74 / tajer-v11)؛ هنا: لا يرجع الإصدار عن 73 ولا الكاش عن v10
    swv=int(re.search(r"const V='tajer-v(\d+)'",open(os.path.join(ROOT,'sw.js'),encoding='utf-8').read()).group(1))
    ck('VER و sw.js للإصدار 73 أو أحدث',float(p.evaluate("VER").split('·')[-1])>=73 and swv>=10,p.evaluate("VER"))
    c.close()
    ck('بلا أخطاء صفحة',not ERR,ERR)
    br.close()
bad=[n for n,o in R if not o]
print('RESULT',len(R)-len(bad),'/',len(R),bad)
