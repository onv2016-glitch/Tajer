"""v74-fix: نصوص تأكيد الحذف والإلغاء موحّدة وقصيرة — «هل تريد تأكيد حذف/إلغاء …؟»، وجملة توضيح واحدة فقط
حين يؤثر الإجراء على شيء آخر (أعداد ترجع لدفعاتها، سند مرتبط، مبلغ مسترجع من الصندوق). بلا خادم.
والمنطق نفسه لم يتغير: التأكيد ما زال يُلغي/يحذف كما كان."""
import os,re
from playwright.sync_api import sync_playwright
URL=os.environ.get('URL','http://127.0.0.1:8099/index.html')
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R=[];ERR=[]
def ck(n,ok,info=''):
    R.append((n,bool(ok)));print(('PASS ' if ok else 'FAIL ')+n,'' if ok else info)
def vis(p,s):return p.evaluate("s=>{const e=document.querySelector(s);return !!e&&getComputedStyle(e).display!='none'}",s)
def dlg(p):
    t=p.inner_text('#cf') if vis(p,'#cf') else (p.inner_text('#m') if vis(p,'#m') else '')
    return re.sub(r'\s*(إلغاء|تأكيد|رجوع|✔ تأكيد)\s*$','',t.strip().split('\n')[0]).strip()
def close(p):p.evaluate("['m','cf'].forEach(i=>{const e=$(i);if(e)e.style.display='none'})")
SRC=open(os.path.join(ROOT,'index.html'),encoding='utf-8').read()
with sync_playwright() as pw:
    br=pw.chromium.launch();c=br.new_context(viewport={'width':390,'height':820});c.add_init_script("window.__SBURL='http://127.0.0.1:9'")
    p=c.new_page();p.on('pageerror',lambda e:ERR.append(str(e)[:150]));p.goto(URL);p.wait_for_timeout(500);p.evaluate("try{auHide()}catch(e){}")
    p.evaluate("""S.offs=['مزرعة الخير'];S.shops=['محل الأمانة'];S.items=[{n:'طماطم',p:0,b:''},{n:'خيار',p:0,b:''}];S.cus=['عهدة سالم'];
     const td=rToday();S.stock.push({id:501,no:7,pi:3,d:td,t:Date.now(),item:'طماطم',off:'مزرعة الخير',q:100,b:10,bt:Date.now(),x:0},{id:502,no:8,pi:3,d:td,t:Date.now(),item:'خيار',off:'مزرعة الخير',q:40,b:8,bt:Date.now(),x:0},{id:503,no:9,pi:3,d:td,t:Date.now(),item:'بصل',off:'مزرعة الخير',q:4,b:2,bt:Date.now(),x:0});
     S.sales.push({id:601,inv:12,d:td,shop:'محل الأمانة',off:'مزرعة الخير',item:'طماطم',q:5,b:10,s:13,bt:Date.now(),src:'stock',bid:501,x:0});
     S.vch.push({id:701,k:'q',no:4,d:td,w:'محل الأمانة',a:50,m:'cash',ref:'',note:'',r:0,x:0,si:12,auto:1});
     S.exp.push({id:801,d:td,t:'كهرباء',a:30,m:'cash',x:0});S.dmg.push({id:901,bid:502,d:td,t:Date.now(),q:2,v:16,n:'',m:'cash',ci:1,x:0});
     S.box.dp.push({id:1001,k:'cash',a:500,d:td,x:0});S.box.tr.push({id:1101,from:'cash',to:'bank',a:100,d:td,x:0});
     S.ob=(S.ob||[]);S.ob.push({id:1201,t:'shop',n:'محل الأمانة',a:20,d:td,x:0});S.jr.push({id:1301,no:2,d:td,note:'',L:[{s:'dr',t:'shop',n:'محل الأمانة',a:5},{s:'cr',t:'off',n:'مزرعة الخير',a:5}],x:0});
     S.ord.push({id:1501,d:td,shop:'محل الأمانة',st:'n',L:[{item:'طماطم',q:3}],bt:1,x:0});
     S.sd.ids=[502];S.sd.P={'مزرعة الخير':3};S.sd.d=td;S._rev=revNow();save()""")
    # ---- المطلوب حرفياً: حذف سطر فاتورة المخزون ----
    p.evaluate("S.dmg.find(d=>d.id==901).x=1;save();stDel(502)");p.wait_for_timeout(100)
    ck('حذف سطر فاتورة المخزون: «هل تريد تأكيد حذف «الصنف» (د-NNN)؟» فقط',dlg(p)=='هل تريد تأكيد حذف «خيار» (د-008)؟',dlg(p))
    p.click('#cfy');p.wait_for_timeout(100)
    ck('...والتأكيد يحذف (x:1) كما كان',p.evaluate("S.stock.find(b=>b.id==502).x")==1)
    p.evaluate("const b=S.stock.find(b=>b.id==502);b.x=0;S.dmg.find(d=>d.id==901).x=0;S.dr.push({id:1401,shop:'محل الأمانة',L:[{item:'خيار',q:1,bi:502,s:9,r:null}],cr:Date.now(),up:Date.now()});save()")
    CASES=[
     ("cancelB(503)",None,'هل تريد تأكيد إلغاء الدفعة د-009 («بصل»)؟'),
     ("cancelL(601)",None,'هل تريد تأكيد إلغاء هذا السطر؟ يرجع العدد للدفعة.'),
     ("svCancel(12)",None,'هل تريد تأكيد إلغاء الفاتورة 12؟ ترجع الأعداد لدفعاتها.'),
     ("cancelM('s',601,501)",None,'هل تريد تأكيد إلغاء هذا البيع؟ يرجع العدد للدفعة.'),
     ("cancelM('d',901,502)",None,'هل تريد تأكيد إلغاء التالف؟ يرجع العدد للدفعة وينقص المبلغ المسترجع'),
     ("vCancel(701)",None,'هل تريد تأكيد إلغاء السند '),
     ("cancelX(801)",None,'هل تريد تأكيد إلغاء المصروف «كهرباء»؟'),
     ("bxDpX(1001)",None,'هل تريد تأكيد إلغاء إضافة الرصيد'),
     ("bxTrX(1101)",None,'هل تريد تأكيد إلغاء التحويل؟'),
     ("obCancel(1201)",None,'هل تريد تأكيد إلغاء الرصيد الافتتاحي لـ «محل الأمانة»؟'),
     ("jCancel(1301)",None,'هل تريد تأكيد إلغاء '),
     ("svDelDraft(1401)",None,'هل تريد تأكيد حذف مسودة «محل الأمانة»؟'),
     ("ordDel(1501)",None,'هل تريد تأكيد حذف طلب «محل الأمانة»؟'),
     ("ordClr()",None,'هل تريد تأكيد مسح كل الطلبات (1)؟'),
     ("delItem(1)",None,'هل تريد تأكيد حذف الصنف «خيار»؟'),
     ("delName('shop',0)",None,'هل تريد تأكيد حذف «محل الأمانة» من القائمة؟'),
     ("S.sd.lines=[{off:'م',item:'س',q:1,b:1}];sdLegDel()",None,'هل تريد تأكيد حذف 1 سطر لم يُدخل للمخزون؟'),
     ("S.draft.lines=[{shop:'محل الأمانة',off:'مزرعة الخير',item:'طماطم',q:1,b:1,s:2}];delLn('draft',0)",None,'هل تريد تأكيد حذف «طماطم» (مزرعة الخير)؟'),
    ]
    for js,_,exp in CASES:
        close(p);p.evaluate(f"try{{{js}}}catch(e){{window.__e=String(e)}}");p.wait_for_timeout(120);t=dlg(p)
        ck(f'نص موحّد: {js[:30]}',t.startswith(exp) and t.count('؟')==1 and len(re.findall(r'[.؟]',t))<=2,t)
    close(p)
    # الإجراء نفسه بعد التأكيد لم يتغير
    p.evaluate("cancelX(801)");p.wait_for_timeout(80);p.click('#ok');p.wait_for_timeout(80)
    ck('التأكيد يلغي المصروف كما كان (x:1)',p.evaluate("S.exp.find(x=>x.id==801).x")==1)
    p.evaluate("ordDel(1501)");p.wait_for_timeout(80);p.click('#m button.alt');p.wait_for_timeout(80)
    ck('«إلغاء» في النافذة لا يحذف الطلب',not p.evaluate("S.ord.find(o=>o.id==1501).x"))
    # فحص المصدر: كل نافذة تأكيد حذف/إلغاء/مسح/إزالة تبدأ بـ «هل تريد تأكيد»
    calls=re.findall(r"\b(?:ask|cfm)\(([`'])(.{0,60})",SRC)
    bad=[t for q,t in calls if re.match(r'(حذف|إلغاء|مسح|إزالة)',t)]
    ck('المصدر: لا نافذة حذف/إلغاء بالأسلوب القديم',not bad,bad)
    old=['يبقى ظاهراً كملغى','هل أنت متأكد من حذف','عملياتك تبقى','يُلغى من المخزون ويُخصم','هل تلغي السند أيضاً','لن يستطيع الدخول بعد ذلك']
    ck('المصدر: لا عبارات توضيح قديمة زائدة',not [o for o in old if o in SRC],[o for o in old if o in SRC])
    # الرقم الدقيق يُفحص في اختبار الإصدار الأحدث؛ هنا: لا يرجع عن 74.1 ولا الكاش عن v12
    swv=int(re.search(r"const V='tajer-v(\d+)'",open(os.path.join(ROOT,'sw.js'),encoding='utf-8').read()).group(1))
    ck('VER للإصدار 74.1 أو أحدث وكاش sw.js v12 أو أحدث',float(p.evaluate("VER").split('·')[-1])>=74.1 and swv>=12,p.evaluate("VER"))
    ck('بلا أخطاء صفحة',not ERR,ERR[:3])
    print('RESULT',sum(1 for _,o in R if o),'/',len(R),[n for n,o in R if not o])
