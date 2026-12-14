"""v68: الترقيم الموحّد من الخادم + الرقم المؤقت بدون اتصال + سجل التدقيق.
يحتاج المحاكي (sbmock) على 54400 وقاعدة tj2 فيها supabase_patch_v68.sql — يشغّله run_all.sh."""
import os,sys,json,subprocess,time
HERE=os.path.dirname(os.path.abspath(__file__))
PGARGS=['psql','-h',os.environ.get('PGHOST','/tmp/pg'),'-p',os.environ.get('PGPORT','54329'),'-U',os.environ.get('PGUSER','postgres'),'-d',os.environ.get('PGDB','tj2')]
from playwright.sync_api import sync_playwright
src=open(os.path.join(HERE,'fuzz.py'),encoding='utf-8').read();JS=src[src.index('JS=r"""')+7:src.index('"""\nbad=0')]
URL=os.environ.get('URL','http://127.0.0.1:8099/index.html')
def sql(q):
    r=subprocess.run([*PGARGS,'-Atc',q],capture_output=True,text=True);return r.stdout.strip()+r.stderr.strip()
sql("truncate orgs, auth.users, mock.pw cascade")
R=[];ERR=[]
def ck(n,ok,info=''):
    R.append((n,bool(ok)));print(('PASS ' if ok else 'FAIL ')+n,'' if ok else info)
def newp(br):
    c=br.new_context(viewport={'width':390,'height':800});c.add_init_script("window.__SBURL='http://127.0.0.1:54400'");p=c.new_page();p.on('pageerror',lambda e:ERR.append(str(e)[:150]));p.on('dialog',lambda d:d.accept());return c,p
def vis(p,s):return p.evaluate("s=>{const e=document.querySelector(s);return !!e&&getComputedStyle(e).display!='none'}",s)
def login(p,em,up=False):
    if up:p.click("text=حساب جديد")
    p.fill('#au_e',em);p.fill('#au_p','Pass1234');p.click('#au_b');p.wait_for_timeout(1000)
# فواتير بسطر واحد عبر مصدر الأرقام الحقيقي takeNo('i')، مع سند قبض مرتبط اختياري (نفس ما يفعله البيع من المخزون)
MKINV="""([k,shop,d,pay])=>{const out=[];for(let i=0;i<k;i++){const n=takeNo('i'),id=uid();S.sales.push({id,inv:n,d:d||iso(new Date()),shop,off:'م68',item:'خيار',q:1,b:1,s:2,bt:Date.now(),x:0});
 if(pay)mkV('q',shop,2,'cash',d||iso(new Date()),'سداد فاتورة '+ni(n),{si:n});out.push(n)}save();return out}"""
NONEG="""()=>tmpScan()"""
with sync_playwright() as pw:
    br=pw.chromium.launch()
    # ================= 1) الوضع المحلي بدون حساب: كما هو بالضبط =================
    lc,L=newp(br);L.goto(URL);L.wait_for_timeout(400)
    L.evaluate(JS,7919*3);L.evaluate("S._rev=revNow();save()")
    r=L.evaluate("""()=>{const q0=S.n.q,i0=S.n.i,v=mkV('q',S.shops[0]||'ع',5,'cash',iso(new Date()),'x'),n=takeNo('i');save();
      return {ok:v.no===q0&&S.n.q===q0+1&&n===i0&&S.n.i===i0+1,vno:vno(v),pool:localStorage.getItem('tj_nos'),q0,no:v.no}}""")
    ck('بدون حساب: الترقيم المحلي المتسلسل كما هو',r['ok'],r)
    ck('بدون حساب: لا حجز أرقام ولا اتصال',r['pool'] is None,r)
    ck('بدون حساب: شكل رقم السند كما هو (ق-xxx)',r['vno']==('ق-'+str(r['q0']).zfill(3)),r)
    # ================= 2) المالك: رفع بيانات قديمة =================
    ac,A=newp(br);A.goto(URL);A.wait_for_timeout(400)
    A.evaluate(JS,7919*13);A.evaluate("S._rev=revNow();save()")
    old=A.evaluate("""()=>{const mx=(a,f)=>a.reduce((m,r)=>Math.max(m,+f(r)||0),0);return{inv:S.sales.map(r=>[String(r.id),r.inv]).sort(),vch:S.vch.map(v=>[String(v.id),v.k,v.no]).sort(),
      mi:mx(S.sales,r=>r.inv),mq:mx(S.vch.filter(v=>v.k=='q'),v=>v.no),mj:mx(S.jr,j=>j.no),md:mx(S.stock,b=>b.no),mp:mx(S.stock,b=>b.pi)}}""")
    A.reload();A.wait_for_timeout(400);login(A,'o@x.com',True);A.fill('#og_n','مؤسسة ٦٨');A.fill('#og_w','غيث');A.click('#og_b');A.wait_for_timeout(1500)
    A.click('#up_b');A.wait_for_timeout(6000);ck('الرفع تم والأرصدة متطابقة',('الأرصدة متطابقة' in A.inner_text('#au')),A.inner_text('#au')[:200]);A.click("text=متابعة");A.wait_for_timeout(2500)
    P=A.evaluate("poolGet().p")
    ck('بعد الدخول: حجز 10 أرقام لكل نوع',all(k in P and sum(b-a+1 for a,b in P[k])==10 for k in 'iqsjdp'),P)
    ck('أول رقم محجوز = بعد أكبر رقم قديم (max المحلي/الخادم)',P['i'][0][0]==old['mi']+1 and P['q'][0][0]==old['mq']+1 and P['j'][0][0]==old['mj']+1 and P['d'][0][0]==old['md']+1 and P['p'][0][0]==old['mp']+1,[P,old['mi'],old['mq'],old['mj'],old['md'],old['mp']])
    srv=sql("select json_agg(json_build_array(app_id,(rec->>'inv')::bigint) order by app_id) from sales")
    ck('أرقام الفواتير القديمة لم تتغير في الخادم',sorted(json.loads(srv))==sorted(old['inv']))
    v=A.evaluate("()=>{const v=mkV('q','ع',3,'cash',iso(new Date()),'ت');save();return v.no}")
    ck('سند جديد يأخذ أول رقم محجوز',v==P['q'][0][0],v)
    # ================= 3) الدلال والمحاسب =================
    dc,D=newp(br);D.goto(URL);D.wait_for_timeout(400);login(D,'d@x.com',True)
    cc,C=newp(br);C.goto(URL);C.wait_for_timeout(400);login(C,'c@x.com',True)
    A.evaluate("go('sus')");A.wait_for_timeout(500)
    A.fill('#us_e','d@x.com');A.fill('#us_n','سالم<img src=x onerror=window.__z=1>');A.select_option('#us_r','dallal');A.evaluate("syAddUser()");A.wait_for_timeout(900)
    A.fill('#us_e','c@x.com');A.fill('#us_n','فهد');A.select_option('#us_r','accountant');A.evaluate("syAddUser()");A.wait_for_timeout(900)
    D.click("text=تحديث بعد إضافتي");D.wait_for_timeout(3500);C.click("text=تحديث بعد إضافتي");C.wait_for_timeout(3000)
    ck('الدلال والمحاسب دخلا',not vis(D,'#au') and not vis(C,'#au'))
    PD=D.evaluate("poolGet().p");PA=A.evaluate("poolGet().p")
    ov=lambda a,b:any(not(y1<x0 or y0>x1) for x0,x1 in a for y0,y1 in b)
    ck('مجموعة الدلال لا تتداخل مع مجموعة المالك',all(k in PD and not ov(PA[k],PD[k]) for k in 'iqsjdp'),[PA,PD])
    ck('المحاسب لا يحجز أرقاماً',C.evaluate("poolLeft(poolGet(),'i')")==0)
    r=C.evaluate("async()=>{try{await sbq('/rest/v1/rpc/reserve_nos',{m:'POST',b:{o:SY.org,k:'i',n:10}});return 'ok'}catch(e){return String(e.st)}}")
    ck('المحاسب يتجاوز الواجهة: الخادم يرفض الحجز',r=='403',r)
    # ================= 4) جهازان يصدران فواتير معاً بلا تكرار =================
    na=A.evaluate(MKINV,[15,'عميل68أ','',0]);A.wait_for_timeout(50);nd=D.evaluate(MKINV,[15,'عميل68د','',0])
    A.wait_for_timeout(5000);A.evaluate("syPull()");D.evaluate("syPull()");A.wait_for_timeout(3000)
    rows=sql("select count(*)||'|'||count(distinct (rec->>'inv'))||'|'||coalesce(min((rec->>'inv')::bigint),0) from sales where rec->>'shop' like 'عميل68%'").split('|')
    ck('30 فاتورة من جهازين: كلها في الخادم بأرقام مختلفة',rows[0]=='30' and rows[1]=='30',rows)
    ck('لا أرقام مؤقتة في الخادم (حتى بعد تجاوز المحجوز دفعة واحدة)',int(rows[2])>0,rows)
    ck('لا أرقام مؤقتة باقية على الجهازين',A.evaluate(NONEG)=={} and D.evaluate(NONEG)=={},[A.evaluate(NONEG),D.evaluate(NONEG)])
    ck('لا تكرار مع الأرقام القديمة',sql(f"select count(*) from sales where rec->>'shop' like 'عميل68%' and (rec->>'inv')::bigint<={old['mi']}")=='0')
    # ================= 5) الدلال بدون اتصال: نفاد المحجوز → رقم مؤقت =================
    dc.set_offline(True);D.wait_for_timeout(300)
    yd=D.evaluate("(()=>{const d=new Date();d.setDate(d.getDate()-1);return iso(d)})()")
    li=D.evaluate("poolLeft(poolGet(),'i')")
    offn=D.evaluate(MKINV,[li+3,'عميل68-بدون',yd,1]);D.wait_for_timeout(1500)
    tmps=[n for n in offn if n<0]
    ck('بعد نفاد المحجوز: 3 فواتير برقم مؤقت',len(tmps)==3 and all(n>0 for n in offn[:li]),offn)
    # قيد ودفعة مخزون وفاتورة مشتريات بعد نفاد المحجوز
    D.evaluate("""()=>{for(let i=poolLeft(poolGet(),'j');i>=0;i--)S.jr.push({id:uid(),no:takeNo('j'),d:iso(new Date()),note:'قيد68',L:[],by:'',bt:Date.now(),x:0});
      for(let i=Math.max(poolLeft(poolGet(),'p'),poolLeft(poolGet(),'d'));i>=0;i--){const pi=takeNo('p');S.stock.push({id:uid(),no:takeNo('d'),d:iso(new Date()),t:Date.now(),item:'طماطم68',off:'م68',q:1,b:1,pi,bt:Date.now(),x:0});
        if(i==0)mkV('s','م68',1,'cash',iso(new Date()),'دفع فاتورة م-'+ni(pi),{pi})}save()}""");D.wait_for_timeout(1500)
    tj=D.evaluate("S.jr.filter(j=>j.note=='قيد68'&&j.no<0).length");tb=D.evaluate("S.stock.filter(b=>b.item=='طماطم68'&&(b.no<0||b.pi<0)).length")
    ck('قيد ودفعة وفاتورة مشتريات مؤقتة بدون اتصال',tj>=1 and tb>=1,[tj,tb])
    t0=tmps[0]
    txt=D.evaluate(f"ni({t0})");ck('الرقم المؤقت يظهر «مؤقت N – غير نهائي»',txt.startswith('مؤقت ') and txt.endswith('– غير نهائي'),txt)
    doc=D.evaluate(f"(()=>{{const d=invDoc({t0},'shop','عميل68-بدون');return {{h:d.html,c:d.cap,n:d.name,m:tmpMark(d.html)}}}})()")
    ck('PDF الفاتورة المؤقتة: رقمها «مؤقت – غير نهائي»',('مؤقت' in doc['h'] and '– غير نهائي' in doc['h']),doc['h'][:200])
    ck('PDF الفاتورة المؤقتة: شريط تحذير أحمر أعلى المستند',doc['m'].startswith('<div') and '⚠ رقم مؤقت – غير نهائي' in doc['m'][:400] and 'لا يُعتمد' in doc['m'][:600])
    ck('نص واتساب للفاتورة المؤقتة يقول غير نهائي',('غير نهائي' in doc['c']) and str(t0) not in doc['c'],doc['c'][:120])
    vt=D.evaluate(f"(()=>{{const v=S.vch.find(v=>v.si=={t0});return {{note:v.note,vno:vno(v)}}}})()")
    ck('ملاحظة السند المرتبط تذكر الفاتورة المؤقتة',vt['note']=='سداد فاتورة '+txt,vt)
    ok=D.evaluate("(()=>{const h=invDoc(%d,'shop','عميل68-بدون').html;return !TMPRE.test(h)&&!tmpMark(h).includes('⚠')})()"%offn[0])
    ck('فاتورة برقم نهائي: بلا شريط تحذير',ok)
    # v70: البحث مخفي عن الموظف؛ هنا نختبر عرض الرقم المؤقت في شاشة البحث نفسها (يراها المالك) فنرفع الإخفاء مؤقتاً
    D.evaluate("SY.hid=SY.hid.filter(x=>x!='fnd');go('fnd')");D.wait_for_timeout(300);D.fill('#fq','عميل68-بدون');D.wait_for_timeout(600)
    body=D.inner_text('#fr')
    ck('شاشة البحث تعرض الفاتورة المؤقتة بعلامة «مؤقت – غير نهائي»',(txt in body),body[:300])
    D.evaluate("syRole();go('home')")
    ck('السجلات المؤقتة لم تُرفع للخادم',sql("select count(*) from sales where rec->>'shop'='عميل68-بدون'")=='0' and sql("select count(*) from sales where (rec->>'inv')::bigint<0")=='0')
    # سجل «وصل للخادم سابقاً بالرقم المؤقت» وأنشأه الدلال قبل يومين (لا يقدر يعدّله بـ UPDATE عادي)
    t1=tmps[1];sid=D.evaluate(f"S.sales.find(r=>r.inv=={t1}).id");rec=D.evaluate(f"JSON.stringify(S.sales.find(r=>r.inv=={t1}))")
    duid=sql("select id from auth.users where email='d@x.com'");org=sql("select id from orgs limit 1")
    sql(f"set session_replication_role=replica; insert into sales(org_id,app_id,rec,d,x,created_by,created_at) values ('{org}','{sid}',$j${rec}$j$::jsonb,'{yd}',false,'{duid}',now()-interval '2 days')")
    D.evaluate(f"(()=>{{const r=S.sales.find(r=>r.id=={sid});SY.base.sales[String(r.id)]=ch(r);syBaseSave()}})()")
    ck('إعداد: سجل مؤقت قديم موجود في الخادم',sql(f"select (rec->>'inv')::bigint from sales where app_id='{sid}'")==str(t1))
    # ================= 6) عودة الاتصال (في يوم لاحق للعملية) =================
    dc.set_offline(False);D.evaluate("syPull()");D.wait_for_timeout(6000);D.evaluate("syPull()");D.wait_for_timeout(3000)
    ck('بعد عودة الاتصال: لا رقم مؤقت على الجهاز',D.evaluate(NONEG)=={},D.evaluate(NONEG))
    rows=sql("select count(*)||'|'||count(distinct rec->>'inv')||'|'||min((rec->>'inv')::bigint) from sales where rec->>'shop'='عميل68-بدون'").split('|')
    ck('كل فواتير الدلال (بدون اتصال) وصلت بأرقام نهائية مختلفة',rows[0]==str(li+3) and rows[1]==str(li+3) and int(rows[2])>0,rows)
    ck('لا رقم مؤقت في أي جدول بالخادم',sql("select (select count(*) from sales where (rec->>'inv')::bigint<0)+(select count(*) from vouchers where (rec->>'no')::bigint<0 or (rec->>'si')::bigint<0 or (rec->>'pi')::bigint<0)+(select count(*) from stock where (rec->>'no')::bigint<0 or (rec->>'pi')::bigint<0)+(select count(*) from journals where (rec->>'no')::bigint<0)")=='0')
    fin=D.evaluate(f"S.sales.find(r=>r.id=={sid}).inv")
    ck('السجل القديم ثُبّت في الخادم بنفس الرقم النهائي الذي على الجهاز',fin>0 and sql(f"select (rec->>'inv')::bigint from sales where app_id='{sid}'")==str(fin),[fin,sql(f"select rec->>'inv' from sales where app_id='{sid}'")])
    ck('...بلا رفض ولا إرجاع (RPC بصلاحية النظام لا UPDATE عادي)',D.evaluate("(SY.rej||[]).length")==0 and sql(f"select count(*) from temp_nos where tmp={t1}")=='1',D.evaluate("SY.rej"))
    lk=json.loads(sql("select coalesce(json_agg(json_build_array((s.rec->>'inv')::bigint,(v.rec->>'si')::bigint,v.rec->>'note')),'[]') from sales s join vouchers v on (v.rec->>'si')=(s.rec->>'inv') where s.rec->>'shop'='عميل68-بدون'"))
    ck('السندات المرتبطة: رابط الفاتورة وملاحظتها بالرقم النهائي',len(lk)==li+3 and all(a==b and n=='سداد فاتورة '+str(a) for a,b,n in lk),lk[-3:])
    ck('القيد والدفعة وفاتورة المشتريات ثُبّتت',sql("select count(*) from journals where rec->>'note'='قيد68' and (rec->>'no')::bigint>0")==str(D.evaluate("S.jr.filter(j=>j.note=='قيد68').length")) and sql("select count(*) from stock where rec->>'item'='طماطم68' and (rec->>'no')::bigint>0 and (rec->>'pi')::bigint>0")==str(D.evaluate("S.stock.filter(b=>b.item=='طماطم68').length")))
    pv=json.loads(sql("select json_build_array((rec->>'pi')::bigint, rec->>'note') from vouchers where rec->>'w'='م68' and rec->>'k'='s' order by id desc limit 1") or '[0,""]')
    ck('سند الصرف المرتبط بفاتورة المشتريات المؤقتة ثُبّت مع ملاحظته',pv[0]>0 and pv[1]=='دفع فاتورة م-'+str(pv[0]),pv)
    ck('سجل التدقيق: تثبيت الأرقام باسم الدلال',int(sql(f"select count(*) from audit_log where action='fixno' and user_id='{duid}'"))>=5)
    lg=D.evaluate("JSON.stringify(LOGS.slice(-30))")
    ck('السجل المحلي يذكر تثبيت الأرقام',('تثبيت أرقام مؤقتة' in lg),'')
    A.evaluate("syPull()");A.wait_for_timeout(2500)
    ck('المالك يستلم الفواتير بالأرقام النهائية',A.evaluate("S.sales.filter(r=>r.shop=='عميل68-بدون').every(r=>r.inv>0)") and A.evaluate("S.sales.filter(r=>r.shop=='عميل68-بدون').length")==li+3)
    ck('الأرقام القديمة ما زالت كما هي',sorted(json.loads(sql("select json_agg(json_build_array(app_id,(rec->>'inv')::bigint)) from sales where rec->>'shop' not like 'عميل68%'")))==sorted(old['inv']))
    # ================= 7) خادم بدون تحديث v68: يكمل بالترقيم المحلي =================
    sql("alter function reserve_nos(uuid,text,int,bigint) rename to reserve_nos_off; alter function fix_temp_nos(uuid,text,bigint[],bigint) rename to fix_temp_nos_off")
    A.evaluate("(()=>{const P=poolGet();P.p={};poolPut(P);SY.nr=0})()")
    exp=A.evaluate("S.n.i");n=A.evaluate(MKINV,[1,'عميل68-قديم','',0])[0];A.wait_for_timeout(4000)
    fn=A.evaluate("S.sales.find(r=>r.shop=='عميل68-قديم').inv")
    ck('بدون تحديث الخادم: لا يتوقف ويكمل بالترقيم المحلي',A.evaluate("SY.nr")==1 and fn>0 and sql("select (rec->>'inv')::bigint from sales where rec->>'shop'='عميل68-قديم'")==str(fn),[n,fn,exp])
    sql("alter function reserve_nos_off(uuid,text,int,bigint) rename to reserve_nos; alter function fix_temp_nos_off(uuid,text,bigint[],bigint) rename to fix_temp_nos")
    A.evaluate("SY.nr=0;syFill()");A.wait_for_timeout(1500)
    P2=A.evaluate("poolGet().p.i")
    ck('بعد تشغيل التحديث: الحجز يعود ويبدأ بعد الرقم المحلي',P2 and P2[0][0]>fn,[P2,fn])
    # ================= 8) سجل التدقيق =================
    A.evaluate("go('aud')");A.wait_for_timeout(2000);t=A.inner_text('#aud_l')
    ck('المالك: شاشة سجل التدقيق تعرض من فعل ماذا',('إضافة' in t and 'سالم' in t and 'تثبيت رقم مؤقت' in t),t[:300])
    ck('المالك يرى «سجل التدقيق» في قسم السجل',A.evaluate("SC.find(s=>s.id=='log').subs.some(x=>x[0]=='aud')"))
    ck('XSS في اسم المستخدم داخل السجل لا يُنفَّذ',A.evaluate("window.__z")is None and A.evaluate("document.querySelectorAll('#aud_l img').length")==0)
    C.evaluate("go('aud')");C.wait_for_timeout(2000)
    ck('المحاسب يفتح سجل التدقيق',C.evaluate("tab")=='aud' and 'إضافة' in C.inner_text('#aud_l'),C.inner_text('#app')[:200])
    D.evaluate("go('aud')");D.wait_for_timeout(300)
    ck('الدلال لا يرى سجل التدقيق في الواجهة',D.evaluate("tab")!='aud' and not D.evaluate("SC.some(s=>s.subs.some(x=>x[0]=='aud'))"))
    r=D.evaluate("async()=>{const j=await sbq('/rest/v1/audit_log?select=id&org_id=eq.'+SY.org);return j.length}")
    ck('الدلال لا يقرأ السجل من الخادم مباشرة',r==0,r)
    ck('بدون حساب: لا يوجد «سجل التدقيق» في القائمة',not L.evaluate("SC.some(s=>s.subs.some(x=>x[0]=='aud'))") and L.evaluate("localStorage.getItem('tj_nos')") is None)
    ck('لا أخطاء في الصفحات',not ERR,ERR[:3])
    bad=[n for n,k in R if not k];print('RESULT',len(R)-len(bad),'/',len(R),bad);br.close()
