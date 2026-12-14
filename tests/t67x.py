import os,sys
HERE=os.path.dirname(os.path.abspath(__file__))
APPURL='file://'+os.path.abspath(os.environ.get('APP',os.path.join(HERE,'..','index.html')))
PGARGS=['psql','-h',os.environ.get('PGHOST','/tmp/pg'),'-p',os.environ.get('PGPORT','54329'),'-U',os.environ.get('PGUSER','postgres'),'-d',os.environ.get('PGDB','tj2')]
import subprocess
from playwright.sync_api import sync_playwright
URL=os.environ.get('URL','http://127.0.0.1:8099/index.html')
subprocess.run([*PGARGS,'-Atc',"truncate orgs, auth.users, mock.pw cascade"],capture_output=True)
with sync_playwright() as pw:
    br=pw.chromium.launch();ctx=br.new_context();ctx.add_init_script("window.__SBURL='http://127.0.0.1:54400'");A=ctx.new_page();errs=[];A.on('pageerror',lambda e:errs.append(str(e)[:100]));A.on('dialog',lambda d:d.accept())
    A.goto(URL);A.wait_for_timeout(300);A.click("text=حساب جديد");A.fill('#au_e','o@x.com');A.fill('#au_p','Pass1234');A.click('#au_b');A.wait_for_timeout(900);A.fill('#og_n','<b>x</b>');A.fill('#og_w','غ');A.click('#og_b');A.wait_for_timeout(2000)
    bad="a'b);window.__x=1;//@x.com"
    A.evaluate("""async(em)=>{const j=await sbq('/auth/v1/signup',{m:'POST',anon:1,b:{email:em,password:'Pass1234'}})}""",bad)
    A.evaluate("""async(em)=>{await sbq('/rest/v1/rpc/add_member',{m:'POST',b:{o:SY.org,em,r:'dallal',who:`x');window.__y=1;//<img src=x onerror=window.__z=1>`}})}""",bad)
    A.evaluate("go('sus')");A.wait_for_timeout(1000)
    A.evaluate("(()=>{const s=document.querySelectorAll('#us_l select');s[s.length-1].value='accountant';s[s.length-1].dispatchEvent(new Event('change'))})()");A.wait_for_timeout(1200)
    print('flags',A.evaluate("[window.__x,window.__y,window.__z]"),'imgs',A.evaluate("document.querySelectorAll('#us_l img').length"),'errs',errs)
    print('role now',subprocess.run([*PGARGS,'-Atc',"select role from members m join auth.users u on u.id=m.user_id where u.email like 'a''b%'"],capture_output=True,text=True).stdout.strip())
    br.close()
