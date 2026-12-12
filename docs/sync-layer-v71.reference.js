/* ===== الطلبات (v71): طلبات العملاء المسبقة — مرجع للتجهيز، ليست سجلاً محاسبياً =====
   S.ord = [{id,d (تاريخ التسليم),shop,st:'n'جديد|'r'جُهّز|'s'سُلّم,L:[{item,q,u,p}],note,bt,x (محذوف)}]
   تُزامَن مع جدول orders مثل بقية السجلات. لا تمس الترقيم ولا المخزون ولا المبيعات. */
let OD={d:'',st:'all',ed:null};
const ORDST={n:'جديد',r:'جُهّز',s:'سُلّم'},ORDU=['فلين','كرتون','كيلو','صندوق','كيس','حبة','ربطة'];
const ordCan=()=>!SY.on||((SY.role=='owner'||SY.role=='dallal')&&!SY.exp);
const ordTom=()=>{const d=new Date();d.setDate(d.getDate()+1);return iso(d)};
const ordDay=()=>OD.d||(OD.d=ordTom());
const ordLive=()=>(S.ord||[]).filter(o=>!o.x);
const ordOf=d=>ordLive().filter(o=>o.d==d&&(OD.st=='all'||o.st==OD.st));
const ordQ=v=>{const x=parseFloat(nrm(String(v==null?'':v)));return isNaN(x)?0:x};
function ordBar(){const d=ordDay(),td=iso(new Date());
 return`<div class="card"><div class="row"><div><label>تاريخ التسليم</label><input type="date" id="od_d" value="${esc(d)}" onchange="OD.d=this.value||ordTom();render()"></div><div><label>الحالة</label><select id="od_st" onchange="OD.st=this.value;render()">${[['all','الكل'],['n','جديد'],['r','جُهّز'],['s','سُلّم']].map(([k,t])=>`<option value="${k}" ${OD.st==k?'selected':''}>${t}</option>`).join('')}</select></div></div>
 <div class="row" style="gap:6px;margin-top:8px"><button class="alt sm" onclick="OD.d='${td}';render()">اليوم</button><button class="alt sm" onclick="OD.d=ordTom();render()">غداً</button></div></div>`}
function ordNote(){return SY.on&&SY.nord?'<div class="warn" style="margin-bottom:10px">الطلبات محفوظة على هذا الجهاز فقط حتى يُشغَّل تحديث الخادم (v71).</div>':''}
function vOrd(){const d=ordDay(),L=ordOf(d).sort((a,b)=>String(a.shop).localeCompare(String(b.shop),'ar')||a.id-b.id),can=ordCan(),inv=can&&syCan('sls');
 let h=`<h1>طلبات العملاء</h1>${ordNote()}`;
 if(OD.ed&&can)h+=ordForm();
 h+=ordBar();
 if(can&&!OD.ed)h+=`<button style="width:100%;margin-bottom:10px" id="od_new" onclick="ordNew()">＋ طلب جديد</button>`;
 if(!can&&SY.on)h+=`<div class="mut" style="margin-bottom:8px;font-size:13px">${SY.exp&&SY.role!='accountant'?esc(SUBX):'للعرض فقط'}</div>`;
 h+=L.length?L.map(o=>`<div class="card ordc" data-id="${o.id}"><div class="li" style="align-items:flex-start;flex-wrap:wrap;gap:6px"><div style="flex:1;min-width:0"><b>${esc(o.shop||'—')}</b> <span class="ost ost-${esc(o.st||'n')}">${ORDST[o.st]||ORDST.n}</span><small class="mut" style="display:block">تسليم ${esc(o.d)} · ${(o.L||[]).length} صنف</small></div>
  ${can?`<select class="ost-sel" onchange="ordSt(${o.id},this.value)" aria-label="الحالة">${Object.entries(ORDST).map(([k,t])=>`<option value="${k}" ${o.st==k?'selected':''}>${t}</option>`).join('')}</select>`:''}</div>
  <div class="ordl">${(o.L||[]).map(l=>`<div class="li" style="padding:5px 0"><span>${esc(l.item)}</span><b>${f(l.q)} ${esc(l.u||'')}${l.p>0?` <small class="mut">@ ${f(l.p)}</small>`:''}</b></div>`).join('')}</div>
  ${o.note?`<small class="mut" style="display:block;margin-top:4px">📝 ${esc(o.note)}</small>`:''}
  ${can?`<div class="ordb"${inv?'':' style="grid-template-columns:1fr 1fr"'}><button class="alt" onclick="ordEdit(${o.id})">تعديل</button>${inv?`<button onclick="ordInv(${o.id})">تحويل إلى فاتورة بيع</button>`:''}<button class="alt" style="color:var(--neg)" onclick="ordDel(${o.id})">حذف</button></div>`:''}</div>`).join(''):`<div class="card mut">لا توجد طلبات ${OD.st=='all'?'':'بحالة «'+ORDST[OD.st]+'» '}لهذا التاريخ.</div>`;
 return h}
// جدول الإجمالي: لكل صنف ووحدة مجموع المطلوب من كل العملاء في اليوم المختار
function ordTot(d){const G={};ordOf(d).forEach(o=>(o.L||[]).forEach(l=>{if(!l.item)return;const u=(l.u||'').trim(),k=l.item+'\u0001'+u,g=G[k]=G[k]||{item:l.item,u,q:0,c:{}};g.q=rd(g.q+ordQ(l.q));const s=o.shop||'—';g.c[s]=rd((g.c[s]||0)+ordQ(l.q))}));
 return Object.values(G).sort((a,b)=>a.item.localeCompare(b.item,'ar')||a.u.localeCompare(b.u,'ar'))}
function vOrdT(){const d=ordDay(),T=ordTot(d),n=ordOf(d).length,cs=new Set(ordOf(d).map(o=>o.shop)).size;
 return`<h1>إجمالي الطلبات</h1>${ordNote()}${ordBar()}<div class="card"><div class="mut" style="font-size:13px;margin-bottom:6px">${n} طلب · ${cs} عميل · تسليم ${esc(d)}</div>${T.length?`<div style="overflow-x:auto"><table class="ordt" id="ord_tot"><colgroup><col><col class="c2"><col class="c3"></colgroup><thead><tr><th>الصنف</th><th>الإجمالي</th><th>العملاء</th></tr></thead><tbody>${T.map(g=>{const C=Object.entries(g.c);return`<tr><td><b>${esc(g.item)}</b><small class="mut" style="display:block">${C.map(([s,q])=>esc(s)+' '+f(q)).join(' · ')}</small></td><td><b>${f(g.q)}</b> ${esc(g.u||'')}</td><td>${C.length}</td></tr>`}).join('')}</tbody></table></div>`:'<span class="mut">لا توجد طلبات لهذا التاريخ.</span>'}</div>`}
// النموذج (إضافة/تعديل) — القيم تُحفظ في OD.ed أثناء الكتابة حتى لا تضيع عند إعادة الرسم
function ordNew(){if(!ordCan())return;OD.ed={d:ordDay(),shop:'',st:'n',note:'',L:[{item:'',q:'',u:'',p:''}]};render();setTimeout(()=>{const e=$('of_s');if(e)e.focus()},50)}
function ordEdit(id){const o=(S.ord||[]).find(x=>x.id==id);if(!o||!ordCan())return;OD.ed=JSON.parse(JSON.stringify({id:o.id,d:o.d,shop:o.shop,st:o.st||'n',note:o.note||'',L:(o.L||[]).map(l=>({item:l.item,q:l.q,u:l.u||'',p:l.p||''}))}));if(!OD.ed.L.length)OD.ed.L.push({item:'',q:'',u:'',p:''});render();window.scrollTo(0,0)}
function ordForm(){const E=OD.ed,un=[...new Set(ORDU.concat((S.ord||[]).flatMap(o=>(o.L||[]).map(l=>l.u)).filter(Boolean)))];
 return`<div class="card" id="of" style="border:1.5px solid var(--pri)"><b>${E.id?'تعديل طلب':'طلب جديد'}</b>
 <label>العميل</label><input id="of_s" list="of_shops" value="${esc(E.shop)}" oninput="OD.ed.shop=this.value" placeholder="من قائمة العملاء أو اسم جديد" autocomplete="off"><datalist id="of_shops">${S.shops.map(s=>`<option value="${esc(s)}">`).join('')}</datalist>
 <div class="row"><div><label>تاريخ التسليم</label><input id="of_d" type="date" value="${esc(E.d)}" onchange="OD.ed.d=this.value"></div><div><label>الحالة</label><select id="of_st" onchange="OD.ed.st=this.value">${Object.entries(ORDST).map(([k,t])=>`<option value="${k}" ${E.st==k?'selected':''}>${t}</option>`).join('')}</select></div></div>
 <datalist id="of_items">${S.items.map(i=>`<option value="${esc(i.n)}">`).join('')}</datalist><datalist id="of_units">${un.map(u=>`<option value="${esc(u)}">`).join('')}</datalist>
 <label>الأصناف</label>${E.L.map((l,i)=>`<div class="ofl"><input class="of-i" id="of_i${i}" list="of_items" placeholder="الصنف ${i+1}" value="${esc(l.item)}" oninput="OD.ed.L[${i}].item=this.value" autocomplete="off"><input id="of_q${i}" inputmode="decimal" placeholder="الكمية" value="${esc(l.q)}" oninput="OD.ed.L[${i}].q=this.value" autocomplete="off"><input id="of_u${i}" list="of_units" placeholder="الوحدة" value="${esc(l.u)}" oninput="OD.ed.L[${i}].u=this.value" autocomplete="off"><input id="of_p${i}" inputmode="decimal" placeholder="السعر؟" title="السعر (اختياري)" value="${esc(l.p)}" oninput="OD.ed.L[${i}].p=this.value" autocomplete="off"><button class="x" onclick="ordLDel(${i})" aria-label="حذف الصنف">×</button></div>`).join('')}
 <button class="alt sm" onclick="ordLAdd()">＋ صنف</button>
 <label>ملاحظة (اختياري)</label><input id="of_n" value="${esc(E.note)}" oninput="OD.ed.note=this.value" maxlength="200">
 <div id="of_x" class="neg" style="display:none;margin:6px 0"></div>
 <div class="row" style="margin-top:10px"><button id="of_b" onclick="ordSave()">حفظ الطلب</button><button class="alt" onclick="OD.ed=null;render()">إلغاء</button></div></div>`}
function ordLAdd(){const L=OD.ed.L,u=(L[L.length-1]||{}).u||'';L.push({item:'',q:'',u,p:''});render();const e=$('of_i'+(L.length-1));if(e)e.focus()}
function ordLDel(i){OD.ed.L.splice(i,1);if(!OD.ed.L.length)OD.ed.L.push({item:'',q:'',u:'',p:''});render()}
function ordSave(){if(!ordCan())return;const E=OD.ed,x=$('of_x'),bad=m=>{x.textContent=m;x.style.display='block'};
 const shop=String(E.shop||'').trim().slice(0,80);if(!shop)return bad('اكتب اسم العميل');if(!/^\d{4}-\d{2}-\d{2}$/.test(E.d||''))return bad('اختر تاريخ التسليم');
 const L=[];for(const l of E.L){const item=String(l.item||'').trim().slice(0,60);if(!item&&!String(l.q||'').trim())continue;const q=ordQ(l.q),p=ordQ(l.p);
  if(!item)return bad('اكتب اسم الصنف');if(!(q>0))return bad('اكتب كمية صحيحة لـ «'+item+'»');if(p<0)return bad('السعر غير صحيح');
  const r={item,q:rd(q),u:String(l.u||'').trim().slice(0,20)};if(p>0)r.p=rd(p);L.push(r)}
 if(!L.length)return bad('أضف صنفاً واحداً على الأقل');if(L.length>100)return bad('الحد 100 صنف في الطلب');
 const note=String(E.note||'').trim().slice(0,200),st=ORDST[E.st]?E.st:'n';
 let o=E.id?(S.ord||[]).find(z=>z.id==E.id):null;
 if(o){Object.assign(o,{d:E.d,shop,st,L,note});lg('edit','تعديل طلب · '+shop+' · تسليم '+E.d)}
 else{o={id:uid(),d:E.d,shop,st,L,note,bt:Date.now()};S.ord.push(o);lg('add','طلب · '+shop+' · تسليم '+E.d+' · '+L.length+' صنف')}
 OD.ed=null;OD.d=E.d;save();render();toast('تم حفظ الطلب ✓')}
function ordSt(id,v){const o=(S.ord||[]).find(z=>z.id==id);if(!o||!ordCan()||!ORDST[v])return;o.st=v;lg('edit','طلب '+o.shop+' ← '+ORDST[v]);save();render()}
function ordDel(id){const o=(S.ord||[]).find(z=>z.id==id);if(!o||!ordCan())return;ask('حذف طلب «'+esc(o.shop)+'» (تسليم '+esc(o.d)+')؟',()=>{o.x=1;lg('cancel','حذف طلب · '+o.shop+' · تسليم '+o.d);if(OD.ed&&OD.ed.id==id)OD.ed=null;save();render();toast('تم حذف الطلب')})}
// «تحويل إلى فاتورة بيع»: يفتح فاتورة بيع جديدة (من المخزون) معبّأة بأصناف الطلب — لا يحفظ شيئاً ولا يغيّر منطق الفاتورة
function ordInv(id){const o=(S.ord||[]).find(z=>z.id==id);if(!o||!ordCan()||!syCan('sls'))return;
 const av={};S.stock.filter(b=>!b.x).forEach(b=>{av[b.item]=rd((av[b.item]||0)+avS(b))});
 const L=[],W=[];(o.L||[]).forEach(l=>{const a=rd(av[l.item]||0),u=l.u?' '+l.u:'';
  if(!(a>0.0001)){W.push(`<b>${esc(l.item)}</b>: غير متوفر في المخزون (المطلوب ${f(l.q)}${esc(u)}) — لم يُضف`);return}
  const q=Math.min(ordQ(l.q),a);if(q<ordQ(l.q))W.push(`<b>${esc(l.item)}</b>: المطلوب ${f(l.q)}${esc(u)} والمتوفر ${f(a)} — أُضيف المتوفر فقط`);
  av[l.item]=rd(a-q);L.push({item:l.item,q:rd(q),bi:0,s:l.p>0?l.p:null,r:null})});
 const run=()=>{SV=Object.assign(svDef(),{shop:o.shop,d:iso(new Date()),open:1,L});svPersist();go('sls');
  mBox(`<b>عُبّئت فاتورة بيع من طلب «${esc(o.shop)}»</b><p class="mut" style="line-height:1.8;margin:6px 0">راجعها ثم اضغط «حفظ وإصدار فاتورة». الكميات بوحدة المخزون، فتأكد أنها نفس وحدة الطلب. لا شيء محجوز حتى تحفظ.</p>${W.length?`<div class="warn" id="oi_w" style="line-height:1.9">${W.join('<br>')}</div>`:''}<button style="width:100%;margin-top:10px" onclick="$('m').style.display='none'">حسناً</button>`)};
 if(SV.L.length||SV.dr)ask('عندك فاتورة بيع قيد الإعداد. استبدالها بأصناف هذا الطلب؟',run);else run()}

/* ===== الحساب والمزامنة مع Supabase (تسجيل دخول + أدوار + قاعدة بيانات) ===== */
const SBC={url:window.__SBURL||'https://obvicsodrphqkvmqamgs.supabase.co',key:'sb_publishable_VvQQXVnEvpzF3fIr8IuTNw_8bazDvrE'};
const SKEY='tj_sess',MKEY='tj_me',BKEY='tj_base',RN={owner:'المالك',dallal:'الموظف',accountant:'المحاسب'};
const cj=o=>o===null||typeof o!='object'?JSON.stringify(o):Array.isArray(o)?'['+o.map(cj).join(',')+']':'{'+Object.keys(o).filter(k=>o[k]!==undefined).sort().map(k=>JSON.stringify(k)+':'+cj(o[k])).join(',')+'}';
const fh=s=>{let h=2166136261;for(let i=0;i<s.length;i++){h^=s.charCodeAt(i);h=Math.imul(h,16777619)}return(h>>>0).toString(36)+s.length.toString(36)};
const ch=o=>fh(cj(o));
const OPT=[['sales','sales'],['stock','stock'],['vouchers','vch'],['expenses','exp'],['damages','dmg'],['journals','jr'],['opening_bals','ob'],['box_transfers','box.tr'],['box_deposits','box.dp'],['box_counts','box.cn'],['orders','ord']];
const oget=p=>p.split('.').reduce((a,k)=>a[k],S),oset=(p,v)=>{const a=p.split('.'),l=a.pop();a.reduce((x,k)=>x[k],S)[l]=v};
const DRK=[['draft','draft'],['dr','dr'],['sd','sd']];
/* ---------- الترقيم الموحّد (v68) ----------
 كل جهاز يحجز من الخادم 10 أرقام لكل نوع ويصرف منها حتى بدون اتصال (الفجوات مقبولة).
 عند نفاد المحجوز بدون اتصال: رقم مؤقت سالب فريد للجهاز يظهر «مؤقت N – غير نهائي»، ولا يُرفع للخادم
 قبل أن يُثبَّت برقم نهائي عبر fix_temp_nos (نفس المؤقت = نفس النهائي دائماً).
 بدون حساب (SY.on=false) أو إذا لم يُشغَّل تحديث قاعدة البيانات v68: الترقيم المحلي القديم كما هو. */
const PKEY='tj_nos',NK=['i','q','s','j','d','p'],NBLK=10;
function poolGet(){let P=null;try{P=JSON.parse(localStorage.getItem(PKEY))}catch(e){}if(!P||typeof P!='object')P={};
 if(!(P.dev>0))P.dev=1+Math.floor(Math.random()*8e10);P.seq=+P.seq||0;
 if(P.org!==SY.org||P.uid!==SY.uid){P.org=SY.org;P.uid=SY.uid;P.p={};P.map={};delete P.v68}
 P.p=P.p||{};P.map=P.map||{};return P}
function poolPut(P){try{localStorage.setItem(PKEY,JSON.stringify(P))}catch(e){}}
const poolLeft=(P,k)=>(P.p[k]||[]).reduce((s,r)=>s+Math.max(0,r[1]-r[0]+1),0);
const syMiss=e=>!!e&&(e.code=='PGRST202'||e.code=='42883'||e.st==404);
function takeNo(k){if(!SY.on||SY.role=='accountant'||SY.nr)return S.n[k]++;
 const P=poolGet(),a=P.p[k]=(P.p[k]||[]).filter(r=>r[0]<=r[1]);let v;
 if(a.length){v=a[0][0]++;S.n[k]=Math.max(S.n[k]||1,v+1)}
 else{if(P.seq>=99999){P.dev=1+Math.floor(Math.random()*8e10);P.seq=0}v=-(P.dev*100000+(++P.seq))}
 poolPut(P);setTimeout(syFill,0);return v}
let FILL=null;
function syFill(){if(!SY.on||SY.role=='accountant'||SY.off||SY.exp||!SY.org)return Promise.resolve();if(FILL)return FILL;
 FILL=Promise.resolve().then(async()=>{try{for(const k of NK){if(poolLeft(poolGet(),k)>=4)continue;let last;
   try{last=+(await sbq('/rest/v1/rpc/reserve_nos',{m:'POST',b:{o:SY.org,k,n:NBLK,fl:Math.max(0,(S.n[k]||1)-1)}}))}
   catch(e){if(syMiss(e)){SY.nr=1;const P=poolGet();P.v68=0;poolPut(P);return}throw e}
   if(!(last>0))continue;const P=poolGet();(P.p[k]=P.p[k]||[]).push([last-NBLK+1,last]);P.v68=1;SY.nr=0;poolPut(P)}}
  catch(e){}}).finally(()=>{FILL=null});return FILL}
// أين قد يوجد رقم مؤقت: [مسار S، الحقل، نوع الترقيم]
const TF=[['sales','inv','i'],['stock','no','d'],['stock','pi','p'],['jr','no','j'],['vch','no',r=>r.k],['vch','si','i'],['vch','inv','i'],['vch','pi','p']];
const TMPF={sales:['inv'],stock:['no','pi'],vouchers:['no','si','inv','pi'],journals:['no']},hasTmp=(t,r)=>!!TMPF[t]&&TMPF[t].some(f=>r[f]<0);
function tmpScan(){const T={};TF.forEach(([p,f,k])=>(oget(p)||[]).forEach(r=>{if(r&&r[f]<0){const kk=typeof k=='function'?k(r):k;(T[kk]=T[kk]||new Set).add(+r[f])}}));return T}
function tmpApply(M){let c=0;const rp=(o,f,k)=>{if(o&&o[f]<0&&M[k]&&M[k][o[f]]!=null){o[f]=M[k][o[f]];c++}};
 TF.forEach(([p,f,k])=>(oget(p)||[]).forEach(r=>rp(r,f,typeof k=='function'?k(r):k)));
 const tx=[];NK.forEach(k=>Object.keys(M[k]||{}).forEach(t=>tx.push([tmpTxt(+t),String(M[k][t])])));
 S.vch.forEach(v=>{if(v&&v.note&&TMPRE.test(v.note))tx.forEach(([a,b])=>{if(v.note.includes(a)){v.note=v.note.split(a).join(b);c++}})});
 if(LI&&LI.inv)LI.inv.forEach(x=>rp(x,'n','i'));if(LS&&LS.pis)LS.pis.forEach(x=>rp(x,'pi','p'));rp(SDN,'n','i');if(PNW&&PNW.lk){rp(PNW.lk,'inv','i');rp(PNW.lk,'si','i');rp(PNW.lk,'pi','p')}
 return c}
async function syFix(){const T=tmpScan(),ks=Object.keys(T);if(!ks.length)return 0;const P=poolGet(),M=P.map,done=[];
 for(const k of ks){M[k]=M[k]||{};const need=[...T[k]].filter(t=>M[k][t]==null).sort((a,b)=>b-a);if(!need.length)continue;
  let res=null;if(!SY.nr){try{res=await sbq('/rest/v1/rpc/fix_temp_nos',{m:'POST',b:{o:SY.org,k,tmps:need,fl:Math.max(0,(S.n[k]||1)-1)}})}
   catch(e){if(e.offline||e.auth||e.exp)throw e;if(syMiss(e)){SY.nr=1;P.v68=0}else continue}}
  if(SY.nr){res={};need.forEach(t=>res[t]=S.n[k]++)}
  need.forEach(t=>{const v=+(res||{})[t];if(v>0){M[k][t]=v;done.push(tmpTxt(t)+' ← '+v)}})}
 poolPut(P);
 // سجل وصل للخادم سابقاً بالرقم المؤقت: الخادم ثبّته بنفسه (fix_temp_nos)، فنعتبر النسخة المثبّتة متزامنة ولا نرسلها كتعديل
 const pre=[];OPT.forEach(([t,p])=>{const B=SY.base[t]||{};(oget(p)||[]).forEach(r=>{if(hasTmp(t,r)&&B[String(r.id)]===ch(r))pre.push([t,r])})});
 const c=tmpApply(M);if(!c)return 0;pre.forEach(([t,r])=>{if(!hasTmp(t,r))SY.base[t][String(r.id)]=ch(r)});syBaseSave();
 if(done.length)lg('edit','تثبيت أرقام مؤقتة: '+done.join('، '));syNums();SY.quiet=1;try{save()}finally{SY.quiet=0}syRender();return c}
function syRender(){const a=document.activeElement,busy=($('m')&&$('m').style.display=='flex')||($('cf')&&$('cf').style.display=='flex')||(a&&/^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName));if(!busy){try{render()}catch(e){}}else toast('تم تثبيت الأرقام المؤقتة بأرقام نهائية')}

let SS=null;try{SS=JSON.parse(localStorage.getItem(SKEY))}catch(e){}
Object.assign(SY,{org:null,role:null,name:'',uid:null,email:'',base:{},ts:{},busy:0,pt:null,off:0,hid:[],need:0,poll:null,rej:[],mem:null,nr:0,sub:null,exp:0,nsub:0,pa:0,subAt:0,subSk:0});

/* ---------- الاتصال ---------- */
let RFP=null;
async function sbRefresh(force){if(!SS)return;if(!force&&SS.exp-Date.now()>60000)return;if(RFP)return RFP;
 RFP=(async()=>{try{const r=await fetch(SBC.url+'/auth/v1/token?grant_type=refresh_token',{method:'POST',headers:{apikey:SBC.key,'Content-Type':'application/json'},body:JSON.stringify({refresh_token:SS.refresh})});
  const j=await r.json();if(!r.ok||!j.access_token)throw{st:r.status};sessSet(j)}catch(e){if(e&&e.st>=400&&e.st<500){SS=null;try{localStorage.removeItem(SKEY)}catch(_){}throw{st:401,msg:'انتهت الجلسة، سجّل دخولك من جديد',auth:1}}throw{offline:true,msg:'لا يوجد اتصال'}}finally{RFP=null}})();return RFP}
function sessSet(j){SS={access:j.access_token,refresh:j.refresh_token,exp:Date.now()+(j.expires_in||3600)*1000,uid:(j.user&&j.user.id)||(SS&&SS.uid),email:(j.user&&j.user.email)||(SS&&SS.email)};try{localStorage.setItem(SKEY,JSON.stringify(SS))}catch(e){}}
async function sbq(path,o){o=o||{};const h=Object.assign({apikey:SBC.key,'Content-Type':'application/json'},o.h||{});
 if(!o.anon&&SS){await sbRefresh();h.Authorization='Bearer '+SS.access}
 let r;try{r=await fetch(SBC.url+path,{method:o.m||'GET',headers:h,body:o.b===undefined?undefined:JSON.stringify(o.b)})}catch(e){throw{offline:true,msg:'لا يوجد اتصال بالإنترنت'}}
 const t=await r.text();let j=null;try{j=t?JSON.parse(t):null}catch(e){j=t}
 if(!r.ok){if(r.status==401&&!o.anon&&!o.retry&&SS){try{await sbRefresh(true)}catch(e){throw e}return sbq(path,Object.assign({},o,{retry:1}))}
  const er={st:r.status,j,msg:(j&&(j.error_description||j.msg||j.message||j.error))||('خطأ '+r.status),code:j&&(j.error_code||j.code)};if(er.code=='TJEXP')er.exp=1;if(er.code=='TJPWD'){er.exp=1;er.pwd=1}throw er}
 if(SY.off){SY.off=0;try{syBar()}catch(e){}}
 return j}
const syErr=e=>{if(!e)return'خطأ';if(e.offline)return'لا يوجد اتصال بالإنترنت';const c=e.code||'',m=String(e.msg||'');
 if(c=='invalid_credentials'||/Invalid login/i.test(m))return'الإيميل أو كلمة المرور غير صحيحة';
 if(c=='user_already_exists'||/already registered/i.test(m))return'هذا الإيميل مسجّل من قبل، سجّل دخولك';
 if(c=='weak_password'||/at least/i.test(m)&&/password/i.test(m))return'كلمة المرور ضعيفة (6 أحرف على الأقل)';
 if(c=='email_not_confirmed')return'أكّد بريدك الإلكتروني من الرسالة المرسلة إليك ثم سجّل دخولك';
 if(c=='over_email_send_rate_limit'||c=='over_request_rate_limit'||e.st==429)return'محاولات كثيرة، انتظر دقيقة وأعد المحاولة';
 if(c=='email_address_invalid'||/invalid.*email/i.test(m))return'الإيميل غير صحيح';
 if(c=='TJEXP')return SUBX;
 if(c=='TJPWD')return'غيّر كلمة المرور المؤقتة أولاً';
 if(c=='same_password')return'اختر كلمة مرور مختلفة عن السابقة';
 if(c=='42501'||e.st==403)return'لا تملك صلاحية هذه العملية';
 return m};

/* ---------- شاشات الدخول ---------- */
const auEl=()=>{let e=$('au');if(!e){e=document.createElement('div');e.id='au';document.body.appendChild(e)}return e};
const auShow=h=>{const e=auEl();e.innerHTML='<div class="auc">'+h+CPR+'</div>';e.style.display='flex'};
const auHide=()=>{const e=$('au');if(e)e.style.display='none'};
const auBrand='<div style="text-align:center;margin-bottom:10px"><div style="font-size:26px;font-weight:800">التاجر الحر</div><div class="mut" style="font-size:13px">عين للبرمجيات</div></div>';
const auErr=m=>{const e=$('aue');if(e){e.textContent=m||'';e.style.display=m?'block':'none'}};
function auLogin(mode,msg){mode=mode||'in';const su=mode=='up';
 auShow(`${auBrand}<div class="card" style="text-align:right"><div class="row" style="gap:6px;margin-bottom:8px"><button class="${su?'alt':''}" onclick="auLogin('in')">دخول</button><button class="${su?'':'alt'}" onclick="auLogin('up')">حساب جديد</button></div>
 ${msg?`<div class="warn" style="margin:6px 0">${esc(msg)}</div>`:''}
 <label>الإيميل</label><input id="au_e" type="email" inputmode="email" autocomplete="username" dir="ltr" style="text-align:left" value="${esc(localStorage.getItem('tj_em')||'')}">
 <label>كلمة المرور${su?' (6 أحرف على الأقل)':''}</label>${pwIn('au_p',`autocomplete="${su?'new-password':'current-password'}" dir="ltr" style="text-align:left" onkeydown="if(event.key=='Enter')auGo('${mode}')"`)}
 <div id="aue" class="neg" style="display:none;margin:8px 0;font-size:14px"></div>
 <button style="width:100%;margin-top:10px" id="au_b" onclick="auGo('${mode}')">${su?'إنشاء الحساب':'دخول'}</button>
 ${su?'<small class="mut" style="display:block;margin-top:8px;line-height:1.7">إذا كنت موظفاً أو محاسباً: اطلب من المالك إضافتك من «المستخدمون»، وسيعطيك كلمة مرور مؤقتة تدخل بها.</small>':''}</div>`)}
async function auGo(mode){const em=($('au_e').value||'').trim(),pw=$('au_p').value||'';if(!em||!pw)return auErr('اكتب الإيميل وكلمة المرور');
 const b=$('au_b');b.disabled=true;b.textContent='...';auErr('');
 try{const j=await sbq(mode=='up'?'/auth/v1/signup':'/auth/v1/token?grant_type=password',{m:'POST',anon:1,b:{email:em,password:pw}});
  try{localStorage.setItem('tj_em',em)}catch(e){}
  if(!j||!j.access_token){b.disabled=false;b.textContent='إنشاء الحساب';return auLogin('in','تم إنشاء الحساب. أكّد بريدك من الرسالة المرسلة إليك ثم سجّل دخولك.')}
  sessSet(j);await syAfterLogin(1)}
 catch(e){b.disabled=false;b.textContent=mode=='up'?'إنشاء الحساب':'دخول';auErr(syErr(e))}}
function auNoOrg(){auShow(`${auBrand}<div class="card" style="text-align:right"><b>حسابك غير مرتبط بمنشأة</b>
 <p class="mut" style="line-height:1.8">إذا كنت موظفاً أو محاسباً: أرسل هذا الإيميل للمالك ليضيفك من «المستخدمون»، ثم اقبل الدعوة هنا:</p><div class="warn" dir="ltr" style="text-align:center;font-weight:700">${esc(SS.email||'')}</div>
 ${(SY.inv||[]).length?`<button style="width:100%;margin-bottom:8px" onclick="SY.invLater=0;auInv()">الدعوات (${SY.inv.length})</button>`:''}<button class="alt" style="width:100%" onclick="SY.invLater=0;syBoot()">تحديث بعد إضافتي</button>
 <hr style="border:0;border-top:1px solid var(--bd);margin:14px 0"><b>أنا المالك وأريد إنشاء منشأتي</b>
 <label>اسم المنشأة</label><input id="og_n" placeholder="مثال: مؤسسة النور للخضار"><label>اسمك</label><input id="og_w" placeholder="مثال: غيث">
 <label>كود الاشتراك</label><input id="og_c" dir="ltr" style="text-align:left" placeholder="TJ-XXXX-XXXX-XXXX" autocomplete="off" autocapitalize="characters" spellcheck="false">
 <small class="mut" style="display:block;line-height:1.7;margin-top:4px">للحصول على كود (تجريبي 7 أيام، أو 3 شهور، أو سنة) تواصل مع <a href="https://wa.me/966508436562" target="_blank" rel="noopener">عين للبرمجيات</a>.</small>
 <div id="aue" class="neg" style="display:none;margin:8px 0;font-size:14px"></div>
 <button style="width:100%" id="og_b" onclick="auMkOrg()">إنشاء المنشأة</button>
 <button class="alt" style="width:100%;margin-top:8px" onclick="syOut(1)">تسجيل الخروج</button></div>`)}
async function auMkOrg(){const n=$('og_n').value.trim(),w=$('og_w').value.trim(),c=(($('og_c')||{}).value||'').trim();if(!n||!w)return auErr('اكتب اسم المنشأة واسمك');const b=$('og_b');b.disabled=true;
 try{try{await sbq('/rest/v1/rpc/create_org',{m:'POST',b:{nm:n,who:w,code:c||null}})}
  catch(e){if(!syMiss(e))throw e;await sbq('/rest/v1/rpc/create_org',{m:'POST',b:{nm:n,who:w}})}// خادم بدون تحديث v69: التسجيل القديم بلا كود
  await syAfterLogin()}catch(e){b.disabled=false;auErr(syErr(e))}}

/* ---------- بعد الدخول ---------- */
async function syBoot(){if(!SS)return auLogin('in');auShow(auBrand+'<div class="card" style="text-align:center">جاري التحميل...</div>');
 try{await syAfterLogin()}catch(e){if(e&&e.auth)auLogin('in',e.msg);else syFail(e)}}
// v70: قائمة منشآت المستخدم (my_orgs) بدل أول عضوية، ثم كلمة المرور المؤقتة، ثم الدعوات، ثم «أي منشأة تفتح؟»
const ORGK='tj_org';
const orgGet=()=>{try{const x=JSON.parse(localStorage.getItem(ORGK));return x&&x.uid==SS.uid?x.org:null}catch(e){return null}};
async function syAfterLogin(pick){let L=null;SY.uid=SS.uid;SY.email=SS.email;
 try{try{L=await sbq('/rest/v1/rpc/my_orgs',{m:'POST',b:{}});SY.v70=1}
  catch(e){if(!syMiss(e))throw e;SY.v70=0;L=await sbq('/rest/v1/members?select=org_id,role,display_name&user_id=eq.'+SS.uid)}}// خادم بدون تحديث v70
 catch(e){if(e.offline){try{const m=JSON.parse(localStorage.getItem(MKEY));if(m&&m.uid==SS.uid){return syOfflineStart(m)}}catch(_){}throw e}throw e}
 L=L||[];SY.orgs=L;SY.inv=[];
 if(SY.v70){if(await sbq('/rest/v1/rpc/my_pw_temp',{m:'POST',b:{}})===true)return auPw(1);
  SY.inv=await sbq('/rest/v1/rpc/my_invites',{m:'POST',b:{}})||[];
  if(SY.inv.length&&!SY.invLater)return auInv()}
 if(!L.length)return auNoOrg();
 let me=L.length==1?L[0]:null;
 if(!me){const k=orgGet();if(!pick&&k)me=L.find(x=>x.org_id==k);if(!me)return auOrgs()}
 return syOpenOrg(me)}
/* v71: عزل بيانات المنشآت على نفس الجهاز — عند فتح منشأة غير المربوطة بها البيانات المحلية (S._org):
   تُحفظ نسخة معزولة كاملة للسابقة (البيانات + بصمات المزامنة + السجل المحلي) باسمها، وتُمسح الحالة،
   ثم تُستعاد النسخة المعزولة للجديدة إن وُجدت (فتُرفع عملياتها المعلّقة لمنشأتها هي) أو يُحمَّل كل شيء من الخادم. */
const ISO='hisbat_org_',ISOB='tj_base_org_',ISOL='hisbat_log_org_';
const isoKeys=()=>{const a=[];try{for(let i=0;i<localStorage.length;i++){const k=localStorage.key(i);if(k&&(k.startsWith(ISO)||k.startsWith(ISOB)||k.startsWith(ISOL)))a.push(k)}}catch(e){}return a};
function isoPend(o){try{const x=JSON.parse(localStorage.getItem(ISO+o)),b=(JSON.parse(localStorage.getItem(ISOB+o))||{}).b||{};if(!x)return 0;const sv=S;let n=0;S=x;try{OPT.forEach(([t,p])=>(oget(p)||[]).forEach(r=>{if(ch(r)!==(b[t]||{})[String(r.id)])n++}))}finally{S=sv}return n}catch(e){return 0}}
function orgIso(nw){const old=S&&S._org;if(!old||old===nw)return;
 let bs=null;try{const x=JSON.parse(localStorage.getItem(BKEY));if(x&&x.org==old)bs=x}catch(e){}
 try{localStorage.setItem(ISO+old,JSON.stringify(S));if(bs)localStorage.setItem(ISOB+old,JSON.stringify(bs));localStorage.setItem(ISOL+old,JSON.stringify(LOGS))}
 catch(e){const er=new Error('تعذر حفظ نسخة بيانات المنشأة السابقة على هذا الجهاز (المساحة ممتلئة). لم يُمسح شيء.');er.iso=1;er.msg=er.message;throw er}
 let nx=null,nb=null,nl=null;try{nx=JSON.parse(localStorage.getItem(ISO+nw));nb=localStorage.getItem(ISOB+nw);nl=JSON.parse(localStorage.getItem(ISOL+nw))}catch(e){}
 try{localStorage.removeItem(BKEY)}catch(e){}
 if(nx&&nx.items&&nx._org===nw){S=nx;if(nb)try{localStorage.setItem(BKEY,nb)}catch(e){}}
 else S={items:DEF.split('،').map(n=>({n,p:1,b:''})),sales:[]};
 LOGS=Array.isArray(nl)?nl:[];if(!LOGS.length)lgAdd('other','فتح منشأة على هذا الجهاز'+(SY.orgName?' · '+SY.orgName:''));
 [ISO,ISOB,ISOL].forEach(k=>{try{localStorage.removeItem(k+nw)}catch(e){}});
 S._rev=revNow();norm();SV=Object.assign(svDef(),S.sv||{});OD={d:'',st:'all',ed:null};LI=null;LS=null;sel=null;SY.quiet=1;try{save()}finally{SY.quiet=0}lgSave()}
async function syOpenOrg(me){
 SY.orgName=me.name||'';orgIso(me.org_id);
 SY.org=me.org_id;SY.role=me.role;SY.name=me.display_name||'';SY.orgName=me.name||'';SY.founder=!!me.founder;
 try{localStorage.setItem(MKEY,JSON.stringify({uid:SY.uid,org:SY.org,role:SY.role,name:SY.name,email:SY.email}));localStorage.setItem(ORGK,JSON.stringify({uid:SY.uid,org:SY.org}))}catch(e){}
 subLoad();await Promise.all([syMySub(),syPltChk()]);
 await syPrepare()}
const RNA={owner:'مالك',dallal:'موظف',accountant:'محاسب'};
function auOrgs(){const L=SY.orgs||[];
 auShow(`${auBrand}<div class="card" style="text-align:right"><b>أي منشأة تفتح؟</b><p class="mut" style="margin:6px 0">حسابك عضو في أكثر من منشأة.</p>
 ${L.map((o,i)=>`<button class="alt" style="width:100%;margin-top:8px;text-align:right" onclick="auPick(${i})"><b>${esc(o.name||'—')}</b> <small class="mut">· ${RNA[o.role]||''}</small></button>`).join('')}
 ${(SY.inv||[]).length?`<button class="alt" style="width:100%;margin-top:14px" onclick="SY.invLater=0;auInv()">الدعوات (${SY.inv.length})</button>`:''}
 <button class="alt" style="width:100%;margin-top:14px" onclick="syOut(1)">تسجيل الخروج</button></div>`)}
async function auPick(i){const o=(SY.orgs||[])[i];if(!o)return;auShow(auBrand+'<div class="card" style="text-align:center">جاري التحميل...</div>');
 try{await syOpenOrg(o)}catch(e){if(e&&e.auth)auLogin('in',e.msg);else syFail(e)}}
// تبديل المنشأة من قائمة الحساب: لا يُسمح والعمليات غير مرفوعة (لا تختلط بيانات منشأتين)
function syOrgSwitch(){$('m').style.display='none';if(SY.off)return toast('لا يوجد اتصال بالإنترنت');const d=syPend();
 if(d)return toast('فيه '+d+' عملية لم تُرفع بعد، انتظر رفعها ثم بدّل المنشأة');
 clearInterval(SY.poll);SY.on=false;auShow(auBrand+'<div class="card" style="text-align:center">جاري التحميل...</div>');syAfterLogin(1).catch(e=>{if(e&&e.auth)auLogin('in',e.msg);else syFail(e)})}
// الدعوات: «منشأة كذا تدعوك كموظف: قبول / رفض»
function auInv(){const L=SY.inv||[];
 auShow(`${auBrand}<div class="card" style="text-align:right"><b>دعوات الانضمام</b>
 ${L.map((v,i)=>`<div class="li" style="align-items:center;flex-wrap:wrap;gap:6px"><div style="flex:1;min-width:180px">منشأة <b>${esc(v.org_name||'—')}</b> تدعوك ك${esc(RNA[v.role]||'')}<small class="mut" style="display:block">من: ${esc(v.inviter||'—')}${v.display_name?' · باسم '+esc(v.display_name):''}</small></div><span style="display:flex;gap:6px"><button class="sm" onclick="auInvAns(${i},true)">قبول</button><button class="sm alt" onclick="auInvAns(${i},false)">رفض</button></span></div>`).join('')}
 <div id="aue" class="neg" style="display:none;margin:8px 0;font-size:14px"></div>
 <button class="alt" style="width:100%;margin-top:12px" onclick="SY.invLater=1;syBoot()">لاحقاً</button>
 <button class="alt" style="width:100%;margin-top:8px" onclick="syOut(1)">تسجيل الخروج</button></div>`)}
async function auInvAns(i,ok){const v=(SY.inv||[])[i];if(!v)return;
 const go1=async()=>{try{await sbq('/rest/v1/rpc/answer_invite',{m:'POST',b:{i:v.id,ok}});toast(ok?'تم قبول الدعوة ✓':'تم رفض الدعوة');
   if(ok)try{localStorage.removeItem(ORGK)}catch(e){}
   await syAfterLogin(ok?1:0)}catch(e){if(e&&e.auth)auLogin('in',e.msg);else auErr(syErr(e))}};
 if(ok)go1();else ask('رفض دعوة «'+esc(v.org_name||'')+'»؟',go1)}
// كلمة المرور: إجبارية بعد كلمة مؤقتة من المالك (forced) أو اختيارية من قائمة الحساب
const pwBad=p=>p.length<8||!/[0-9٠-٩]/.test(p)||!/[^0-9٠-٩\s]/.test(p);
function pwForm(forced){return`<b>${forced?'غيّر كلمة المرور المؤقتة':'تغيير كلمة المرور'}</b>${forced?'<p class="mut" style="line-height:1.8;margin:6px 0">أعطاك المالك كلمة مرور مؤقتة. اختر كلمة مرور جديدة خاصة بك قبل المتابعة.</p>':''}
 <label>كلمة المرور الجديدة (8 أحرف على الأقل، فيها أرقام وحروف)</label>${pwIn('pw_1','autocomplete="new-password" dir="ltr" style="text-align:left"')}
 <label>أعد كتابتها</label>${pwIn('pw_2',`autocomplete="new-password" dir="ltr" style="text-align:left" onkeydown="if(event.key=='Enter')auPwGo(${forced?1:0})"`)}
 <div id="aue" class="neg" style="display:none;margin:8px 0;font-size:14px"></div>
 <button style="width:100%;margin-top:10px" id="pw_b" onclick="auPwGo(${forced?1:0})">حفظ كلمة المرور</button>`}
function auPw(forced){SY.on=false;clearInterval(SY.poll);$('m').style.display='none';auShow(`${auBrand}<div class="card" style="text-align:right">${pwForm(1)}<button class="alt" style="width:100%;margin-top:8px" onclick="syOut(1)">تسجيل الخروج</button></div>`)}
function pwForce(){if(SY.pwf)return;SY.pwf=1;toast('غيّر كلمة المرور المؤقتة أولاً، وعملياتك محفوظة على الجهاز');auPw(1)}
function pwOpen(){$('m').style.display='none';mBox(pwForm(0)+'<button class="alt" style="width:100%;margin-top:8px" onclick="$(\'m\').style.display=\'none\'">إلغاء</button>')}
async function auPwGo(forced){const a=$('pw_1').value,b2=$('pw_2').value;auErr('');
 if(pwBad(a))return auErr('كلمة المرور: 8 أحرف على الأقل وفيها أرقام وحروف');if(a!==b2)return auErr('كلمتا المرور غير متطابقتين');
 const b=$('pw_b');b.disabled=true;
 try{await sbq('/auth/v1/user',{m:'PUT',b:{password:a}});
  try{await sbq('/rest/v1/rpc/pw_changed',{m:'POST',b:{}})}catch(e){if(!syMiss(e))throw e}
  toast('تم تغيير كلمة المرور ✓');SY.pwf=0;
  if(forced){auShow(auBrand+'<div class="card" style="text-align:center">جاري التحميل...</div>');await syAfterLogin()}else $('m').style.display='none'}
 catch(e){b.disabled=false;if(e&&e.auth)return auLogin('in',e.msg);auErr(syErr(e))}}
function syOfflineStart(m){SY.org=m.org;SY.role=m.role;SY.name=m.name;SY.uid=m.uid;SY.email=m.email;SY.off=1;SY.nr=poolGet().v68===0?1:0;subLoad();syLoadBase();syRole();SY.on=true;auHide();syTimer();go('home',1);setTimeout(syMark,400);toast('تعمل بدون اتصال، ستُرفع عملياتك عند عودة الإنترنت')}

/* ---------- نسخة الخادم ---------- */
async function syFetchAll(tbl,sel,extra){const out=[];for(let o=0;;o+=1000){let j;try{j=await sbq(`/rest/v1/${tbl}?select=${sel}&org_id=eq.${SY.org}${extra||''}&order=created_at.asc,id.asc`,{h:{Range:`${o}-${o+999}`,'Range-Unit':'items'}})}catch(e){if(e.st==416)break;throw e}out.push(...j);if(j.length<1000)break}return out}
// v71: خادم بلا جدول orders (لم يُشغَّل patch v71) → الطلبات تبقى على الجهاز فقط ولا تُرفع ولا يُرجَع شيء منها
const ordMiss=e=>!!e&&(e.code=='PGRST205'||e.code=='42P01'||(e.st==404&&!e.code));
function ordOff(){SY.nord=1;const i=OPT.findIndex(([t])=>t=='orders');if(i>=0)OPT.splice(i,1)}
async function syFetchSnap(){const ops={},run=[];OPT.forEach(([t])=>run.push(syFetchAll(t,'app_id,rec,created_at,updated_at').catch(e=>{if(t=='orders'&&ordMiss(e)){ordOff();return null}throw e}).then(r=>{if(r)ops[t]=r})));
 const q=p=>sbq(p+(p.includes('?')?'&':'?')+'org_id=eq.'+SY.org);
 const [pa,pi,se,dr]=await Promise.all([syFetchAll('parties','kind,name,rec'),q('/rest/v1/pins?select=month,rec'),q('/rest/v1/org_settings?select=data'),sbq(`/rest/v1/drafts?select=kind,rec&org_id=eq.${SY.org}&user_id=eq.${SY.uid}`)].concat([Promise.all(run)]));
 return{ops,parties:pa,pins:pi,settings:(se[0]&&se[0].data)||{},drafts:dr}}
const idv=r=>{const n=+r.id;return isNaN(n)?Infinity:n},sortIds=a=>a.map((r,i)=>[r,i]).sort((x,y)=>idv(x[0])-idv(y[0])||x[1]-y[1]).map(x=>x[0]);
const syCfg=()=>({me:S.me,bo:{oc:S.box.oc,ob:S.box.ob,od:S.box.od},obd:S.obd,sp:S.sp,logKeep:S.logKeep,yc:S.yc,nl:S.nl});
function syHas(){return OPT.some(([t,p])=>(oget(p)||[]).length)}
function syPartList(){const L=[];[['shop',S.shops],['off',S.offs],['cus',S.cus]].forEach(([k,a])=>(a||[]).forEach(n=>L.push({kind:k,name:n,rec:{}})));(S.items||[]).forEach((it,i)=>L.push({kind:'item',name:it.n,rec:Object.assign({},it,{o:i})}));return L}
function syApply(srv,keep){const B=SY.base;
 OPT.forEach(([t,p])=>{const loc=new Map((oget(p)||[]).map(r=>[String(r.id),r])),arr=[],bs={};
  srv.ops[t].forEach(x=>{const k=x.app_id,l=loc.get(k);bs[k]=ch(x.rec);
   if(keep&&l&&ch(l)!=((B[t]||{})[k]))arr.push(l);else arr.push(x.rec);SY.ts[t]=syMax(SY.ts[t],x.updated_at||x.created_at)});
  if(keep)loc.forEach((l,k)=>{if(!(k in bs))arr.push(l)});
  oset(p,sortIds(arr));B[t]=Object.assign({},bs)});
 // القوائم
 const pb={},names={shop:[],off:[],cus:[]},items=[];srv.parties.forEach(x=>{pb[x.kind+'|'+x.name]=ch(x.rec);if(x.kind=='item')items.push(x.rec);else names[x.kind].push(x.name)});
 items.sort((a,b)=>(a.o||0)-(b.o||0));
 if(keep||(!srv.parties.length&&SY.role=='owner')){const lp=syPartList();lp.forEach(x=>{const k=x.kind+'|'+x.name;if(!(k in pb)){if(x.kind=='item')items.push(x.rec);else names[x.kind].push(x.name)}})}
 S.shops=names.shop;S.offs=names.off;S.cus=names.cus;S.items=items.map(r=>{const o=Object.assign({},r);delete o.o;return o});B.parties=pb;
 // الأشهر المقفلة
 const pn={};srv.pins.forEach(x=>pn[x.month]=ch(x.rec));S.pins=srv.pins.map(x=>x.rec);B.pins=pn;
 // الإعدادات
 const d=srv.settings||{};if(d.me)S.me=d.me;if(d.bo){S.box.oc=d.bo.oc||0;S.box.ob=d.bo.ob||0;S.box.od=d.bo.od||''}['obd','sp','logKeep','yc','nl'].forEach(k=>{if(d[k]!==undefined)S[k]=d[k]});B.cfg=ch(d&&Object.keys(d).length?syCfgOf(d):syCfg());
 // المسودات
 B.drafts={};DRK.forEach(([k,f])=>{const x=srv.drafts.find(r=>r.kind==k);if(x){S[f]=x.rec;B.drafts[k]=ch(x.rec)}});
 syNums();S._org=SY.org;SY.quiet=1;try{norm();save()}finally{SY.quiet=0}syBaseSave()}
const syCfgOf=d=>({me:d.me,bo:d.bo,obd:d.obd,sp:d.sp,logKeep:d.logKeep,yc:d.yc,nl:d.nl});
const syMax=(a,b)=>!a||(b&&b>a)?b:a;
function syNums(){const mx=(a,f)=>a.reduce((m,r)=>Math.max(m,+f(r)||0),0);S.n=S.n||{i:1,q:1,s:1};
 S.n.i=Math.max(S.n.i||1,mx(S.sales,r=>r.inv)+1);S.n.q=Math.max(S.n.q||1,mx(S.vch.filter(v=>v.k=='q'),v=>v.no)+1);S.n.s=Math.max(S.n.s||1,mx(S.vch.filter(v=>v.k=='s'),v=>v.no)+1);
 S.n.j=Math.max(S.n.j||1,mx(S.jr,j=>j.no)+1);S.n.d=Math.max(S.n.d||1,mx(S.stock,b=>b.no)+1);S.n.p=Math.max(S.n.p||1,mx(S.stock,b=>b.pi)+1)}
function syBaseSave(){try{localStorage.setItem(BKEY,JSON.stringify({org:SY.org,uid:SY.uid,b:SY.base,ts:SY.ts}))}catch(e){}}
function syLoadBase(){try{const x=JSON.parse(localStorage.getItem(BKEY));if(x&&x.org==SY.org&&x.uid==SY.uid){SY.base=x.b||{};SY.ts=x.ts||{}}}catch(e){}OPT.forEach(([t])=>{SY.base[t]=SY.base[t]||{}})}

/* ---------- التحضير بعد الدخول ---------- */
const syFp=()=>{try{const z='9999-12-31',r=raData('0',z);return{نقد:bxBal('cash'),بنك:bxBal('bank'),عملاء:r.ct,موردون:r.ot,مخزون:r.sv,عهد:r.cut,صافي_الربح:r.net,المركز:r.pos,فواتير:S.sales.length,سندات:S.vch.length,مخزون_دفعات:S.stock.length,مصاريف:S.exp.length,قيود:S.jr.length}}catch(e){return{}}};
function syFail(e){auShow(`${auBrand}<div class="card" style="text-align:right"><b class="neg">تعذر تحميل البيانات</b><p class="mut">${esc(syErr(e))}</p><button style="width:100%" onclick="syBoot()">إعادة المحاولة</button><button class="alt" style="width:100%;margin-top:8px" onclick="syOut(1)">تسجيل الخروج</button></div>`)}
async function syPrepare(){try{await syPrepare0()}catch(e){if(e&&e.auth)auLogin('in',e.msg);else syFail(e)}}
async function syPrepare0(){auShow(auBrand+'<div class="card" style="text-align:center">جاري تحميل بياناتك...</div>');
 const srv=await syFetchSnap(),srvEmpty=!OPT.some(([t])=>srv.ops[t].length)&&!srv.parties.length;
 const linked=S._org===SY.org,has=syHas();
 SY.base={};OPT.forEach(([t])=>SY.base[t]={});SY.ts={};
 if(linked){syLoadBase();syApply(srv,true)}
 else if(has&&srvEmpty&&SY.role=='owner'&&!S._org){return auUpload()}
 else{if(has){try{localStorage.setItem(S._org?'hisbat_legacy_org_'+S._org:'hisbat_legacy_'+Date.now(),JSON.stringify(S))}catch(e){}}syApply(srv,false)}
 syGo()}
function syGo(){syRole();SY.on=true;SY.off=0;auHide();syTimer();go('home',1);syBar();toast('مرحباً '+(SY.name||''));setTimeout(()=>{try{pendAlert()}catch(e){}},900);setTimeout(syMark,400);setTimeout(syFill,600)}
function auUpload(){const c=(p)=>(oget(p)||[]).length;
 auShow(`${auBrand}<div class="card" style="text-align:right"><b>رفع بياناتك الحالية إلى حسابك</b>
 <p class="mut" style="line-height:1.8">وجدنا بيانات على هذا الجهاز: ${c('sales')} سطر بيع، ${c('vch')} سند، ${c('stock')} دفعة مخزون، ${c('exp')} مصروف، ${c('jr')} قيد. سنرفعها إلى قاعدة البيانات، ثم نقارن الأرصدة قبل وبعد للتأكد أنها تطابقت. نسخة من بياناتك الحالية تبقى محفوظة على الجهاز.</p>
 <div id="up_s" class="mut" style="margin:8px 0"></div><button style="width:100%" id="up_b" onclick="syUpload()">رفع البيانات الآن</button>
 <button class="alt" style="width:100%;margin-top:8px" onclick="syUpSkip()">بدء حساب فارغ بدون رفع</button></div>`)}
async function syUpSkip(){try{localStorage.setItem('hisbat_legacy_'+Date.now(),JSON.stringify(S))}catch(e){}const srv=await syFetchSnap();SY.base={};OPT.forEach(([t])=>SY.base[t]={});syApply(srv,false);syGo()}
async function syUpload(){const b=$('up_b'),st=$('up_s');b.disabled=true;
 try{try{localStorage.setItem('hisbat_legacy_'+Date.now(),JSON.stringify(S))}catch(e){}
  const before=syFp();st.textContent='جاري الرفع...';SY.base={};OPT.forEach(([t])=>SY.base[t]={});SY.on=true;SY.role='owner';SY.org=SY.org;S._org=SY.org;
  const bad=await syPush(1,n=>{st.textContent='جاري الرفع... '+n});if(bad&&bad.length)throw{msg:'تعذر رفع '+bad.length+' سجل، لم يُغيَّر شي. صوّر الشاشة وأرسلها للدعم.'};
  st.textContent='جاري التحقق من تطابق الأرصدة...';const srv=await syFetchSnap();SY.base={};OPT.forEach(([t])=>SY.base[t]={});syApply(srv,false);const after=syFp();
  const rows=Object.keys(before).map(k=>{const ok=Math.abs((before[k]||0)-(after[k]||0))<0.005;return`<tr><td>${k.replace(/_/g,' ')}</td><td>${f(before[k])}</td><td>${f(after[k])}</td><td>${ok?'✓':'✗'}</td></tr>`}).join(''),all=Object.keys(before).every(k=>Math.abs((before[k]||0)-(after[k]||0))<0.005);
  auShow(`${auBrand}<div class="card" style="text-align:right"><b class="${all?'pos':'neg'}">${all?'تم الرفع والأرصدة متطابقة ✓':'تم الرفع لكن فيه فروقات ✗'}</b><div class="wrap"><table style="width:100%;font-size:13px"><tr><th>البند</th><th>قبل</th><th>بعد</th><th></th></tr>${rows}</table></div><button style="width:100%;margin-top:10px" onclick="syGo()">متابعة</button></div>`)}
 catch(e){SY.on=false;b.disabled=false;st.innerHTML='<span class="neg">'+esc(syErr(e))+'</span>'}}

/* ---------- الدفع (الإرسال إلى الخادم) ---------- */
async function syPush(all,prog){if(!SY.on&&!all)return[];if(S._org&&S._org!==SY.org)return[];/* v71: لا تُرفع بيانات منشأة لغير منشأتها */if(SY.role=='accountant')return[];if(SY.exp&&!all)return[];if(SY.busy){SY.need=1;return[]}SY.busy=1;const rej=[];let n=0;
 try{
  let fx=0;OPT.forEach(([t,p])=>(oget(p)||[]).forEach(r=>{if(r&&r.id==null){r.id=uid();fx++}}));if(fx){SY.quiet=1;try{save()}finally{SY.quiet=0}}
  await syFix();
  for(const [t,p] of OPT){const B=SY.base[t]=SY.base[t]||{},chg=[];(oget(p)||[]).forEach(r=>{if(hasTmp(t,r))return;const k=String(r.id),h=ch(r);if(B[k]!==h)chg.push({k,h,r})});
   for(let i=0;i<chg.length;i+=60){const b=chg.slice(i,i+60);
    try{await sbq(`/rest/v1/${t}?on_conflict=org_id,app_id`,{m:'POST',h:{Prefer:'resolution=merge-duplicates,return=minimal'},b:b.map(x=>({org_id:SY.org,app_id:x.k,rec:x.r}))});b.forEach(x=>B[x.k]=x.h)}
    catch(e){if(e.offline||e.exp)throw e;if(e.auth)throw e;if(t=='orders'&&ordMiss(e)){ordOff();break}for(const x of b){try{await sbq(`/rest/v1/${t}?on_conflict=org_id,app_id`,{m:'POST',h:{Prefer:'resolution=merge-duplicates,return=minimal'},b:[{org_id:SY.org,app_id:x.k,rec:x.r}]});B[x.k]=x.h}catch(e2){if(e2.offline||e2.exp)throw e2;rej.push({t,k:x.k,e:e2})}}}
    n+=b.length;if(prog)prog(n)}}
  // القوائم
  const PB=SY.base.parties=SY.base.parties||{},cur=syPartList(),seen={},pch=[];
  cur.forEach(x=>{const k=x.kind+'|'+x.name,h=ch(x.rec);seen[k]=1;if(PB[k]!==h)pch.push({k,h,x})});
  const pfer={Prefer:(SY.role=='owner'?'resolution=merge-duplicates':'resolution=ignore-duplicates')+',return=minimal'};
  for(let i=0;i<pch.length;i+=100){const b=pch.slice(i,i+100),row=z=>({org_id:SY.org,kind:z.x.kind,name:z.x.name,rec:z.x.rec});
   try{await sbq('/rest/v1/parties?on_conflict=org_id,kind,name',{m:'POST',h:pfer,b:b.map(row)});b.forEach(z=>PB[z.k]=z.h)}
   catch(e){if(e.offline||e.auth||e.exp)throw e;for(const z of b){try{await sbq('/rest/v1/parties?on_conflict=org_id,kind,name',{m:'POST',h:pfer,b:[row(z)]});PB[z.k]=z.h}catch(e2){if(e2.offline||e2.exp)throw e2;PB[z.k]=z.h;rej.push({t:'parties',k:z.k,e:e2})}}}}
  if(SY.role=='owner'){for(const k of Object.keys(PB)){if(seen[k])continue;const[kind,...nm]=k.split('|'),name=nm.join('|');try{await sbq(`/rest/v1/parties?org_id=eq.${SY.org}&kind=eq.${kind}&name=eq.${encodeURIComponent(name)}`,{m:'DELETE'});delete PB[k]}catch(e){if(e.offline||e.exp)throw e;rej.push({t:'parties',k,e})}}}
  if(SY.role=='owner'){
   const PN=SY.base.pins=SY.base.pins||{},cp={};(S.pins||[]).forEach(r=>cp[r.m]=r);
   for(const m of Object.keys(cp)){const h=ch(cp[m]);if(PN[m]===h)continue;try{await sbq('/rest/v1/pins?on_conflict=org_id,month',{m:'POST',h:{Prefer:'resolution=ignore-duplicates,return=minimal'},b:[{org_id:SY.org,month:m,rec:cp[m]}]});PN[m]=h}catch(e){if(e.offline||e.exp)throw e;PN[m]=h;rej.push({t:'pins',k:m,e})}}
   for(const m of Object.keys(PN)){if(cp[m])continue;try{await sbq(`/rest/v1/pins?org_id=eq.${SY.org}&month=eq.${m}`,{m:'DELETE'});delete PN[m]}catch(e){if(e.offline||e.exp)throw e;rej.push({t:'pins',k:m,e})}}
   const cg=syCfg(),hc=ch(cg);if(SY.base.cfg!==hc){try{await sbq(`/rest/v1/org_settings?org_id=eq.${SY.org}`,{m:'PATCH',h:{Prefer:'return=minimal'},b:{data:cg}});SY.base.cfg=hc}catch(e){if(e.offline||e.exp)throw e;SY.base.cfg=hc;rej.push({t:'org_settings',k:'cfg',e})}}}
  // المسودات
  const DB=SY.base.drafts=SY.base.drafts||{};
  for(const [k,fl] of DRK){const v=S[fl];if(v===undefined)continue;const h=ch(v);if(DB[k]===h)continue;
   try{await sbq('/rest/v1/drafts?on_conflict=org_id,user_id,kind',{m:'POST',h:{Prefer:'resolution=merge-duplicates,return=minimal'},b:[{org_id:SY.org,user_id:SY.uid,kind:k,rec:v,updated_at:new Date().toISOString()}]});DB[k]=h}catch(e){if(e.offline||e.exp)throw e;DB[k]=h;rej.push({t:'drafts',k,e})}}
  syBaseSave();syBar()
 }catch(e){if(e.offline){SY.off=1;syBar()}else if(e.auth){auLogin('in',e.msg)}else if(e.pwd){pwForce()}else if(e.exp){subExp()}else{toast(syErr(e))}return rej}
 finally{SY.busy=0;if(SY.need){SY.need=0;syMark()}}
 if(!SY.off)setTimeout(syFill,0);
 if(rej.length&&!all){SY.rej=rej;await syRevert(rej)}
 return rej}
async function syRevert(rej){const forb=rej.some(r=>r.e&&(r.e.st==403||r.e.code=='42501'));
 toast(forb?'لا تملك صلاحية هذا التعديل (الموظف يعدّل عمليته هو في نفس اليوم فقط)':'تعذر حفظ بعض التغييرات: '+syErr(rej[0].e));
 try{for(const x of rej){const op=OPT.find(o=>o[0]==x.t);
   if(!op)continue;
   const p=op[1],arr=oget(p),i=arr.findIndex(r=>String(r.id)==x.k),B=SY.base[x.t];
   const rows=await sbq(`/rest/v1/${x.t}?select=rec&org_id=eq.${SY.org}&app_id=eq.${encodeURIComponent(x.k)}`);
   if(rows&&rows[0]){if(i>=0)arr[i]=rows[0].rec;else arr.push(rows[0].rec);B[x.k]=ch(rows[0].rec)}else{if(i>=0)arr.splice(i,1);delete B[x.k]}}
  syNums();SY.quiet=1;try{save()}finally{SY.quiet=0}syBaseSave();render()}catch(e){}}
function syMark(){if(SY.quiet||!SY.on)return;clearTimeout(SY.pt);SY.pt=setTimeout(()=>{syPush().then(()=>{})},700)}

/* ---------- التحديث الدوري من الأجهزة الأخرى ---------- */
async function syPull(){if(!SY.on||SY.busy||document.hidden)return;if(S._org&&S._org!==SY.org)return;
 if(SY.off){try{await sbq('/rest/v1/members?select=role&user_id=eq.'+SY.uid)}catch(e){return}}
 if(!SY.nsub&&(SY.exp||Date.now()-SY.subAt>60000))await syMySub();
 await syPush();if(SY.off)return
 let changed=0;
 try{
  for(const [t,p] of OPT){const T=SY.ts[t],since=T?new Date(new Date(T).getTime()-5000).toISOString():null,extra=since?`&or=(created_at.gt.${since},updated_at.gt.${since})`:'';
   let rows;try{rows=await syFetchAll(t,'app_id,rec,created_at,updated_at',extra)}catch(e){if(t=='orders'&&ordMiss(e)){ordOff();continue}throw e}if(!rows.length)continue;
   const arr=oget(p),idx=new Map(arr.map((r,i)=>[String(r.id),i])),B=SY.base[t]=SY.base[t]||{};
   rows.forEach(x=>{const k=x.app_id,h=ch(x.rec),i=idx.get(k);SY.ts[t]=syMax(SY.ts[t],x.updated_at||x.created_at);
    if(i!==undefined){if(ch(arr[i])!=B[k]&&B[k]!==undefined)return;if(ch(arr[i])==h){B[k]=h;return}arr[i]=x.rec;B[k]=h;changed++}else{arr.push(x.rec);idx.set(k,arr.length-1);B[k]=h;changed++}})}
  const [pa,pi,se]=await Promise.all([syFetchAll('parties','kind,name,rec'),sbq(`/rest/v1/pins?select=month,rec&org_id=eq.${SY.org}`),sbq(`/rest/v1/org_settings?select=data&org_id=eq.${SY.org}`)]);
  const pb={};pa.forEach(x=>pb[x.kind+'|'+x.name]=1);const loc=new Set(syPartList().map(x=>x.kind+'|'+x.name)),B2=SY.base.parties||{};
  let pc=false;pa.forEach(x=>{const k=x.kind+'|'+x.name;if(!loc.has(k)){pc=true;if(x.kind=='item')S.items.push(Object.assign({},x.rec,{o:undefined}));else if(x.kind=='shop')S.shops.push(x.name);else if(x.kind=='off')S.offs.push(x.name);else S.cus.push(x.name)}B2[k]=ch(x.rec)});
  if(pc)changed++;SY.base.parties=B2;
  const d=(se[0]&&se[0].data)||{};if(Object.keys(d).length&&ch(syCfgOf(d))!=SY.base.cfg&&ch(syCfg())==SY.base.cfg){if(d.me)S.me=d.me;if(d.bo){S.box.oc=d.bo.oc||0;S.box.ob=d.bo.ob||0;S.box.od=d.bo.od||''}['obd','sp','logKeep','yc','nl'].forEach(k=>{if(d[k]!==undefined)S[k]=d[k]});SY.base.cfg=ch(syCfgOf(d));changed++}
  const pm=new Set((S.pins||[]).map(r=>r.m));let pn=false;pi.forEach(x=>{if(!pm.has(x.month)){S.pins.push(x.rec);pn=true}});if(SY.role!='owner'){const sv=new Set(pi.map(x=>x.month));const before=S.pins.length;S.pins=S.pins.filter(r=>sv.has(r.m));if(S.pins.length!=before)pn=true}if(pn)changed++;SY.base.pins=Object.fromEntries(pi.map(x=>[x.month,ch(x.rec)]));
  }catch(e){if(e.offline){SY.off=1;syBar()}else if(e.auth)auLogin('in',e.msg);return}
 if(changed){syNums();SY.quiet=1;try{save()}finally{SY.quiet=0}syBaseSave();syBar();const a=document.activeElement,busy=($('m')&&$('m').style.display=='flex')||($('cf')&&$('cf').style.display=='flex')||(a&&/^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName));if(!busy){try{render()}catch(e){}}else toast('وصلت تحديثات من جهاز آخر')}}
function syTimer(){clearInterval(SY.poll);SY.poll=setInterval(syPull,20000);addEventListener('online',()=>{syPull()});document.addEventListener('visibilitychange',()=>{if(!document.hidden)syPull()})}

/* ---------- الأدوار في الواجهة ---------- */
const SC0=JSON.parse(JSON.stringify(SC));
function syRole(){const R=SY.role,own=R=='owner',acc=R=='accountant';
 const hid=own?[]:['ob','set','sct','sbk','rpn','sus'];if(!own&&!acc)hid.push('aud');if(acc||SY.exp)hid.push('sti','sdy','dmg','inv','vs','vq','vch','jrn');
 // v70: الموظف يسجّل البيع والمشتريات فقط — تُخفى التقارير والأرباح والكشوف والأرصدة والصندوق والسندات والبحث
 if(R=='dallal')hid.push('rep','rall','rmv','sld','shp','off','box','bnk','bex','vs','vq','vch','jrn','cus','fnd');
 if(SY.exp&&own)hid.push('ob');if(!own||!SY.sub)hid.push('ssub');if(!SY.pa)hid.push('plt');SY.hid=hid;
 const L=JSON.parse(JSON.stringify(SC0)).filter(s=>s.id!='ob'||!hid.includes('ob'));
 L.forEach(s=>{if(s.id=='set'){if(!own){s.t='الإعدادات';s.ic='gear'}/* v71: لغير المالك لا أصناف هنا، فقط المظهر */s.subs=own?s.subs.concat([['sus','المستخدمون']]):s.subs.filter(x=>x[0]=='sme');if(!hid.includes('ssub'))s.subs.push(['ssub','الاشتراك']);if(SY.pa)s.subs.push(['plt','لوحة المنصة'])}else s.subs=s.subs.filter(x=>!hid.includes(x[0]));if(s.id=='log'&&(own||acc))s.subs=s.subs.concat([['aud','سجل التدقيق']])});
 SC.splice(0,SC.length,...L.filter(s=>s.subs.length));LSUB={}}
const syCan=t=>!(SY.on&&SY.hid.includes(t));
// v70: الموظف (القيمة الداخلية dallal) لا يرى الأرصدة ولا الأرباح في الواجهة — إخفاء واجهة فقط، ليس عزلاً للبيانات
const noBal=()=>SY.on&&SY.role=='dallal';
const syRoleBar=()=>SY.on?`<div class="card" style="margin-top:12px;text-align:center"><div style="font-size:14px">👤 <b>${esc(SY.name||SY.email)}</b> · ${RN[SY.role]||''} · <span id="sybar">${SY.off?'<b class="neg">بدون اتصال</b>':'<span class="pos">متصل ✓</span>'}</span></div>${SY.role=='accountant'?'<small class="mut">حسابك للعرض فقط</small><br>':''}<button class="alt sm" style="margin-top:6px" onclick="syOut()">تسجيل الخروج</button></div>`:'';
function syBar(){const e=$('sybar');if(e)e.innerHTML=SY.off?'<b class="neg">بدون اتصال</b>':'<span class="pos">متصل ✓</span>'}
function syRo(){toast(SY.exp&&SY.role!='accountant'?SUBX:'حسابك للعرض فقط، لا يمكنك التعديل');setTimeout(()=>{if(adoptStore())render()},0)}
function syPend(){let n=0;OPT.forEach(([t,p])=>(oget(p)||[]).forEach(r=>{if(ch(r)!==(SY.base[t]||{})[String(r.id)])n++}));return n}
function syOut(force){const d=syPend();
 if(force)return syOut2();
 ask(d?'فيه '+d+' عملية لم تُرفع بعد (لا يوجد اتصال). إذا خرجت الآن قد تضيع. هل تريد الخروج؟':'تسجيل الخروج؟',syOut2)}
async function syOut2(){try{if(SS)await fetch(SBC.url+'/auth/v1/logout',{method:'POST',headers:{apikey:SBC.key,Authorization:'Bearer '+SS.access}})}catch(e){}
 const own=SY.role=='owner';SS=null;SY.on=false;try{localStorage.removeItem(SKEY);localStorage.removeItem(MKEY);localStorage.removeItem(BKEY);localStorage.removeItem(SUBK);if(!own){localStorage.removeItem(K);localStorage.removeItem(REVK)}}catch(e){}
 if(!own){try{await IDB.put('')}catch(e){}// v71: النسخ المعزولة لمنشآت أخرى تُمسح أيضاً، إلا ما فيه عمليات لم تُرفع (لا تضيع)
  const ids=new Set(isoKeys().map(k=>k.replace(/^(hisbat_org_|tj_base_org_|hisbat_log_org_)/,'')));ids.forEach(o=>{if(!isoPend(o))[ISO,ISOB,ISOL].forEach(k=>{try{localStorage.removeItem(k+o)}catch(e){}})})}
 location.reload()}

function syMenu(){mBox(`<b>👤 ${esc(SY.name||SY.email)}</b><div class="mut" style="margin:6px 0;line-height:1.9">${RN[SY.role]||''}<br><span dir="ltr">${esc(SY.email||'')}</span><br>${SY.orgName?esc(SY.orgName)+'<br>':''}<span id="sybar2">${SY.off?'<b class="neg">بدون اتصال</b>':'<span class="pos">متصل ✓</span>'}</span>${SY.role=='accountant'?'<br>حسابك للعرض فقط':''}</div>${(SY.orgs||[]).length>1||(SY.inv||[]).length?`<button class="alt" style="width:100%;margin-bottom:8px" onclick="syOrgSwitch()">${(SY.orgs||[]).length>1?'تبديل المنشأة':'الدعوات'}${(SY.inv||[]).length?' ('+SY.inv.length+' دعوة)':''}</button>`:''}${SY.role=='owner'?'<button class="alt" style="width:100%;margin-bottom:8px" onclick="$(\'m\').style.display=\'none\';goU(\'sus\')">المستخدمون</button>':''}${syCan('ssub')?'<button class="alt" style="width:100%;margin-bottom:8px" onclick="$(\'m\').style.display=\'none\';goU(\'ssub\')">الاشتراك</button>':''}${syCan('plt')?'<button class="alt" style="width:100%;margin-bottom:8px" onclick="$(\'m\').style.display=\'none\';goU(\'plt\')">لوحة المنصة</button>':''}${SY.off?'':'<button class="alt" style="width:100%;margin-bottom:8px" onclick="pwOpen()">تغيير كلمة المرور</button>'}<button class="alt" style="width:100%;margin-bottom:8px" onclick="$('m').style.display='none';syOut()">تسجيل الخروج</button><button style="width:100%" onclick="$('m').style.display='none'">إغلاق</button>`)}

/* ---------- سجل التدقيق (للمالك والمحاسب) ---------- */
const AUDT={sales:'بيع',stock:'مخزون',vouchers:'سند',expenses:'مصروف',damages:'تالف',journals:'قيد',opening_bals:'رصيد افتتاحي',box_transfers:'تحويل صندوق',box_deposits:'إيداع/سحب',box_counts:'جرد صندوق',numbers:'ترقيم',subscription:'الاشتراك',members:'المستخدمون',orders:'طلب'};
const AUDA={add:'إضافة',edit:'تعديل',cancel:'إلغاء',fixno:'تثبيت رقم مؤقت',sub:'اشتراك',mem_add:'إضافة مستخدم',mem_del:'إزالة مستخدم',mem_role:'تغيير دور',inv_send:'إرسال دعوة',inv_accept:'قبول دعوة',inv_reject:'رفض دعوة',inv_cancel:'إلغاء دعوة',pwreset:'إعادة تعيين كلمة المرور',pwchange:'تغيير كلمة المرور'};
let AUD={rows:[],ppl:{}};
function vAudit(){if(!SY.on||!['owner','accountant'].includes(SY.role))return'<h1>سجل التدقيق</h1><div class="card">للمالك والمحاسب فقط</div>';setTimeout(()=>syAudLoad(0),0);
 return`<h1>سجل التدقيق</h1><div class="card mut" style="font-size:13px;line-height:1.8">كل عملية تصل للخادم تُسجَّل هنا تلقائياً: من أضافها أو عدّلها أو ألغاها ومتى (بتوقيت الرياض). لا يمكن تعديل هذا السجل ولا حذفه.</div><div class="card" id="aud_l">جاري التحميل...</div><button class="alt" id="aud_m" style="width:100%;display:none" onclick="syAudLoad(1)">عرض المزيد</button>`}
function audWhat(t,ref){const id=String(ref),fd=a=>(a||[]).find(r=>String(r.id)==id);
 if(t=='sales'){const r=fd(S.sales);return r?'فاتورة '+ni(r.inv)+' · '+r.shop+' · '+r.item+' '+f(r.q)+' × '+f(r.s):''}
 if(t=='vouchers'){const v=fd(S.vch);return v?vno(v)+' · '+v.w+' · '+f(v.a)+' ر.س':''}
 if(t=='stock'){const b=fd(S.stock);return b?bno(b)+' · م-'+ni(b.pi)+' · '+b.item+' · '+b.off:''}
 if(t=='journals'){const j=fd(S.jr);return j?jno(j)+' · '+j.note:''}
 if(t=='expenses'){const e=fd(S.exp);return e?(e.t||'')+' · '+f(e.a)+' ر.س':''}
 if(t=='damages'){const d=fd(S.dmg);return d?f(d.q)+(d.n?' · '+d.n:''):''}
 if(t=='orders'){const o=fd(S.ord);return o?o.shop+' · تسليم '+o.d+' · '+(o.L||[]).length+' صنف':''}
 if(t=='numbers')return({i:'فواتير البيع',q:'سندات القبض',s:'سندات الصرف',j:'القيود',d:'دفعات المخزون',p:'فواتير المشتريات'})[ref]||'';
 return''}
function audRow(r){const p=AUD.ppl[r.user_id],who=p?(p.display_name||'—')+' ('+(RN[p.role]||'')+')':r.action=='sub'?'إدارة المنصة':'مستخدم محذوف',
 at=(()=>{try{return new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Riyadh',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hourCycle:'h23'}).format(new Date(r.at)).replace(',','')}catch(e){return r.at}})(),
 w=audWhat(r.tbl,r.ref),cl=r.action=='cancel'?'neg':r.action=='add'?'pos':'';
 return`<div class="li" style="align-items:flex-start"><div><b class="${cl}">${esc(r.tbl=='orders'&&r.action=='cancel'?'حذف':AUDA[r.action]||r.action)}</b> · ${esc(AUDT[r.tbl]||r.tbl||'')}${w?`<small style="display:block">${esc(w)}</small>`:''}${r.note?`<small style="display:block">${esc(r.note)}</small>`:''}<small class="mut" style="display:block">👤 ${esc(who)}</small></div><small class="mut" dir="ltr" style="white-space:nowrap">${esc(at)}</small></div>`}
async function syAudLoad(more){const e=$('aud_l');if(!e)return;
 try{if(!more){AUD.rows=[];const L=await sbq('/rest/v1/rpc/audit_people',{m:'POST',b:{o:SY.org}});AUD.ppl={};(L||[]).forEach(m=>AUD.ppl[m.user_id]=m)}
  const last=AUD.rows.length?AUD.rows[AUD.rows.length-1].id:null;
  const j=await sbq(`/rest/v1/audit_log?select=id,user_id,at,tbl,ref,action,note&org_id=eq.${SY.org}${last?'&id=lt.'+last:''}&order=id.desc`,{h:{Range:'0-99','Range-Unit':'items'}})||[];
  AUD.rows=AUD.rows.concat(j);if(!$('aud_l'))return;$('aud_l').innerHTML=AUD.rows.length?AUD.rows.map(audRow).join(''):'لا توجد عمليات بعد';const mb=$('aud_m');if(mb)mb.style.display=j.length>=100?'block':'none'}
 catch(x){const e2=$('aud_l');if(e2)e2.innerHTML='<span class="neg">'+esc(syErr(x))+'</span>'}}

/* ---------- الاشتراك (v69) ----------
 الخادم هو الحكم: منشأة منتهية الاشتراك يرفض الخادم أي كتابة فيها (رمز TJEXP). هنا فقط نعكس الحالة في الواجهة:
 قراءة وتصدير فقط، ولا نرسل شيئاً، ولا نرجع أي سجل محلي (العمليات غير المرفوعة تبقى على الجهاز وتُرفع بعد التجديد).
 خادم بدون تحديث v69 (my_sub غير موجودة): كأن الاشتراك ساري دائماً. */
const SUBK='tj_sub',SUBX='انتهى الاشتراك: البرنامج للعرض والتصدير فقط حتى التجديد';
const SKN={lifetime:'دائم',trial:'تجريبي 7 أيام',m3:'3 شهور',y1:'سنة',custom:'مخصص'};
const subDate=t=>{try{return new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Riyadh',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date(t))}catch(e){return String(t||'').slice(0,10)}};
const subDays=()=>{const s=SY.sub;if(!s||!s.ends)return null;return Math.max(0,Math.ceil((Date.parse(s.ends)-(Date.now()+(SY.subSk||0)))/864e5))};
function subCalc(){const s=SY.sub;SY.exp=s&&(s.active===false||(s.ends&&Date.parse(s.ends)<=Date.now()+(SY.subSk||0)))?1:0}
function subSet(j){const was=SY.exp;SY.sub=j&&typeof j=='object'&&!Array.isArray(j)?j:null;
 if(SY.sub&&SY.sub.now){const sk=Date.parse(SY.sub.now)-Date.now();if(!isNaN(sk))SY.subSk=sk}SY.subAt=Date.now();subCalc();
 try{localStorage.setItem(SUBK,JSON.stringify({org:SY.org,s:SY.sub,sk:SY.subSk||0}))}catch(e){}
 if(SY.on&&was!=SY.exp)subChanged()}
function subLoad(){try{const x=JSON.parse(localStorage.getItem(SUBK));if(x&&x.org==SY.org){SY.sub=x.s||null;SY.subSk=+x.sk||0;subCalc()}}catch(e){}}
function subChanged(){syRole();const a=document.activeElement,busy=($('m')&&$('m').style.display=='flex')||($('cf')&&$('cf').style.display=='flex')||(a&&/^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName));
 if(!syCan(tab))go('home',1);else if(!busy){try{render()}catch(e){}}
 if(SY.exp)toast(SUBX);else{toast('الاشتراك ساري ✓');setTimeout(syMark,300);setTimeout(syFill,600)}}
// رفض الخادم بـ TJEXP والواجهة تظن الاشتراك سارياً: نعتبره منتهياً ونتحقق من الخادم في الدورة القادمة
function subExp(){subSet(Object.assign({kind:null},SY.sub||{},{active:false,now:new Date(Date.now()+(SY.subSk||0)).toISOString()}));SY.subAt=0}
async function syMySub(){if(SY.nsub||!SY.org)return;
 try{subSet(await sbq('/rest/v1/rpc/my_sub',{m:'POST',b:{o:SY.org}}))}catch(e){if(syMiss(e)){SY.nsub=1;subSet(null)}}}
async function syPltChk(){try{SY.pa=(await sbq('/rest/v1/rpc/is_platform_admin',{m:'POST',b:{}}))===true?1:0}catch(e){SY.pa=0}}
function subBanner(){if(!SY.on||!SY.sub)return'';const own=SY.role=='owner';
 if(SY.exp){const n=syPend();return`<div class="warn bn-r" id="sub_bn"><b class="neg">انتهى الاشتراك</b> — البرنامج الآن للعرض والتصدير فقط، وبياناتك كلها محفوظة ولا يُحذف منها شيء.${n?`<br>${n} عملية محفوظة على هذا الجهاز وستُرفع تلقائياً بعد التجديد.`:''}<br>${own?`<button class="sm" style="margin-top:6px" onclick="goU('ssub')">تجديد بكود</button>`:'تواصل مع مالك المنشأة لتجديد الاشتراك.'}</div>`}
 // v71: أصفر حتى يبقى يومان، ثم أحمر
 const d=subDays();if(d!=null&&d<=7)return`<div class="warn ${d<=2?'bn-r':'bn-y'}" id="sub_bn">يتبقى على انتهاء الاشتراك ${d} ${d==1?'يوم':d==2?'يومان':'أيام'} (حتى ${esc(subDate(SY.sub.ends))}).${own?` <button class="sm alt" onclick="goU('ssub')">تجديد</button>`:' تواصل مع مالك المنشأة للتجديد.'}</div>`;
 return''}
function vSub(){if(!SY.on||SY.role!='owner')return'<h1>الاشتراك</h1><div class="card">للمالك فقط</div>';
 if(Date.now()-SY.subAt>5000)setTimeout(()=>syMySub().then(()=>{if(tab=='ssub'&&!(document.activeElement&&document.activeElement.id=='sb_c'))render()}),0);
 const s=SY.sub||{},d=subDays(),life=s.kind=='lifetime';
 return`<h1>الاشتراك</h1><div class="card" id="sb_st"><div class="li"><span>نوع الاشتراك</span><b>${esc(SKN[s.kind]||'—')}</b></div>
 <div class="li"><span>الحالة</span><b class="${SY.exp?'neg':'pos'}">${SY.exp?'منتهي — للعرض والتصدير فقط':'ساري'}</b></div>
 ${life?'<div class="li"><span>ينتهي</span><b>لا ينتهي</b></div>':`<div class="li"><span>ينتهي في</span><b dir="ltr">${s.ends?esc(subDate(s.ends)):'—'}</b></div>${d!=null&&!SY.exp?`<div class="li"><span>المتبقي</span><b>${d} يوم</b></div>`:''}`}</div>
 ${life?'<div class="card mut">اشتراك منشأتك دائم ولا يحتاج تجديداً.</div>':`<div class="card"><b>تجديد بكود</b><small class="mut" style="display:block;margin:4px 0;line-height:1.7">أدخل كود 3 شهور أو سنة. المدة تُضاف على المتبقي من اشتراكك (أو تبدأ من اليوم إذا كان منتهياً). للحصول على كود تواصل مع <a href="https://wa.me/966508436562" target="_blank" rel="noopener">عين للبرمجيات</a>.</small>
 <input id="sb_c" dir="ltr" style="text-align:left" placeholder="TJ-XXXX-XXXX-XXXX" autocomplete="off" autocapitalize="characters" spellcheck="false" onkeydown="if(event.key=='Enter')syRedeem()">
 <div id="sb_x" class="neg" style="display:none;margin:6px 0"></div><button id="sb_b" style="width:100%;margin-top:8px" onclick="syRedeem()">تفعيل الكود</button></div>`}`}
async function syRedeem(){const c=(($('sb_c')||{}).value||'').trim(),b=$('sb_b'),x=$('sb_x');x.style.display='none';if(!c){x.textContent='أدخل كود الاشتراك';x.style.display='block';return}
 b.disabled=true;try{const j=await sbq('/rest/v1/rpc/redeem_code',{m:'POST',b:{o:SY.org,code:c}});subSet(j);if(tab=='ssub')render();toast('تم التجديد ✓'+(j&&j.ends?' حتى '+subDate(j.ends):''))}
 catch(e){b.disabled=false;x.textContent=syErr(e);x.style.display='block'}}

/* ---------- لوحة المنصة (لمدير المنصة فقط — الحماية الحقيقية في الخادم) ---------- */
let PLT={orgs:[],codes:[],last:[]};
function vPlt(){if(!SY.on||!SY.pa)return'<h1>لوحة المنصة</h1><div class="card">لمدير المنصة فقط</div>';setTimeout(pltLoad,0);
 return`<h1>لوحة المنصة</h1><div class="card"><b>توليد أكواد اشتراك</b>
 <label>النوع</label><select id="pl_k"><option value="trial">تجريبي 7 أيام (للتسجيل الجديد فقط)</option><option value="m3">3 شهور</option><option value="y1">سنة</option></select>
 <label>العدد (1 – 50)</label><input id="pl_n" type="number" inputmode="numeric" min="1" max="50" value="1">
 <label>ملاحظة (اختياري، مثل اسم العميل)</label><input id="pl_t" maxlength="120">
 <div id="pl_x" class="neg" style="display:none;margin:6px 0"></div><button id="pl_b" style="width:100%;margin-top:8px" onclick="pltMake()">توليد</button><div id="pl_o"></div></div>
 <h2>المنشآت</h2><div class="card" id="pl_g">جاري التحميل...</div><h2>الأكواد</h2><div class="card" id="pl_c">جاري التحميل...</div>`}
const pltSt=o=>!o.kind?'<b class="neg">بلا اشتراك</b>':o.kind=='lifetime'?'<b class="pos">دائم</b>':`<b class="${o.active?'pos':'neg'}">${esc(SKN[o.kind]||o.kind)} · ${o.active?'حتى':'انتهى'} <span dir="ltr">${esc(subDate(o.ends))}</span></b>`;
async function pltLoad(){const g=$('pl_g'),c=$('pl_c');if(!g||!c)return;
 try{const [o,k]=await Promise.all([sbq('/rest/v1/rpc/plt_orgs',{m:'POST',b:{}}),sbq('/rest/v1/rpc/plt_codes',{m:'POST',b:{}})]);PLT.orgs=o||[];PLT.codes=k||[];if(!$('pl_g'))return;
  $('pl_g').innerHTML=PLT.orgs.length?PLT.orgs.map((x,i)=>`<div class="li" style="align-items:center"><div><b>${esc(x.name)}</b><small dir="ltr" style="display:block;text-align:right">${esc(x.owners||'—')}</small><small class="mut" style="display:block">${+x.members||0} مستخدم · أُنشئت ${esc(subDate(x.created_at))}</small><small style="display:block">${pltSt(x)}</small></div><button class="alt sm" onclick="pltOrg(${i})">تعديل</button></div>`).join(''):'لا توجد منشآت';
  $('pl_c').innerHTML=PLT.codes.length?PLT.codes.map((x,i)=>`<div class="li" style="align-items:center"><div><b dir="ltr">TJ-····-····-${esc(x.hint)}</b> · ${esc(SKN[x.kind]||x.kind)}${x.note?`<small style="display:block">${esc(x.note)}</small>`:''}<small class="mut" style="display:block">${x.revoked_at?'<span class="neg">ملغى</span>':x.used_at?'مستخدم'+(x.org_name?' في «'+esc(x.org_name)+'»':'')+' · '+esc(subDate(x.used_at)):'<span class="pos">متاح</span>'} · أُنشئ ${esc(subDate(x.created_at))}</small></div>${!x.used_at&&!x.revoked_at?`<button class="x" title="إلغاء الكود" onclick="pltRevoke(${i})">×</button>`:''}</div>`).join(''):'لا توجد أكواد بعد'}
 catch(e){const t='<span class="neg">'+esc(syErr(e))+'</span>';if($('pl_g'))$('pl_g').innerHTML=t;if($('pl_c'))$('pl_c').innerHTML=t}}
async function pltMake(){const k=$('pl_k').value,n=Math.floor(num('pl_n')),t=$('pl_t').value.trim(),b=$('pl_b'),x=$('pl_x');x.style.display='none';
 if(!(n>=1&&n<=50)){x.textContent='العدد من 1 إلى 50';x.style.display='block';return}b.disabled=true;
 try{const L=await sbq('/rest/v1/rpc/plt_make_codes',{m:'POST',b:{kind:k,n,note:t||null}});PLT.last=Array.isArray(L)?L:[];
  $('pl_o').innerHTML=`<div class="warn" style="margin-top:10px"><b>انسخ الأكواد الآن — لن تظهر مرة أخرى</b> (الخادم يحفظ بصمة الكود فقط).<div id="pl_codes" dir="ltr" style="text-align:left;font-family:monospace;font-size:15px;line-height:1.9;margin:8px 0;user-select:all">${PLT.last.map(esc).join('<br>')}</div><button class="sm" onclick="pltCopy()">نسخ الكل</button></div>`;
  $('pl_t').value='';pltLoad()}
 catch(e){x.textContent=syErr(e);x.style.display='block'}finally{b.disabled=false}}
function pltCopy(){const t=PLT.last.join('\n'),ok=()=>toast('تم النسخ ✓');try{navigator.clipboard.writeText(t).then(ok,()=>toast('حدد الأكواد وانسخها يدوياً'))}catch(e){toast('حدد الأكواد وانسخها يدوياً')}}
function pltRevoke(i){const c=PLT.codes[i];if(!c)return;ask('إلغاء الكود …'+esc(c.hint)+'؟ لن يمكن استخدامه بعد ذلك.',async()=>{try{await sbq('/rest/v1/rpc/plt_revoke_code',{m:'POST',b:{cid:c.id}});toast('تم إلغاء الكود ✓')}catch(e){toast(syErr(e))}pltLoad()})}
function pltOrg(i){const o=PLT.orgs[i];if(!o)return;
 mBox(`<b>اشتراك «${esc(o.name)}»</b><div class="mut" style="margin:6px 0">${pltSt(o)}</div>
 <label>تمديد بعدد أيام</label><div class="row" style="gap:6px"><input id="po_d" type="number" inputmode="numeric" min="1" max="3660" value="30"><button class="sm" onclick="pltSet(${i},'extend')">تمديد</button></div>
 <label>حتى تاريخ (نهاية اليوم بتوقيت الرياض)</label><div class="row" style="gap:6px"><input id="po_u" type="date"><button class="sm" onclick="pltSet(${i},'until')">تعيين</button></div>
 <div id="po_x" class="neg" style="display:none;margin:6px 0"></div>
 <button style="width:100%;margin-top:10px" onclick="pltSet(${i},'lifetime')">اجعله دائماً</button>
 <button style="width:100%;margin-top:8px;background:var(--neg);color:#fff" onclick="pltSet(${i},'stop')">إيقاف الآن (قراءة فقط)</button>
 <button class="alt" style="width:100%;margin-top:8px" onclick="$('m').style.display='none'">إغلاق</button>`)}
async function pltSet(i,act){const o=PLT.orgs[i];if(!o)return;const x=$('po_x'),b={o:o.org_id,act};
 if(act=='extend'){const d=Math.floor(num('po_d'));if(!(d>=1&&d<=3660)){x.textContent='عدد الأيام من 1 إلى 3660';x.style.display='block';return}b.days=d}
 if(act=='until'){const u=$('po_u').value;if(!/^\d{4}-\d{2}-\d{2}$/.test(u)){x.textContent='اختر التاريخ';x.style.display='block';return}b.until=u}
 const run=async()=>{try{await sbq('/rest/v1/rpc/plt_set_sub',{m:'POST',b});$('m').style.display='none';toast('تم ✓');if(o.org_id==SY.org)await syMySub()}catch(e){if(x&&$('m').style.display=='flex'){x.textContent=syErr(e);x.style.display='block'}else toast(syErr(e))}pltLoad()};
 if(act=='stop')ask('إيقاف اشتراك «'+esc(o.name)+'» الآن؟ تصبح المنشأة للعرض والتصدير فقط حتى التجديد.',run);else run()}

/* ---------- شاشة المستخدمين (للمالك) ---------- */
function vUsers(){if(SY.role!='owner')return'<h1>المستخدمون</h1><div class="card">للمالك فقط</div>';setTimeout(syUsersLoad,0);const v=SY.v70;
 return`<h1>المستخدمون</h1><div class="card"><b>إضافة مستخدم</b><small class="mut" style="display:block;margin:4px 0;line-height:1.7">${v?'إذا كان الإيميل جديداً يُنشأ له حساب بكلمة المرور المؤقتة ويغيّرها عند أول دخول، وإذا كان لديه حساب تصله دعوة يقبلها أو يرفضها عند دخوله.':'يُنشئ المستخدم حسابه أولاً من شاشة «حساب جديد» ثم تضيفه هنا بنفس الإيميل.'}</small>
 <label>الإيميل</label><input id="us_e" type="email" dir="ltr" style="text-align:left" inputmode="email" autocomplete="off"><label>الاسم</label><input id="us_n" maxlength="60"><label>الدور</label><select id="us_r"><option value="dallal">موظف (يسجّل البيع والمشتريات ويعدّل عمليته في نفس اليوم)</option><option value="accountant">محاسب (عرض فقط)</option><option value="owner">مالك (كل الصلاحيات)</option></select>
 ${v?`<label>كلمة مرور مؤقتة (8 أحرف على الأقل، فيها أرقام وحروف)</label><div style="display:flex;gap:6px">${pwIn('us_p','dir="ltr" style="text-align:left" autocomplete="new-password" spellcheck="false"')}<button class="alt sm" onclick="$('us_p').value=pwGen();pwTg('us_p',1)">توليد</button></div>`:''}
 <div id="us_x" class="neg" style="margin:6px 0;display:none"></div><div id="us_ok" class="pos" style="margin:6px 0;display:none;line-height:1.7"></div><button style="width:100%;margin-top:8px" id="us_b" onclick="syAddUser()">${v?'إضافة':'إضافة'}</button></div><h2>المستخدمون الحاليون</h2><div class="card" id="us_l">جاري التحميل...</div>${v?'<h2>بانتظار القبول</h2><div class="card" id="us_i">جاري التحميل...</div>':''}`}
// كلمة مرور مؤقتة عشوائية (بدون حروف متشابهة)، فيها حرف ورقم دائماً
function pwGen(){const A='abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ',N='23456789',all=A+N,r=new Uint32Array(10);crypto.getRandomValues(r);
 const c=[...r].map((x,i)=>i==0?A[x%A.length]:i==1?N[x%N.length]:all[x%all.length]);for(let i=c.length-1;i>0;i--){const j=r[i]%(i+1);[c[i],c[j]]=[c[j],c[i]]}return c.join('')}
async function syUsersLoad(){const e=$('us_l');if(!e)return;try{const L=await sbq('/rest/v1/rpc/list_members',{m:'POST',b:{o:SY.org}});SY.mem=L;
 const me=L.find(m=>m.user_id==SY.uid)||{},fnd=!!me.founder;SY.founder=fnd;
 e.innerHTML=L.length?L.map((m,i)=>{const self=m.user_id==SY.uid,lock=self||m.founder||(m.role=='owner'&&!fnd&&SY.v70);
  return`<div class="li" style="align-items:center;flex-wrap:wrap;gap:6px"><div style="flex:1;min-width:150px"><b>${esc(m.display_name||'—')}</b>${m.founder?' <span class="pos" style="font-size:12px">· المؤسس</span>':''}${self?' <span class="mut" style="font-size:12px">· أنت</span>':''}<small dir="ltr" style="display:block;text-align:right">${esc(m.email)}</small></div><span style="display:flex;gap:6px;align-items:center"><select onchange="syRoleSet(${i},this.value)" ${self||m.founder?'disabled':''}>${['owner','dallal','accountant'].map(r=>`<option value="${r}" ${m.role==r?'selected':''}>${RN[r]}</option>`).join('')}</select>${SY.v70&&!lock?`<button class="alt sm" onclick="syPwReset(${i},0)" title="كلمة مرور مؤقتة">🔑</button>`:''}${lock?'':`<button class="x" onclick="syDelUser(${i})">×</button>`}</span></div>`}).join(''):'لا يوجد'}catch(x){e.innerHTML='<span class="neg">'+esc(syErr(x))+'</span>'}
 if(SY.v70)syInvLoad()}
async function syInvLoad(){const e=$('us_i');if(!e)return;try{const L=await sbq('/rest/v1/rpc/list_invites',{m:'POST',b:{o:SY.org}})||[];SY.invs=L;
 e.innerHTML=L.length?L.map((v,i)=>`<div class="li" style="align-items:center;flex-wrap:wrap;gap:6px"><div style="flex:1;min-width:150px"><b>${esc(v.display_name||'—')}</b> <small class="mut">· ${RN[v.role]||''}</small><small dir="ltr" style="display:block;text-align:right">${esc(v.email)}</small></div><span style="display:flex;gap:6px"><button class="alt sm" onclick="syPwReset(${i},1)" title="كلمة مرور مؤقتة">🔑</button><button class="x" onclick="syInvCancel(${i})">×</button></span></div>`).join(''):'<span class="mut">لا توجد دعوات معلّقة</span>'}catch(x){e.innerHTML='<span class="neg">'+esc(syErr(x))+'</span>'}}
// دالة الخادم tj-admin (Edge Function): إنشاء الحساب وإعادة تعيين كلمة المرور بمفتاح الخدمة الموجود في Supabase فقط
async function syAdmin(b){try{return await sbq('/functions/v1/tj-admin',{m:'POST',b})}
 catch(e){if(e.offline)throw e;if(e.st==404&&!(e.j&&e.j.msg))throw{msg:'دالة الخادم tj-admin غير منشورة بعد في Supabase (راجع دليل النشر)'};if(e.j&&e.j.msg)throw{msg:e.j.msg};throw e}}
async function syAddUser(){const em=$('us_e').value.trim(),nm=$('us_n').value.trim(),r=$('us_r').value,x=$('us_x'),ok=$('us_ok');x.style.display='none';if(ok)ok.style.display='none';
 const bad=m=>{x.textContent=m;x.style.display='block'};if(!em||!nm)return bad('اكتب الإيميل والاسم');
 if(!SY.v70){try{await sbq('/rest/v1/rpc/add_member',{m:'POST',b:{o:SY.org,em,r,who:nm}});toast('تمت الإضافة ✓');$('us_e').value='';$('us_n').value='';syUsersLoad()}catch(e){bad(syErr(e))}return}
 const pw=$('us_p').value;if(!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(em))return bad('الإيميل غير صحيح');if(pwBad(pw))return bad('كلمة المرور المؤقتة: 8 أحرف على الأقل وفيها أرقام وحروف');
 const b=$('us_b');b.disabled=true;
 try{const j=await syAdmin({action:'add',org:SY.org,email:em,name:nm,role:r,password:pw});
  // v71: إذا كان عضواً بالفعل تظهر الرسالة فقط (بلا سطر «أعطِ المستخدم»)
  const mem=!!(j&&(j.member||/عضو .*بالفعل/.test(j.msg||'')));
  ok.innerHTML=esc(j&&j.msg||'تم إرسال الدعوة')+(mem?'':'<br><b>أعطِ المستخدم:</b> الإيميل <span dir="ltr">'+esc(em)+'</span> وكلمة المرور المؤقتة <span dir="ltr">'+esc(pw)+'</span> (إذا كان حسابه جديداً).');ok.style.display='block';
  $('us_e').value='';$('us_n').value='';$('us_p').value='';syUsersLoad()}catch(e){bad(syErr(e))}finally{b.disabled=false}}
function syPwReset(i,inv){const m=(inv?SY.invs:SY.mem||[])[i];if(!m)return;const pw=pwGen();
 mBox(`<b>كلمة مرور مؤقتة لـ ${esc(m.display_name||m.email)}</b><small class="mut" style="display:block;margin:6px 0;line-height:1.7">سيُطلب منه تغييرها عند دخوله التالي. لا تُرسلها إلا له.</small>${pwIn('rp_p',`dir="ltr" style="text-align:left" value="${esc(pw)}" autocomplete="new-password" spellcheck="false"`,1)}<div id="rp_x" class="neg" style="display:none;margin:6px 0"></div><div id="rp_ok" class="pos" style="display:none;margin:6px 0;line-height:1.7"></div><button style="width:100%;margin-top:8px" id="rp_b" onclick="syPwReset2('${esc(m.user_id||'')}')">تعيين</button><button class="alt" style="width:100%;margin-top:8px" onclick="$('m').style.display='none'">إغلاق</button>`)}
async function syPwReset2(u){const pw=$('rp_p').value,x=$('rp_x'),ok=$('rp_ok'),b=$('rp_b');x.style.display='none';if(pwBad(pw)){x.textContent='كلمة المرور المؤقتة: 8 أحرف على الأقل وفيها أرقام وحروف';x.style.display='block';return}
 b.disabled=true;try{const j=await syAdmin({action:'reset',org:SY.org,user:u,password:pw});ok.textContent=j&&j.msg||'تم';ok.style.display='block';b.style.display='none';$('rp_p').readOnly=true}catch(e){b.disabled=false;x.textContent=syErr(e);x.style.display='block'}}
function syInvCancel(i){const v=(SY.invs||[])[i];if(!v)return;ask('إلغاء دعوة «'+esc(v.display_name||v.email)+'»؟',async()=>{try{await sbq('/rest/v1/rpc/cancel_invite',{m:'POST',b:{o:SY.org,i:v.id}});toast('تم إلغاء الدعوة')}catch(e){toast(syErr(e))}syUsersLoad()})}
async function syRoleSet(i,r){const m=(SY.mem||[])[i];if(!m)return;try{if(SY.v70)await sbq('/rest/v1/rpc/set_member_role',{m:'POST',b:{o:SY.org,u:m.user_id,r}});else await sbq('/rest/v1/rpc/add_member',{m:'POST',b:{o:SY.org,em:m.email,r,who:m.display_name||null}});toast('تم تغيير الدور ✓')}catch(e){toast(syErr(e))}syUsersLoad()}
function syDelUser(i){const m=(SY.mem||[])[i];if(!m)return;ask('إزالة «'+esc(m.display_name||m.email)+'» من المنشأة؟ لن يستطيع الدخول بعد ذلك، وتبقى عملياته القديمة.',async()=>{try{await sbq('/rest/v1/rpc/remove_member',{m:'POST',b:{o:SY.org,u:m.user_id}});toast('تمت الإزالة ✓')}catch(e){toast(syErr(e))}syUsersLoad()})}
