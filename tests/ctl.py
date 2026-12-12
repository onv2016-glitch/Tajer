import os,sys
HERE=os.path.dirname(os.path.abspath(__file__))
APPURL='file://'+os.path.abspath(os.environ.get('APP',os.path.join(HERE,'..','index.html')))
PGARGS=['psql','-h',os.environ.get('PGHOST','/tmp/pg'),'-p',os.environ.get('PGPORT','54329'),'-U',os.environ.get('PGUSER','postgres'),'-d',os.environ.get('PGDB','tj2')]
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    br=pw.chromium.launch();p=br.new_page();p.goto(APPURL);p.wait_for_timeout(300)
    p.evaluate("""()=>{mBox('<img src=x onerror="window.__x=1">')}""");p.wait_for_timeout(200)
    print('control detects:',p.evaluate("window.__x||document.querySelectorAll('img[src=x]').length"))
    P='<img src=x onerror="window.__x=2">'
    p.evaluate("(P)=>{window.__x=0;document.querySelectorAll('img[src=x]').forEach(e=>e.remove());S.shops=[P];S.sales.push({id:uid(),inv:1,d:iso(new Date()),shop:P,off:P,item:P,q:1,b:1,s:2,bt:1});save();go('shp')}",P);p.wait_for_timeout(200)
    print('payload shown as text:',P in p.inner_text('#app'),'| executed:',p.evaluate("window.__x"))
    br.close()
