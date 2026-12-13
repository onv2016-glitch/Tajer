import os,sys
HERE=os.path.dirname(os.path.abspath(__file__))
APPURL='file://'+os.path.abspath(os.environ.get('APP',os.path.join(HERE,'..','index.html')))
PGARGS=['psql','-h',os.environ.get('PGHOST','/tmp/pg'),'-p',os.environ.get('PGPORT','54329'),'-U',os.environ.get('PGUSER','postgres'),'-d',os.environ.get('PGDB','tj2')]
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    br=pw.chromium.launch();p=br.new_page(viewport={'width':390,'height':780},device_scale_factor=1);p.on('dialog',lambda d:d.accept())
    p.goto(APPURL);p.wait_for_timeout(400)
    p.evaluate("""()=>{const D=iso(new Date());S.offs=['المعتق','سنيفر'];S.shops=['أحمد','سالم'];S.lastBackup=Date.now();S.box.oc=5000;
      S.sales.push({id:uid(),inv:1,d:D,shop:'أحمد',off:'المعتق',item:'طماط كبير',q:50,b:20,s:30,bt:1});save();go('home')}""")
    p.wait_for_timeout(300);p.screenshot(path='/tmp/ux_home.png')
    # task: expense / voucher / sale: count interactive controls per screen
    res={}
    for t in ['inv','sti','vch','bex','box','rall','set']:
        p.evaluate("t=>go(t)",t);p.wait_for_timeout(150)
        res[t]=p.evaluate("""()=>({inputs:document.querySelectorAll('#app input:not([type=hidden]),#app select,#app textarea').length,buttons:document.querySelectorAll('#app button').length,h:document.getElementById('app').scrollHeight})""")
    print(res)
    p.evaluate("go('vch')");p.wait_for_timeout(150);p.screenshot(path='/tmp/ux_vch.png')
    br.close()
