"""v78: استعادة كلمة المرور + اشتراك 6 شهور (m6). على محاكي v78 (54409 فوق tj13 = v74 + v78).
(أ) «نسيت كلمة المرور؟»: الرسالة المحايدة نفسها لإيميل مسجّل وغير مسجّل، المهلة بين الطلبات، الرابط → شاشة «كلمة مرور جديدة»
(حقلان + العين + الشروط) ومسح المفاتيح من الرابط فوراً وعدم حفظها/تسجيلها، الكلمة الجديدة تعمل والقديمة لا، الرابط المستخدم/المنتهي
برسالة واضحة وزر «طلب رابط جديد»، جهاز فيه عمليات غير مرفوعة يكملها بعد الاستعادة، الموظف بكلمة مؤقتة (v70) لا يُجبر بعدها.
(ب) m6: لوحة المنصة تولّد أكواد «6 شهور»، التسجيل بكود m6، التجديد يمدّد من تاريخ الانتهاء، والتسميات."""
import os,re,subprocess,json,time,urllib.request
from playwright.sync_api import sync_playwright
PG=lambda db:['psql','-h',os.environ.get('PGHOST','/tmp/pg'),'-p',os.environ.get('PGPORT','54329'),'-U',os.environ.get('PGUSER','postgres'),'-d',db]
URL=os.environ.get('URL','http://127.0.0.1:8099/index.html')
SB=os.environ.get('SB15','http://127.0.0.1:54409');DB='tj13'
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY=re.search(r"key:'([^']+)'",open(os.path.join(ROOT,'index.html'),encoding='utf-8').read()).group(1)
def sql(q):
    r=subprocess.run([*PG(DB),'-Atc',q],capture_output=True,text=True);return r.stdout.strip()+r.stderr.strip()
def mock(path):
    rq=urllib.request.Request(SB+path,headers={'apikey':KEY});return json.loads(urllib.request.urlopen(rq).read() or b'{}')
class NoRedir(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**k):return None
def loc(link):
    try:urllib.request.build_opener(NoRedir).open(link)
    except urllib.error.HTTPError as e:return e.headers.get('Location')
R=[];ERR=[]
def ck(n,ok,info=''):
    R.append((n,bool(ok)));print(('PASS ' if ok else 'FAIL ')+n,'' if ok else info)
def vis(p,s):return p.evaluate("s=>{const e=document.querySelector(s);return !!e&&getComputedStyle(e).display!='none'}",s)
def newp(br,w=390,h=844):
    c=br.new_context(viewport={'width':w,'height':h},device_scale_factor=1);c.add_init_script(f"window.__SBURL='{SB}'");p=c.new_page();p.on('pageerror',lambda e:ERR.append(str(e)[:150]));p.on('dialog',lambda d:d.accept());return c,p
def au(p):return p.inner_text('#au') if vis(p,'#au') else ''
def signup(p,em,pw='Pass1234'):
    p.goto(URL);p.wait_for_timeout(400);p.click("text=حساب جديد");p.fill('#au_e',em);p.fill('#au_p',pw);p.click('#au_b');p.wait_for_timeout(1300)
def login(p,em,pw,goto=True):
    if goto:p.goto(URL);p.wait_for_timeout(500)
    p.fill('#au_e',em);p.fill('#au_p',pw);p.click('#au_b');p.wait_for_timeout(2000)
def mkorg(p,nm,who,code):
    p.fill('#og_n',nm);p.fill('#og_w',who);p.fill('#og_c',code);p.click('#og_b');p.wait_for_timeout(2600)
def forgot(p,em):
    if vis(p,'#au_fg'):p.click('#au_fg')
    else:p.evaluate("auForgot()")
    p.wait_for_timeout(150);p.fill('#rc_e',em);p.click('#rc_b');p.wait_for_timeout(900)
    return p.inner_text('#au_rcm') if vis(p,'#au_rcm') else ('ERR:'+p.inner_text('#aue') if vis(p,'#aue') else '')
sql("truncate orgs, auth.users, mock.pw, sub_codes, sub_log, invites, pw_temp, platform_admins cascade")
for c,h,k in(('TJ-SIXA-6666-AAAA','AAAA','m6'),('TJ-ONEY-2222-BBBB','BBBB','y1')):sql(f"insert into sub_codes(hash,hint,kind) values (code_hash('{c}'),'{h}','{k}')")
NEUTRAL='إن كان الإيميل مسجلاً فسيصلك رابط'
with sync_playwright() as pw:
    br=pw.chromium.launch()
    # ================= (ب) m6 =================
    oc,O=newp(br);signup(O,'o78@x.com');mkorg(O,'منشأة ستة','غيث','TJ-SIXA-6666-AAAA')
    ck('(ب) التسجيل بكود m6: الاشتراك «6 شهور» (≈ 182 يوماً)',not vis(O,'#au') and O.evaluate("SY.sub&&SY.sub.kind")=='m6' and 180<=O.evaluate("subDays()")<=185,[O.evaluate("SY.sub"),au(O)[:100]])
    O.evaluate("go('ssub')");O.wait_for_timeout(800)
    ck('(ب) شاشة الاشتراك تكتب «6 شهور»','6 شهور' in O.inner_text('#sb_st'),O.inner_text('#app')[:200])
    ck('(ب) نص التسجيل يذكر 6 شهور',"أو 6 شهور" in open(os.path.join(ROOT,'index.html'),encoding='utf-8').read())
    sql("select platform_grant('o78@x.com')");O.reload();O.wait_for_timeout(3500);O.evaluate("go('plt')");O.wait_for_timeout(1300)
    opts=O.evaluate("[...document.querySelectorAll('#pl_k option')].map(o=>o.value+':'+o.innerText.trim())")
    ck('(ب) لوحة المنصة: نوع «6 شهور» في التوليد',any(x=='m6:6 شهور' for x in opts),opts)
    O.select_option('#pl_k','m6');O.fill('#pl_n','2');O.click('#pl_b');O.wait_for_timeout(1300)
    M6=[x.strip() for x in O.inner_text('#pl_codes').split('\n') if re.fullmatch(r'TJ-[A-Z0-9]{4}-[A-Z0-9]{4}-[A-Z0-9]{4}',x.strip())]
    ck('(ب) توليد كودين m6 (مرة واحدة) والخادم يحفظهما m6',len(M6)==2 and sql("select count(*) from sub_codes where kind='m6' and used_at is null")=='2',M6)
    O.wait_for_timeout(600)
    ck('(ب) قائمة الأكواد تكتب «6 شهور»','6 شهور' in O.inner_text('#pl_c'))
    e0=sql("select extract(epoch from ends)::bigint from org_subs");O.evaluate("go('ssub')");O.wait_for_timeout(800);O.fill('#sb_c',M6[0]);O.click('#sb_b');O.wait_for_timeout(3000)
    e1=sql("select extract(epoch from ends)::bigint from org_subs")
    d=(int(e1)-int(e0))/86400
    ck('(ب) التجديد بكود m6 يمدّد من تاريخ الانتهاء (+181..184 يوماً)',181<=d<=184 and O.evaluate("SY.sub.kind")=='m6',[d])
    ck('(ب) سجل التدقيق: «تجديد بكود · 6 شهور»',sql("select count(*) from audit_log where action='sub' and note like 'تجديد بكود · 6 شهور%'")=='1')
    O.evaluate("go('plt')");O.wait_for_timeout(1300)
    ck('(ب) قائمة المنشآت تكتب «6 شهور»','6 شهور' in O.inner_text('#app'))
    # عمليات غير مرفوعة على جهاز المالك (بدون اتصال)
    O.evaluate("go('home')");O.wait_for_timeout(200);oc.set_offline(True)
    O.evaluate("S.exp.push({id:778001,d:rToday(),t:'كهرباء قبل الاستعادة',a:45,m:'cash',x:0});save()");O.wait_for_timeout(1200)
    ck('(أ) تجهيز: مصروف غير مرفوع على الجهاز (بدون اتصال)',sql("select count(*) from expenses where app_id='778001'")=='0')
    oc.set_offline(False)
    # ================= (أ) نسيت كلمة المرور =================
    fc,F=newp(br);F.goto(URL);F.wait_for_timeout(500)
    ck('(أ) زر «نسيت كلمة المرور؟» في شاشة الدخول',vis(F,'#au_fg') and 'نسيت كلمة المرور' in F.inner_text('#au_fg'))
    F.evaluate("auLogin('up')");F.wait_for_timeout(100)
    ck('(أ) ...وليس في «حساب جديد»',not vis(F,'#au_fg'));F.evaluate("auLogin('in')");F.wait_for_timeout(100)
    m1=forgot(F,'nobody@x.com')
    ck('(أ) إيميل غير مسجّل: رسالة محايدة «إن كان الإيميل مسجلاً فسيصلك رابط»',m1.startswith(NEUTRAL),m1)
    m2=forgot(F,'o78@x.com')
    ck('(أ) قبل انتهاء المهلة: «انتظر N ثانية» (من الجهاز، لأي إيميل)',m2.startswith('ERR:انتظر') and mock('/mock/last_recover?email=o78@x.com')['link'] is None,m2)
    F.evaluate("localStorage.removeItem('tj_rcv_t')");F.evaluate("auForgot()");F.wait_for_timeout(100);F.fill('#rc_e','o78@x.com');F.click('#rc_b');F.wait_for_timeout(900)
    m3=F.inner_text('#au_rcm')
    ck('(أ) إيميل مسجّل: نفس الرسالة المحايدة حرفياً',m3==m1,[m1,m3])
    lk=mock('/mock/last_recover?email=o78@x.com')['link']
    ck('(أ) الطلب وصل للخادم ورابط العودة = رابط التطبيق الحالي',lk and 'type=recovery' in lk and urllib.parse.quote(URL,safe='') in lk,lk)
    ck('(أ) لا يُرسل شيء لإيميل غير مسجّل (الخادم)',mock('/mock/last_recover?email=nobody@x.com')['link'] is None)
    sql("select 1");F.evaluate("localStorage.removeItem('tj_rcv_t')")
    # المحاكي له مهلته (60 ث/إيميل) مثل Supabase: الرد المحايد نفسه حتى عند 429
    F.evaluate("auForgot()");F.wait_for_timeout(100);F.fill('#rc_e','o78@x.com');F.click('#rc_b');F.wait_for_timeout(900)
    ck('(أ) رفض الخادم للتكرار (429) يبقى بنفس الرسالة المحايدة',F.inner_text('#au_rcm')==m1)
    # فتح الرابط: المفاتيح تُمسح فوراً
    L=loc(lk);tok=re.search(r'access_token=([^&]+)',L).group(1)
    rc,Rp=newp(br);Rp.goto(L);Rp.wait_for_timeout(800)
    ck('(أ) الرابط يفتح شاشة «كلمة مرور جديدة» بحقلين وأيقونة العين',vis(Rp,'#au_rs') and 'كلمة مرور جديدة' in au(Rp) and Rp.evaluate("!!$('rs_1')&&!!$('rs_2')") and Rp.evaluate("document.querySelectorAll('#au_rs .pwt, #au_rs [onclick^=pwTg]').length")>=2)
    ck('(أ) المفاتيح مُسحت من شريط العنوان فوراً',('access_token' not in Rp.evaluate("location.href")) and Rp.evaluate("location.hash")=='',Rp.evaluate("location.href"))
    st=Rp.evaluate("JSON.stringify(Object.assign({},localStorage))")
    ck('(أ) المفتاح لا يُحفظ في التخزين ولا يُسجَّل في السجل',tok not in st and tok not in Rp.evaluate("JSON.stringify(LOGS||[])"))
    Rp.fill('#rs_1','abc');Rp.fill('#rs_2','abc');Rp.click('#rs_b');Rp.wait_for_timeout(300)
    ck('(أ) شروط كلمة المرور الحالية (8 أحرف وأرقام وحروف)','8 أحرف' in Rp.inner_text('#aue'))
    Rp.fill('#rs_1','NewPass2026');Rp.fill('#rs_2','NewPass2027');Rp.click('#rs_b');Rp.wait_for_timeout(300)
    ck('(أ) عدم التطابق برسالة',"غير متطابقتين" in Rp.inner_text('#aue'))
    Rp.fill('#rs_2','NewPass2026');Rp.click('#rs_b');Rp.wait_for_timeout(1500)
    ck('(أ) الحفظ ⇒ رسالة «تم تغيير كلمة المرور» وشاشة الدخول (لا جلسة على هذا الجهاز)','تم تغيير كلمة المرور' in au(Rp) and vis(Rp,'#au_e'),au(Rp)[:200])
    login(Rp,'o78@x.com','Pass1234',goto=False)
    ck('(أ) الكلمة القديمة لا تعمل',vis(Rp,'#au') and 'غير صحيحة' in Rp.inner_text('#aue'))
    login(Rp,'o78@x.com','NewPass2026',goto=False);Rp.wait_for_timeout(1500)
    ck('(أ) الكلمة الجديدة تعمل',not vis(Rp,'#au') and Rp.evaluate("SY.on"))
    rc.close()
    # الرابط المستخدم = غير صالح
    xc,Xp=newp(br);Xp.goto(loc(lk));Xp.wait_for_timeout(700)
    ck('(أ) الرابط المستخدم: «منتهٍ أو غير صالح» + زر «طلب رابط جديد»',vis(Xp,'#au_rx') and 'منتهٍ أو غير صالح' in au(Xp) and vis(Xp,'#rx_new'),au(Xp)[:200])
    ck('(أ) ...والرابط يُمسح من شريط العنوان',Xp.evaluate("location.hash")=='')
    Xp.click('#rx_new');Xp.wait_for_timeout(200)
    ck('(أ) «طلب رابط جديد» يفتح شاشة الطلب',vis(Xp,'#rc_e'))
    xc.close()
    # رابط منتهٍ (الوقت) على جهاز المالك الذي فيه عمليات غير مرفوعة
    urllib.request.urlopen(urllib.request.Request(SB+'/mock/expire_recover?email=o78@x.com',headers={'apikey':KEY}))
    time.sleep(0.2);subprocess.run([*PG(DB),'-Atc','select 1'])
    # طلب جديد (مهلة المحاكي 60 ث: نفرّغها بإعادة الطلب من إيميل آخر لا يهم — نستعمل expire فقط ثم نطلب بعد مسح مهلة المحاكي)
    mock('/mock/expire_recover?email=o78@x.com&reset=1')
    O.evaluate("localStorage.removeItem('tj_rcv_t')")
    r=O.evaluate("async()=>{try{await sbq('/auth/v1/recover?redirect_to='+encodeURIComponent(auBack()),{m:'POST',anon:1,b:{email:'o78@x.com'}});return 'ok'}catch(e){return e.st}}")
    lk2=mock('/mock/last_recover?email=o78@x.com')['link']
    ck('(أ) طلب ثانٍ بعد المهلة يصل',r=='ok' and lk2 and lk2!=lk,[r])
    mock('/mock/expire_recover?email=o78@x.com')
    O.goto(loc(lk2));O.wait_for_timeout(1200)
    ck('(أ) رابط منتهي الوقت: رسالة واضحة وزر رابط جديد',vis(O,'#au_rx') and vis(O,'#rx_new'),[au(O)[:150],O.evaluate('location.href'),O.inner_text('body')[:200],loc(lk2)])
    ck('(أ) ...وبيانات الجهاز غير المرفوعة كما هي',O.evaluate("S.exp.some(x=>x.id==778001)"))
    O.click('#au_rx button.alt');O.wait_for_timeout(3500)
    ck('(أ) «رجوع» يكمل بجلسة الجهاز نفسها',not vis(O,'#au') and O.evaluate("SY.on"))
    # استعادة ناجحة على نفس الجهاز: الجلسة والبيانات تبقى وتُرفع
    mock('/mock/expire_recover?email=o78@x.com&reset=1');O.evaluate("localStorage.removeItem('tj_rcv_t')")
    O.evaluate("async()=>{try{await sbq('/auth/v1/recover?redirect_to='+encodeURIComponent(auBack()),{m:'POST',anon:1,b:{email:'o78@x.com'}})}catch(e){}}");O.wait_for_timeout(300)
    lk3=mock('/mock/last_recover?email=o78@x.com')['link'];O.goto(loc(lk3));O.wait_for_timeout(1000)
    ck('(أ) على جهاز فيه جلسة: شاشة كلمة مرور جديدة',vis(O,'#au_rs'))
    O.fill('#rs_1','Third2026x');O.fill('#rs_2','Third2026x');O.click('#rs_b');O.wait_for_timeout(4000)
    ck('(أ) بعد الحفظ: يكمل بجلسة الجهاز ويرفع العملية المعلّقة (لا فقدان)',not vis(O,'#au') and O.evaluate("S.exp.some(x=>x.id==778001)") and sql("select count(*) from expenses where app_id='778001'")=='1',[sql("select count(*) from expenses where app_id='778001'"),au(O)[:100]])
    # الموظف بكلمة مؤقتة (v70)
    org=sql("select id from orgs limit 1")
    uid=sql("insert into auth.users(email,encrypted_password) values ('emp78@x.com','x') returning id").split('\n')[0]
    sql(f"insert into mock.pw(uid,pw) values ('{uid}','Temp1234x')");sql(f"update auth.users set encrypted_password=(select encrypted_password from auth.users where id='{uid}') where id='{uid}'")
    sql(f"insert into members(org_id,user_id,role,display_name) values ('{org}','{uid}','dallal','موظف')");sql(f"insert into pw_temp(user_id,org_id,pw_hash) select id,'{org}',encrypted_password from auth.users where id='{uid}'")
    ec,E=newp(br);E.goto(URL);E.wait_for_timeout(400);m=forgot(E,'emp78@x.com')
    lk4=mock('/mock/last_recover?email=emp78@x.com')['link'];E.goto(loc(lk4));E.wait_for_timeout(800)
    E.fill('#rs_1','Emp2026new');E.fill('#rs_2','Emp2026new');E.click('#rs_b');E.wait_for_timeout(1500)
    ck('(أ) الموظف ذو الكلمة المؤقتة يستعيد كلمته، ويُزال قيد «المؤقتة» من الخادم',sql(f"select count(*) from pw_temp where user_id='{uid}'")=='0' and sql(f"select count(*) from audit_log where action='pwchange' and ref='{uid}'")=='1')
    login(E,'emp78@x.com','Emp2026new',goto=False);E.wait_for_timeout(2500)
    ck('(أ) ...ويدخل مباشرة بلا شاشة «تغيير الكلمة المؤقتة»',not vis(E,'#au') and E.evaluate("SY.role")=='dallal',au(E)[:150])
    ec.close()
    # بدون اتصال: طلب الاستعادة
    nc,N=newp(br);N.goto(URL);N.wait_for_timeout(400);nc.set_offline(True);N.evaluate("localStorage.removeItem('tj_rcv_t')")
    N.click('#au_fg');N.fill('#rc_e','o78@x.com');N.click('#rc_b');N.wait_for_timeout(600)
    ck('(أ) بدون اتصال: «لا يوجد اتصال» ولا تُحتسب مهلة',('لا يوجد اتصال' in N.inner_text('#aue')) and N.evaluate("localStorage.getItem('tj_rcv_t')") is None)
    nc.close()
    # XSS في الإيميل
    zc,Z=newp(br);Z.goto(URL);Z.wait_for_timeout(400);Z.evaluate("localStorage.setItem('tj_em','<img src=x onerror=window.__x=1>')");Z.evaluate("auForgot()");Z.wait_for_timeout(200)
    ck('(أ) XSS في الإيميل المحفوظ لا يُنفَّذ',not Z.evaluate("!!window.__x"))
    for w in (390,360):
        Z.set_viewport_size({'width':w,'height':800});Z.evaluate("auForgot()");Z.wait_for_timeout(80);a=Z.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
        Z.evaluate("RCV={access:'x',exp:Date.now()+9e5};auReset()");Z.wait_for_timeout(80);b=Z.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
        ck(f'(أ) لا تجاوز أفقي على {w} (الطلب وكلمة المرور الجديدة)',a and b)
    sw=open(os.path.join(ROOT,'sw.js'),encoding='utf-8').read()
    swv=int(re.search(r"const V='tajer-v(\d+)'",sw).group(1))
    ck('VER للإصدار 78 أو أحدث وكاش v16 أو أحدث (الدقيق في اختبار الإصدار الأحدث)',float(Z.evaluate("VER").split('·')[-1])>=78 and swv>=16,Z.evaluate("VER"))
    src=open(os.path.join(ROOT,'index.html'),encoding='utf-8').read()
    ck('لا مفتاح خدمة ولا سر في الصفحة',not re.search(r'sb_secret_|service_role',src) and src.count("const AU_BACK=")==1)
    zc.close();oc.close();fc.close()
    ck('لا أخطاء صفحة',not ERR,ERR)
    br.close()
print('RESULT',sum(1 for _,o in R if o),'/',len(R),[n for n,o in R if not o])
