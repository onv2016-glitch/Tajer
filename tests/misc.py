import os,sys
HERE=os.path.dirname(os.path.abspath(__file__))
APPURL='file://'+os.path.abspath(os.environ.get('APP',os.path.join(HERE,'..','index.html')))
PGARGS=['psql','-h',os.environ.get('PGHOST','/tmp/pg'),'-p',os.environ.get('PGPORT','54329'),'-U',os.environ.get('PGUSER','postgres'),'-d',os.environ.get('PGDB','tj2')]
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    br=pw.chromium.launch();ctx=br.new_context(viewport={'width':390,'height':800});ctx.add_init_script("")
    A=ctx.new_page();errs=[];A.on('pageerror',lambda e:errs.append('A:'+str(e)[:80]));A.on('dialog',lambda d:d.accept())
    A.goto(APPURL);A.wait_for_timeout(400)
    B=ctx.new_page();B.on('pageerror',lambda e:errs.append('B:'+str(e)[:80]));B.on('dialog',lambda d:d.accept());B.goto(APPURL);B.wait_for_timeout(400)
    # A records a sale, B (stale) records an expense
    A.evaluate("()=>{S.sales.push({id:uid(),inv:1,d:'2026-12-08',shop:'عميل',off:'مورد',item:'خيار',q:10,b:5,s:8,bt:1});save()}")
    B.evaluate("()=>{S.exp.push({id:uid(),d:'2026-12-08',t:'وقود',a:50,m:'cash'});save()}")
    B.wait_for_timeout(200)
    C=ctx.new_page();C.goto(APPURL);C.wait_for_timeout(400)
    print('after stale-tab save -> sales:',C.evaluate("S.sales.length"),'exp:',C.evaluate("S.exp.length"))
    # malformed restore
    C.evaluate("()=>{go('sbk')}");C.wait_for_timeout(100)
    has=C.evaluate("!!document.getElementById('bk')");print('bk textarea',has)
    if has:
        C.fill('#bk','{"items":{},"sales":"x"}');C.evaluate("bkRestore()");C.wait_for_timeout(100)
        C.evaluate("()=>{const b=[...document.querySelectorAll('#m button,#cf button')].filter(b=>!b.classList.contains('alt'));if(b.length)b[b.length-1].click()}");C.wait_for_timeout(150)
        print('after bad restore S.sales type:',C.evaluate("typeof S.sales"),'LS sales len:',C.evaluate("JSON.parse(localStorage.getItem(K)).sales.length"))
    print(errs[:5]);br.close()
