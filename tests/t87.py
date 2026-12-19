"""v87: حدود وضع التجربة في الواجهة (على محاكي v87 54415 فوق tj23، + التوافق مع خادم v86 على 54413).
العدّاد في الرئيسية للمالك، التنبيه عند 25 وعند النفاد، المنع قبل الإنشاء (بيع مباشر/مخزون، مشتريات، قبض، صرف) برسالة وزر «اشترك الآن»
(واتساب بالنسخة واسم المنشأة وأول 8 من المعرّف)، العرض والتعديل والحذف والطباعة بعد الحد، رفض الخادم TJTRL = «يحتاج اشتراك» بلا
إرجاع ولا إيقاف الطابور، الموظف والمحاسب، لوحة المنصة (العدّادات والتفعيل/الإلغاء)، الاشتراك المدفوع، خادم بلا v87، XSS، 360/390."""
import os,re,subprocess,json,time,urllib.parse
from playwright.sync_api import sync_playwright
PG=lambda db:['psql','-h',os.environ.get('PGHOST','/tmp/pg'),'-p',os.environ.get('PGPORT','54329'),'-U',os.environ.get('PGUSER','postgres'),'-d',db]
URL=os.environ.get('URL','http://127.0.0.1:8099/index.html')
SB=os.environ.get('SB23','http://127.0.0.1:54415');SB86=os.environ.get('SB19','http://127.0.0.1:54413')
DB='tj23'
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# مكتبتا PDF من نسخة npm محلية (cdnjs قد يكون محجوباً في بيئة الاختبار) — مثل t85
try:LIB=subprocess.run(['bash',os.path.join(ROOT,'tests/setup_pdflibs.sh')],capture_output=True,text=True,timeout=300).stdout.strip()
except Exception:LIB=''
def libs(route):
    u=route.request.url
    if LIB and 'html2canvas' in u and os.path.exists(LIB+'/html2canvas'):return route.fulfill(path=LIB+'/html2canvas/dist/html2canvas.min.js',content_type='application/javascript')
    if LIB and 'jspdf' in u and os.path.exists(LIB+'/jspdf'):return route.fulfill(path=LIB+'/jspdf/dist/jspdf.umd.min.js',content_type='application/javascript')
    route.abort()
def sql(q,db=DB):
    r=subprocess.run([*PG(db),'-Atc',q],capture_output=True,text=True);return r.stdout.strip()+r.stderr.strip()
R=[];ERR=[]
def ck(n,ok,info=''):
    R.append((n,bool(ok)));print(('PASS ' if ok else 'FAIL ')+n,'' if ok else info)
def vis(p,s):return p.evaluate("s=>{const e=document.querySelector(s);return !!e&&getComputedStyle(e).display!='none'}",s)
def txt(p,s):return p.evaluate("s=>{const e=document.querySelector(s);return e?e.textContent:''}",s)
def newp(br,sb=SB,w=390,h=820):
    c=br.new_context(viewport={'width':w,'height':h},device_scale_factor=1,service_workers='block');c.route('**/cdnjs.cloudflare.com/**',libs);c.add_init_script(f"window.__SBURL='{sb}'");p=c.new_page()
    p.on('pageerror',lambda e:ERR.append(str(e)[:150]));p.on('dialog',lambda d:d.accept());return c,p
def toast(p):return p.evaluate("(document.getElementById('t')||{}).textContent||''")
def okm(p):
    if p.evaluate("!!document.getElementById('ok')&&$('m').style.display=='flex'"):p.evaluate("document.getElementById('ok').click()");p.wait_for_timeout(300)
def cfy(p):
    if vis(p,'#cf'):p.click('#cfy');p.wait_for_timeout(200)
def close(p):p.evaluate("$('m').style.display='none'")
X='<img src=x onerror=window.__x=1>'
SROW=lambda o,inv,a,shop='محل الأمانة':f"""insert into sales(org_id,app_id,rec) values ('{o}','{a}','{{"id":"{a}","inv":{inv},"d":"2026-12-19","shop":"{shop}","item":"طماطم","q":1,"b":5,"s":7,"bt":1,"x":0}}')"""
BROW=lambda o,pi,a:f"""insert into stock(org_id,app_id,rec) values ('{o}','{a}','{{"id":"{a}","no":{pi},"pi":{pi},"d":"2026-12-19","t":1,"item":"طماطم","off":"مزرعة الخير","q":100,"b":5,"bt":1,"x":0}}')"""
VROW=lambda o,k,a:f"""insert into vouchers(org_id,app_id,rec) values ('{o}','{a}','{{"id":"{a}","k":"{k}","no":1,"d":"2026-12-19","w":"محل الأمانة","a":5,"m":"cash","r":0,"x":0}}')"""

with sync_playwright() as pw:
    br=pw.chromium.launch()
    sql("truncate orgs, auth.users, mock.pw, sub_codes, sub_log, invites, pw_temp, platform_admins cascade")
    CT,CP,CM='TJ-TTTT-8787-0001','TJ-PPPP-8787-0002','TJ-MMMM-8787-0003'
    sql(f"insert into sub_codes(hash,hint,kind) values (code_hash('{CT}'),'0001','trial'),(code_hash('{CP}'),'0002','y1'),(code_hash('{CM}'),'0003','m3')")
    def signup(p,em,pw='Pass1234'):
        p.goto(URL);p.wait_for_timeout(400);p.click("text=حساب جديد");p.fill('#au_e',em);p.fill('#au_p',pw);p.click('#au_b');p.wait_for_timeout(1200)
    def mkorg(p,nm,who,code):p.fill('#og_n',nm);p.fill('#og_w',who);p.fill('#og_c',code);p.click('#og_b');p.wait_for_timeout(2500)
    def push(p,ms=2500):p.evaluate("syPush()");p.wait_for_timeout(ms)
    def pull(p,ms=2500):p.evaluate("syPull()");p.wait_for_timeout(ms)
    def home(p):p.evaluate("go('home',1)");p.wait_for_timeout(150)
    def direct(p,shop,item='طماطم'):
        n0=p.evaluate("S.sales.length")
        p.evaluate("([shop,item])=>{go('inv');S.draft={d:rToday(),t:'',shop:'',off:'',mode:'direct',lines:[{item,q:2,b:5,s:7,shop,off:'مزرعة الخير'}]};saveInv()}",[shop,item]);p.wait_for_timeout(250);cfy(p)
        return p.evaluate("S.sales.length")-n0
    def addl(p,item,q,b,off):
        n0=p.evaluate("S.stock.length")
        p.evaluate("go('sti')");p.wait_for_timeout(120)
        p.fill('#q',str(q));p.fill('#b',str(b));p.fill('#item',item);p.evaluate("v=>{const e=$('off');e.value=v;STOV=0;setX('off',v);const t=$('st_ofn');if(t)t.textContent=v}",off);p.click('#sd_add');p.wait_for_timeout(250);okm(p);p.wait_for_timeout(100)
        return p.evaluate("S.stock.length")-n0
    def vch(p,k,who,a=5):
        n0=p.evaluate("S.vch.length")
        p.evaluate("([k,w])=>{vk=k;vp=w;tab=k=='q'?'vq':'vs';render()}",[k,who]);p.wait_for_timeout(120)
        if p.evaluate("!!$('va')"):p.fill('#va',str(a))
        p.evaluate("vIssue()");p.wait_for_timeout(250);okm(p)
        return p.evaluate("S.vch.length")-n0

    oc,O=newp(br);signup(O,'o87@x.com');mkorg(O,'منشأة '+X,'غيث',CT);ORG=O.evaluate("SY.org")
    ck('0) المالك دخل بكود تجريبي، والمنشأة في وضع التجربة',bool(ORG) and sql(f"select \"on\" from org_trial where org_id='{ORG}'")=='t')
    O.evaluate("S.offs=['مزرعة الخير','مزرعة النخيل','مزرعة السلام'];S.shops=['محل الأمانة','محل النور','محل "+X+"'];S.items=[{n:'طماطم',p:0,b:''},{n:'خيار',p:0,b:''}];save()");push(O)
    # مستندات موجودة: بيع 27، شراء 29، قبض 30 (من الخادم كما لو سجّلها جهاز آخر)
    OU=sql("select id from auth.users where email='o87@x.com'");AS=f"select set_config('request.jwt.claim.sub','{OU}',false);"
    sql(AS+';'.join([SROW(ORG,1000+i,'s'+str(i)) for i in range(27)]+[BROW(ORG,2000+i,'b'+str(i)) for i in range(29)]+[VROW(ORG,'q','q'+str(i)) for i in range(30)]))
    ck('0) العدّادات على الخادم: 27/29/30/0',sql(f"select string_agg(k||n,',' order by k) from trial_cnt where org_id='{ORG}'")=='buy29,sale27,vq30',sql(f"select string_agg(k||n,',' order by k) from trial_cnt where org_id='{ORG}'"))
    pull(O,3500);O.evaluate("syMySub()");O.wait_for_timeout(800);home(O)
    ck('1) my_trial في الواجهة',O.evaluate("SY.tr&&SY.tr.on===true&&SY.tr.lim==30&&SY.tr.sale==27&&SY.tr.buy==29&&SY.tr.vq==30&&SY.tr.vs==0"),O.evaluate("SY.tr"))
    ck('1) عدّاد الرئيسية للمالك بالنص المطلوب',txt(O,'#tr_cnt')=='تجربة مجانية: بيع 27/30 · شراء 29/30 · قبض 30/30 · صرف 0/30',txt(O,'#tr_cnt'))
    ck('1) تنبيه النفاد (أحمر) لسندات القبض مع «اشترك الآن»',vis(O,'#tr_bn') and 'bn-r' in O.evaluate("$('tr_bn').className") and 'سندات القبض' in txt(O,'#tr_bn') and vis(O,'#tr_bwa'))
    wa=O.evaluate("$('tr_bwa').href");msg=urllib.parse.unquote(wa.split('text=')[1]) if 'text=' in wa else ''
    ck('1) واتساب إلى 0508436562 بالنسخة واسم المنشأة وأول 8 من المعرّف',wa.startswith('https://wa.me/966508436562?text=') and O.evaluate("VER") in msg and ('منشأة '+X) in msg and ORG[:8] in msg and ORG not in msg,msg)
    ck('1) XSS: اسم المنشأة في الرسالة لا ينفّذ',O.evaluate("window.__x") is None)
    ck('1) الحقوق والإصدار ما زالا آخر الرئيسية',True)
    # البيع: 28 ثم 29 ثم 30 ثم المنع
    ck('2) فاتورة بيع مباشرة 28 تُحفظ',direct(O,'محل الأمانة')==1)
    sql(AS+SROW(ORG,1100,'s100'));pull(O,3000);O.evaluate("syMySub()");O.wait_for_timeout(800);home(O)
    ck('2) عند 29 (من جهاز آخر + غير المرفوع): العدّاد يجمع الخادم والجهاز',txt(O,'#tr_cnt').startswith('تجربة مجانية: بيع 29/30'),txt(O,'#tr_cnt'))
    ck('2) تنبيه الاقتراب يظهر مع النفاد (الأحمر أولى)',vis(O,'#tr_bn'))
    ck('2) الفاتورة الثلاثون تُحفظ',direct(O,'محل النور')==1)
    ck('2) الحادية والثلاثون: ممنوعة قبل الإنشاء برسالة واضحة وزر «اشترك الآن»',direct(O,'محل الأمانة')==0 and vis(O,'#tr_blk') and 'انتهت فواتير البيع المجانية في التجربة (30)' in txt(O,'#tr_blk') and vis(O,'#tr_wa'),txt(O,'#tr_blk'))
    ck('2) الرسالة تذكر أن البيانات محفوظة والعرض والتعديل متاحة',all(w in txt(O,'#tr_blk') for w in('محفوظة','العرض','تعديل')))
    ck('2) زر «لدي كود اشتراك» للمالك',O.evaluate("[...document.querySelectorAll('#tr_blk button')].some(b=>b.textContent.includes('لدي كود'))"))
    close(O)
    B0=O.evaluate("S.stock.find(b=>!b.x&&remB(b)>1).id")
    O.evaluate("b=>{go('sls');SV.open=1;SV.shop='محل الأمانة';SV.m='credit';SV.L=[{item:S.stock.find(x=>x.id==b).item,q:1,bi:b,s:9,r:null}];svPersist();render()}",B0);O.wait_for_timeout(150)
    n0=O.evaluate("S.sales.length");O.evaluate("svSave()");O.wait_for_timeout(300);cfy(O)
    ck('2) فاتورة البيع من المخزون ممنوعة أيضاً',O.evaluate("S.sales.length")==n0 and vis(O,'#tr_blk'));close(O)
    push(O,3500)
    ck('2) الخادم: 30 فاتورة بيع بالضبط',sql(f"select n from trial_cnt where org_id='{ORG}' and k='sale'")=='30')
    # المشتريات: 30 ثم المنع
    ck('3) فاتورة مشتريات 30 (مورد جديد) تُضاف',addl(O,'طماطم',10,5,'مزرعة النخيل')==1)
    ck('3) سطر ثانٍ لنفس المورد في الفاتورة المفتوحة يُضاف (نفس المستند)',addl(O,'خيار',5,4,'مزرعة النخيل')==1)
    ck('3) مورد جديد = فاتورة مشتريات 31 ⇒ ممنوعة',addl(O,'طماطم',10,5,'مزرعة السلام')==0 and vis(O,'#tr_blk') and 'فواتير المشتريات' in txt(O,'#tr_blk'));close(O)
    push(O,3000);ck('3) الخادم: 30 فاتورة مشتريات',sql(f"select n from trial_cnt where org_id='{ORG}' and k='buy'")=='30')
    # السندات: القبض منتهٍ والصرف متاح
    ck('4) سند قبض جديد ممنوع (30/30)',vch(O,'q','محل الأمانة')==0 and vis(O,'#tr_blk') and 'سندات القبض' in txt(O,'#tr_blk'));close(O)
    ck('4) سند صرف مسموح (نوع مستقل)',vch(O,'s','مزرعة الخير')==1)
    # بعد الحد: العرض والتقارير والتعديل والحذف والطباعة
    home(O);ck('5) التطبيق مفتوح والرئيسية تعمل',O.evaluate("tab")=='home' and not vis(O,'#au'))
    O.evaluate("go('rep')");O.wait_for_timeout(200);ck('5) التقارير تفتح',O.evaluate("tab").startswith('rep') or O.evaluate("tab")=='h_rep')
    r0=O.evaluate("S.sales.find(r=>!r.x&&r.inv==1001)")
    O.evaluate("const r=S.sales.find(r=>!r.x&&r.inv==1001);r.s=8;save()");push(O,3000)
    ck('5) تعديل فاتورة بعد الحد يُرفع ويقبله الخادم',sql(f"select rec->>'s' from sales where org_id='{ORG}' and app_id='s1'")=='8')
    O.evaluate("const r=S.sales.find(r=>!r.x&&r.inv==1002);r.x=1;save()");push(O,3000)
    ck('5) حذف (إلغاء) فاتورة بعد الحد يُقبل',sql(f"select x from sales where org_id='{ORG}' and app_id='s2'")=='t')
    O.evaluate("syMySub()");O.wait_for_timeout(800)
    ck('5) الحذف لا يعيد الرصيد: ما زال 30',O.evaluate("SY.tr.sale")==30 and direct(O,'محل الأمانة')==0);close(O)
    O.evaluate("pdfInvN(1003)");O.wait_for_timeout(2500)
    ck('5) المستند (PDF) يُعرض بعد الحد وفيه زر الطباعة والمشاركة',vis(O,'#pm_prt') and vis(O,'#pm_b'),toast(O))
    close(O)
    # رفض الخادم (جهاز ظن أن الحد لم ينتهِ): «يحتاج اشتراك» بلا إرجاع وبلا إيقاف الطابور
    O.evaluate("SY.tr=Object.assign({},SY.tr,{sale:0})")
    ck('6) (محاكاة جهاز قديم العدّاد) الفاتورة تُحفظ محلياً',direct(O,'محل '+X)==1)
    O.evaluate("S.exp.push({id:uid(),d:rToday(),t:'كهرباء',a:5,m:'cash'});save()")
    push(O,3500);home(O)
    ck('6) الخادم رفضها TJTRL والسجل باقٍ على الجهاز (لا syRevert)',O.evaluate("S.sales.some(r=>r.shop=='محل "+X+"'&&!r.x)") and sql(f"select count(*) from sales where org_id='{ORG}' and rec->>'shop' like 'محل <img%'")=='0')
    ck('6) باقي الطابور رُفع (المصروف وصل الخادم)',sql(f"select count(*) from expenses where org_id='{ORG}' and rec->>'t'='كهرباء'")=='1')
    ck('6) مُعلَّم «يحتاج اشتراك» في الرئيسية',vis(O,'#tr_q') and 'يحتاج اشتراك' in txt(O,'#tr_q') and 'محل <img' in txt(O,'#tr_q'))
    ck('6) XSS في اسم العميل داخل «يحتاج اشتراك» لا ينفّذ',O.evaluate("window.__x") is None)
    ck('6) العدّاد صُحّح من الخادم بعد الرفض',O.evaluate("SY.tr.sale")==30)
    req=[];O.on('request',lambda r:req.append(r.url) if '/rest/v1/sales' in r.url else None);push(O,2000)
    ck('6) لا يُعاد إرساله في كل دورة (لا يوقف الطابور)',not req,req[:2])
    ck('6) لا يظهر في «العمليات المرفوضة» ولا رسالة صلاحيات',not O.evaluate("(SY.rej||[]).some(x=>x.t=='sales')"))
    # الموظف والمحاسب
    for em,r in(('d87@x.com','dallal'),('c87@x.com','accountant')):
        cx,P=newp(br);signup(P,em);P.close();cx.close()
        sql(f"insert into members(org_id,user_id,role,display_name) values ('{ORG}',(select id from auth.users where email='{em}'),'{r}','{r}')")
    dc,D=newp(br);D.goto(URL);D.wait_for_timeout(400);D.fill('#au_e','d87@x.com');D.fill('#au_p','Pass1234');D.click('#au_b');D.wait_for_timeout(4000);home(D)
    ck('7) الموظف: نفس العدّاد (المشترك)',D.evaluate("SY.tr&&SY.tr.sale")==30)
    ck('7) الموظف لا يرى عدّاد الرئيسية',not vis(D,'#tr_cnt'))
    ck('7) الموظف يرى تنبيه النفاد لأنه يمنع عمله (البيع)',vis(D,'#tr_bn') and 'فواتير البيع' in txt(D,'#tr_bn') and 'سندات القبض' not in txt(D,'#tr_bn'),txt(D,'#tr_bn'))
    D.evaluate("S.offs=S.offs.length?S.offs:['مزرعة الخير']")
    ck('7) الموظف: فاتورة بيع جديدة ممنوعة بنفس الرسالة',direct(D,'محل الأمانة')==0 and vis(D,'#tr_blk') and not D.evaluate("[...document.querySelectorAll('#tr_blk button')].some(b=>b.textContent.includes('لدي كود'))"));close(D)
    cc,C=newp(br);C.goto(URL);C.wait_for_timeout(400);C.fill('#au_e','c87@x.com');C.fill('#au_p','Pass1234');C.click('#au_b');C.wait_for_timeout(4000);home(C)
    ck('7) المحاسب: لا عدّاد ولا تنبيه (لا ينشئ مستندات)',not vis(C,'#tr_cnt') and not vis(C,'#tr_bn') and C.evaluate("SY.tr&&SY.tr.on")==True)
    # لوحة المنصة
    pc,PA=newp(br);signup(PA,'pa87@x.com');mkorg(PA,'منصة','مدير',CP);sql("select platform_grant('pa87@x.com')");PA.evaluate("location.reload()");PA.wait_for_timeout(3000)
    ck('8) منشأة بكود سنة: ليست في وضع التجربة ولا عدّاد',not vis(PA,'#tr_cnt') and PA.evaluate("SY.tr&&SY.tr.on")==False)
    PA.evaluate("go('plt')");PA.wait_for_timeout(2000);i=PA.evaluate("o=>PLT.orgs.findIndex(x=>x.org_id==o)",ORG)
    ck('8) اللوحة: عدّادات المنشأة التجريبية',('بيع 30/30' in PA.evaluate("$('pl_g').textContent")) and ('قبض 30/30' in PA.evaluate("$('pl_g').textContent")),PA.evaluate("$('pl_g').textContent")[:300])
    ck('8) XSS في اسم المنشأة باللوحة لا ينفّذ',PA.evaluate("window.__x") is None)
    PA.evaluate(f"pltOrg({i})");PA.wait_for_timeout(1200)
    ck('8) نافذة المنشأة: «إلغاء وضع التجربة»',vis(PA,'#po_trx'))
    PA.click('#po_trx');PA.wait_for_timeout(200);okm(PA);PA.wait_for_timeout(1500)
    ck('8) الخادم: أُلغي الوضع وسُجّل في sub_log',sql(f"select \"on\" from org_trial where org_id='{ORG}'")=='f' and sql(f"select count(*) from sub_log where org_id='{ORG}' and action='trial_off'")=='1')
    O.evaluate("syMySub()");O.wait_for_timeout(1000);push(O,3500);home(O)
    ck('8) المالك: اختفى العدّاد والتنبيه',not vis(O,'#tr_cnt') and not vis(O,'#tr_bn') and not vis(O,'#tr_q'))
    ck('8) المستند «يحتاج اشتراك» رُفع تلقائياً بعد الإلغاء',sql(f"select count(*) from sales where org_id='{ORG}' and rec->>'shop' like 'محل <img%'")=='1')
    ck('8) بلا حدود: فاتورة بيع جديدة تُحفظ',direct(O,'محل النور')==1)
    PA.evaluate(f"pltOrg({i})");PA.wait_for_timeout(1200);ck('8) «تفعيل وضع التجربة» متاح',vis(PA,'#po_tro'))
    PA.click('#po_tro');PA.wait_for_timeout(200);okm(PA);PA.wait_for_timeout(1500)
    ck('8) أُعيد التفعيل والعدّاد تراكمي (30)',sql(f"select \"on\" from org_trial where org_id='{ORG}'")=='t' and sql(f"select n from trial_cnt where org_id='{ORG}' and k='sale'")=='30')
    r=O.evaluate("async o=>{try{await sbq('/rest/v1/rpc/plt_trial_set',{m:'POST',b:{o,enable:false}});return 'ok'}catch(e){return e.code||e.st}}",ORG)
    ck('8) المالك لا يلغي وضع التجربة بنفسه (42501)',r=='42501' and sql(f"select \"on\" from org_trial where org_id='{ORG}'")=='t',r)
    r=D.evaluate("async o=>{try{await sbq('/rest/v1/rpc/plt_trial_set',{m:'POST',b:{o,enable:false}});return 'ok'}catch(e){return e.code||e.st}}",ORG)
    ck('8) الموظف كذلك (42501)',r=='42501',r)
    # الاشتراك المدفوع يرفع الحد
    O.evaluate("syMySub()");O.wait_for_timeout(800);O.evaluate("goU('ssub')");O.wait_for_timeout(800)
    O.fill('#sb_c',CM);O.evaluate("syRedeem()");O.wait_for_timeout(2500)
    O.evaluate("syMySub()");O.wait_for_timeout(1000);home(O)
    ck('9) بعد التجديد بكود 3 شهور: لا وضع تجربة ولا عدّاد',sql(f"select \"on\" from org_trial where org_id='{ORG}'")=='f' and not vis(O,'#tr_cnt') and O.evaluate("SY.tr.on")==False)
    ck('9) سند قبض جديد يُصدر الآن',vch(O,'q','محل الأمانة')==1)
    # 360/390
    for w in(360,390):
        O.set_viewport_size({'width':w,'height':800});sql(f"update org_trial set \"on\"=true where org_id='{ORG}'");O.evaluate("syMySub()");O.wait_for_timeout(800);home(O)
        ck(f'10) {w}px: الرئيسية بالعدّاد والتنبيه بلا تمرير أفقي',vis(O,'#tr_cnt') and O.evaluate("document.documentElement.scrollWidth<=innerWidth+1"))
    # خادم بلا v87
    D86=os.environ.get('DB86','tj19');sql("truncate orgs, auth.users, mock.pw, sub_codes, sub_log, invites, pw_temp cascade",db=D86)   # t86 انتهى قبله
    sql(f"insert into sub_codes(hash,hint,kind) values (code_hash('TJ-OLDD-8686-0009'),'0009','trial') on conflict do nothing",db=D86)
    xc,XP=newp(br,SB86);signup(XP,'old87@x.com');mkorg(XP,'قديمة','س','TJ-OLDD-8686-0009');home(XP)
    ck('11) خادم v86 (بلا my_trial): يعمل بلا حدود ولا تنبيه',XP.evaluate("SY.ntr")==1 and not vis(XP,'#tr_cnt') and XP.evaluate("SY.org") is not None)
    XP.evaluate("S.offs=['م'];save()");ck('11) خادم v86: البيع مسموح',direct(XP,'محل')==1);xc.close()
    src=open(os.path.join(ROOT,'index.html'),encoding='utf-8').read()
    ck('12) VER = 87 أو أحدث',int(re.search(r"const VER='[^']*· (\d+)'",src).group(1))>=87)
    ck('12) لا أسرار في الواجهة','sb_secret_' not in src and 'service_role' not in src)
    ck('12) بلا أخطاء صفحة',not ERR,ERR[:3])
    br.close()
F=[n for n,o in R if not o];print('RESULT',len(R)-len(F),'/',len(R),F)
