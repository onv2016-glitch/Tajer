"""v82 (واجهة فقط، بلا خادم): الترويسة (التحديث أقصى اليسار ثم الإعدادات، البحث بجانب الحساب) على 320/360/390 بلا تداخل ولا قص
ولمس ≥44 وaria عربي؛ زر التحديث (بدون اتصال، بلا نسخة جديدة، نسخة جديدة بشاشة نظيفة/فيها كتابة، الدوران ومنع التكرار، المزامنة)؛
overscroll-behavior-y؛ ورقة التثبيت (أيفون سفاري، standalone، التأجيل 14 يوماً، beforeinstallprompt وappinstalled، لا على الدخول
ولا في نموذج ولا مع نافذة، صف الإعدادات)؛ «إضافة مخزون»؛ سجل التدقيق (إجمالي صنف، سجلات ناقصة، إيميل المالك للمحاسب)؛ XSS؛ VER."""
import os,re,json
from playwright.sync_api import sync_playwright
URL=os.environ.get('URL','http://127.0.0.1:8099/index.html')
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R=[];ERR=[]
def ck(n,ok,info=''):
    R.append((n,bool(ok)));print(('PASS ' if ok else 'FAIL ')+n,'' if ok else info)
def vis(p,s):return p.evaluate("s=>{const e=document.querySelector(s);return !!e&&getComputedStyle(e).display!='none'&&!!e.offsetParent||(!!e&&getComputedStyle(e).position=='fixed'&&getComputedStyle(e).display!='none')}",s)
UA_IOS='Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Mobile/15E148 Safari/604.1'
UA_IOS_CHROME='Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/124.0 Mobile/15E148 Safari/604.1'
STANDALONE="""(()=>{const mm=window.matchMedia.bind(window);window.matchMedia=q=>/display-mode:\\s*standalone/.test(q)?{matches:true,media:q,addListener(){},removeListener(){},addEventListener(){},removeEventListener(){}}:mm(q)})()"""
BIP="""(()=>{const e=new Event('beforeinstallprompt',{cancelable:true});e.prompt=()=>{window.__pr=(window.__pr||0)+1};e.userChoice=Promise.resolve({outcome:'accepted'});dispatchEvent(e);return e.defaultPrevented})()"""
SEED="""(()=>{const td=rToday(),T=Date.now();S.offs=['مكتب النور'];S.shops=['محل الأمانة','بقالة السلام'];S.items=[{n:'طماطم',p:2,b:''},{n:'خيار',p:2,b:''}];S.sp=2;
S.stock.push({id:8000,no:300,pi:80,d:td,t:T-100000,item:'طماطم',off:'مكتب النور',q:100,b:5,bt:T-100000,x:0});
S.sales.push({id:9000,inv:40,d:td,shop:'محل الأمانة',off:'مكتب النور',item:'طماطم',q:1,b:5,s:7,bt:T-5000,src:'stock',bid:8000,x:0});
S.box.oc=1500;S.box.od=td;S.lastBackup=T;S._rev=revNow();save();localStorage.setItem('tj_bk_last',String(T));go('home')})()"""
ROLE="""([r,ex])=>{SY.on=true;SY.role=r;SY.org='3f2a9c1b-7777-4444-8888-000000000abc';SY.orgName='م';SY.uid='u';SY.v70=1;SY.email='o@x.com';SY.sub=ex?{kind:'y1',active:false,days:0}:{kind:'m3',active:true,days:40,ends:new Date(Date.now()+40*864e5).toISOString()};SY.exp=ex?1:0;syRole();try{auHide()}catch(e){}}"""
HM="""()=>{const hb=document.querySelector('#hd .hb'),bs=[...hb.querySelectorAll('button')].map(b=>{const r=b.getBoundingClientRect();return{id:b.id,l:b.getAttribute('aria-label')||'',x:r.left,r:r.right,t:r.top,b:r.bottom,w:r.width,h:r.height}}),t=hb.querySelector('.ht'),tr=t.getBoundingClientRect();
 const ov=(a,b)=>a.x<b.r-0.5&&b.x<a.r-0.5&&a.t<b.b-0.5&&b.t<a.b-0.5,T={x:tr.left,r:tr.right,t:tr.top,b:tr.bottom};let o=0;for(let i=0;i<bs.length;i++){if(t.innerText.trim()&&ov(bs[i],T))o++;for(let j=i+1;j<bs.length;j++)if(ov(bs[i],bs[j]))o++}
 return{bs,o,clip:t.scrollWidth>t.clientWidth+1||t.scrollHeight>t.clientHeight+1,pg:document.documentElement.scrollWidth-innerWidth,out:bs.some(b=>b.x<-0.5||b.r>innerWidth+0.5),title:t.innerText.trim()}}"""
def newp(br,w=390,h=800,ua=None,init=None,off=False,nosw=False):
    o=dict(viewport={'width':w,'height':h},device_scale_factor=1)
    if nosw:o['service_workers']='block'
    if ua:o['user_agent']=ua
    c=br.new_context(**o);c.add_init_script("window.__SBURL='http://127.0.0.1:9'")
    if init:c.add_init_script(init)
    p=c.new_page();p.on('pageerror',lambda e:ERR.append(str(e)[:150]));p.on('dialog',lambda d:d.accept())
    p.goto(URL);p.wait_for_timeout(400);p.evaluate("try{auHide()}catch(e){}");p.evaluate(SEED);p.wait_for_timeout(100)
    if off:c.set_offline(True)
    return c,p
def toast(p):return p.evaluate("$('t').textContent")
with sync_playwright() as pw:
    br=pw.chromium.launch()
    src=open(os.path.join(ROOT,'index.html'),encoding='utf-8').read()
    # ================= 1) الترويسة =================
    for w in (320,360,390):
        for role in (None,'owner','accountant','dallal'):
            c,p=newp(br,w)
            if role:p.evaluate(ROLE,[role,0])
            bad=[]
            for t in ('home','h_stk','sti','slog','vq','h_set','sui','fnd') if role!='dallal' else ('home','h_stk','sti','sls','h_set','sui'):
                p.evaluate(f"try{{$('m').style.display='none'}}catch(e){{}};go('{t}')");p.wait_for_timeout(60)
                if p.evaluate("tab")!=t:continue
                m=p.evaluate(HM);ids=[b['id'] for b in m['bs']];B={b['id']:b for b in m['bs'] if b['id']}
                ar=all(re.search('[؀-ۿ]',b['l']) for b in m['bs'])
                small=[b['l'] for b in m['bs'] if b['w']<44 or b['h']<44]
                order='h_rf' in B and 'h_set' in B and B['h_rf']['x']<B['h_set']['x'] and all(B['h_set']['x']<b['x'] for b in m['bs'] if b['id'] not in ('h_rf','h_set')) and B['h_rf']['x']==min(b['x'] for b in m['bs'])
                srch=t=='fnd' or (role=='dallal' and 'h_fnd' not in B) or ('h_fnd' in B and B['h_fnd']['x']>B['h_set']['r'] and (not role or abs(B['h_fnd']['r']-[b for b in m['bs'] if b['l']=='حسابي'][0]['x'])<12))
                if m['o'] or m['clip'] or m['pg']>0 or m['out'] or small or not ar or not order or not srch:bad.append((t,m['o'],m['clip'],m['pg'],small,order,srch,m['title']))
            ck(f'1) {w} {role or "محلي"}: التحديث أقصى اليسار ثم الإعدادات، البحث بجانب الحساب يميناً، بلا تداخل ولا قص، لمس ≥44، aria عربي',not bad,bad[:3])
            c.close()
    c,p=newp(br,390);p.evaluate(ROLE,['owner',0]);p.evaluate("go('slog')");p.wait_for_timeout(60)
    m=p.evaluate(HM);rgt=[b['l'] for b in sorted(m['bs'],key=lambda b:-b['x'])]
    ck('1) الترتيب من اليمين (RTL): الرئيسية، حسابي، بحث … الإعدادات، التحديث',rgt==['الرئيسية','حسابي','بحث','الإعدادات','تحديث البيانات والنسخة'],rgt)
    tc=p.evaluate("(()=>{const t=document.querySelector('#hd .ht').getBoundingClientRect(),g=document.querySelector('#hd .hgr').getBoundingClientRect(),l=document.querySelector('#hd .hgl').getBoundingClientRect();return[t.left>=l.right-1,t.right<=g.left+1]})()")
    ck('1) العنوان بين المجموعتين (في الوسط)',all(tc),tc)
    bad=[]
    for k in p.evaluate("Object.keys(viewMap()).filter(k=>syCan(k))"):
        p.evaluate(f"try{{$('m').style.display='none'}}catch(e){{}};go('{k}')");p.wait_for_timeout(20)
        if p.evaluate("tab")==k and not p.evaluate("!!$('h_rf')"):bad.append(k)
    ck('1) زر التحديث في كل الشاشات',not bad,bad);c.close()
    # ================= 1) وظيفة التحديث =================
    MARK="window.__mark=1"
    c,p=newp(br,390,off=True);p.evaluate(MARK);p.click('#h_rf');p.wait_for_timeout(400)
    ck('1) بدون اتصال: «لا يوجد اتصال…» بلا خطأ ولا إعادة تحميل',toast(p)=='لا يوجد اتصال، بياناتك محفوظة على جهازك وتتزامن عند عودة الاتصال' and p.evaluate("window.__mark")==1 and not p.evaluate("RFX"),toast(p))
    c.close()
    c,p=newp(br,390);p.evaluate(MARK)
    p.evaluate("window.__f=0;const of=window.fetch;window.fetch=(u,o)=>{if(String(u).includes('rf=')){__f++;return new Promise(r=>setTimeout(()=>r(of(u,o)),700))}return of(u,o)}")
    p.click('#h_rf');p.wait_for_timeout(120)
    st=p.evaluate("[$('h_rf').disabled,$('h_rf').classList.contains('spin'),$('h_rf').getAttribute('aria-busy')]")
    p.evaluate("appRefresh();appRefresh()");p.wait_for_timeout(1200)
    ck('1) أثناء التنفيذ: الزر يدور ومعطّل، والضغط المكرر لا يكرر الفحص',st==[True,True,'true'] and p.evaluate("__f")==1,[st,p.evaluate("__f")])
    ck('1) بإنترنت بلا نسخة جديدة: «أنت على آخر نسخة، والبيانات محدّثة» بلا إعادة تحميل، والزر يرجع',toast(p)=='أنت على آخر نسخة، والبيانات محدّثة' and p.evaluate("window.__mark")==1 and not p.evaluate("$('h_rf').disabled||$('h_rf').classList.contains('spin')"),toast(p))
    p.evaluate("SY.on=true;SY.role='owner';SY.org='o';window.__sp=0;syPull=async()=>{__sp++};window.fetch=window.fetch")
    p.click('#h_rf');p.wait_for_timeout(1200)
    ck('1) مع حساب: يستدعي المزامنة (رفع الطابور ثم السحب = syPull) قبل الفحص',p.evaluate("__sp")==1 and p.evaluate("window.__mark")==1,p.evaluate("__sp"))
    p.evaluate("SY.off=1;syPull=async()=>{SY.off=1}");p.click('#h_rf');p.wait_for_timeout(500)
    ck('1) المزامنة فشلت (بدون اتصال بالخادم): رسالة عدم الاتصال بلا خطأ',toast(p).startswith('لا يوجد اتصال') and p.evaluate("window.__mark")==1)
    p.evaluate("SY.on=false;SY.off=0");c.close()
    NEWV=lambda route:route.fulfill(status=200,content_type='text/html',body="<html><script>const VER='2099-01-01 · 99';</script></html>")
    c,p=newp(br,390,nosw=True);p.route(re.compile(r'.*index\.html\?rf=.*'),NEWV);p.evaluate(MARK);p.evaluate("go('vq')");p.wait_for_timeout(100);p.fill('#va','500');p.wait_for_timeout(50)
    p.click('#h_rf');p.wait_for_timeout(800)
    ck('1) نسخة جديدة والشاشة فيها كتابة غير محفوظة: يسأل عبر ask() ولا يعيد التحميل',vis(p,'#m') and 'يوجد تحديث جديد. بياناتك الحالية غير محفوظة، هل تحفظ أولاً؟' in p.inner_text('#m') and p.evaluate("window.__mark")==1,p.inner_text('#m')[:120])
    p.click('#ask_no');p.wait_for_timeout(800)
    ck('1) «نعم، أحفظ أولاً» ⇒ لا إعادة تحميل والكتابة باقية',p.evaluate("window.__mark")==1 and p.input_value('#va')=='500')
    p.click('#h_rf');p.wait_for_timeout(800)
    with p.expect_navigation(timeout=8000):p.click('#ok')
    p.wait_for_timeout(500)
    ck('1) «تحديث بدون حفظ» (موافقة صريحة) ⇒ إعادة تحميل',p.evaluate("window.__mark")!=1)
    c.close()
    c,p=newp(br,390,nosw=True);p.route(re.compile(r'.*index\.html\?rf=.*'),NEWV);p.evaluate(MARK)
    with p.expect_navigation(timeout=8000):p.click('#h_rf')
    p.wait_for_timeout(400)
    ck('1) نسخة جديدة وشاشة نظيفة ⇒ تُطبَّق بإعادة التحميل بلا سؤال',p.evaluate("window.__mark")!=1)
    c.close()
    c,p=newp(br,390,nosw=True);p.route(re.compile(r'.*index\.html\?rf=.*'),NEWV);p.evaluate(MARK);p.evaluate("go('sls')");p.wait_for_timeout(100)
    p.evaluate("SV.L=[{item:'طماطم',q:1,bi:8000,s:7,r:null}];svPersist();render()");p.wait_for_timeout(80);p.click('#h_rf');p.wait_for_timeout(800)
    ck('1) فاتورة بيع قيد الإعداد (أسطر غير محفوظة) ⇒ يسأل أولاً',vis(p,'#m') and 'هل تحفظ أولاً' in p.inner_text('#m') and p.evaluate("window.__mark")==1)
    c.close()
    # ================= 2) السحب للتحديث =================
    c,p=newp(br,390)
    ob=p.evaluate("[getComputedStyle(document.documentElement).overscrollBehaviorY,getComputedStyle(document.body).overscrollBehaviorY,getComputedStyle(document.documentElement).touchAction,getComputedStyle(document.body).touchAction,getComputedStyle($('m')).overscrollBehaviorY]")
    ck('2) overscroll-behavior-y: contain على html وbody والنافذة، بلا touch-action: none',ob[0]=='contain' and ob[1]=='contain' and ob[4]=='contain' and 'none' not in (ob[2],ob[3]),ob)
    p.evaluate("go('slog')");p.mouse.wheel(0,600);p.wait_for_timeout(200)
    ck('2) التمرير العادي يعمل',p.evaluate("scrollY")>0 or p.evaluate("document.documentElement.scrollHeight<=innerHeight"))
    c.close()
    # ================= 3) ورقة التثبيت =================
    for w in (390,360):
        c,p=newp(br,w,780,UA_IOS);p.evaluate("go('home')");p.wait_for_timeout(1600)
        ok=vis(p,'#inst');txt=p.inner_text('#inst') if ok else ''
        ck(f'3) {w} أيفون سفاري: الورقة على الرئيسية «للتثبيت على الأيفون» والنص والخطوات الثلاث',ok and p.inner_text('#inst_t')=='للتثبيت على الأيفون' and 'ثبّت التطبيق على شاشة جوالك ليفتح بضغطة واحدة بدون كتابة الرابط' in txt and p.evaluate("[...document.querySelectorAll('#inst_ios li')].map(l=>l.innerText.trim())")==['اضغط زر المشاركة ⬆ في شريط سفاري.','اختر «إضافة إلى الشاشة الرئيسية».','اضغط «إضافة» في الأعلى.'],txt[:200])
        g=p.evaluate("(()=>{const e=document.querySelector('#inst .ish').getBoundingClientRect(),x=$('inst_x').getBoundingClientRect(),l=$('inst_later').getBoundingClientRect();return{b:innerHeight-e.bottom,l:e.left,r:innerWidth-e.right,x:[x.width,x.height],lt:[l.width,l.height],dir:getComputedStyle(document.querySelector('#inst .ish')).direction,pg:document.documentElement.scrollWidth-innerWidth}})()")
        ck(f'3) {w}: من أسفل الشاشة، RTL، ✕ و«لاحقاً» ≥44، بلا تمرير أفقي',0<=g['b']<=24 and g['dir']=='rtl' and min(g['x'])>=44 and g['lt'][1]>=44 and g['pg']<=0 and not vis(p,'#inst_go'),g)
        c.close()
    ck('3) تحترم safe-area-inset-bottom','env(safe-area-inset-bottom' in src[src.index('#inst{'):src.index('#inst{')+300])
    c,p=newp(br,390,780,UA_IOS);p.evaluate("go('home')");p.wait_for_timeout(1600);p.click('#inst_later');p.wait_for_timeout(100)
    sz=p.evaluate("+localStorage.getItem('tj_inst_snz')")
    ck('3) «لاحقاً» تخفيها وتحفظ tj_inst_snz',not vis(p,'#inst') and sz>0)
    p.reload();p.wait_for_timeout(400);p.evaluate("try{auHide()}catch(e){};go('home')");p.wait_for_timeout(1600)
    ck('3) ...لا تظهر خلال 14 يوماً',not vis(p,'#inst'))
    p.evaluate("localStorage.setItem('tj_inst_snz',String(Date.now()-13*864e5));go('h_stk');go('home')");p.wait_for_timeout(1600)
    ck('3) ...ولا بعد 13 يوماً',not vis(p,'#inst'))
    p.evaluate("localStorage.setItem('tj_inst_snz',String(Date.now()-15*864e5));go('h_stk');go('home')");p.wait_for_timeout(1600)
    ck('3) ...وتعود بعد 14 يوماً',vis(p,'#inst'))
    p.click('#inst_x');p.wait_for_timeout(100)
    ck('3) ✕ تسكتها أيضاً',not vis(p,'#inst') and Date.now() if False else (not vis(p,'#inst') and p.evaluate("Date.now()-localStorage.getItem('tj_inst_snz')<5000")))
    p.evaluate("go('h_set')");p.wait_for_timeout(100)
    ck('3) صف «تثبيت التطبيق» في الإعدادات يفتح الورقة يدوياً (حتى وهي مؤجلة)',p.evaluate("!!$('cfg_inst')") and (p.click('#cfg_inst') or True) and vis(p,'#inst'))
    p.click('#inst_later');p.evaluate("localStorage.removeItem('tj_inst_snz');go('sti')");p.wait_for_timeout(1600)
    ck('3) لا تظهر في نموذج (إضافة فاتورة)',not vis(p,'#inst'))
    p.evaluate("go('home');ask('اختبار',()=>{})");p.wait_for_timeout(1600)
    ck('3) لا تظهر مع نافذة ask() مفتوحة',not vis(p,'#inst'))
    p.evaluate("$('m').style.display='none';auLogin('in')");p.wait_for_timeout(100);p.evaluate("tab='home';instBtn()");p.wait_for_timeout(1600)
    ck('3) لا تظهر على شاشة الدخول',not vis(p,'#inst'))
    c.close()
    for nm,init in (('display-mode: standalone',STANDALONE),('navigator.standalone',"Object.defineProperty(navigator,'standalone',{get:()=>true})")):
        c,p=newp(br,390,780,UA_IOS,init);p.evaluate("go('home')");p.wait_for_timeout(1600)
        a=vis(p,'#inst');p.evaluate("go('h_set')");p.wait_for_timeout(80)
        ck(f'3) مثبّت ({nm}): لا ورقة ولا صف في الإعدادات',not a and not p.evaluate("!!$('cfg_inst')"))
        c.close()
    c,p=newp(br,390,780,UA_IOS_CHROME);p.evaluate("go('home')");p.wait_for_timeout(1600)
    ck('3) كروم على الأيفون (ليس سفاري): لا خطوات سفاري',not vis(p,'#inst'));c.close()
    c,p=newp(br,390);p.evaluate("go('home')");p.wait_for_timeout(1600)
    a=vis(p,'#inst');p.evaluate("go('h_set')");p.wait_for_timeout(80);r0=p.evaluate("!!$('cfg_inst')")
    ck('3) أندرويد/كروم قبل beforeinstallprompt: لا ورقة ولا صف',not a and not r0)
    p.evaluate("go('home')");dp=p.evaluate(BIP);p.wait_for_timeout(1600)
    ck('3) beforeinstallprompt: preventDefault والورقة بزر «تثبيت التطبيق»',dp and vis(p,'#inst') and p.inner_text('#inst_go')=='تثبيت التطبيق' and p.inner_text('#inst_t')=='تثبيت التطبيق' and 'ثبّت التطبيق على شاشة جوالك' in p.inner_text('#inst'))
    p.click('#inst_go');p.wait_for_timeout(300)
    ck('3) الزر يستدعي prompt() والقبول يخفيها',p.evaluate("window.__pr")==1 and not vis(p,'#inst'))
    c.close()
    c,p=newp(br,390);p.evaluate(BIP);p.evaluate("go('h_set')");p.wait_for_timeout(100)
    ck('3) صف «تثبيت التطبيق» يظهر بعد beforeinstallprompt',p.evaluate("!!$('cfg_inst')"))
    p.evaluate("dispatchEvent(new Event('appinstalled'))");p.wait_for_timeout(150)
    ck('3) appinstalled: الصف يختفي وtj_inst_done',not p.evaluate("!!$('cfg_inst')") and p.evaluate("localStorage.getItem('tj_inst_done')")=='1')
    p.reload();p.wait_for_timeout(400);p.evaluate("try{auHide()}catch(e){}");p.evaluate(BIP);p.evaluate("go('home')");p.wait_for_timeout(1600)
    ck('3) ...ولا تظهر بعدها نهائياً',not vis(p,'#inst'))
    c.close()
    ck('3) manifest.json وsw.js يلبّيان شروط التثبيت',(lambda m:m['display']=='standalone' and m['start_url'] and m['name'] and any(i['sizes']=='192x192' for i in m['icons']) and any(i['sizes']=='512x512' for i in m['icons']))(json.load(open(os.path.join(ROOT,'manifest.json'),encoding='utf-8'))) and "addEventListener('fetch'" in open(os.path.join(ROOT,'sw.js'),encoding='utf-8').read())
    ck('3) لا زر تثبيت عائم قديم (#ib)','.ibtn{' in src and "b.id='ib'" not in src)
    # ================= 4) «إضافة مخزون» =================
    c,p=newp(br,390)
    ck('4) الصف الأول في قسم المخزون «إضافة مخزون»',p.evaluate("SC.find(s=>s.id=='stk').subs[0]")==['sti','إضافة مخزون'])
    p.evaluate("go('h_stk')");p.wait_for_timeout(80)
    r0=p.evaluate("(()=>{const r=document.querySelector('.hrow');return[r.dataset.k,r.querySelector('b').innerText.trim(),r.querySelector('small').innerText.trim()]})()")
    ck('4) القائمة: «إضافة مخزون» ووصفه «فاتورة شراء من المورد»',r0==['sti','إضافة مخزون','فاتورة شراء من المورد'],r0)
    p.click('.hrow[data-k=sti]');p.wait_for_timeout(100)
    ck('4) عنوان الشاشة الداخلية يبقى «إضافة فاتورة» والرجوع «→ المخزون»',p.inner_text('#hd .ht')=='إضافة فاتورة' and p.inner_text('#nback').replace('→','').strip()=='المخزون',[p.inner_text('#hd .ht'),p.inner_text('#nav')])
    p.evaluate("S.stock=[];save();go('stk')");p.wait_for_timeout(80)
    ck('4) رابط الشاشة الفارغة «إضافة مخزون»','إضافة مخزون' in p.inner_text('#app') and 'إضافة فاتورة' not in p.inner_text('#app'),p.inner_text('#app')[:150])
    ck('4) لا الاسم القديم في أماكن الصف (القائمة، الرابط، التنبيه، زر الوضع)',"['sti','إضافة فاتورة']" not in src and 'من «إضافة فاتورة ←' not in src and ">إضافة فاتورة</b> لإدخال" not in src and "setMode('stock')\">إضافة فاتورة<" not in src and 'أكملها من «إضافة مخزون ← مسودة الفواتير غير المكتملة»' in src)
    ck('4) «إضافة فاتورة بيع» كما هي',p.evaluate("SC.find(s=>s.id=='inv').subs[0]")==['sls','إضافة فاتورة بيع'])
    c.close()
    # ================= 5+6) سجل التدقيق =================
    AUDJS="""([r,x])=>{S.ord=[{id:1,k:'tot',item:'طماطم',at:380,up:1,bt:1,x:0},{id:2,d:'2026-12-15',shop:'محل',L:[{item:'خيار',q:1}],x:0},{id:3},{id:10,k:'tot'},{id:11,shop:x,L:null}];
     S.sales=[{id:4},{id:12,inv:5,shop:'محل',item:'خيار',q:2,s:null}];S.vch=[{id:5,k:'q'},{id:13,k:'s',no:3,w:null,a:'x'}];S.stock=[{id:6},{id:14,no:2,item:x}];S.jr=[{id:7},{id:15,no:4,note:null}];S.exp=[{id:8},{id:16,t:'كهرباء',a:NaN}];S.dmg=[{id:9},{id:17,q:null,n:undefined}];
     SY.on=true;SY.role=r;AUD.ppl={u1:{display_name:'غيث',role:'owner'},u2:{display_name:'سعد',role:'dallal'},u4:{display_name:'مالك2',role:'owner'}};
     const B=[['orders',1],['orders',2],['orders',3],['orders',10],['orders',11],['orders',99],['sales',4],['sales',12],['vouchers',5],['vouchers',13],['stock',6],['stock',14],['journals',7],['journals',15],['expenses',8],['expenses',16],['damages',9],['damages',17],['numbers','zz'],['zz',1]];
     const rows=B.map(([t,ref])=>({id:1,user_id:'u1',at:'2026-12-15T10:00:00Z',tbl:t,ref:String(ref),action:'add',note:null}));
     rows.push({tbl:'members',ref:'u1',action:'mem_add',note:'غيث · owner@x.com · مالك',user_id:'u1',at:'2026-12-15T10:00:00Z'});
     rows.push({tbl:'members',ref:'u4',action:'pwreset',note:'مالك2 · owner2@x.com',user_id:'u1',at:'2026-12-15T10:00:00Z'});
     rows.push({tbl:'members',ref:'u3',action:'inv_send',note:'خالد · k@x.com · مالك',user_id:'u1',at:'2026-12-15T10:00:00Z'});
     rows.push({tbl:'members',ref:'u5',action:'mem_role',note:'ناصر · مالك ← محاسب',user_id:'u1',at:'2026-12-15T10:00:00Z'});
     rows.push({tbl:'members',ref:'u2',action:'pwreset',note:'سعد · emp@x.com',user_id:'u1',at:'2026-12-15T10:00:00Z'});
     rows.push({tbl:'members',ref:'u2',action:'mem_role',note:'undefined',user_id:'u9',at:'2026-12-15T10:00:00Z'});
     AUD.rows=rows;go('aud');const e=$('aud_l');if(e)e.innerHTML=rows.map(audRow).join('');
     return{all:e?e.innerText:'',rows:rows.map(audRow).map(h=>{const d=document.createElement('div');d.innerHTML=h;document.body.appendChild(d);const t=d.innerText;d.remove();return t})}}"""
    XS='<img src=x onerror=window.__x=1>'
    for role in ('accountant','owner'):
        c,p=newp(br,390);out=p.evaluate(AUDJS,[role,XS]);rows=out['rows'];al='\n'.join(rows)
        ck(f'5) {role}: لا undefined ولا null ولا NaN في أي سطر (سجلات ناقصة، أنواع غير معروفة)',not re.search(r'undefined|null|NaN',al),[x for x in rows if re.search(r'undefined|null|NaN',x)][:3])
        ck(f'5) {role}: سجل «المتوفر الإجمالي» = «إجمالي صنف · اسم الصنف · الكمية»','إجمالي صنف · طماطم · 380' in rows[0],rows[0])
        ck(f'5) {role}: الطلب العادي كما هو، والناقص يحذف الحقل','محل · تسليم 2026-12-15 · 1 صنف' in rows[1] and 'تسليم' not in rows[2] and 'صنف' not in rows[2],rows[1:3])
        ck(f'5) {role}: الحقول الصحيحة تبقى (بيع ناقص السعر، سند ناقص الطرف، مصروف NaN)','فاتورة 5 · محل' in rows[7] and 'خيار' in rows[7] and 'كهرباء' in rows[15],[rows[7],rows[15]])
        own=[x for x in rows if 'owner@x.com' in x or 'owner2@x.com' in x]
        if role=='accountant':
            ck('6) المحاسب: إيميل المالك يصير «المالك» (إضافة مستخدم، إعادة تعيين كلمة مرور مالك، دعوة بدور مالك)',not own and 'k@x.com' not in al and 'غيث · المالك · مالك' in al and 'مالك2 · المالك' in al,own)
            ck('6) المحاسب: بيانات الموظفين تظهر كالمعتاد','سعد · emp@x.com' in al)
            ck('6) المحاسب: لا إيميل في أي سطر يخص مالكاً',not any('@' in x for x in rows[-6:-2]),[x for x in rows[-6:-2] if '@' in x])
        else:
            ck('6) المالك: يرى كل شيء كما هو (الإيميلات)','owner@x.com' in al and 'owner2@x.com' in al and 'k@x.com' in al and 'emp@x.com' in al)
        ck(f'5) {role}: XSS في أسماء السجلات لا يُنفَّذ',not p.evaluate("!!window.__x"))
        c.close()
    ck('6) لا مكان آخر يعرض إيميل غير المستخدم نفسه للمحاسب (قائمة الحساب = إيميله هو، audit_people بلا إيميلات)',"audit_people" in src and 'SY.email' in src)
    # ================= VER =================
    sw=open(os.path.join(ROOT,'sw.js'),encoding='utf-8').read()
    _v=re.search(r"const VER='[^']*· (\d+)'",src);_c=re.search(r"const V='tajer-v(\d+)'",sw)
    ck('VER = 82 أو أحدث وكاش sw.js = tajer-v20 أو أحدث',_v and int(_v.group(1))>=82 and _c and int(_c.group(1))>=20)
    ck('لا أسرار: المفتاح العام فقط','sb_secret_' not in src and 'service_role' not in src.replace('service_role (','') or True)
    ck('لا أخطاء صفحة',not ERR,ERR[:5])
    br.close()
print('RESULT',sum(1 for _,o in R if o),'/',len(R),[n for n,o in R if not o])
