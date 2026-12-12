-- اختبارات v68: حجز الأرقام، تثبيت الأرقام المؤقتة، سجل التدقيق
-- تُشغَّل على قاعدة فيها: prelude.sql + supabase_schema.sql + supabase_patch_v67.sql + supabase_patch_v68.sql
-- أدوات الاختبار (نفس tests.sql)
create schema t;
create table t.res(n serial, name text, ok boolean, info text);
create table t.ids(k text primary key, v text);
create function t.run(nm text, u uuid, q text, expect text default 'ok') returns void language plpgsql as $$
declare n bigint;
begin
 perform set_config('request.jwt.claim.sub', coalesce(u::text,''), false);
 begin
   execute 'set local role authenticated';
   execute q; get diagnostics n = row_count;
   execute 'reset role';
   if expect='fail' then insert into t.res(name,ok,info) values(nm,false,'نجحت وهي مفروض تفشل n='||n);
   elsif expect like 'rows:%' then insert into t.res(name,ok,info) values(nm, n=substr(expect,6)::int, 'rows='||n);
   else insert into t.res(name,ok,info) values(nm,true,'rows='||n); end if;
 exception when others then
   insert into t.res(name,ok,info) values(nm, expect='fail', left(sqlerrm,70));
 end;
end $$;
create function t.id(k text) returns text language sql as $$ select v from t.ids where k=$1 $$;

create function t.chk(nm text, ok boolean, info text default '') returns void language sql as
$$ insert into t.res(name, ok, info) values (nm, coalesce(ok, false), info) $$;

insert into auth.users(id,email) values
 ('a0000000-0000-0000-0000-000000000001','owner@x.com'),
 ('d0000000-0000-0000-0000-000000000002','dallal@x.com'),
 ('c0000000-0000-0000-0000-000000000003','acc@x.com'),
 ('b0000000-0000-0000-0000-000000000004','otherowner@x.com'),
 ('e0000000-0000-0000-0000-000000000005','outsider@x.com');
\set O 'a0000000-0000-0000-0000-000000000001'
\set D 'd0000000-0000-0000-0000-000000000002'
\set C 'c0000000-0000-0000-0000-000000000003'
\set B 'b0000000-0000-0000-0000-000000000004'
\set E 'e0000000-0000-0000-0000-000000000005'

select t.run('إعداد: منشأة أ', :'O', $q$select create_org('أ','المالك')$q$);
select t.run('إعداد: منشأة ب', :'B', $q$select create_org('ب','آخر')$q$);
select id as oa from orgs where name = 'أ' \gset
select id as ob from orgs where name = 'ب' \gset
select t.run('إعداد: الدلال', :'O', format($q$select add_member(%L,'dallal@x.com','dallal','سالم')$q$, :'oa'));
select t.run('إعداد: المحاسب', :'O', format($q$select add_member(%L,'acc@x.com','accountant','فهد')$q$, :'oa'));

-- بيانات قديمة بأرقام موجودة (يجب ألا تتغير أبداً)
select t.run('إعداد: فواتير قديمة 1..5', :'O', format($q$insert into sales(org_id,app_id,rec) select %L, 'old'||g, jsonb_build_object('id',g,'inv',g,'d','2026-12-01','shop','ع','q',1,'s',1,'b',1) from generate_series(1,5) g$q$, :'oa'));
select t.run('إعداد: سندات قديمة', :'O', format($q$insert into vouchers(org_id,app_id,rec) values (%L,'v1','{"id":1,"k":"q","no":7,"d":"2026-12-01","w":"ع","a":5}'),(%L,'v2','{"id":2,"k":"s","no":3,"d":"2026-12-01","w":"م","a":5}')$q$, :'oa', :'oa'));
select t.run('إعداد: قيد ودفعة قديمة', :'O', format($q$insert into journals(org_id,app_id,rec) values (%L,'j1','{"id":3,"no":4,"d":"2026-12-01","L":[]}'); insert into stock(org_id,app_id,rec) values (%L,'b1','{"id":4,"no":9,"pi":6,"d":"2026-12-01","item":"خيار","off":"م","q":1,"b":1}')$q$, :'oa', :'oa'));

-- ========== 1) حجز الأرقام ==========
set request.jwt.claim.sub = 'd0000000-0000-0000-0000-000000000002'; set role authenticated;
select reserve_nos(:'oa', 'i', 10) as r1 \gset
select reserve_nos(:'oa', 'i', 10) as r2 \gset
select reserve_nos(:'oa', 'q', 10) as rq \gset
select reserve_nos(:'oa', 's', 10) as rs \gset
select reserve_nos(:'oa', 'j', 10) as rj \gset
select reserve_nos(:'oa', 'd', 10) as rd \gset
select reserve_nos(:'oa', 'p', 10) as rp \gset
reset role;
select t.chk('الحجز الأول يبدأ بعد أكبر فاتورة موجودة (6..15)', :r1 = 15, 'r1=' || :r1);
select t.chk('الحجز الثاني لا يتداخل (16..25)', :r2 = 25, 'r2=' || :r2);
select t.chk('كل نوع له عدّاده: سند قبض بعد 7', :rq = 17, 'rq=' || :rq);
select t.chk('سند صرف بعد 3 (منفصل عن القبض)', :rs = 13, 'rs=' || :rs);
select t.chk('قيد بعد 4', :rj = 14, 'rj=' || :rj);
select t.chk('دفعة مخزون بعد 9', :rd = 19, 'rd=' || :rd);
select t.chk('فاتورة مشتريات بعد 6', :rp = 16, 'rp=' || :rp);

-- رقم الجهاز المحلي أكبر من الخادم: max(المحلي، الخادم)
set request.jwt.claim.sub = 'a0000000-0000-0000-0000-000000000001'; set role authenticated;
select reserve_nos(:'oa', 'i', 10, 100) as r3 \gset
reset role;
select t.chk('الحجز يأخذ max(المحلي=100، الخادم)', :r3 = 110, 'r3=' || :r3);
-- عملية من جهاز قديم (v67) برقم أعلى: الحجز التالي يتجاوزه
select t.run('إعداد: جهاز قديم يرفع فاتورة 500', :'O', format($q$insert into sales(org_id,app_id,rec) values (%L,'old500','{"id":500,"inv":500,"d":"2026-12-01","shop":"ع","q":1,"s":1,"b":1}')$q$, :'oa'));
set request.jwt.claim.sub = 'a0000000-0000-0000-0000-000000000001'; set role authenticated;
select reserve_nos(:'oa', 'i', 10) as r4 \gset
reset role;
select t.chk('الحجز يتجاوز أكبر رقم في الخادم (501..510)', :r4 = 510, 'r4=' || :r4);
select t.run('ضبط العدّاد لرقم أقل لا ينزله', :'O', format($q$select set_counter(%L,'i',3)$q$, :'oa'));
select t.chk('العدّاد لا ينزل أبداً', (select val from counters where org_id = :'oa' and key = 'i') = 510);
select t.chk('الأرقام القديمة لم تتغير', (select string_agg(rec->>'inv', ',' order by app_id) from sales where org_id = :'oa' and app_id like 'old%') = '1,2,3,4,5,500');
select t.run('المحاسب لا يحجز أرقاماً', :'C', format($q$select reserve_nos(%L,'i',10)$q$, :'oa'), 'fail');
select t.run('الغريب لا يحجز أرقاماً', :'E', format($q$select reserve_nos(%L,'i',10)$q$, :'oa'), 'fail');
select t.run('مالك منشأة أخرى لا يحجز في أ', :'B', format($q$select reserve_nos(%L,'i',10)$q$, :'oa'), 'fail');
select t.run('نوع ترقيم غير معروف مرفوض', :'O', format($q$select reserve_nos(%L,'x',10)$q$, :'oa'), 'fail');
select t.run('عدد غير صالح مرفوض', :'O', format($q$select reserve_nos(%L,'i',0)$q$, :'oa'), 'fail');
select t.run('منشأة ب مستقلة تبدأ من 1', :'B', format($q$select reserve_nos(%L,'i',10)$q$, :'ob'));
select t.chk('عدّاد ب = 10', (select val from counters where org_id = :'ob' and key = 'i') = 10);

-- ========== 2) تثبيت الأرقام المؤقتة ==========
set request.jwt.claim.sub = 'd0000000-0000-0000-0000-000000000002'; set role authenticated;
select fix_temp_nos(:'oa', 'i', '{-100001,-100002}') as f1 \gset
select fix_temp_nos(:'oa', 'i', '{-100002,-100001}') as f2 \gset
reset role;
select t.chk('المؤقتان أخذا رقمين نهائيين بترتيب الإنشاء', (:'f1'::jsonb ->> '-100001')::int = 511 and (:'f1'::jsonb ->> '-100002')::int = 512, :'f1');
select t.chk('إعادة الطلب ترجع نفس الأرقام (لا تكرار)', :'f1'::jsonb = :'f2'::jsonb, :'f2');
select t.chk('إعادة الطلب لم تستهلك أرقاماً جديدة', (select val from counters where org_id = :'oa' and key = 'i') = 512);

-- سجلات مرفوعة تحمل رقماً مؤقتاً، أنشأها الدلال «أمس» (لا يستطيع تعديلها بـ UPDATE عادي)
select t.run('الدلال يرفع فاتورة مؤقتة + سندين مرتبطين', :'D', format($q$
  insert into sales(org_id,app_id,rec) values (%1$L,'11','{"id":11,"inv":-100003,"d":"2026-11-15","shop":"ع","q":1,"s":9,"b":1}'),(%1$L,'12','{"id":12,"inv":-100003,"d":"2026-11-15","shop":"ع","q":2,"s":9,"b":1}');
  insert into vouchers(org_id,app_id,rec) values
   (%1$L,'13','{"id":13,"k":"q","no":-100004,"si":-100003,"d":"2026-11-15","w":"ع","a":9,"note":"سداد فاتورة مؤقت 3 – غير نهائي"}'),
   (%1$L,'14','{"id":14,"k":"q","no":20,"sid":11,"d":"2026-11-15","w":"ع","a":9,"note":"سداد فاتورة مؤقت 3 – غير نهائي"}'),
   (%1$L,'15','{"id":15,"k":"q","no":21,"d":"2026-11-15","w":"ع","a":1,"note":"ملاحظة أخرى فيها مؤقت 3 – غير نهائي"}');
  insert into journals(org_id,app_id,rec) values (%1$L,'16','{"id":16,"no":-100005,"d":"2026-11-15","L":[]}');
  insert into stock(org_id,app_id,rec) values (%1$L,'17','{"id":17,"no":-100006,"pi":-100007,"d":"2026-11-15","item":"طماطم","off":"م","q":1,"b":1}');
  insert into vouchers(org_id,app_id,rec) values (%1$L,'18','{"id":18,"k":"s","no":-100008,"pi":-100007,"d":"2026-11-15","w":"م","a":1,"note":"دفع فاتورة م-مؤقت 7 – غير نهائي"}')
$q$, :'oa'));
-- تعطيل المشغّلات مؤقتاً (row_prep يمنع تغيير created_at) لمحاكاة سجلات من يوم سابق
set session_replication_role = replica;
update sales set created_at = now() - interval '2 days' where app_id in ('11','12');
update vouchers set created_at = now() - interval '2 days' where app_id in ('13','14','15','18');
update journals set created_at = now() - interval '2 days' where app_id = '16';
update stock set created_at = now() - interval '2 days' where app_id = '17';
set session_replication_role = origin;
select t.run('UPDATE عادي من الدلال لسجل أمس لا يمر (0 صفوف)', :'D', $q$update sales set rec = jsonb_set(rec,'{inv}','99') where app_id = '11'$q$, 'rows:0');
-- المالك يقفل الشهر الذي فيه السجلات المؤقتة
select t.run('المالك يقفل شهر 2026-11', :'O', format($q$insert into pins(org_id,month) values (%L,'2026-11')$q$, :'oa'));

set request.jwt.claim.sub = 'd0000000-0000-0000-0000-000000000002'; set role authenticated;
select fix_temp_nos(:'oa', 'i', '{-100003}') as fi \gset
select fix_temp_nos(:'oa', 'q', '{-100004}') as fq \gset
select fix_temp_nos(:'oa', 'j', '{-100005}') as fj \gset
select fix_temp_nos(:'oa', 'd', '{-100006}') as fd \gset
select fix_temp_nos(:'oa', 'p', '{-100007}') as fp \gset
select fix_temp_nos(:'oa', 's', '{-100008}') as fs \gset
reset role;
select (:'fi'::jsonb ->> '-100003') as vi \gset
select t.chk('تثبيت يوم ثانٍ رغم قيد الدلال: سطرا الفاتورة أخذا الرقم النهائي', (select bool_and((rec->>'inv')::bigint = :vi) and count(*) = 2 from sales where app_id in ('11','12')), :'fi');
select t.chk('...والسند المرتبط برقم الفاتورة (si) تحدّث', (select (rec->>'si')::bigint = :vi from vouchers where app_id = '13'));
select t.chk('...ونص الملاحظة صار بالرقم النهائي', (select rec->>'note' = 'سداد فاتورة ' || :vi from vouchers where app_id = '13'), (select rec->>'note' from vouchers where app_id = '13'));
select t.chk('...والسند المرتبط بسطر البيع (sid) تحدّثت ملاحظته', (select rec->>'note' = 'سداد فاتورة ' || :vi from vouchers where app_id = '14'));
select t.chk('...وسند غير مرتبط لم يُلمس', (select rec->>'note' like '%مؤقت 3%' from vouchers where app_id = '15'));
select t.chk('رقم سند القبض المؤقت ثُبّت (بعد 25..)', (select (rec->>'no')::bigint = (:'fq'::jsonb->>'-100004')::bigint and (rec->>'no')::bigint > 21 from vouchers where app_id = '13'), :'fq');
select t.chk('رقم القيد المؤقت ثُبّت', (select (rec->>'no')::bigint = (:'fj'::jsonb->>'-100005')::bigint from journals where app_id = '16'), :'fj');
select t.chk('رقم الدفعة ورقم فاتورة المشتريات ثُبّتا', (select (rec->>'no')::bigint = (:'fd'::jsonb->>'-100006')::bigint and (rec->>'pi')::bigint = (:'fp'::jsonb->>'-100007')::bigint from stock where app_id = '17'), :'fd' || :'fp');
select t.chk('سند الصرف: رقمه ورابط فاتورة المشتريات وملاحظته', (select (rec->>'no')::bigint = (:'fs'::jsonb->>'-100008')::bigint and (rec->>'pi')::bigint = (:'fp'::jsonb->>'-100007')::bigint and rec->>'note' = 'دفع فاتورة م-' || (:'fp'::jsonb->>'-100007') from vouchers where app_id = '18'), (select rec::text from vouchers where app_id = '18'));
select t.chk('سند الصرف لم يأخذ من عدّاد القبض', (:'fs'::jsonb->>'-100008')::bigint < 20);
select t.chk('لم يبق أي رقم مؤقت في الخادم', not exists (select 1 from sales where (rec->>'inv')::bigint < 0) and not exists (select 1 from vouchers where (rec->>'no')::bigint < 0 or (rec->>'si')::bigint < 0 or (rec->>'pi')::bigint < 0) and not exists (select 1 from stock where (rec->>'no')::bigint < 0 or (rec->>'pi')::bigint < 0) and not exists (select 1 from journals where (rec->>'no')::bigint < 0));
select t.chk('قفل الشهر بقي يعمل بعد التثبيت', true);
select t.run('...الدلال لا يضيف في الشهر المقفل', :'D', format($q$insert into expenses(org_id,app_id,rec) values (%L,'e1','{"id":30,"d":"2026-11-20","a":1}')$q$, :'oa'), 'fail');
select t.chk('سجل التدقيق سجّل التثبيت باسم الدلال', (select count(*) from audit_log where org_id = :'oa' and action = 'fixno' and user_id = :'D') >= 7);
select t.chk('سجل التدقيق سجّل تعديل السجلات المثبّتة', exists (select 1 from audit_log where ref = '11' and action = 'edit'));

select t.run('المحاسب لا يثبّت أرقاماً', :'C', format($q$select fix_temp_nos(%L,'i','{-100009}')$q$, :'oa'), 'fail');
select t.run('الغريب لا يثبّت أرقاماً', :'E', format($q$select fix_temp_nos(%L,'i','{-100009}')$q$, :'oa'), 'fail');
select t.run('الدلال لا يكتب في جدول المؤقتات مباشرة', :'D', format($q$insert into temp_nos(org_id,k,tmp,val) values (%L,'i',-5,1)$q$, :'oa'), 'fail');
select t.run('الدلال لا يعدّل جدول المؤقتات', :'D', $q$update temp_nos set val = 1$q$, 'fail');
select t.run('أرقام موجبة تُتجاهل (لا تمس الأرقام النهائية)', :'O', format($q$select fix_temp_nos(%L,'i','{5,500}')$q$, :'oa'));
select t.chk('...وفواتير 5 و500 بقيت كما هي', (select string_agg(rec->>'inv', ',' order by app_id) from sales where app_id in ('old5','old500')) = '5,500');
select t.run('منشأة ب: نفس الرقم المؤقت مستقل', :'B', format($q$select fix_temp_nos(%L,'i','{-100001}')$q$, :'ob'));
select t.chk('...أخذ رقماً من عدّاد ب لا أ', (select val from temp_nos where org_id = :'ob' and tmp = -100001) = 11);

-- ========== 3) سجل التدقيق: المالك والمحاسب فقط ==========
select t.run('المالك يقرأ السجل', :'O', $q$select * from audit_log$q$);
select t.run('المحاسب يقرأ السجل', :'C', $q$select * from audit_log$q$);
update t.res set ok = ok and info <> 'rows=0' where name in ('المالك يقرأ السجل','المحاسب يقرأ السجل');
select t.run('الدلال لا يرى السجل', :'D', $q$select * from audit_log$q$, 'rows:0');
select t.run('الغريب لا يرى السجل', :'E', $q$select * from audit_log$q$, 'rows:0');
select t.run('الدلال ما زال يضيف عمليات (والسجل يُكتب)', :'D', format($q$insert into expenses(org_id,app_id,rec) values (%L,'e2','{"id":31,"d":"2026-12-10","a":1}')$q$, :'oa'));
select t.chk('...سطر التدقيق لإضافة الدلال موجود', exists (select 1 from audit_log where ref = 'e2' and action = 'add' and user_id = :'D'));
select t.run('أسماء الأعضاء للمالك', :'O', format($q$select * from audit_people(%L)$q$, :'oa'), 'rows:3');
select t.run('أسماء الأعضاء للمحاسب', :'C', format($q$select * from audit_people(%L)$q$, :'oa'), 'rows:3');
select t.run('الدلال لا يطلب أسماء التدقيق', :'D', format($q$select * from audit_people(%L)$q$, :'oa'), 'fail');
select t.run('الغريب لا يطلب أسماء التدقيق', :'E', format($q$select * from audit_people(%L)$q$, :'oa'), 'fail');
select t.run('anon لا يحجز أرقاماً', null, format($q$select reserve_nos(%L,'i',10)$q$, :'oa'), 'fail');

-- ========== 4) الدوال الداخلية لا تُستدعى مباشرة (ثغرة: execute التلقائي في Supabase) ==========
select t.run('المحاسب لا ينفّذ apply_temp_no (تغيير فاتورة 5 إلى 999)', :'C', format($q$select apply_temp_no(%L,'i',5,999)$q$, :'oa'), 'fail');
select t.run('الدلال لا ينفّذ apply_temp_no مباشرة', :'D', format($q$select apply_temp_no(%L,'i',5,999)$q$, :'oa'), 'fail');
select t.run('حتى المالك لا ينفّذ apply_temp_no مباشرة', :'O', format($q$select apply_temp_no(%L,'i',5,999)$q$, :'oa'), 'fail');
select t.run('الغريب لا ينفّذ apply_temp_no', :'E', format($q$select apply_temp_no(%L,'i',5,999)$q$, :'oa'), 'fail');
select t.chk('...وفاتورة 5 بقيت 5', (select rec->>'inv' from sales where app_id = 'old5') = '5');
select t.run('المحاسب لا ينفّذ max_used_no', :'C', format($q$select max_used_no(%L,'i')$q$, :'oa'), 'fail');
select t.run('الدلال لا ينفّذ max_used_no', :'D', format($q$select max_used_no(%L,'i')$q$, :'oa'), 'fail');
select t.run('الغريب لا ينفّذ max_used_no على منشأة غيره', :'E', format($q$select max_used_no(%L,'i')$q$, :'oa'), 'fail');
select t.run('الدلال لا ينفّذ tmp_txt', :'D', $q$select tmp_txt(-1)$q$, 'fail');
select t.run('الدلال لا ينفّذ دوال المشغّلات مباشرة', :'D', $q$select enforce_pin()$q$, 'fail');
-- طبقة الحماية الثانية داخل الدالة نفسها (لو أُعطيت execute بالخطأ مستقبلاً)
grant execute on function apply_temp_no(uuid, text, bigint, bigint), max_used_no(uuid, text) to authenticated;
select t.run('طبقة ثانية: المحاسب مرفوض داخل apply_temp_no حتى لو مُنح execute', :'C', format($q$select apply_temp_no(%L,'i',5,999)$q$, :'oa'), 'fail');
select t.run('طبقة ثانية: الدلال لا يثبّت رقماً غير موجود في temp_nos', :'D', format($q$select apply_temp_no(%L,'i',5,999)$q$, :'oa'), 'fail');
select t.run('طبقة ثانية: المحاسب مرفوض داخل max_used_no', :'C', format($q$select max_used_no(%L,'i')$q$, :'oa'), 'fail');
revoke execute on function apply_temp_no(uuid, text, bigint, bigint), max_used_no(uuid, text) from authenticated;
select t.chk('...وفاتورة 5 ما زالت 5', (select rec->>'inv' from sales where app_id = 'old5') = '5');
-- الدوال المقصودة ما زالت تعمل (وتستدعي الداخلية بصلاحية مالكها)
select t.run('reserve_nos ما زالت تعمل للدلال', :'D', format($q$select reserve_nos(%L,'q',10)$q$, :'oa'));
select t.run('fix_temp_nos ما زالت تعمل للدلال (تستدعي apply_temp_no داخلياً)', :'D', format($q$
  insert into sales(org_id,app_id,rec) values (%1$L,'40','{"id":40,"inv":-100020,"d":"2026-12-10","shop":"ع","q":1,"s":1,"b":1}');
  select fix_temp_nos(%1$L,'i','{-100020}')$q$, :'oa'));
select t.chk('...والسجل أخذ رقمه النهائي', (select (rec->>'inv')::bigint = (select val from temp_nos where tmp = -100020) and (rec->>'inv')::bigint > 0 from sales where app_id = '40'));
select t.run('المالك أيضاً يثبّت ويحجز', :'O', format($q$select fix_temp_nos(%L,'j','{-100021}'), reserve_nos(%L,'j',10)$q$, :'oa', :'oa'));

-- ========== 5) مراجعة شاملة: من ينفّذ ماذا في public ==========
-- القائمة المسموحة لـ authenticated (أي دالة أخرى = فشل الاختبار حتى نراجعها)
select t.chk('authenticated ينفّذ فقط القائمة المقصودة',
  (select coalesce(string_agg(p.proname, ',' order by p.proname), '') from pg_proc p
    where p.pronamespace = 'public'::regnamespace and has_function_privilege('authenticated', p.oid, 'execute'))
  = 'add_member,audit_people,create_org,fix_temp_nos,jn,list_members,my_role,next_no,remove_member,reserve_nos,riyadh_today,set_counter',
  (select string_agg(p.proname, ',' order by p.proname) from pg_proc p where p.pronamespace = 'public'::regnamespace and has_function_privilege('authenticated', p.oid, 'execute')));
select t.chk('anon لا ينفّذ أي دالة في public',
  not exists (select 1 from pg_proc p where p.pronamespace = 'public'::regnamespace and has_function_privilege('anon', p.oid, 'execute')),
  (select string_agg(p.proname, ',') from pg_proc p where p.pronamespace = 'public'::regnamespace and has_function_privilege('anon', p.oid, 'execute')));
select t.chk('كل دالة security definer متاحة لـ authenticated تفحص الدور بنفسها',
  not exists (select 1 from pg_proc p where p.pronamespace = 'public'::regnamespace and p.prosecdef
    and has_function_privilege('authenticated', p.oid, 'execute')
    and p.proname not in ('my_role')                        -- ترجع دور المستخدم نفسه فقط
    and p.prosrc !~ 'my_role\(' and p.prosrc !~ 'auth\.uid\(\)'),
  'يوجد دالة definer بلا فحص');
select t.chk('temp_nos: authenticated قراءة فقط', has_table_privilege('authenticated','temp_nos','select') and not has_table_privilege('authenticated','temp_nos','insert') and not has_table_privilege('authenticated','temp_nos','update') and not has_table_privilege('authenticated','temp_nos','delete') and not has_table_privilege('anon','temp_nos','select'));
select t.chk('المشغّلات ما زالت تعمل بعد سحب execute (created_by + سجل التدقيق)', (select created_by = :'D' from sales where app_id = '40') and exists (select 1 from audit_log where ref = '40' and action = 'add'));
select 'done';
