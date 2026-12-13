"""لقطات كل الشاشات لكل دور بعرض 390 + قياس تجاوز شريط التبويبات والصفحة أفقياً.
الاستخدام: python3 shots_v72.py URL [OUTDIR=/tmp/tajer_shots] (خارج المستودع فقط)  — يطبع JSON بالنتائج. الأدوار تُحاكى محلياً (SY.on) مع خادم وهمي ميت، فلا شيء يُرسل لأي خادم."""
import sys,json,os
from playwright.sync_api import sync_playwright
URL=sys.argv[1];OUT=os.path.abspath(sys.argv[2] if len(sys.argv)>2 else '/tmp/tajer_shots')
# اللقطات لا تُكتب داخل المستودع أبداً (v73)
if OUT.startswith(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))):sys.exit('OUTDIR داخل المستودع — استخدم مساراً في /tmp')
os.makedirs(OUT,exist_ok=True)
SEED="""(()=>{const t=iso(new Date()),y=iso(new Date(Date.now()-864e5));S.shops=['محل الأمانة','بقالة السلام'];S.offs=['مزرعة الخير','مكتب النور'];S.cus=['عهدة أحمد'];
S.stock.push({id:uid(),no:takeNo('d'),d:t,t:Date.now(),item:'طماطم',off:'مزرعة الخير',q:100,b:10,pi:takeNo('p'),bt:Date.now(),x:0});
S.stock.push({id:uid(),no:takeNo('d'),d:t,t:Date.now(),item:'خيار',off:'مكتب النور',q:60,b:8,pi:takeNo('p'),bt:Date.now(),x:0});
const b=S.stock[0];S.sales.push({id:uid(),inv:takeNo('i'),d:t,shop:'محل الأمانة',off:'مزرعة الخير',item:'طماطم',q:20,b:10,s:13,bt:Date.now(),src:'stk',bid:b.id,x:0});
S.sales.push({id:uid(),inv:takeNo('i'),d:y,shop:'بقالة السلام',off:'مكتب النور',item:'كوسه',q:10,b:5,s:7,bt:Date.now(),x:0});
S.vch.push({id:uid(),k:'q',no:takeNo('q'),d:t,w:'محل الأمانة',a:100,m:'cash',r:0});
S.exp.push({id:uid(),d:t,t:'نقل',a:30,m:'cash'});
S.ord=[{id:uid(),d:ordTom(),shop:'محل الأمانة',st:'n',L:[{item:'طماطم',q:200},{item:'خيار',q:100}],bt:Date.now()},{id:uid(),d:ordTom(),shop:'بقالة السلام',st:'n',L:[{item:'خيار',q:50}],bt:Date.now()}];
S.lastBackup=0;S._rev=revNow();save()})()"""
ROLE="""r=>{if(r=='local')return;SY.on=true;SY.role=r;SY.org='00000000-0000-0000-0000-0000000000aa';SY.uid='u';SY.name='تجربة';SY.sub=null;SY.v70=1;syRole();auHide&&auHide()}"""
res={}
with sync_playwright() as p:
    br=p.chromium.launch()
    for role in ['local','owner','dallal','accountant']:
        c=br.new_context(viewport={'width':390,'height':800},device_scale_factor=1);c.add_init_script("window.__SBURL='http://127.0.0.1:9'")
        pg=c.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:120]));pg.on('dialog',lambda d:d.accept())
        pg.goto(URL);pg.wait_for_timeout(700);pg.evaluate("try{auHide()}catch(e){}");pg.evaluate(SEED);pg.evaluate(ROLE,role);pg.wait_for_timeout(200)
        keys=pg.evaluate("['home'].concat(Object.keys(viewMap()).filter(k=>k!='home'&&k!='fnd'&&syCan(k)))")
        R={}
        for k in keys:
            pg.evaluate(f"try{{$('m').style.display='none'}}catch(e){{}};go('{k}')");pg.wait_for_timeout(120)
            m=pg.evaluate("(()=>{const n=$('nav');return{nav:n.scrollWidth>n.clientWidth+1?n.scrollWidth-n.clientWidth:0,tabs:n.querySelectorAll('button').length,page:document.documentElement.scrollWidth>innerWidth+1?document.documentElement.scrollWidth-innerWidth:0}})()")
            R[k]=m;pg.screenshot(path=f'{OUT}/{role}_{k}.png',full_page=False)
        res[role]={'screens':R,'errs':errs};c.close()
    br.close()
print(json.dumps(res,ensure_ascii=False))
