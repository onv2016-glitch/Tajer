import os,sys
HERE=os.path.dirname(os.path.abspath(__file__))
APPURL='file://'+os.path.abspath(os.environ.get('APP',os.path.join(HERE,'..','index.html')))
PGARGS=['psql','-h',os.environ.get('PGHOST','/tmp/pg'),'-p',os.environ.get('PGPORT','54329'),'-U',os.environ.get('PGUSER','postgres'),'-d',os.environ.get('PGDB','tj2')]
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    br=pw.chromium.launch();p=br.new_page();p.goto(APPURL);p.wait_for_timeout(300)
    r=p.evaluate("""()=>{const D='2026-12-08';S.offs=['مورد جديد'];S.shops=['عميل جديد'];S.box.oc=1000;
      S.vch.push({id:uid(),k:'s',no:1,d:D,w:'مورد جديد',a:300,m:'cash',ref:'',note:'عربون',r:0});
      S.vch.push({id:uid(),k:'q',no:1,d:D,w:'عميل جديد',a:200,m:'cash',ref:'',note:'دفعة مقدمة',r:0});
      const x=raData('0',D);return {cash:x.cash,ct:x.ct,ot:x.ot,pos:x.pos,supplierAcc:acc('off','مورد جديد','0',D).rem,shopAcc:acc('shop','عميل جديد','0',D).rem,of:x.of,cl:x.cl}}""")
    print(r);br.close()
