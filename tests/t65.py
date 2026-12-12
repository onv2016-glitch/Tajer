import os,sys
HERE=os.path.dirname(os.path.abspath(__file__))
APPURL='file://'+os.path.abspath(os.environ.get('APP',os.path.join(HERE,'..','index.html')))
PGARGS=['psql','-h',os.environ.get('PGHOST','/tmp/pg'),'-p',os.environ.get('PGPORT','54329'),'-U',os.environ.get('PGUSER','postgres'),'-d',os.environ.get('PGDB','tj2')]
import json
from playwright.sync_api import sync_playwright
def conf(p):
    p.evaluate("""()=>{for(const id of ['cx','cf','m']){const e=document.getElementById(id);if(e&&getComputedStyle(e).display!='none'&&e.innerHTML){const b=[...e.querySelectorAll('button')].filter(b=>!b.classList.contains('alt'));if(b.length){b[b.length-1].click();return}}}}""");p.wait_for_timeout(80)
def modal(p):
    return p.evaluate("""()=>['cx','cf','m'].map(id=>{const e=document.getElementById(id);return e&&getComputedStyle(e).display!='none'&&e.innerHTML?e.innerText.slice(0,90).replace(/\\n/g,' | '):''}).filter(Boolean)""")
R={}
with sync_playwright() as pw:
    br=pw.chromium.launch();ctx=br.new_context(viewport={'width':390,'height':800});errs=[]
    A=ctx.new_page();A.on('pageerror',lambda e:errs.append('A:'+str(e)[:90]));A.on('dialog',lambda d:d.accept())
    A.goto(APPURL);A.wait_for_timeout(400)
    seed="""()=>{S.offs=['مورد'];S.shops=['عميل'];S.box.oc=0;S.box.ob=0;S.box.od='';const D='2026-12-02';
     S.box.dp.push({id:501,k:'cash',a:300,d:D,note:''});S.box.dp.push({id:502,k:'cash',a:50,d:D,note:''});
     S.box.tr.push({id:601,d:D,from:'bank',to:'cash',a:100});S.box.ob=500;
     S.jr.push({id:701,no:1,d:D,note:'t',L:[{s:'dr',t:'cash',n:'',a:80},{s:'cr',t:'cus',n:'يحيى',a:80}],by:'',bt:1,x:0});S.cus=['يحيى'];
     S.vch.push({id:801,k:'s',no:1,d:'2026-12-03',w:'مورد',a:450,m:'cash',ref:'',note:'',r:0});save();go('box')}"""
    A.evaluate(seed);A.wait_for_timeout(100)
    R['cash bal start (300+50+100+80-450)']=A.evaluate("bxBal('cash')")
    # cancel deposit 501 (300) -> cash goes to -220? bal=80 -> after cancel -220 => prompt
    A.evaluate("bxDpX(501)");conf(A);R['cancel deposit modal']=modal(A)
    A.evaluate("$('m').style.display='none';$('cf').style.display='none'");R['deposit still active']=A.evaluate("!S.box.dp[0].x")
    A.evaluate("bxTrX(601)");conf(A);R['cancel transfer modal']=modal(A);A.evaluate("$('m').style.display='none'")
    A.evaluate("jCancel(701)");conf(A);R['cancel journal modal']=modal(A);A.evaluate("$('m').style.display='none'")
    # decreasing edit -> no prompt
    A.evaluate("()=>{S.vch[0].a=450;save();vEdit(801)}");A.fill('#vea','100');A.evaluate("vEditSave(801)");conf(A);R['edit decrease modal']=modal(A);R['edit decrease applied']=A.evaluate("S.vch[0].a")
    # sync across windows
    B=ctx.new_page();B.on('pageerror',lambda e:errs.append('B:'+str(e)[:90]));B.on('dialog',lambda d:d.accept());B.goto(APPURL);B.wait_for_timeout(400)
    A.evaluate("()=>{S.sales.push({id:uid(),inv:9,d:'2026-12-05',shop:'عميل',off:'مورد',item:'خيار',q:1,b:1,s:2,bt:1});save()}");B.wait_for_timeout(400)
    R['B auto-adopted A sale (no reload)']=B.evaluate("S.sales.some(r=>r.inv==9)")
    B.evaluate("()=>{S.exp.push({id:uid(),d:'2026-12-05',t:'وقود',a:5,m:'cash'});save()}");B.wait_for_timeout(300)
    R['A has B expense too']=A.evaluate("S.exp.length")+0;R['A kept its sale']=A.evaluate("S.sales.some(r=>r.inv==9)")
    # missed-event conflict path
    A.evaluate("()=>{localStorage.setItem(REVK,String(revNow()+5));S.sales.push({id:uid(),inv:10,d:'2026-12-05',shop:'عميل',off:'مورد',item:'س',q:1,b:1,s:2,bt:1});save()}");A.wait_for_timeout(150)
    R['conflict dialog shown']=modal(A);R['conflict backup saved']=A.evaluate("!!localStorage.getItem('hisbat_conflict')")
    conf(A)
    # voucher-only parties appear in lists
    A.evaluate("()=>{S.offs.push('مورد مسبق');S.vch.push({id:uid(),k:'s',no:9,d:'2026-12-05',w:'مورد مسبق',a:70,m:'cash',ref:'',note:'',r:0});save();go('off')}");A.wait_for_timeout(150)
    R['supplier-list shows voucher-only']=A.evaluate("document.getElementById('app').innerText.includes('مورد مسبق')")
    # restore round-trip + validation
    A.evaluate("go('sbk')");A.wait_for_timeout(100)
    A.evaluate("()=>{$('bk').value=JSON.stringify(S)}");A.evaluate("bkRestore()");conf(A);A.wait_for_timeout(100)
    R['restore ok, pre_restore saved']=[A.evaluate("Array.isArray(S.sales)&&S.sales.length"),A.evaluate("!!localStorage.getItem('hisbat_pre_restore')")]
    A.evaluate("go('sbk')");A.evaluate("()=>{$('bk').value='{\"items\":[],\"sales\":[],\"vch\":5}'}");A.evaluate("bkRestore()");R['bad restore toast']=A.evaluate("document.getElementById('t').innerText")
    for k,v in R.items():print(k,':',v)
    print('errs',errs);br.close()
