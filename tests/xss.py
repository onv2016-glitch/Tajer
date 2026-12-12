import os,sys
HERE=os.path.dirname(os.path.abspath(__file__))
APPURL='file://'+os.path.abspath(os.environ.get('APP',os.path.join(HERE,'..','index.html')))
PGARGS=['psql','-h',os.environ.get('PGHOST','/tmp/pg'),'-p',os.environ.get('PGPORT','54329'),'-U',os.environ.get('PGUSER','postgres'),'-d',os.environ.get('PGDB','tj2')]
import json,sys
from playwright.sync_api import sync_playwright
P='<img src=x onerror="window.__x=1">'
TABS=['home','inv','ilog','shp','off','sti','sdy','stk','sld','dmg','sls','vch','vs','vq','jrn','cus','box','bnk','bex','rep','rmv','rpn','rall','log','ob','set','sct','sme','sbk']
with sync_playwright() as pw:
    br=pw.chromium.launch();ctx=br.new_context(viewport={'width':390,'height':800});p=ctx.new_page();errs=[];hits=[]
    p.on('pageerror',lambda e:errs.append(str(e)));p.on('dialog',lambda d:d.accept())
    p.goto(APPURL);p.wait_for_timeout(400)
    p.evaluate("""(P)=>{const D=new Date().toISOString().slice(0,10);
     S.me={name:P,ph:P,ad:P};S.offs=[P,'مورد'];S.shops=[P,'عميل'];S.cus=[P];
     S.items.push({n:P,p:1,b:''});
     S.stock.push({id:uid(),no:1,d:D,t:Date.now(),item:P,off:P,q:100,b:10,pi:1,bt:Date.now(),x:0});
     const b=S.stock[0];
     S.sales.push({id:uid(),inv:1,d:D,shop:P,off:P,item:P,q:5,b:10,s:15,bt:Date.now(),src:'stock',bid:b.id});
     S.sales.push({id:uid(),inv:2,d:D,shop:P,off:P,item:P,q:5,b:10,s:15,bt:Date.now()});
     S.vch.push({id:uid(),k:'q',no:1,d:D,w:P,a:10,m:'cash',ref:P,note:P,by:P,ph:P,r:0});
     S.vch.push({id:uid(),k:'s',no:1,d:D,w:P,a:10,m:'bank',ref:P,note:P,by:P,ph:P,r:0});
     S.exp.push({id:uid(),d:D,t:P,a:5,m:'cash'});
     S.ob.push({id:uid(),t:'shop',n:P,a:50,d:D,note:P,by:P,bt:Date.now()});
     S.dmg.push({id:uid(),bid:b.id,d:D,t:Date.now(),q:1,v:0,n:P});
     S.jr.push({id:uid(),no:1,d:D,note:P,L:[{t:'cus',n:P,a:20},{t:'cash',n:'الصندوق',a:-20}],by:P,bt:Date.now(),x:0});
     S.draft={d:D,shop:P,mode:'direct',lines:[{id:uid(),item:P,q:1,b:1,s:2,shop:P,off:P}]};
     S.sd={d:D,t:'',tm:'',off:P,lines:[{id:uid(),off:P,item:P,q:1,b:1}]};
     S.dr=[];S.box.dp.push({id:uid(),k:'cash',a:5,d:D,n:P,c:P});
     lg('add',P);save()}""",P)
    p.reload();p.wait_for_timeout(400)
    clicks=0
    for t in TABS:
        try:
            p.evaluate("t=>go(t)",t);p.wait_for_timeout(120)
        except Exception as e: errs.append('go '+t+': '+str(e)[:100]);continue
        n=p.evaluate("document.querySelectorAll('#app [onclick], #m [onclick]').length")
        for i in range(min(n,60)):
            try:
                p.evaluate("""i=>{const e=document.querySelectorAll('#app [onclick]')[i];if(e&&!/(del|rm|clear|reset|wipe|erase)/i.test(e.getAttribute('onclick')||'')){e.click()}}""",i)
                clicks+=1
            except Exception as e: pass
            x=p.evaluate("window.__x||document.querySelectorAll('img[src=x]').length")
            if x:
                hits.append((t,i,p.evaluate("(i)=>{const e=document.querySelectorAll('#app [onclick]')[i];return e?e.getAttribute('onclick').slice(0,80):''}",i)));p.evaluate("window.__x=0;document.querySelectorAll('img[src=x]').forEach(e=>e.remove())")
            p.evaluate("['m','cf'].forEach(k=>{const e=document.getElementById(k);if(e){e.style.display='none';e.innerHTML=''}})")
            p.evaluate("t=>{if(tab!=t)go(t)}",t)
        x=p.evaluate("window.__x||document.querySelectorAll('img[src=x]').length")
        if x: hits.append((t,'render',''));p.evaluate("window.__x=0")
    print('clicks',clicks);print('errs',errs[:10]);print('HITS',hits)
    br.close()
