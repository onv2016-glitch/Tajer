import os,sys
HERE=os.path.dirname(os.path.abspath(__file__))
APPURL='file://'+os.path.abspath(os.environ.get('APP',os.path.join(HERE,'..','index.html')))
PGARGS=['psql','-h',os.environ.get('PGHOST','/tmp/pg'),'-p',os.environ.get('PGPORT','54329'),'-U',os.environ.get('PGUSER','postgres'),'-d',os.environ.get('PGDB','tj2')]
from playwright.sync_api import sync_playwright
def conf(p):
    # click the confirm (non-alt) button in whichever modal is visible
    p.evaluate("""()=>{for(const id of ['cf','m']){const e=document.getElementById(id);if(e&&e.style.display!='none'&&e.innerHTML){const b=[...e.querySelectorAll('button')].filter(b=>!b.classList.contains('alt'));if(b.length){b[b.length-1].click();return id}}}return null}""")
    p.wait_for_timeout(80)
def modal(p):
    return p.evaluate("""()=>['cf','m'].map(id=>{const e=document.getElementById(id);return e&&e.style.display!='none'&&e.innerHTML?e.innerText.slice(0,160).replace(/\\n/g,' | '):''}).filter(Boolean)""")
with sync_playwright() as pw:
    br=pw.chromium.launch();p=br.new_page(viewport={'width':390,'height':800});errs=[]
    p.on('pageerror',lambda e:errs.append(str(e)));p.on('dialog',lambda d:d.accept())
    p.goto(APPURL);p.wait_for_timeout(300)
    def reset():
        p.evaluate("""()=>{S={items:[{n:'طماط',p:1,b:''}],sales:[]};norm();S.offs=['مورد'];S.shops=['عميل'];S._rev=revNow();S.box.oc=700;S.box.ob=0;
         S.sales.push({id:uid(),inv:1,d:'2026-12-01',shop:'عميل',off:'مورد',item:'خيار',q:100,b:20,s:30,bt:1});save();go('vch')}""");p.wait_for_timeout(120)
    out={}
    # A: supplier payment 1000 with cash 700
    reset();p.evaluate("()=>{vk='s';vp='مورد';render()}");p.fill('#va','1000');p.evaluate("()=>{vIssue()}");p.wait_for_timeout(80);conf(p)
    out['A after issue-confirm modal']=modal(p);out['A vouchers']=p.evaluate("S.vch.length");
    conf(p);out['A vouchers after overdraft confirm']=p.evaluate("S.vch.length")+0;out['A cash bal']=p.evaluate("bxBal('cash')");out['A modal']=modal(p)
    # B: edit voucher to bigger amount (no overdraft check expected)
    reset();p.evaluate("()=>{S.vch.push({id:99,k:'s',no:1,d:'2026-12-02',w:'مورد',a:100,m:'cash',ref:'',note:'',r:0});save();vEdit(99)}");p.fill('#vea','5000');p.evaluate("vEditSave(99)");p.wait_for_timeout(80)
    out['B modal after vEditSave']=modal(p);conf(p);out['B cash after edit']=p.evaluate("bxBal('cash')");out['B modal2']=modal(p)
    # C: cancel a receipt voucher making cash negative
    reset();p.evaluate("()=>{S.box.oc=0;S.vch.push({id:98,k:'q',no:1,d:'2026-12-02',w:'عميل',a:500,m:'cash',ref:'',note:'',r:0});S.vch.push({id:97,k:'s',no:1,d:'2026-12-03',w:'مورد',a:400,m:'cash',ref:'',note:'',r:0});save();vCancel(98)}");p.wait_for_timeout(80)
    out['C modal on cancel receipt']=modal(p);conf(p);out['C cash after cancelling receipt']=p.evaluate("bxBal('cash')");out['C modal2']=modal(p)
    print(*[f'{k}: {v}' for k,v in out.items()],sep='\n');print('errs',errs);br.close()
