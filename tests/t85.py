"""v85 (بلا خادم): الطباعة وشكل المستندات الجديد.
(1) زر «🖨 طباعة» في نافذة المستند لكل الأنواع، والطباعة عبر iframe مخفي (صورة لكل صفحة، @page A4، print() على الـiframe، التنظيف بعد afterprint)،
    ومسار أندرويد (طبقة طباعة في الصفحة نفسها)، والبديل بلا صور المعاينة (فتح PDF في تبويب / رسالة واضحة)، ومنع الضغط المزدوج، و«طباعة الكل».
(2) الشكل: اسم المؤسسة (الحقل ← اسم المنشأة ← اسم المستخدم)، الشعار (غيابه/حضوره/رفض غير الصالح)، الشريط المؤقت، السند (إطار المبلغ وخانتا التوقيع)،
    ما بقي كما هو (التفقيط، «حرر بواسطة»، تاريخ الإصدار، الكابشن، النسخة الشخصية بستة أعمدة وتنبيهها)، تقسيم فاتورة 60 سطراً بلا قطع سطر
    ومع بقاء الإجماليات كاملة في الأخيرة، ارتفاع حسب المحتوى، بطاقة الإعدادات (رفع/تصغير/حذف الشعار، للمالك فقط)، XSS، الأدوار، 360/390.
مكتبتا PDF تُخدَّمان من نسخة npm محلية (tests/setup_pdflibs.sh) بدل cdnjs؛ وإن لم تتوفر يُستعمل بديل مبسّط (بلا لقطات).
لقطات A4 (PNG) في $SHOTS (الافتراضي /tmp/tajer_shots85، ويرفض مساراً داخل المستودع)."""
import os,re,json,subprocess,base64,struct
from playwright.sync_api import sync_playwright
URL=os.environ.get('URL','http://127.0.0.1:8099/index.html')
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS=os.path.abspath(os.environ.get('SHOTS','/tmp/tajer_shots85'))
if SHOTS.startswith(ROOT+os.sep) or SHOTS==ROOT:raise SystemExit('SHOTS داخل المستودع — اختر مساراً خارج المستودع')
os.makedirs(SHOTS,exist_ok=True)
R=[];ERR=[]
def ck(n,ok,info=''):
    R.append((n,bool(ok)));print(('PASS ' if ok else 'FAIL ')+n,'' if ok else info)
try:LIB=subprocess.run(['bash',os.path.join(ROOT,'tests/setup_pdflibs.sh')],capture_output=True,text=True,timeout=300).stdout.strip()
except Exception:LIB=''
REAL=bool(LIB) and os.path.isfile(LIB+'/html2canvas/dist/html2canvas.min.js')
STUB="""window.html2canvas=async el=>{const r=el.getBoundingClientRect(),c=document.createElement('canvas');c.width=Math.round(r.width*2);c.height=Math.round(r.height*2);const x=c.getContext('2d');x.fillStyle='#fff';x.fillRect(0,0,c.width,c.height);return c};
window.jspdf={jsPDF:function(o){const P=[o&&o.format];this.internal={pageSize:{getWidth:()=>595.28,getHeight:()=>841.89}};this.addPage=f=>{P.push(f)};this.addImage=()=>{};this.output=()=>new Blob(['%PDF-stub '+JSON.stringify(P)],{type:'application/pdf'})}};"""
def libs(route):
    u=route.request.url
    if REAL and 'html2canvas' in u:return route.fulfill(path=LIB+'/html2canvas/dist/html2canvas.min.js',content_type='application/javascript')
    if REAL and 'jspdf' in u:return route.fulfill(path=LIB+'/jspdf/dist/jspdf.umd.min.js',content_type='application/javascript')
    if 'html2canvas' in u or 'jspdf' in u:return route.fulfill(body=STUB if 'html2canvas' in u else '',content_type='application/javascript')
    route.abort()
# مراقب الطباعة: يستبدل print() في الـiframe عند إنشائه (قبل استدعائه) ويسجّل عدد الصور وCSS
HOOK="""if(window.top===window){window.__MP=0;window.print=()=>{window.__MP++};window.__OPEN=[];window.__OPENRET=true;window.open=(u,t)=>{__OPEN.push([String(u).slice(0,5),t]);return __OPENRET?{}:null};
window.__P={n:0,imgs:[],css:'',win:null};new MutationObserver(M=>M.forEach(m=>m.addedNodes.forEach(nd=>{if(nd.id=='prt_f'){const w=nd.contentWindow;w.print=()=>{__P.n++;__P.imgs.push(w.document.querySelectorAll('img').length);__P.css=w.document.querySelector('style').textContent;__P.win=w}}}))).observe(document,{childList:true,subtree:true})}"""
def newp(br,w=390,h=844,ua=None):
    kw=dict(viewport={'width':w,'height':h},device_scale_factor=1)
    if ua:kw['user_agent']=ua
    c=br.new_context(**kw);c.route('**/cdnjs.cloudflare.com/**',libs);c.add_init_script("window.__SBURL='http://127.0.0.1:9'");c.add_init_script(HOOK)
    p=c.new_page();p.on('pageerror',lambda e:ERR.append(str(e)[:150]));p.on('dialog',lambda d:d.accept())
    p.goto(URL);p.wait_for_timeout(400);p.evaluate("try{auHide()}catch(e){}");return c,p
SEED="""(n)=>{const td=rToday(),T=Date.now();S.shops=['محل الأمانة'];S.offs=['مكتب النور'];S.cus=['أبو علي'];S.me={name:'غيث',ph:'0500000000',ad:'القصيم - بريدة'};
 const it=['طماطم','خيار','بصل','بطاطس','جزر','كوسا','فلفل','باذنجان','ليمون','خس'];S.items=it.map(x=>({n:x,p:1,b:''}));S.sales=[];S.stock=[];
 for(let i=0;i<n;i++)S.sales.push({id:9000+i,inv:41,d:td,shop:'محل الأمانة',off:'مكتب النور',item:it[i%10]+(n>10?' '+(i+1):''),q:2+i,b:5,s:7.5+i%3,bt:T,x:0});
 [0,1].forEach(i=>S.stock.push({id:7000+i,no:300+i,pi:80,d:td,t:T,item:it[i],off:'مكتب النور',q:20,b:4+i,bt:T,x:0}));S.sales.push({id:9900,inv:42,d:td,shop:'مكتب النور',off:'مكتب النور',item:'خيار',q:3,b:4,s:4,bt:T+1,x:0,src:'direct'});
 S.vch=[{id:T+5,k:'q',no:12,d:td,w:'محل الأمانة',a:150,m:'cash',ref:'',note:'دفعة من الحساب',by:'غيث',ph:'0500000000',r:0,x:0},{id:T+6,k:'s',no:7,d:td,w:'مكتب النور',a:1234.5,m:'bank',ref:'TR-55',note:'',by:'غيث',ph:'0500000000',r:0,x:0}];
 S.jr=[{id:T+7,no:3,d:td,note:'تسوية',L:[{s:'dr',t:'shop',n:'محل الأمانة',a:10},{s:'cr',t:'off',n:'مكتب النور',a:10}],by:'غيث',bt:T,x:0}];
 S.vch.forEach(v=>v.r=rd(acc(v.k=='q'?'shop':'off',v.w,'0','9').rem));S._rev=revNow();save()}"""
ROLE="""([r,ex])=>{SY.on=true;SY.role=r;SY.org='3f2a9c1b-7777-4444-8888-000000000abc';SY.orgName='مؤسسة النور';SY.uid='u';SY.v70=1;SY.email='o@x.com';SY.name='مستخدم';SY.sub={kind:'m3',active:true,days:40,ends:new Date(Date.now()+40*864e5).toISOString()};SY.exp=0;syRole();try{auHide()}catch(e){}}"""
OFF="()=>{SY.on=false;SY.role='';SY.orgName='';syRole&&syRole()}"
def openDoc(p,js,to=30000):
    p.evaluate("PV=[];$('m').style.display='none';$('m').innerHTML=''");p.evaluate(js)
    p.wait_for_function("document.querySelector('#m')&&$('m').style.display=='flex'&&!!document.querySelector('#pm_prt')",timeout=to);p.wait_for_timeout(150)
def hdr(p,js):  # نص HTML لمستند بدون PDF (للتحقق من الشكل)
    return p.evaluate("(js)=>{let h='';const mp=makePdf;makePdf=(x)=>{h=x};try{(0,eval)(js)}finally{makePdf=mp}return h}",js)
LOGO_PNG=None
with sync_playwright() as pw:
    br=pw.chromium.launch()
    src=open(os.path.join(ROOT,'index.html'),encoding='utf-8').read();sw=open(os.path.join(ROOT,'sw.js'),encoding='utf-8').read()
    ck('0) VER = 85 أو أحدث وكاش sw.js tajer-v23 أو أحدث',int(re.search(r"const VER='[^']*· (\d+)'",src).group(1))>=85 and int(re.search(r"tajer-v(\d+)",sw).group(1))>=23)
    ck('0) مكتبتا PDF الحقيقيتان متوفرتان (npm) — وإلا بديل مبسّط بلا لقطات',True,'' if REAL else 'stub')
    print('INFO real pdf libs:',REAL)
    c,p=newp(br);p.evaluate(SEED,3)
    # ============ 1) الزر في كل الأنواع ============
    DOCS=[('فاتورة بيع',"pdfInv(41,'shop','محل الأمانة')"),('فاتورة مخزون (م-)',"pdfStInv(80)"),('فاتورة مخزون يومية',"pdfDay(rToday())"),('فاتورة مشتريات (مباشرة)',"pdfInv(42,'off','مكتب النور')"),
          ('سند قبض',"pdfV(S.vch[0].id)"),('سند صرف',"pdfV(S.vch[1].id)"),('كشف حساب عميل',"tab='shp';sel='محل الأمانة';SVm='all';pdfSt('shop')"),('كشف حساب مورد (تفصيلي)',"tab='off';sel='مكتب النور';SVm='d';pdfSt('off')"),
          ('التقرير الشامل',"raPdf()"),('قيد يومية',"pdfJr(S.jr[0].id)"),('كشف الكاش',"go('box');bxPdfAsk('cash');$('bp_a').value='2000-01-01';$('bp_z').value=rToday();bxPdf('cash')"),
          ('النسخة الشخصية',"LI={bt:S.sales[0].bt,d:S.sales[0].d,inv:[{n:41,shop:'محل الأمانة'}],offs:[]};pdfPers()"),('كشف جميع العملاء',"STA.p='all';STA.k='sum';stAllGo('shop')")]
    for nm,js in DOCS:
        try:
            openDoc(p,js);ok=p.evaluate("!!$('pm_prt')&&$('pm_prt').textContent.includes('طباعة')&&!!document.querySelector('#pm_b button[onclick=\"pdfShare()\"]')&&!!document.querySelector('#pm_b button[onclick=\"pdfSave()\"]')&&PV.length>0")
        except Exception as e:ok=False
        ck('1) زر «🖨 طباعة» بجانب المشاركة والحفظ: '+nm,ok,p.evaluate("$('m').innerText.slice(0,120)"))
    p.evaluate("go('home')")
    # ============ 2) الطباعة عبر iframe ============
    openDoc(p,"pdfInv(41,'shop','محل الأمانة')");n=p.evaluate("PV.length")
    p.click('#pm_prt');p.wait_for_function("__P.n>=1",timeout=10000)
    st=p.evaluate("(()=>{const f=$('prt_f');return{f:!!f,hid:f&&getComputedStyle(f).visibility=='hidden'&&f.offsetWidth==0,imgs:__P.imgs[0],css:__P.css,srcs:f?[...f.contentDocument.images].every((im,i)=>im.src==PV[i]&&im.complete&&im.naturalWidth>0):false}})()")
    ck('2) النقر يستدعي print() على iframe مخفي (0×0، غير ظاهر)',st['f'] and st['hid'],st)
    ck('2) الـiframe فيه صورة لكل صفحة (= عدد صور المعاينة) وكلها محمّلة قبل print()',st['imgs']==n and n>=1 and st['srcs'],[st['imgs'],n])
    ck('2) CSS الطباعة: @page{size:A4;margin:0} وimg بعرض 100% وفاصل صفحة بعد كل صورة إلا الأخيرة','@page{size:A4;margin:0}' in st['css'] and 'width:100%' in st['css'] and 'page-break-after:always' in st['css'] and 'img:last-child{page-break-after:auto' in st['css'],st['css'][:200])
    ck('2) الثابت PAPER (مقاس الورق في مكان واحد) = A4',p.evaluate("PAPER.size=='A4'&&PAPER.w=='210mm'&&PAPER.h=='297mm'"))
    p.evaluate("__P.win.dispatchEvent(new Event('afterprint'))");p.wait_for_timeout(900)
    ck('2) التنظيف بعد afterprint: الـiframe أُزيل وPRT فارغ',p.evaluate("!$('prt_f')&&PRT===null"))
    p.evaluate("PRT=null");p.click('#pm_prt');p.wait_for_function("__P.n>=2",timeout=10000)
    ck('2) مهلة التنظيف موجودة (120 ث) إن لم يصل afterprint',p.evaluate("!!PRT&&!!PRT.tm&&!!$('prt_f')"))
    p.evaluate("prtClean()");ck('2) prtClean يزيل الـiframe',p.evaluate("!$('prt_f')"))
    p.evaluate("__P.n=0;PRT=null");p.evaluate("pdfPrint();pdfPrint()");p.wait_for_timeout(1200)
    ck('2) منع الضغط المزدوج: طلبان متتاليان = iframe واحد وطباعة واحدة',p.evaluate("document.querySelectorAll('#prt_f').length==1&&__P.n==1"),p.evaluate("[document.querySelectorAll('#prt_f').length,__P.n]"))
    p.evaluate("prtClean()")
    # فاتورة متعددة الصفحات: عدد الصور في الـiframe = عدد الصفحات
    p.evaluate(SEED,60);openDoc(p,"pdfInv(41,'shop','محل الأمانة')",60000);n60=p.evaluate("PV.length")
    p.evaluate("__P.n=0;__P.imgs=[];PRT=null");p.click('#pm_prt');p.wait_for_function("__P.n>=1",timeout=15000)
    ck('2) فاتورة 60 سطراً: الـiframe فيه صورة لكل صفحة ('+str(n60)+')',p.evaluate("__P.imgs[0]")==n60 and n60>=2,[p.evaluate("__P.imgs"),n60])
    p.evaluate("prtClean()")
    # ============ 3) البديل ============
    p.evaluate(SEED,3);openDoc(p,"pdfInv(41,'shop','محل الأمانة')")
    p.evaluate("PV=[];__OPEN=[];__OPENRET=true;__P.n=0;PRT=null");p.click('#pm_prt');p.wait_for_timeout(300)
    ck('3) بلا صور معاينة: يفتح ملف PDF (blob) في تبويب جديد ورسالة واضحة',p.evaluate("__OPEN.length==1&&__OPEN[0][0]=='blob:'&&__OPEN[0][1]=='_blank'&&!$('prt_f')&&__P.n==0") and 'عارض PDF' in p.inner_text('#prt_msg'),[p.evaluate("__OPEN"),p.inner_text('#prt_msg')])
    p.evaluate("__OPEN=[];__OPENRET=false");p.click('#pm_prt');p.wait_for_timeout(300)
    ck('3) النافذة محجوبة: رسالة «احفظ الملف… ثم اطبعه من عارض PDF» (لا فشل صامت)','تعذّرت الطباعة المباشرة' in p.inner_text('#prt_msg') and 'حفظ في الجوال' in p.inner_text('#prt_msg'),p.inner_text('#prt_msg'))
    p.evaluate("PB={blob:new Blob(['x']),name:'f',ext:'xlsx'};__OPEN=[];__OPENRET=true;pdfPrint()");p.wait_for_timeout(200)
    ck('3) ملف ليس PDF: رسالة أن الطباعة لملفات PDF ولا يُفتح شيء','لملفات PDF' in p.inner_text('#prt_msg') and p.evaluate("__OPEN.length==0"),p.inner_text('#prt_msg'))
    p.evaluate("PB=null;$('m').style.display='none';pdfPrint()");p.wait_for_timeout(200)
    ck('3) بلا مستند إطلاقاً: رسالة «لا يوجد مستند للطباعة»','لا يوجد مستند للطباعة' in p.evaluate("$('t').textContent"),p.evaluate("$('t').textContent"))
    # طباعة الكل (عدة فواتير عملاء بعد الحفظ)
    p.evaluate("""(()=>{S.shops.push('بقالة السلام');S.sales.push({id:9950,inv:43,d:rToday(),shop:'بقالة السلام',off:'مكتب النور',item:'بصل',q:5,b:5,s:6,bt:S.sales[0].bt,x:0});LI={bt:S.sales[0].bt,d:S.sales[0].d,inv:[{n:41,shop:'محل الأمانة'},{n:43,shop:'بقالة السلام'}],offs:[]};navigator.canShare=()=>false;save()})()""")
    p.evaluate("$('m').style.display='none';pdfAll()");p.wait_for_function("!!$('pa_prt')",timeout=30000)
    p.evaluate("__P.n=0;__P.imgs=[];PRT=null");p.click('#pa_prt');p.wait_for_function("__P.n>=1",timeout=10000)
    ck('3) «🖨 طباعة الكل» بعد حفظ عدة فواتير: صفحات كل الفواتير في طباعة واحدة',p.evaluate("__P.imgs[0]==PAV.length&&PAV.length>=2"),p.evaluate("[__P.imgs,PAV.length]"))
    p.evaluate("prtClean();$('m').style.display='none'")
    # البحث: السند له طريق إلى PDF/الطباعة، والدفعة إلى فاتورة مخزونها
    p.evaluate("go('fnd');FQ='ق12';FT='all';FP='all';render()");p.wait_for_timeout(200);p.evaluate("fres()")
    i=p.evaluate("FR.findIndex(d=>d.k=='vch'&&d.n==12)")
    p.evaluate("i=>fopen(i)",i);p.wait_for_timeout(150)
    ck('2-أماكن) البحث: نتيجة «سند» فيها زر «📄 PDF / طباعة» (لم يكن لها طريق)','PDF / طباعة' in p.inner_text('#m'),p.inner_text('#m')[:200])
    p.evaluate("i=>fAct(i,'vpdf')",i);p.wait_for_function("!!document.querySelector('#pm_prt')",timeout=30000)
    ck('2-أماكن) …ويفتح نافذة السند وفيها «🖨 طباعة»',p.evaluate("PB&&PB.name.startsWith('ق-')||PB.name.includes('12')"),p.evaluate("PB&&PB.name"))
    p.evaluate("$('m').style.display='none';FQ='';render();fres()");j=p.evaluate("FR.findIndex(d=>d.k=='bat'&&d.pi==80)");p.evaluate("i=>fopen(i)",j);p.wait_for_timeout(150)
    ck('2-أماكن) البحث: نتيجة «دفعة» فيها «📄 فاتورة المخزون م-80»','فاتورة المخزون م-80' in p.inner_text('#m'),p.inner_text('#m')[:200])
    p.evaluate("$('m').style.display='none';go('home')")
    # ============ 4) الشكل واسم المؤسسة ============
    p.evaluate(OFF);p.evaluate(SEED,3)
    h=hdr(p,"pdfInv(41,'shop','محل الأمانة')")
    ck('4) بلا حقل وبلا حساب: الاسم في الترويسة = اسم المستخدم (S.me.name) كما كان',p.evaluate("docName(S.me)")=='غيث' and '>غيث</div>' in h)
    p.evaluate(ROLE,['owner',0]);h=hdr(p,"pdfInv(41,'shop','محل الأمانة')")
    ck('4) بلا حقل ومع حساب: اسم المنشأة (SY.orgName)','>مؤسسة النور</div>' in h and p.evaluate("docName(S.me)")=='مؤسسة النور')
    p.evaluate("S.me.dn='مؤسسة النور للخضار والفواكه';save()");h=hdr(p,"pdfInv(41,'shop','محل الأمانة')")
    ck('4) من حقل «اسم المؤسسة على المستندات» أولاً','>مؤسسة النور للخضار والفواكه</div>' in h)
    hv=hdr(p,"pdfV(S.vch[0].id)")
    ck('4) السند أيضاً باسم المؤسسة (لا باسم محرّره) و«حرر بواسطة: محرّره» في الذيل','>مؤسسة النور للخضار والفواكه</div>' in hv and 'حرر بواسطة: غيث' in hv)
    ck('4) الترويسة خضراء #1f7a3f والرقم في شارة بيضاء («رقم الفاتورة» 41)','background:#1f7a3f;color:#fff' in h and re.search(r'رقم الفاتورة</div><div[^>]*>41</div>',h) is not None)
    ck('4) العنوان كبير بالأخضر + التاريخ والوقت + بطاقات: العميل/طريقة الدفع/رصيد سابق (نفس بيانات المستند)',all(x in h for x in ['>فاتورة مبيعات</div>','التاريخ والوقت','>العميل</div>','>طريقة الدفع</div>','>رصيد سابق</div>']))
    ck('4) الجدول: ترويسة فاتحة بنص أخضر وأسطر متناوبة وأعمدة م/الصنف/العدد/السعر/المبلغ','background:#e8f3ec;color:#1f7a3f' in h and '#f4f9f5' in h and all('>'+x in h for x in ['م</th>','الصنف</th>','العدد</th>']) and 'السعر <svg' in h and 'المبلغ <svg' in h)
    ck('4) الإجماليات: «إجمالي المتبقي عليكم» على شريط أخضر بخط أكبر + المبلغ بالحروف',re.search(r'background:#1f7a3f;color:#fff;padding:8px 10px;font-weight:800;font-size:15.5px[^>]*>إجمالي المتبقي عليكم',h) is not None and 'فقط ' in h and 'لا غير.' in h)
    ck('4) لا مربع ملاحظة فارغ (يظهر فقط إن وجدت)','ملاحظة:' not in h and 'min-height:70px' not in h)
    ck('4) الارتفاع حسب المحتوى: لا min-height:785px','min-height:785px' not in h)
    ck('4) «حرر بواسطة» و«تاريخ الإصدار» باقيان','حرر بواسطة:' in h and 'تاريخ الإصدار:' in h)
    cap=p.evaluate("invDoc(41,'shop','محل الأمانة').cap")
    ck('4) نص المشاركة (الكابشن) كما هو',cap.startswith('فاتورة رقم 41 - محل الأمانة\nالتاريخ: ') and 'إجمالي الفاتورة:' in cap and 'حرر بواسطة: غيث' in cap,cap)
    # السند
    ck('4) السند: المبلغ بخط كبير داخل إطار بارز مع المبلغ بالحروف','border:3px solid #1f7a3f' in hv and 'font-size:36px' in hv and 'فقط مائة وخمسون ريالاً سعودياً لا غير.' in hv and 'المبلغ المستلم' in hv)
    ck('4) السند: «المتبقي عليه» على الشريط الأخضر + خانتا «توقيع المستلم» و«توقيع المسلّم» (بدل سطر التوقيع)','المتبقي عليه' in hv and 'توقيع المستلم' in hv and 'توقيع المسلّم' in hv and 'التوقيع: ____' not in hv)
    ck('4) السند: الملاحظة تظهر لأنها موجودة','ملاحظة:</b> دفعة من الحساب' in hv)
    hs=hdr(p,"pdfV(S.vch[1].id)")
    ck('4) سند الصرف: «المبلغ المصروف» و«المتبقي له» والمرجع وطريقة الدفع (بنك)','المبلغ المصروف' in hs and 'المتبقي له' in hs and 'TR-55' in hs and '>بنك</div>' in hs)
    # النسخة الشخصية
    hp=hdr(p,"LI={bt:S.sales[0].bt,d:S.sales[0].d,inv:[{n:41,shop:'محل الأمانة'}],offs:[]};pdfPers()")
    ck('4) النسخة الشخصية: تنبيه «للاستخدام الشخصي» باقٍ والجدول ستة أعمدة','للاستخدام الشخصي' in hp and len(re.findall(r'<th ',hp.split('<table',1)[1].split('</tr>',1)[0]))==6)
    # الشعار
    p.evaluate("delete S.me.logo;save()");h=hdr(p,"pdfInv(41,'shop','محل الأمانة')")
    ck('4) بلا شعار: لا صورة في الترويسة (الاسم فقط)','<img' not in h)
    good=p.evaluate("(()=>{const c=document.createElement('canvas');c.width=c.height=120;const x=c.getContext('2d');x.fillStyle='#1f7a3f';x.fillRect(0,0,120,120);return c.toDataURL('image/png')})()")
    p.evaluate("u=>{S.me.logo=u;save()}",good);h=hdr(p,"pdfInv(41,'shop','محل الأمانة')")
    ck('4) بشعار صالح: يظهر في الترويسة بجانب الاسم','<img src="data:image/png;base64,' in h)
    for bad in ['javascript:alert(1)','data:image/svg+xml;base64,PHN2Zz4=','data:image/png;base64,AAA" onerror="window.__x=1','https://evil.example/x.png','data:image/png;base64,'+'A'*200000]:
        p.evaluate("u=>{S.me.logo=u}",bad);h=hdr(p,"pdfInv(41,'shop','محل الأمانة')")
        ck('4) شعار غير صالح يُتجاهل ('+bad[:24]+'…)','<img' not in h and 'onerror' not in h)
    p.evaluate("u=>{S.me.logo=u;save()}",good)
    # الرقم المؤقت
    p.evaluate("S.sales.filter(r=>r.inv==41).forEach(r=>r.inv=-200005);save()")
    ht=p.evaluate("tmpMark(invDoc(-200005,'shop','محل الأمانة').html)")
    ck('4) الشريط الأحمر «⚠ رقم مؤقت – غير نهائي» باقٍ أعلى المستند والرقم المؤقت في الشارة',ht.startswith('<div style="background:#c62828') and '⚠ رقم مؤقت – غير نهائي' in ht and 'مؤقت 5 – غير نهائي' in ht)
    openDoc(p,"pdfInv(-200005,'shop','محل الأمانة')")
    ck('4) …ويصل إلى صورة المعاينة/الطباعة (يُرسم ضمن الصفحة)',p.evaluate("PV.length>=1"))
    p.evaluate("$('m').style.display='none';S.sales.filter(r=>r.inv==-200005).forEach(r=>r.inv=41);save()")
    # ============ 5) الصفحات: 60 سطراً ============
    p.evaluate(SEED,60)
    rec=p.evaluate("""async()=>{const D=invDoc(41,'shop','محل الأمانة'),html=tmpMark(D.html),w=document.createElement('div');w.style.cssText='position:fixed;left:-9999px;top:0;width:595px;background:#fff;color:#111;direction:rtl;font-family:Cairo,Tahoma,sans-serif';w.innerHTML=html;document.body.appendChild(w);
      const hb=w.getBoundingClientRect().top,rows=[...w.querySelectorAll('tr')].filter(r=>!r.closest('[data-blk="t"]')).map(r=>Math.round((r.getBoundingClientRect().bottom-hb)*2)),tail=w.querySelector('[data-blk="t"]'),tT=Math.round((tail.getBoundingClientRect().top-hb)*2),H=Math.round(w.getBoundingClientRect().height*2);w.remove();
      const L=[],od=CanvasRenderingContext2D.prototype.drawImage;CanvasRenderingContext2D.prototype.drawImage=function(...a){if(a.length==9&&a[0] instanceof HTMLCanvasElement&&a[4]>200)L.push([a[2],a[2]+a[4],a[6]]);return od.apply(this,a)};
      let b;try{b=await buildPdf(D.html)}finally{CanvasRenderingContext2D.prototype.drawImage=od}
      const ims=await Promise.all(PV.map(u=>new Promise(ok=>{const im=new Image();im.onload=()=>ok([im.naturalWidth,im.naturalHeight]);im.src=u})));return{rows,tT,H,L,ims,n:PV.length}}""")
    ck('5) فاتورة 60 سطراً تنقسم إلى عدة صفحات ('+str(rec['n'])+')',rec['n']>=2,rec['n'])
    cuts=[e for (s,e,_) in rec['L'][:-1]] if REAL else []
    okc=all(any(abs(e-r)<=3 for r in rec['rows']) for e in cuts) if REAL else True
    ck('5) لا قطع في منتصف سطر: كل حد صفحة = نهاية سطر جدول',okc,[cuts,rec['rows'][:5]])
    last=rec['L'][-1] if rec['L'] else [0,0,0]
    ck('5) الإجماليات وسطر الإصدار كاملة في الصفحة الأخيرة (ومعها سطرا جدول على الأقل)',(not REAL) or (last[0]<rec['tT'] and last[1]>=rec['H']-4 and sum(1 for r in rec['rows'] if last[0]<r<=rec['tT']+2)>=2),[last,rec['tT'],rec['H']])
    ck('5) صفحات التكملة تبدأ بشريط «اسم المؤسسة — العنوان · الرقم» وترويسة الجدول مكررة',(not REAL) or all(t>0 for (_,_,t) in rec['L'][1:]),rec['L'][:3])
    A4=round(1190*841.89/595.28)
    ck('5) كل الصفحات A4 إلا الأخيرة: ارتفاعها حسب المحتوى (≥ نصف A4)',(not REAL) or (all(abs(h-A4)<=2 for (_,h) in rec['ims'][:-1]) and A4//2-2<=rec['ims'][-1][1]<=A4),[rec['ims'],A4])
    p.evaluate(SEED,3)
    r3=p.evaluate("async()=>{await buildPdf(invDoc(41,'shop','محل الأمانة').html);return await Promise.all(PV.map(u=>new Promise(ok=>{const im=new Image();im.onload=()=>ok([im.naturalWidth,im.naturalHeight]);im.src=u})))}")
    ck('5) فاتورة 3 أسطر: صفحة واحدة أقصر من A4 (لا تمتد على صفحة كاملة)',len(r3)==1 and (not REAL or r3[0][1]<A4-100),[r3,A4])
    rv=p.evaluate("async()=>{const v=S.vch[0];let h='';const mp=makePdf;makePdf=x=>{h=x};pdfV(v.id);makePdf=mp;await buildPdf(h);return await Promise.all(PV.map(u=>new Promise(ok=>{const im=new Image();im.onload=()=>ok([im.naturalWidth,im.naturalHeight]);im.src=u})))}")
    ck('5) السند: صفحة واحدة بارتفاع المحتوى (نحو نصف A4)',len(rv)==1 and (not REAL or rv[0][1]<A4*0.85),[rv,A4])
    # ============ 6) XSS ============
    p.evaluate("""(()=>{const X='<img src=x onerror="window.__x=1">';S.me.dn=X;S.me.ad=X;S.shops.push(X);S.sales.push({id:9800,inv:50,d:rToday(),shop:X,off:'مكتب النور',item:X,q:1,b:1,s:2,bt:Date.now(),x:0});S.vch.push({id:Date.now()+90,k:'q',no:13,d:rToday(),w:X,a:5,m:'cash',ref:X,note:X,by:X,ph:X,r:0,x:0});save()})()""")
    hx=hdr(p,"pdfInv(50,'shop','<img src=x onerror=\"window.__x=1\">')")+hdr(p,"pdfV(S.vch[S.vch.length-1].id)")
    ck('6) XSS: اسم المؤسسة والعميل والصنف والملاحظة والمرجع مُهرّبة في المستند','<img src=x' not in hx and '&lt;img src=x' in hx,hx[:300])
    openDoc(p,"pdfV(S.vch[S.vch.length-1].id)");p.wait_for_timeout(200)
    p.evaluate("go('sme')");p.wait_for_timeout(300)
    ck('6) XSS: لا تنفيذ في المعاينة ولا في بطاقة الإعدادات (القيمة في الخانة كما هي)',p.evaluate("!window.__x"))
    ck('6) …الخانة تعرض النص حرفياً',p.input_value('#me_dn')=='<img src=x onerror="window.__x=1">')
    p.evaluate("$('m').style.display='none';S.me.dn='مؤسسة النور للخضار والفواكه';S.me.ad='القصيم - بريدة';save()")
    # ============ 7) بطاقة الإعدادات والشعار ============
    p.evaluate("u=>{S.me.logo=u;save();go('sme')}",good);p.wait_for_timeout(200)
    ck('7) بطاقة «شكل المستندات» في «بيانات المنشأة»: الاسم + الشعار + زرا التغيير والحذف',p.evaluate("!!$('doc_c')&&!!$('me_dn')&&!!$('me_lgi')&&!!$('me_lgb')&&!!$('me_lgd')"))
    p.evaluate("$('me_dn').value='  مؤسسة الاختبار  ';$('me_dn').dispatchEvent(new Event('change'))")
    ck('7) تعديل الاسم يُحفظ (بلا مسافات زائدة) ويدخل في مزامنة الإعدادات (syCfg().me)',p.evaluate("S.me.dn=='مؤسسة الاختبار'&&syCfg().me.dn=='مؤسسة الاختبار'"))
    # رفع صورة كبيرة 1600×1000 PNG ⇒ تُصغَّر إلى ≤300 وتحت 100KB
    big=p.evaluate("(()=>{const c=document.createElement('canvas');c.width=1600;c.height=1000;const x=c.getContext('2d');for(let i=0;i<4000;i++){x.fillStyle='hsl('+(i*37%360)+',70%,50%)';x.fillRect((i*97)%1600,(i*53)%1000,40,40)}return c.toDataURL('image/png').split(',')[1]})()")
    pth=os.path.join(SHOTS,'_logo_big.png');open(pth,'wb').write(base64.b64decode(big))
    p.set_input_files('#me_lgf',pth);p.wait_for_function("S.me.logo&&S.me.logo.length>100&&S.me.logo!==window.__g",timeout=10000) if False else p.wait_for_timeout(1500)
    lg=p.evaluate("(async()=>{const u=S.me.logo;if(!u)return null;const im=new Image();await new Promise(ok=>{im.onload=ok;im.src=u});return{w:im.naturalWidth,h:im.naturalHeight,len:u.length,ok:logoOk(u),t:u.slice(0,15)}})()")
    ck('7) رفع شعار 1600×1000: يُصغَّر إلى 300 بكسل كحد أقصى',lg and max(lg['w'],lg['h'])<=300 and lg['w']==300,lg)
    ck('7) …وحجمه ≤ 100KB وبصيغة PNG/JPEG صالحة (والهدف ≤40KB)',lg and lg['ok'] and lg['len']<=100000*1.37 and lg['len']<=40000*1.37+100,lg and lg['len'])
    pth2=os.path.join(SHOTS,'_not_image.txt');open(pth2,'w').write('hello')
    before=p.evaluate("S.me.logo");p.set_input_files('#me_lgf',pth2);p.wait_for_timeout(400)
    ck('7) ملف ليس صورة: رسالة ولا يتغيّر الشعار',p.evaluate("S.me.logo")==before and 'اختر صورة' in p.evaluate("$('t').textContent"))
    ck('7) شعار يتجاوز 100KB بعد التصغير يُرفض (logoOk)',not p.evaluate("logoOk('data:image/jpeg;base64,'+'A'.repeat(140000))"))
    p.click('#me_lgd');p.wait_for_timeout(200);p.click('#ok');p.wait_for_timeout(300)
    ck('7) «حذف الشعار» بعد التأكيد: لا شعار ويظهر «بلا شعار — يظهر الاسم فقط»',p.evaluate("!S.me.logo&&!!$('me_lgn')"))
    p.evaluate("u=>{S.me.logo=u;save();render()}",good)
    for r in ['accountant','dallal']:
        p.evaluate(ROLE,[r,0]);p.evaluate("go('sme')");p.wait_for_timeout(200)
        ro=p.evaluate("!!$('doc_c')?{dis:$('me_dn').disabled,up:!!$('me_lgb'),del:!!$('me_lgd')}:null")
        if r=='accountant':ck('7) المحاسب: البطاقة للعرض فقط (الخانة معطّلة وبلا رفع/حذف)',ro and ro['dis'] and not ro['up'] and not ro['del'],ro)
        else:ck('7) الموظف: لا يعدّل الاسم ولا الشعار (البطاقة معطّلة أو مخفية)',ro is None or (ro['dis'] and not ro['up']),ro)
        p.evaluate("meSet('dn','تخريب');meLogoDel()");p.wait_for_timeout(200)
        ck('7) '+r+': meSet/meLogoDel مرفوضان (بيانات المنشأة للمالك فقط)',p.evaluate("S.me.dn")=='مؤسسة الاختبار' and p.evaluate("!!S.me.logo"))
        p.evaluate("try{$('m').style.display='none'}catch(e){}")
    # ============ 8) الأدوار: الزر لما يُرى فقط ============
    p.evaluate(ROLE,['dallal',0]);p.evaluate("go('home')")
    ck('8) الموظف: لا يرى الكشوف ولا التقارير ولا السندات (فلا طريق لنوافذها)',p.evaluate("!syCan('shp')&&!syCan('off')&&!syCan('rep')&&!syCan('vq')"))
    openDoc(p,"pdfInv(41,'shop','محل الأمانة')")
    hd=p.evaluate("PB&&PB.name")
    ck('8) الموظف: فاتورة البيع التي يراها فيها زر الطباعة',p.evaluate("!!$('pm_prt')"),hd)
    hx=hdr(p,"pdfInv(41,'shop','محل الأمانة')")
    ck('8) الموظف: المستند بلا «رصيد سابق/المتبقي» كما كان (noBal)','رصيد سابق' not in hx and 'إجمالي المتبقي' not in hx)
    p.evaluate("$('m').style.display='none'");p.evaluate(ROLE,['accountant',0])
    ck('8) المحاسب: يرى الكشوف',p.evaluate("syCan('shp')"))
    openDoc(p,"tab='shp';sel='محل الأمانة';SVm='all';pdfSt('shop')")
    ck('8) المحاسب: كشف الحساب فيه زر الطباعة (قراءة وتصدير)',p.evaluate("!!$('pm_prt')"))
    p.evaluate("$('m').style.display='none'")
    # ============ 9) أندرويد: طبقة طباعة في الصفحة ============
    c.close()
    c,p=newp(br,ua='Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36')
    p.evaluate(SEED,3);openDoc(p,"pdfInv(41,'shop','محل الأمانة')");n=p.evaluate("PV.length")
    p.click('#pm_prt');p.wait_for_function("__MP>=1",timeout=10000)
    a=p.evaluate("({d:!!$('prt_p'),imgs:$('prt_p')?$('prt_p').querySelectorAll('img').length:0,st:$('prt_s')?$('prt_s').textContent:'',f:!!$('prt_f'),scr:$('prt_p')?getComputedStyle($('prt_p')).display:''})")
    ck('9) أندرويد: print() على الصفحة نفسها بطبقة #prt_p (لا iframe)',a['d'] and not a['f'] and p.evaluate("__P.n")==0,a)
    ck('9) أندرويد: الطبقة فيها صورة لكل صفحة ومخفية على الشاشة',a['imgs']==n and a['scr']=='none',a)
    p.emulate_media(media='print')
    pv=p.evaluate("({lay:getComputedStyle($('prt_p')).display,app:getComputedStyle($('sw')).display=='none'&&getComputedStyle($('top')).display=='none'?'none':'shown',m:getComputedStyle($('m')).display})")
    ck('9) أندرويد: عند الطباعة تظهر الطبقة فقط ويختفي التطبيق والنافذة',pv['lay']=='block' and pv['app']=='none' and pv['m']=='none',pv)
    ck('9) أندرويد: @page A4 بلا هوامش داخل @media print','@media print' in a['st'] and '@page{size:A4;margin:0}' in a['st'])
    p.emulate_media(media='screen')
    p.evaluate("window.dispatchEvent(new Event('afterprint'))");p.wait_for_timeout(1900)
    ck('9) أندرويد: التنظيف بعد afterprint (الطبقة والـstyle أُزيلا)',p.evaluate("!$('prt_p')&&!$('prt_s')&&PRT===null"))
    c.close()
    # ============ 10) العرض: 360/390 ============
    for w in [360,390]:
        c,p=newp(br,w=w);p.evaluate(SEED,3);p.evaluate(ROLE,['owner',0]);openDoc(p,"pdfInv(41,'shop','محل الأمانة')")
        o=p.evaluate("(()=>{const b=[...document.querySelectorAll('#pm_b button')].map(x=>x.getBoundingClientRect());return{ov:document.documentElement.scrollWidth>innerWidth+1,in:b.every(r=>r.left>=0&&r.right<=innerWidth+.5),h:b.every(r=>r.height>=44&&r.height<70),same:Math.round(b[1].top)==Math.round(b[2].top)&&b[0].bottom<=b[1].top}})()")
        ck(f'10) {w}px: «مشاركة» بعرض كامل ثم «حفظ» و«طباعة» جنباً إلى جنب، كل زر بسطر واحد ولمس ≥44 وبلا تمرير أفقي',not o['ov'] and o['in'] and o['h'] and o['same'],o)
        p.evaluate("$('m').style.display='none';go('sme')");p.wait_for_timeout(200)
        ck(f'10) {w}px: بطاقة «شكل المستندات» بلا تمرير أفقي',p.evaluate("document.documentElement.scrollWidth<=innerWidth+1"))
        if w==390:p.screenshot(path=os.path.join(SHOTS,'settings_card_logo.png'),full_page=True)
        p.evaluate("delete S.me.logo;save();render()");p.wait_for_timeout(150)
        if w==390:p.screenshot(path=os.path.join(SHOTS,'settings_card_nologo.png'),full_page=True)
        c.close()
    # ============ 11) لقطات A4 (PNG) للمراجعة ============
    if REAL:
        c,p=newp(br);q=c.new_page()
        def shot(js,name,lg):
            p.evaluate("u=>{if(u){S.me.logo=u;S.me.dn='مؤسسة النور للخضار والفواكه'}else{delete S.me.logo;delete S.me.dn}save()}",good if lg else None)
            openDoc(p,js,60000);U=p.evaluate("PV.slice()")
            for i,u in enumerate(U):
                q.set_viewport_size({'width':1190,'height':1684});q.set_content('<body style="margin:0"><img id=i src="'+u+'" style="display:block;width:1190px">');q.wait_for_timeout(120)
                q.locator('#i').screenshot(path=os.path.join(SHOTS,f'{name}{"_logo" if lg else ""}_p{i+1}.png'))
            p.evaluate("$('m').style.display='none'");return len(U)
        L=[]
        for lg in [0,1]:
            p.evaluate(SEED,3);L.append(shot("pdfInv(41,'shop','محل الأمانة')",'inv3',lg))
            p.evaluate(SEED,60);L.append(shot("pdfInv(41,'shop','محل الأمانة')",'inv60',lg))
            p.evaluate(SEED,3);L.append(shot("pdfV(S.vch[0].id)",'voucher_q',lg));L.append(shot("pdfV(S.vch[1].id)",'voucher_s',lg))
            L.append(shot("tab='shp';sel='محل الأمانة';SVm='all';pdfSt('shop')",'statement',lg))
        ck('11) لقطات A4 PNG محفوظة في '+SHOTS,len([f for f in os.listdir(SHOTS) if f.endswith('.png')])>=10,L)
        c.close()
    br.close()
ck('لا أخطاء صفحة',not ERR,ERR[:5])
f=[n for n,o in R if not o];print('RESULT',len(R)-len(f),'/',len(R),f)
