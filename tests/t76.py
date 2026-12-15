"""v76: سرعة وسهولة التسجيل (بلا خادم، وبلا أي تغيير محاسبي).
يقيس عدد اللمسات والكتابة لتدفقات حقيقية في الواجهة ويتحقق أنها لا تزيد عن v75، ويفحص: آخر العملاء/الموردين كأزرار، أكثر 12 صنفاً
كبطاقات (v81: بلا تعبئة آخر سعر ولا «نفس فاتورة آخر مرة» — السعر يكتبه المستخدم)، Enter/«تم» ينقل ويضيف، أزرار ≥44 بكسل،
منع التكرار بالضغط المزدوج، التأكيد البصري، «تراجع» لأسطر فاتورة البيع قبل حفظها (والتأكيد باقٍ لما يمس الأرصدة)، العرض
الواضح للخارج، بلا إنترنت، الأدوار، XSS، و390/360."""
import os,re,json
from playwright.sync_api import sync_playwright
URL=os.environ.get('URL','http://127.0.0.1:8099/index.html')
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R=[];ERR=[]
def ck(n,ok,info=''):
    R.append((n,bool(ok)));print(('PASS ' if ok else 'FAIL ')+n,'' if ok else info)
def vis(p,s):return p.evaluate("s=>{const e=document.querySelector(s);return !!e&&getComputedStyle(e).display!='none'}",s)
X='<img src=x onerror=window.__x=1>'
SETUP="""(()=>{const td=rToday(),T=Date.now();
S.offs=['مكتب النور','مزرعة الخير','مزارع الوادي'];S.shops=['محل الأمانة','بقالة السلام','سوبرماركت الريم','مطعم النخيل'];
const its=['طماطم','خيار','بصل','بطاطس','جزر','كوسا','فلفل','باذنجان','ليمون','خس','بقدونس','نعناع','ملفوف','زهرة','فاصوليا'];
S.items=its.map(n=>({n,p:0,b:''}));S.sp=2;S.me.name='غيث';
its.forEach((n,i)=>S.stock.push({id:5000+i,no:100+i,pi:50,d:td,t:T-100000+i,item:n,off:'مكتب النور',q:500,b:8+i,bt:T-100000+i,x:0}));
S.stock.push({id:5100,no:200,pi:51,d:td,t:T-90000,item:'طماطم',off:'مزرعة الخير',q:10,b:7,bt:T-90000,x:0});
const L=[['طماطم',5,12],['خيار',3,13],['بصل',2,14]];L.forEach(([it,q,s],k)=>{const b=S.stock.find(x=>x.item==it);S.sales.push({id:6000+k,inv:7,d:td,shop:'محل الأمانة',off:b.off,item:it,q,b:b.b,s,bt:T-50000,src:'stock',bid:b.id,x:0})});
S.sales.push({id:6100,inv:6,d:td,shop:'بقالة السلام',off:'مكتب النور',item:'جزر',q:4,b:12,s:15,bt:T-40000,src:'stock',bid:5004,x:0});
for(let k=0;k<6;k++)S.sales.push({id:6200+k,inv:5,d:td,shop:'مطعم النخيل',off:'مكتب النور',item:'ليمون',q:1,b:16,s:18,bt:T-200000-k,src:'stock',bid:5008,x:0});
S.n.i=8;S.box.oc=10000;S.box.od=td;S._rev=revNow();save();go('home')})()"""
def newp(br,w=390,off=False):
    c=br.new_context(viewport={'width':w,'height':820},has_touch=True);c.add_init_script("window.__SBURL='http://127.0.0.1:9'")
    p=c.new_page();p.on('pageerror',lambda e:ERR.append(str(e)[:150]));p.goto(URL);p.wait_for_timeout(400);p.evaluate("try{auHide()}catch(e){}");p.evaluate(SETUP);p.wait_for_timeout(120)
    if off:c.set_offline(True)
    return c,p
class Meter:
    def __init__(s,p):s.p=p;s.taps=0;s.chars=0
    def tap(s,sel):s.p.click(sel);s.p.wait_for_timeout(120);s.taps+=1
    def js(s,code):s.p.evaluate(code);s.p.wait_for_timeout(120);s.taps+=1
    def key(s,txt):s.p.keyboard.type(txt);s.chars+=len(txt);s.p.wait_for_timeout(60)
    def put(s,sel,txt):s.p.click(sel);s.p.keyboard.press('Control+A');s.p.keyboard.type(txt);s.taps+=1;s.chars+=len(txt);s.p.wait_for_timeout(60)  # تحديد الخانة واستبدال ما فيها
    def enter(s):s.p.keyboard.press('Enter');s.p.wait_for_timeout(150);s.taps+=1
    def ok(s):
        if s.p.evaluate("getComputedStyle($('m')).display!='none'&&!!document.querySelector('#m #ok')"):s.tap('#m #ok')
        if s.p.evaluate("getComputedStyle($('cf')).display!='none'"):s.tap('#cfy')
CARD=lambda g,n:f"[...document.querySelectorAll('#{g} button')].find(b=>b.querySelector('b').innerText.trim()=={json.dumps(n)}).click()"
CHIP=lambda g,n:f"[...document.querySelectorAll('#{g} button')].find(b=>b.innerText.trim()=={json.dumps(n)}).click()"
# أرقام v75 (قبل) — مقيسة بنفس الطريقة على v75 (انظر WORKLOG v76): لمسات، كتابة
BEFORE={'sale1':(9,4),'sale3':(17,6),'buy':(9,10),'pay':(7,3),'rcv':(7,3),'newc':(8,11),'newo':(9,19)}
# v81: لا تعبئة لآخر سعر ولا «نفس فاتورة آخر مرة» (السعر يكتبه المستخدم)، والبلاطة تفتح قائمة صفوف أولها «إضافة …»
ROW=lambda k:f"document.querySelector('.hrow[data-k={k}]').click()"
with sync_playwright() as pw:
    br=pw.chromium.launch()
    # ================= 1) قياس اللمسات (بعد) =================
    A={}
    def sale(m,its,shop=None,new=None):
        m.tap("button.tl >> text=إنشاء فاتورة بيع");m.js(ROW('sls'))
        if shop:m.js(CHIP('sv_rc',shop))
        if new:m.tap('#svt');m.key(new)
        for it,q,pr in its:m.js(CARD('sv_ig',it));m.key(q);m.put('#svp',pr);m.tap('button.add >> text=إضافة للفاتورة')
        m.tap("text=حفظ وإصدار فاتورة");m.ok()
    c,p=newp(br);m=Meter(p);n0=p.evaluate("S.sales.length");sale(m,[('طماطم','5','12')],'محل الأمانة');A['sale1']=(m.taps,m.chars)
    r=p.evaluate("S.sales.slice(-1)[0]")
    ck('1) بيع سطر لعميل متكرر: السعر يكتبه المستخدم (12) ويُحفظ',p.evaluate("S.sales.length")-n0==1 and r['item']=='طماطم' and r['q']==5 and r['s']==12,r);c.close()
    c,p=newp(br);m=Meter(p);n0=p.evaluate("S.sales.length");sale(m,[('طماطم','5','12'),('خيار','3','13'),('بصل','2','14')],'محل الأمانة');A['sale3']=(m.taps,m.chars)
    ck('1) بيع 3 أسطر بالأسعار المكتوبة',p.evaluate("S.sales.slice(-3).map(r=>[r.item,r.q,r.s])")==[['طماطم',5,12],['خيار',3,13],['بصل',2,14]] and p.evaluate("S.sales.length")-n0==3,p.evaluate("S.sales.slice(-3).map(r=>[r.item,r.q,r.s])"));c.close()
    c,p=newp(br);m=Meter(p);m.tap("button.tl >> text=المخزون");m.js(ROW('sti'))
    m.js(CHIP('st_rc','مكتب النور'));m.js(CARD('st_ig','طماطم'));m.key('50');m.enter();foc=p.evaluate("document.activeElement.id");m.key('8');n0=p.evaluate("S.stock.length");m.enter();m.ok();A['buy']=(m.taps,m.chars)
    b=p.evaluate("S.stock[S.stock.length-1]")
    ck('1) سطر شراء: Enter بعد العدد ينقل للسعر الفارغ، والسعر المكتوب (8) يُحفظ',foc=='b' and p.evaluate("S.stock.length")-n0==1 and b['item']=='طماطم' and b['q']==50 and b['b']==8 and b['off']=='مكتب النور',[foc,b]);c.close()
    for k,lab,nm in (('pay','الصرف','مكتب النور'),('rcv','القبض','محل الأمانة')):
        c,p=newp(br);m=Meter(p);m.tap("button.tl >> text=السندات");m.js(f"[...document.querySelectorAll('.hub [onclick]')].find(b=>b.innerText.includes('{lab}')).click()")
        m.js(CHIP('vq_rc',nm));foc=p.evaluate("document.activeElement.id");m.key('500');n0=p.evaluate("S.vch.length");m.enter();m.ok();A[k]=(m.taps,m.chars)
        v=p.evaluate("S.vch[S.vch.length-1]")
        ck(f'1) سند {lab}: زر الطرف ثم المبلغ (المؤشر فيه تلقائياً) ثم «تم»',foc=='va' and p.evaluate("S.vch.length")-n0==1 and v['w']==nm and v['a']==500,[foc,v]);c.close()
    c,p=newp(br);m=Meter(p);n0=p.evaluate("S.sales.length");sale(m,[('طماطم','5','12')],new='مطعم الريف');A['newc']=(m.taps,m.chars)
    ck('1) عميل جديد أثناء الفاتورة: يُضاف للقائمة والفاتورة تُحفظ',p.evaluate("S.shops.includes('مطعم الريف')") and p.evaluate("S.sales.length")-n0==1);c.close()
    c,p=newp(br);m=Meter(p);m.tap("button.tl >> text=المخزون");m.js(ROW('sti'))
    m.tap('#off');m.key('مزارع الشمال');m.js(CARD('st_ig','طماطم'));m.key('50');m.enter();m.key('10');n0=p.evaluate("S.stock.length");m.enter();m.ok();A['newo']=(m.taps,m.chars)
    ck('1) مورد جديد أثناء فاتورة المخزون: Enter بعد العدد ينقل للسعر ثم يضيف',p.evaluate("S.offs.includes('مزارع الشمال')") and p.evaluate("S.stock.length")-n0==1 and p.evaluate("S.stock[S.stock.length-1].b")==10);c.close()
    print('TAPS',json.dumps({k:{'before':BEFORE.get(k),'after':v} for k,v in A.items()},ensure_ascii=False))
    PR={'sale1':2,'sale3':6,'newc':2}  # v81: كتابة سعر البيع صارت يدوية (لا آخر سعر) — تُستبعد من المقارنة
    for k,(bt,bc) in BEFORE.items():
        at,ac=A[k];ck(f'1) لمسات وكتابة لا تزيد عن v75 (بعد استبعاد كتابة السعر اليدوية في v81) — {k}: {bt}+{bc} ← {at}+{ac}',at<=bt and ac-PR.get(k,0)<=bc,A[k])
    # ================= 2) الاختيار السريع (بلا تعبئة سعر) =================
    c,p=newp(br)
    p.evaluate("go('h_inv')");p.wait_for_timeout(100);p.evaluate(ROW('sls'));p.wait_for_timeout(120)
    ck('2) صف «إضافة فاتورة بيع» يفتح النموذج مباشرة',p.evaluate("SV.open")==1 and p.evaluate("!!$('svt')"))
    rc=p.evaluate("[...document.querySelectorAll('#sv_rc .chip')].map(b=>b.innerText.trim())")
    ck('2) آخر 3 عملاء فقط (حسب آخر بيع) بلا «المزيد»',rc==['بقالة السلام','محل الأمانة','مطعم النخيل'] and 'المزيد' not in p.inner_text('#sv_qk'),rc)
    ig=p.evaluate("[...document.querySelectorAll('#sv_ig .icard b')].map(b=>b.innerText.trim())")
    ck('2) بطاقات الأصناف: 12 كحد أقصى، والأكثر بيعاً أولاً (ليمون ثم جزر/طماطم/خيار/بصل)',len(ig)==12 and ig[0]=='ليمون' and set(ig[1:5])=={'جزر','طماطم','خيار','بصل'},ig)
    p.evaluate("S.stock.filter(b=>b.item=='خس').forEach(b=>b.x=1);save();render()");p.wait_for_timeout(80)
    ig2=p.evaluate("[...document.querySelectorAll('#sv_ig .icard b')].map(b=>b.innerText.trim())")
    ck('2) الصنف غير المتوفر لا يظهر بطاقة، والقائمة الكاملة باقية',('خس' not in ig2) and p.evaluate("!!$('svi')"),ig2)
    ck('2) لا زر «نفس فاتورة آخر مرة» (v81)',not p.evaluate("!!$('sv_same')"))
    p.evaluate(CHIP('sv_rc','بقالة السلام'));p.wait_for_timeout(100)
    ck('2) زر العميل يعيّن الاسم، ولا «نفس فاتورة آخر مرة»',p.input_value('#svt')=='بقالة السلام' and p.evaluate("SV.shop")=='بقالة السلام' and not p.evaluate("!!$('sv_same')"))
    p.evaluate(CARD('sv_ig','جزر'));p.wait_for_timeout(100)
    ck('2) صنف بيع سابقاً لهذا العميل بـ15 ⇒ لا آخر سعر: الربح التلقائي كما هو (12 + 2 = 14) والمؤشر في العدد',p.input_value('#svp')=='14' and p.evaluate("document.activeElement.id")=='svq',[p.input_value('#svp'),p.evaluate("document.activeElement.id")])
    p.evaluate(CHIP('sv_rc','محل الأمانة'));p.evaluate(CARD('sv_ig','خيار'));p.wait_for_timeout(100)
    ck('2) تغيير العميل (سعره المعتاد 13) والصنف ⇒ الربح التلقائي (9 + 2 = 11) لا آخر سعر',p.input_value('#svp')=='11',p.input_value('#svp'))
    p.fill('#svq','2');p.press('#svq','Enter');p.wait_for_timeout(150)
    ck('2) Enter/«تم» في العدد يضيف السطر بالربح التلقائي (11)',p.evaluate("SV.L.length")==1 and p.evaluate("svPlan().rows[0].s")==11,p.evaluate("svPlan().rows.map(r=>r.s)"))
    ck('2) تأكيد بصري: نافذة ✓ خضراء باسم الصنف، والسطر الجديد مميّز',p.evaluate("$('okf').classList.contains('on')") and 'خيار' in p.inner_text('#okf') and p.evaluate("!!document.querySelector('#sv_tbl tr.nw')"))
    # الشراء
    p.evaluate("go('sti')");p.wait_for_timeout(120)
    rc=p.evaluate("[...document.querySelectorAll('#st_rc .chip')].map(b=>b.innerText.trim())")
    ck('2) فاتورة المخزون: آخر الموردين أولاً',rc[:2]==['مزرعة الخير','مكتب النور'] or rc[:2]==['مكتب النور','مزرعة الخير'],rc)
    ck('2) فاتورة المخزون: 12 بطاقة صنف',p.evaluate("document.querySelectorAll('#st_ig .icard').length")==12)
    p.evaluate(CHIP('st_rc','مزرعة الخير'));p.evaluate(CARD('st_ig','طماطم'));p.wait_for_timeout(80)
    ck('2) صنف اشتُري سابقاً من نفس المورد ⇒ السعر فارغ (لا آخر سعر) والمؤشر في العدد',p.input_value('#b')=='' and p.input_value('#item')=='طماطم' and p.input_value('#off')=='مزرعة الخير' and p.evaluate("document.activeElement.id")=='q' and not p.evaluate("!!$('st_lp')"),[p.input_value('#b'),p.evaluate("document.activeElement.id")])
    p.evaluate(CHIP('st_rc','مكتب النور'));p.wait_for_timeout(80)
    ck('2) تغيير المورد ⇒ السعر يبقى فارغاً',p.input_value('#b')=='',p.input_value('#b'))
    p.fill('#b','9.5');p.evaluate(CHIP('st_rc','مزرعة الخير'));p.wait_for_timeout(80)
    ck('2) السعر المكتوب يدوياً لا يُستبدل',p.input_value('#b')=='9.5')
    p.evaluate("render()");p.wait_for_timeout(60);p.fill('#q','4');p.fill('#item','طماطم');p.evaluate("v=>{const e=$('off');e.value=v;STOV=0;setX('off',v);const t=$('st_ofn');if(t)t.textContent=v}",'مزرعة الخير');p.evaluate("pick()");p.wait_for_timeout(60)
    ck('2) السعر الفارغ يبقى فارغاً',p.input_value('#b')=='',p.input_value('#b'))
    n0=p.evaluate("S.stock.length");p.click('#sd_add');p.wait_for_timeout(200);bp=p.evaluate("S.stock[S.stock.length-1]")
    ck('2) ...والسطر يُحفظ «السعر لم يصل» (pp) كما كان',p.evaluate("S.stock.length")-n0==1 and bp.get('pp')==1,bp)
    p.fill('#b','');p.fill('#q','');p.press('#q','Enter');p.wait_for_timeout(60)
    ck('2) Enter في العدد والسعر فارغ ⇒ ينتقل للسعر',p.evaluate("document.activeElement.id")=='b')
    # السعر الدقيق (v75) من الإجمالي المكتوب
    p.evaluate(CHIP('st_rc','مزارع الوادي')) if p.evaluate("[...document.querySelectorAll('#st_rc .chip')].some(b=>b.innerText.trim()=='مزارع الوادي')") else p.evaluate("v=>{const e=$('off');e.value=v;STOV=0;setX('off',v)}",'مزارع الوادي')
    p.evaluate(CARD('st_ig','نعناع'));p.fill('#q','101');p.fill('#tt','1000');p.wait_for_timeout(60)
    ck('2) إجمالي مكتوب 1000 لعدد 101: السعر 9.901 والدقيق 1000/101',p.input_value('#b')=='9.901' and abs(p.evaluate("BPX")-1000/101)<1e-15,[p.input_value('#b'),p.input_value('#tt')])
    p.click('#sd_add');p.wait_for_timeout(200)
    b=p.evaluate("S.stock[S.stock.length-1]")
    ck('2) ...ويُضاف بالسعر الدقيق، مع تأكيد بصري وتمييز السطر',abs(b['q']*b['b']-1000)<1e-9 and b['item']=='نعناع' and p.evaluate("$('okf').classList.contains('on')") and p.evaluate("!!document.querySelector('#sl_tbl tr.nw')"),b)
    c.close()
    # ================= 3) أزرار ≥48 ومسافات =================
    c,p=newp(br)
    p.evaluate("go('sti')");p.wait_for_timeout(100);p.evaluate(CHIP('st_rc','مكتب النور'));p.evaluate(CARD('st_ig','طماطم'));p.fill('#q','3');p.press('#q','Enter');p.wait_for_timeout(200)
    p.evaluate("svGo('sls')");p.wait_for_timeout(100);p.evaluate(CHIP('sv_rc','محل الأمانة'));p.evaluate(CARD('sv_ig','بصل'));p.fill('#svq','1');p.press('#svq','Enter');p.wait_for_timeout(150)
    def sizes(v,sel):
        p.evaluate(f"go('{v}')" if v!='sls' else "svGo('sls')");p.wait_for_timeout(120)
        return p.evaluate(f"[...document.querySelectorAll('{sel}')].filter(e=>e.offsetParent).map(e=>{{const r=e.getBoundingClientRect();return[Math.round(r.width),Math.round(r.height)]}})")
    S1=sizes('sti','#sl_tbl .ia button, #sd_add, #st_rc .chip, #st_ig .icard');S2=sizes('sls','#sv_tbl .ia button, #sv_rc .chip, #sv_ig .icard')
    ck('3) القلم و× والـ＋ والأزرار السريعة ≥ 44×44 (المخزون؛ v81: هدف اللمس ≥44)',S1 and all(w>=44 and h>=44 for w,h in S1),S1)
    ck('3) ...(فاتورة البيع)',S2 and all(w>=44 and h>=44 for w,h in S2),S2)
    gap=p.evaluate("(()=>{const a=document.querySelector('#sv_tbl .ia .ie').getBoundingClientRect(),b=document.querySelector('#sv_tbl .ia .id').getBoundingClientRect();return Math.abs(a.left-b.right)<Math.abs(b.left-a.right)?Math.abs(a.left-b.right):Math.abs(b.left-a.right)})()")
    ck('3) مسافة ≥ 8 بكسل بين القلم و× (تمنع الضغط الخاطئ)',gap>=8,gap)
    # ================= 4) الضغط المزدوج =================
    p.evaluate("go('sti')");p.wait_for_timeout(100);p.evaluate(CHIP('st_rc','مكتب النور'));p.evaluate(CARD('st_ig','كوسا'));p.fill('#q','4')
    n0=p.evaluate("S.stock.length");p.dblclick('#sd_add');p.wait_for_timeout(300)
    ck('4) ضغط مزدوج على «＋» في المخزون = سطر واحد',p.evaluate("S.stock.length")-n0==1,p.evaluate("S.stock.length")-n0)
    p.evaluate("svGo('sls')");p.wait_for_timeout(100);p.evaluate(CARD('sv_ig','خيار'));p.fill('#svq','1')
    n0=p.evaluate("SV.L.length");p.dblclick('button.add >> text=إضافة للفاتورة');p.wait_for_timeout(300)
    ck('4) ضغط مزدوج على «إضافة للفاتورة» = سطر واحد',p.evaluate("SV.L.length")-n0==1)
    n0=p.evaluate("S.sales.length");i0=p.evaluate("S.n.i");p.dblclick("text=حفظ وإصدار فاتورة");p.wait_for_timeout(300)
    if vis(p,'#cf'):p.click('#cfy');p.wait_for_timeout(150)
    ck('4) ضغط مزدوج على «حفظ وإصدار فاتورة» = فاتورة واحدة',p.evaluate("S.n.i")-i0==1 and p.evaluate("S.sales.length")-n0==2,[p.evaluate("S.n.i")-i0,p.evaluate("S.sales.length")-n0])
    p.evaluate("$('m').style.display='none';go('vq')");p.wait_for_timeout(100);p.evaluate(CHIP('vq_rc','محل الأمانة'));p.fill('#va','30')
    n0=p.evaluate("S.vch.length");p.dblclick("text=إصدار السند");p.wait_for_timeout(300)
    if vis(p,'#m') and p.evaluate("!!document.querySelector('#m #ok')"):p.click('#m #ok');p.wait_for_timeout(150)
    ck('4) ضغط مزدوج على «إصدار السند» = سند واحد',p.evaluate("S.vch.length")-n0==1,p.evaluate("S.vch.length")-n0)
    # ================= 5) تراجع بدل التأكيد (الآمن فقط) =================
    p.evaluate("$('m').style.display='none';svGo('sls');SV.L=[{item:'طماطم',q:1,bi:0,s:12,r:null},{item:'خيار',q:2,bi:0,s:13,r:null},{item:'بصل',q:3,bi:0,s:14,r:null}];svPersist();render()");p.wait_for_timeout(100)
    p.click("#sv_tbl tbody tr:nth-child(2) .id");p.wait_for_timeout(150)
    ck('5) حذف سطر من فاتورة البيع (قبل حفظها): فوراً بلا نافذة، وزر «تراجع»',p.evaluate("SV.L.map(l=>l.item)")==['طماطم','بصل'] and not vis(p,'#m') and not vis(p,'#cf') and vis(p,'#t_undo'))
    p.click('#t_undo');p.wait_for_timeout(150)
    ck('5) «تراجع» يعيد السطر في مكانه',p.evaluate("SV.L.map(l=>[l.item,l.q])")==[['طماطم',1],['خيار',2],['بصل',3]])
    p.click("text=مسح الأصناف");p.wait_for_timeout(150)
    ck('5) «مسح الأصناف»: بلا نافذة تأكيد + «تراجع»',p.evaluate("SV.L.length")==0 and not vis(p,'#m') and vis(p,'#t_undo'))
    p.click('#t_undo');p.wait_for_timeout(150)
    ck('5) «تراجع» يعيد كل الأصناف',p.evaluate("SV.L.length")==3)
    b=p.evaluate("sdLines()[0]");p.evaluate(f"stDel({b['id']})");p.wait_for_timeout(120)
    ck('5) حذف سطر مخزون (يمس رصيد المورد) ما زال بتأكيد',vis(p,'#cf') and 'هل تريد تأكيد حذف' in p.inner_text('#cf'));p.click('#cfn') if vis(p,'#cf') else None
    inv=p.evaluate("S.sales.filter(r=>!r.x&&r.src=='stock').slice(-1)[0].inv");p.evaluate(f"svCancel({inv})");p.wait_for_timeout(120)
    ck('5) إلغاء فاتورة بيع ما زال بتأكيد',vis(p,'#m') and 'هل تريد تأكيد إلغاء الفاتورة' in p.inner_text('#m'))
    p.evaluate("$('m').style.display='none'");c.close()
    # ================= 6) العرض الواضح للخارج =================
    c,p=newp(br);p.evaluate("go('sui')");p.wait_for_timeout(100)
    fs0=p.evaluate("parseFloat(getComputedStyle(document.body).fontSize)");mut0=p.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--mut').trim()")
    ck('6) خيار «عرض واضح للخارج» في المظهر',p.evaluate("!!$('ui_sun')") and '☀️' in p.inner_text('#ui_sun'))
    p.click('#ui_sun .tg');p.wait_for_timeout(120)
    fs1=p.evaluate("parseFloat(getComputedStyle(document.body).fontSize)");mut1=p.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--mut').trim()")
    ck('6) يكبّر الخط ويقوّي التباين، ويُحفظ للجهاز',p.evaluate("document.documentElement.getAttribute('data-sun')")=='1' and fs1>fs0 and mut1!=mut0 and json.loads(p.evaluate("localStorage.getItem('hisbat_ui')")).get('sun')==1,[fs0,fs1,mut0,mut1])
    p.reload();p.wait_for_timeout(400);p.evaluate("try{auHide()}catch(e){}")
    ck('6) يبقى بعد إعادة الفتح',p.evaluate("document.documentElement.getAttribute('data-sun')")=='1')
    p.evaluate(SETUP)
    bad=[]
    for w in (390,360):
        p.set_viewport_size({'width':w,'height':820})
        for v in ('home','sls','sti','vq','vs','box','stk','shp','ord','h_stk','h_vch','sui'):
            p.evaluate(f"go('{v}')" if v!='sls' else "svGo('sls')");p.wait_for_timeout(90)
            if p.evaluate("document.documentElement.scrollWidth>innerWidth+1"):bad.append((w,v))
    ck('6) العرض الواضح: لا تجاوز أفقي لأي شاشة على 390 و360',not bad,bad)
    p.evaluate("uiSet('sun',0)");c.close()
    bad=[]
    for w in (390,360):
        c,p=newp(br,w)
        for v in ('home','sls','sti','vq','vs'):
            p.evaluate(f"go('{v}')" if v!='sls' else "svGo('sls')");p.wait_for_timeout(90)
            if v=='sls':p.evaluate(CHIP('sv_rc','محل الأمانة'));p.evaluate(CARD('sv_ig','طماطم'));p.wait_for_timeout(60)
            if p.evaluate("document.documentElement.scrollWidth>innerWidth+1"):bad.append((w,v))
        c.close()
    ck('6) العرض العادي: لا تجاوز أفقي على 390 و360',not bad,bad)
    # ================= 7) بدون إنترنت، الأدوار، XSS =================
    c,p=newp(br,off=True);m=Meter(p);sale(m,[('طماطم','5','12'),('خيار','3','13'),('بصل','2','14')],'محل الأمانة')
    ck('7) بدون اتصال: الأزرار والحفظ تعمل',p.evaluate("S.sales.filter(r=>r.inv==8&&!r.x).length")==3);c.close()
    c,p=newp(br);p.evaluate("SY.on=1;SY.role='accountant';syRole();svGo('sls')");p.wait_for_timeout(120)
    ck('7) المحاسب: البلاطة لا تفتح نموذج البيع (قراءة فقط)',p.evaluate("SV.open")!=1)
    p.evaluate("SY.on=0;SY.role='owner';syRole()");c.close()
    c,p=newp(br)
    p.evaluate(f"S.shops.push({X!r});S.offs.push({X!r});S.items.push({{n:{X!r},p:0,b:''}});S.stock.push({{id:5300,no:400,pi:53,d:rToday(),t:Date.now(),item:{X!r},off:{X!r},q:5,b:1,bt:Date.now(),x:0}});S.sales.push({{id:6300,inv:4,d:rToday(),shop:{X!r},off:{X!r},item:{X!r},q:1,b:1,s:2,bt:Date.now(),src:'stock',bid:5300,x:0}});save()")
    p.evaluate("svGo('sls')");p.wait_for_timeout(100);p.evaluate("svShopPick(0)");p.wait_for_timeout(80);p.evaluate("$('sv_same')&&$('sv_same').click()");p.wait_for_timeout(100)
    p.evaluate("svPickI(0)");p.wait_for_timeout(60);p.fill('#svq','1') if p.evaluate("!!$('svq')") else None;p.evaluate("svAdd()");p.wait_for_timeout(100)
    p.evaluate("go('sti')");p.wait_for_timeout(80);p.evaluate("stPickO(0);stPickI(0)");p.wait_for_timeout(60);p.evaluate("go('vq')");p.wait_for_timeout(80);p.evaluate("vPick(0)");p.wait_for_timeout(60)
    p.evaluate("svGo('sls');SV.L=[{item:"+repr(X)+",q:1,bi:0,s:2,r:null}];svPersist();render();svDel(0)");p.wait_for_timeout(100)
    ck('7) XSS في أسماء العملاء/الموردين/الأصناف (الأزرار، البطاقات، التعبئة، التراجع): لا تنفيذ',not p.evaluate("!!window.__x"))
    sw=open(os.path.join(ROOT,'sw.js'),encoding='utf-8').read()
    swv=int(re.search(r"const V='tajer-v(\d+)'",sw).group(1))
    ck('7) VER للإصدار 76 أو أحدث وكاش v14 أو أحدث (الدقيق في اختبار الإصدار الأحدث)',float(p.evaluate("VER").split('·')[-1])>=76 and swv>=14,p.evaluate("VER"))
    c.close()
    ck('7) لا أخطاء صفحة',not ERR,ERR)
    br.close()
print('RESULT',sum(1 for _,o in R if o),'/',len(R),[n for n,o in R if not o])
