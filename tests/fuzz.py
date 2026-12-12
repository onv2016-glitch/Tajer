import os,sys
HERE=os.path.dirname(os.path.abspath(__file__))
APPURL='file://'+os.path.abspath(os.environ.get('APP',os.path.join(HERE,'..','index.html')))
PGARGS=['psql','-h',os.environ.get('PGHOST','/tmp/pg'),'-p',os.environ.get('PGPORT','54329'),'-U',os.environ.get('PGUSER','postgres'),'-d',os.environ.get('PGDB','tj2')]
import sys,json
from playwright.sync_api import sync_playwright
JS=r"""(seed)=>{
let s=seed;const R=()=>{s=(s*1664525+1013904223)%4294967296;return s/4294967296};
const ri=(a,b)=>a+Math.floor(R()*(b-a+1)),pick=a=>a[ri(0,a.length-1)],m2=()=>Math.round((R()*900+1)*100)/100;
const D=()=>'2026-'+pick(['10','11','12'])+'-'+String(ri(1,28)).padStart(2,'0');
const sh=['أحمد','سالم','محل النور','ك٣'],of=['المعتق','سنيفر','مزرعة ٥'],cu=['يحيى','المحاسب'];
S={items:[{n:'طماط',p:1,b:''}],sales:[]};norm();S.offs=of.slice();S.shops=sh.slice();S.cus=cu.slice();
S.box.oc=pick([0,0,m2()]);S.box.ob=pick([0,0,m2()]);S.box.od='';
const x=()=>R()<0.12?1:0;
// stock purchases
for(let i=0;i<ri(2,8);i++){S.stock.push({id:uid(),no:i+1,d:D(),t:1,item:'طماط',off:pick(of),q:ri(10,200),b:m2()/10,pi:i+1,bt:i,x:x()})}
S.stock.forEach(b=>{b.b=Math.round(b.b*100)/100});
// stock sales
S.stock.filter(b=>!b.x).forEach(b=>{let left=b.q;for(let k=0;k<ri(0,3);k++){const q=Math.min(left,ri(1,40));if(q<=0)break;left-=q;S.sales.push({id:uid(),inv:S.n.i++,d:b.d>D()?b.d:D(),shop:pick(sh),off:b.off,item:'طماط',q,b:b.b,s:Math.round((b.b*(0.5+R()))*100)/100,bt:1,src:'stock',bid:b.id,x:x()})}});
// direct sales
for(let i=0;i<ri(1,8);i++){const o=pick(of);S.sales.push({id:uid(),inv:S.n.i++,d:D(),shop:pick(sh),off:o,item:'خيار',q:ri(1,50)*pick([1,1,0.5]),b:m2()/10,s:m2()/8,bt:1,x:x()})}
S.sales.forEach(r=>{r.b=Math.round(r.b*100)/100;r.s=Math.round(r.s*100)/100});
// vouchers
for(let i=0;i<ri(2,10);i++){const k=pick(['q','s']);S.vch.push({id:uid(),k,no:S.n[k]++,d:D(),w:k=='q'?pick(sh):pick(of),a:m2(),m:pick(['cash','bank']),ref:'',note:'',r:0,x:x()})}
// expenses
for(let i=0;i<ri(0,5);i++)S.exp.push({id:uid(),d:D(),t:pick(['كهرباء','وقود']),a:m2(),m:pick(['cash','bank']),x:x()});
// transfers/deposits
for(let i=0;i<ri(0,3);i++){const a=pick(['cash','bank']);S.box.tr.push({id:uid(),d:D(),from:a,to:a=='cash'?'bank':'cash',a:m2(),x:x()})}
for(let i=0;i<ri(0,3);i++)S.box.dp.push({id:uid(),k:pick(['cash','bank']),a:m2(),d:D(),n:'',c:'',x:x()});
// opening balances
for(let i=0;i<ri(0,3);i++){const t=pick(['shop','off']);S.ob.push({id:uid(),t,n:t=='shop'?pick(sh):pick(of),a:pick([1,-1])*m2(),d:D(),note:'',by:'',bt:1})}
// balanced journals
const acctsT=()=>{const t=pick(['shop','off','cus','cash','bank']);return t=='shop'?{t,n:pick(sh)}:t=='off'?{t,n:pick(of)}:t=='cus'?{t,n:pick(cu)}:{t,n:''}};
for(let i=0;i<ri(0,6);i++){const a=m2(),A=acctsT();let B=acctsT();while(B.t==A.t&&B.n==A.n)B=acctsT();S.jr.push({id:uid(),no:S.n.j++,d:D(),note:'t',L:[{s:'cr',t:A.t,n:A.n,a},{s:'dr',t:B.t,n:B.n,a}],by:'',bt:1,x:x()})}
// damage (v=0 or v>0)
const V=seed%2==0;let vsum=0;
S.stock.filter(b=>!b.x).forEach(b=>{if(R()<0.4){const r=avB(b);if(r>1){const q=Math.min(r,ri(1,5)),v=V?Math.round(R()*q*b.b*50)/100:0;S.dmg.push({id:uid(),bid:b.id,d:D(),t:1,q,v,n:'',m:pick(['cash','bank']),ci:1,x:x()});if(!S.dmg[S.dmg.length-1].x)vsum+=v}}});
// ---- reference model
const rd2=n=>Math.round(n*100)/100,sum=(L,f)=>L.filter(r=>!r.x).reduce((a,r)=>a+f(r),0);
const jl=(t,n)=>S.jr.filter(j=>!j.x).flatMap(j=>j.L.filter(l=>l.t==t&&l.n==n));
const out={seed,errs:[]};
['cash','bank'].forEach(k=>{
 const ref=(k=='cash'?S.box.oc:S.box.ob)+sum(S.vch.filter(v=>(v.m=='bank'?'bank':'cash')==k),v=>v.k=='q'?v.a:-v.a)-sum(S.exp.filter(e=>e.m==k),e=>e.a)
  +sum(S.box.tr.filter(t=>t.to==k),t=>t.a)-sum(S.box.tr.filter(t=>t.from==k),t=>t.a)+sum(S.box.dp.filter(d=>d.k==k),d=>d.a)+sum(S.dmg.filter(d=>d.ci&&(d.m=='bank'?'bank':'cash')==k),d=>d.v)
  +S.jr.filter(j=>!j.x).flatMap(j=>j.L.filter(l=>l.t==k)).reduce((a,l)=>a+(l.s=='dr'?l.a:-l.a),0);
 if(Math.abs(rd2(ref)-bxBal(k))>0.005)out.errs.push(['bal '+k,rd2(ref),bxBal(k)]);
 if(Math.abs(bxAt(k,'2026-12-31')-bxBal(k))>0.005)out.errs.push(['bxAt '+k]);
});
let recT=0,payT=0;
sh.forEach(n=>{const ref=sum(S.sales.filter(r=>r.shop==n),r=>r.q*r.s)-sum(S.vch.filter(v=>v.k=='q'&&v.w==n),v=>v.a)+sum(S.ob.filter(o=>o.t=='shop'&&o.n==n),o=>o.a)+jl('shop',n).reduce((a,l)=>a+(l.s=='dr'?l.a:-l.a),0);
 const a=acc('shop',n,'0','9999');recT+=a.rem;if(Math.abs(rd2(ref)-a.rem)>0.005)out.errs.push(['shop '+n,rd2(ref),a.rem]);
 const a2=acc('shop',n,'2026-11-10','9999');if(Math.abs(a2.rem-a.rem)>0.0151)out.errs.push(['split shop '+n,a2.rem,a.rem]);
 const a3=acc('shop',n,'2026-11-10','2026-11-20'),a4=acc('shop',n,'0','2026-11-20');if(Math.abs(a3.rem-a4.rem)>0.0151)out.errs.push(['split2 shop '+n,a3.rem,a4.rem])});
of.forEach(n=>{const ref=sum(S.sales.filter(r=>r.off==n&&!r.src),r=>r.q*r.b)+sum(S.stock.filter(b=>b.off==n),b=>b.q*b.b)-sum(S.vch.filter(v=>v.k=='s'&&v.w==n),v=>v.a)+sum(S.ob.filter(o=>o.t=='off'&&o.n==n),o=>o.a)+jl('off',n).reduce((a,l)=>a+(l.s=='cr'?l.a:-l.a),0);
 const a=acc('off',n,'0','9999');payT+=a.rem;if(Math.abs(rd2(ref)-a.rem)>0.005)out.errs.push(['off '+n,rd2(ref),a.rem]);
 const a2=acc('off',n,'2026-11-10','9999');if(Math.abs(a2.rem-a.rem)>0.0151)out.errs.push(['split off '+n,a2.rem,a.rem])});
cu.forEach(n=>{const ref=jl('cus',n).reduce((a,l)=>a+(l.s=='dr'?l.a:-l.a),0);if(Math.abs(rd2(ref)-cusBal(n))>0.005)out.errs.push(['cus '+n,rd2(ref),cusBal(n)])});
// report
const Z='2026-12-31',ra=raData('2026-10-01',Z);
const net=raData('0',Z).net;
const obS=sum(S.ob,o=>o.t=='shop'?o.a:-o.a),dpS=sum(S.box.dp,d=>d.a);
const gap=rd2(ra.pos-(raData('0',Z).net+S.box.oc+S.box.ob+dpS+obS));
out.gap=gap;out.vsum=rd2(vsum);out.V=V;
if(Math.abs(raData('0',Z).pos-ra.pos)>0.005)out.errs.push(['pos depends on a']);
out.pa=0;const pa=0;
// net = sum of day nets (split periods)
const sp=raData('0','2026-11-15').net+raData('2026-11-16',Z).net;if(Math.abs(sp-net)>0.011)out.errs.push(['net split',sp,net]);
// pos ct/ot match
if(Math.abs(ra.ct-rd2(raNames('shop').reduce((a,n)=>a+acc('shop',n,'0',Z).rem,0)))>0.01)out.errs.push(['ct']);
return out}"""
bad=0;gaps={}
with sync_playwright() as pw:
    br=pw.chromium.launch();p=br.new_page();errs=[];p.on('pageerror',lambda e:errs.append(str(e)))
    p.goto(APPURL);p.wait_for_timeout(400)
    N=int(sys.argv[1]) if len(sys.argv)>1 else 300
    for s in range(1,N+1):
        r=p.evaluate(JS,s*7919)
        if r['errs']:
            bad+=1
            if bad<=6:print(json.dumps(r,ensure_ascii=False))
    print('datasets',N,'failing',bad,'pageerrors',errs[:3]);br.close()
