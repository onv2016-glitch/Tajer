import os,sys
HERE=os.path.dirname(os.path.abspath(__file__))
APPURL='file://'+os.path.abspath(os.environ.get('APP',os.path.join(HERE,'..','index.html')))
PGARGS=['psql','-h',os.environ.get('PGHOST','/tmp/pg'),'-p',os.environ.get('PGPORT','54329'),'-U',os.environ.get('PGUSER','postgres'),'-d',os.environ.get('PGDB','tj2')]
from playwright.sync_api import sync_playwright
def vis(p):
    return p.evaluate("""()=>['cx','cf','m'].map(id=>{const e=document.getElementById(id);return e&&getComputedStyle(e).display!='none'&&e.innerHTML?e.innerText.slice(0,100).replace(/\\n/g,' | '):''}).filter(Boolean)""")
def conf(p):
    p.evaluate("""()=>{for(const id of ['cx','cf','m']){const e=document.getElementById(id);if(e&&getComputedStyle(e).display!='none'&&e.innerHTML){const b=[...e.querySelectorAll('button')].filter(b=>!b.classList.contains('alt'));if(b.length){b[b.length-1].click();return}}}}""");p.wait_for_timeout(80)
with sync_playwright() as pw:
    br=pw.chromium.launch();p=br.new_page(viewport={'width':390,'height':800});errs=[];p.on('pageerror',lambda e:errs.append(str(e)[:100]));p.on('dialog',lambda d:d.accept())
    p.goto(APPURL);p.wait_for_timeout(400)
    p.evaluate("""()=>{const D='2026-12-02';S.offs=['مورد'];S.shops=['عميل'];S.box.oc=0;S.box.ob=0;
      S.stock.push({id:900,no:1,d:D,t:1,item:'طماط',off:'مورد',q:100,b:10,pi:1,bt:1,x:0});save();go('stk')}""")
    p.evaluate("dmgB(900)");p.fill('#dm_q','10');p.fill('#dm_v','40');p.select_option('#dm_m','bank');p.evaluate("doDmg(900)");p.wait_for_timeout(100);conf(p)
    R={}
    R['dmg saved']=p.evaluate("S.dmg.map(d=>[d.q,d.v,d.m,d.ci])")
    R['bank bal (expect 40)']=p.evaluate("bxBal('bank')");R['cash bal (expect 0)']=p.evaluate("bxBal('cash')")
    R['bank statement line']=p.evaluate("bxMv('bank').map(m=>[m.l,m.a])")
    x=p.evaluate("(()=>{const r=raData('0','2026-12-31');return {net:r.net,pos:r.pos,dl:r.dl}})()");R['report']=x
    # net=-(100)+40... loss = 10*10-40=60 -> net -60; pos = bank 40 + sv 90*10=900 - payable 1000 = -60
    p.evaluate("S.vch.push({id:910,k:'s',no:1,d:'2026-12-03',w:'مورد',a:30,m:'bank',ref:'',note:'',r:0});save()")
    p.evaluate("cancelM('d',S.dmg[0].id,900,1)");conf(p);R['cancel damage prompts (bank 10 < 40)']=vis(p)
    for k,v in R.items():print(k,':',v)
    print('errs',errs);br.close()
