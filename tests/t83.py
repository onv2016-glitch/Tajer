"""v83: التسجيل يرسل redirect_to = auBack() (مثل الاسترجاع) ونص رسالة ما بعد التسجيل.
(أ) بلا خادم: اعتراض طلب /auth/v1/signup (حالة تأكيد البريد مفعّل: رد بلا access_token، وحالة مطفأ: رد بجلسة).
(ب) محاكي v78 (54409): المحاكي يستلم redirect_to نفسه. T83_NOSRV=1 يتخطى (ب)."""
import os,re,json,time,urllib.request,urllib.parse
from playwright.sync_api import sync_playwright
URL=os.environ.get('URL','http://127.0.0.1:8099/index.html')
SB=os.environ.get('SB15','http://127.0.0.1:54409')
NOSRV=os.environ.get('T83_NOSRV')=='1'
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R=[];ERR=[]
def ck(n,ok,info=''):
    R.append((n,bool(ok)));print(('PASS ' if ok else 'FAIL ')+n,'' if ok else info)
MSG='أرسلنا رسالة تأكيد إلى بريدك. افتحها وأكّد حسابك، وإن لم تصلك خلال دقيقة فتفقّد الرسائل غير المرغوبة (Spam / Junk).'
src=open(os.path.join(ROOT,'index.html'),encoding='utf-8').read();sw=open(os.path.join(ROOT,'sw.js'),encoding='utf-8').read()
def newp(br,url=URL,sb='http://127.0.0.1:9'):
    c=br.new_context(viewport={'width':390,'height':800},service_workers='block');c.add_init_script(f"window.__SBURL='{sb}'")
    p=c.new_page();p.on('pageerror',lambda e:ERR.append(str(e)[:150]));return c,p
def signup(p,em='new@x.com',pw='Pass1234'):
    p.evaluate("auLogin('up')");p.wait_for_timeout(80);p.fill('#au_e',em);p.fill('#au_p',pw);p.click('#au_b');p.wait_for_timeout(700)
with sync_playwright() as pw:
    br=pw.chromium.launch()
    # ---------- (أ) بلا خادم ----------
    for case,url in (('عادي',URL),('مع ?x و#hash',URL+'?x=1&y=2#abc')):
        c,p=newp(br);REQ=[]
        def h(route,req,REQ=REQ):
            REQ.append((req.url,req.method,req.post_data or ''))
            route.fulfill(status=200,content_type='application/json',body=json.dumps({'id':'u1','email':'new@x.com','confirmation_sent_at':'2026-12-16T10:00:00Z'}))
        p.route('http://127.0.0.1:9/auth/v1/**',h);p.goto(url);p.wait_for_timeout(400)
        signup(p)
        exp=p.evaluate("location.origin+location.pathname")
        su=[r for r in REQ if '/auth/v1/signup' in r[0]]
        q=urllib.parse.parse_qs(urllib.parse.urlsplit(su[0][0]).query) if su else {}
        ck(f'1) {case}: طلب التسجيل فيه redirect_to = auBack() = عنوان الصفحة نفسها بلا ? ولا #',su and q.get('redirect_to')==[exp] and '?' not in exp and '#' not in exp and exp.endswith('/index.html'),[su[:1],exp])
        ck(f'1) {case}: redirect_to مُرمَّز في الرابط (encodeURIComponent)',su and ('redirect_to='+urllib.parse.quote(exp,safe='')) in su[0][0],su[:1])
        ck(f'1) {case}: نفس رابط العودة الذي يستخدمه الاسترجاع',p.evaluate("auBack()")==exp)
        ck(f'1) {case}: الإيميل وكلمة المرور في جسم الطلب لا في الرابط',su and json.loads(su[0][2])=={'email':'new@x.com','password':'Pass1234'} and 'Pass1234' not in su[0][0])
        txt=p.inner_text('#au') if p.evaluate("!!$('au')") else ''
        ck(f'2) {case}: الرسالة بعد التسجيل (تأكيد البريد مفعّل) بالنص المطلوب حرفياً',MSG in txt and p.evaluate("!!document.querySelector('#au .warn')") and p.inner_text('#au .warn').strip()==MSG,txt[:200])
        ck(f'2) {case}: يرجع لشاشة الدخول والإيميل محفوظ',p.evaluate("!!$('au_b')") and p.inner_text('#au_b')=='دخول' and p.input_value('#au_e')=='new@x.com')
        c.close()
    c,p=newp(br);REQ=[]
    def h2(route,req):
        REQ.append(req.url)
        if '/token' in req.url:return route.fulfill(status=400,content_type='application/json',body=json.dumps({'error':'invalid_grant','error_description':'Invalid login credentials'}))
        route.fulfill(status=200,content_type='application/json',body='{}')
    p.route('http://127.0.0.1:9/**',h2);p.goto(URL);p.wait_for_timeout(400)
    p.evaluate("auLogin('in')");p.fill('#au_e','a@x.com');p.fill('#au_p','Pass1234');p.click('#au_b');p.wait_for_timeout(600)
    tk=[u for u in REQ if '/auth/v1/token' in u]
    ck('1) الدخول لم يتغيّر: token?grant_type=password بلا redirect_to',tk and 'redirect_to' not in tk[0] and tk[0].endswith('/auth/v1/token?grant_type=password'),tk)
    ck('2) الرسالة لا تظهر في الدخول العادي',MSG not in p.inner_text('#au'))
    c.close()
    # تأكيد البريد مطفأ (الإعداد الحالي): الرد فيه جلسة ⇒ يكمل الدخول بلا رسالة التأكيد
    c,p=newp(br);REQ=[]
    def h3(route,req):
        REQ.append(req.url)
        if '/auth/v1/signup' in req.url:return route.fulfill(status=200,content_type='application/json',body=json.dumps({'access_token':'a.b.c','refresh_token':'r','expires_in':3600,'expires_at':int(time.time())+3600,'user':{'id':'u1','email':'new@x.com'}}))
        route.fulfill(status=404,content_type='application/json',body='{"message":"x"}')
    p.route('http://127.0.0.1:9/**',h3);p.goto(URL);p.wait_for_timeout(400);signup(p);p.wait_for_timeout(500)
    ck('2) تأكيد البريد مطفأ: لا تظهر رسالة التأكيد ويكمل الدخول',MSG not in (p.inner_text('#au') if p.evaluate("!!$('au')&&$('au').style.display!='none'") else '') and any('redirect_to=' in u for u in REQ if '/signup' in u))
    c.close()
    # كلمة مرور مخالفة: لا طلب أصلاً
    c,p=newp(br);REQ=[];p.route('http://127.0.0.1:9/**',lambda r,q:(REQ.append(q.url),r.abort()));p.goto(URL);p.wait_for_timeout(400);signup(p,pw='abc')
    ck('1) كلمة مرور مخالفة: لا يُرسل طلب التسجيل (قاعدة v79 كما هي)',not REQ)
    c.close()
    # XSS: الرسالة تمر على esc ولا تأخذ نصاً من الخادم
    ck('2) الرسالة ثابتة في الكود (SUOK) ولا تأخذ نصاً من رد الخادم',"const SUOK='"+MSG+"'" in src and "return auLogin('in',SUOK)" in src)
    ck('2) النص القديم حُذف','تم إنشاء الحساب. أكّد بريدك' not in src)
    ck('لا أسرار: لا service_role ولا sb_secret في index.html','sb_secret_' not in src and 'service_role' not in src)
    _v=re.search(r"const VER='[^']*· (\d+)'",src);_c=re.search(r"const V='tajer-v(\d+)'",sw)
    ck("VER = 83 أو أحدث وكاش sw.js = tajer-v21 أو أحدث",_v and int(_v.group(1))>=83 and _c and int(_c.group(1))>=21)
    # ---------- (ب) المحاكي ----------
    if not NOSRV:
        c,p=newp(br,sb=SB);p.goto(URL);p.wait_for_timeout(500)
        em='v83_%d@x.com'%int(time.time()*1000)
        signup(p,em);p.wait_for_timeout(800)
        exp=p.evaluate("location.origin+location.pathname")
        ak=p.evaluate("SBC.key")
        rq=urllib.request.Request(SB+'/mock/last_signup?email='+urllib.parse.quote(em),headers={'apikey':ak})
        try:
            with urllib.request.urlopen(rq,timeout=5) as r:got=json.loads(r.read())
        except Exception as e:got={'err':str(e)}
        ck('(ب) المحاكي استلم redirect_to = عنوان التطبيق، والحساب أُنشئ ودخل (تأكيد البريد مطفأ في المحاكي)',got.get('redirect_to')==exp and p.evaluate("!!SS&&SS.email")==em,[got,exp])
        c.close()
    ck('لا أخطاء صفحة',not ERR,ERR[:5])
    br.close()
print('RESULT',sum(1 for _,o in R if o),'/',len(R),[n for n,o in R if not o])
