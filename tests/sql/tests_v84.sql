-- اختبارات v84: صلاحيات لكل مستخدم مفروضة من الخادم (العرض/الإضافة/التعديل/الحذف لكل قسم، منع الرفع، السبب الإلزامي،
-- قفل N ساعة من created_at الخادم، المسميات، إخفاء إيميل المالك، التحكم بالمنشأة للمالك فقط، عزل المنشآت) + الثغرات.
-- تُشغَّل على: prelude + schema + v67 + v68 + v69 + tests_v70_pre + v70 + v71 + v74 + v78 + tests_v84_pre + v84 + v84 ثم هذا الملف
-- (يجهّزها tests/sql/run_v84.sh)
\set O  'a0000000-0000-0000-0000-000000000001'
\set O2 'a0000000-0000-0000-0000-000000000002'
\set D  'd0000000-0000-0000-0000-000000000003'
\set C  'c0000000-0000-0000-0000-000000000004'
\set B  'b0000000-0000-0000-0000-000000000005'
\set E  'e0000000-0000-0000-0000-000000000006'
\set D2 'd0000000-0000-0000-0000-000000000008'
\set C2 'c0000000-0000-0000-0000-000000000009'
\set ALL '{"stock":"vaed","sales":"vaed","dmg":"vaed","ord":"vaed","vch":"vaed","exp":"vaed","box":"vaed","ob":"vaed","names":"vaed","acc":"v","rep":"v","aud":"v"}'
select id as oa from orgs where name = 'أ' \gset
select id as ob from orgs where name = 'ب' \gset

-- أدوات: عدد صفوف استعلام بصلاحية مستخدم، وقيمة، و upsert مثل التطبيق (PostgREST merge-duplicates)، وتعتيق سجل
create function t.cnt(u uuid, q text) returns bigint language plpgsql as $$
declare n bigint;
begin
 perform set_config('request.jwt.claim.sub', coalesce(u::text, ''), false);
 begin execute 'set local role authenticated'; execute 'select count(*) from (' || q || ') z' into n; execute 'reset role'; return n;
 exception when others then return -1; end;
end $$;
create function t.val(u uuid, q text) returns text language plpgsql as $$
declare v text;
begin
 perform set_config('request.jwt.claim.sub', coalesce(u::text, ''), false);
 begin execute 'set local role authenticated'; execute q into v; execute 'reset role'; return v;
 exception when others then return 'ERR:' || sqlstate || ':' || sqlerrm; end;
end $$;
create function t.up(tb text, k text, r text) returns text language sql as $$
 select format('insert into %I(org_id, app_id, rec) values (%L, %L, %L::jsonb) on conflict (org_id, app_id) do update set rec = excluded.rec',
               tb, (select id from orgs where name = 'أ'), k, r) $$;
create function t.age(tb text, k text, h int) returns void language plpgsql as $$
begin
 perform set_config('session_replication_role', 'replica', true);
 execute format('update %I set created_at = now() - make_interval(hours => %s) where app_id = %L', tb, h, k);
 perform set_config('session_replication_role', 'origin', true);
end $$;
create function t.recof(tb text, k text) returns jsonb language plpgsql as $$
declare r jsonb; begin execute format('select rec from %I where app_id = %L', tb, k) into r; return r; end $$;

-- ========== 1) البنية وإعادة التشغيل ==========
select t.chk('مشغّل b_perm على الجداول الأحد عشر', (select count(*) from pg_trigger where tgname = 'b_perm' and not tgisinternal) = 11);
select t.chk('ترتيب مشغّلات sales: b_perm بعد a_prep (created_at من الخادم قبل الفحص)',
  (select string_agg(tgname, ',' order by tgname) from pg_trigger where tgrelid = 'sales'::regclass and not tgisinternal) = 'a0_sub,a1_pw,a_prep,b_perm,b_pin,z_audit',
  (select string_agg(tgname, ',' order by tgname) from pg_trigger where tgrelid = 'sales'::regclass and not tgisinternal));
select t.chk('مشغّل c_sold (v74) باقٍ على stock', exists (select 1 from pg_trigger where tgrelid = 'stock'::regclass and tgname = 'c_sold'));
select t.chk('سياسات العرض/الإضافة/التعديل لكل جدول عمليات (33) ولا سياسة حذف',
  (select count(*) from pg_policies where tablename in ('sales','stock','vouchers','expenses','damages','journals','opening_bals','box_transfers','box_deposits','box_counts','orders')
    and policyname ~ '_(sel|ins|upd)$') = 33
  and not exists (select 1 from pg_policies where tablename in ('sales','stock','vouchers','expenses','damages','journals','opening_bals','box_transfers','box_deposits','box_counts','orders') and cmd = 'DELETE'));
select t.chk('job_titles بلا صلاحية مباشرة لأحد', not has_table_privilege('authenticated', 'job_titles', 'select') and not has_table_privilege('anon', 'job_titles', 'select')
  and not has_table_privilege('authenticated', 'job_titles', 'insert'));
select t.chk('members: لا كتابة مباشرة (الصلاحيات عبر الدوال فقط)', not has_table_privilege('authenticated', 'members', 'update') and not has_table_privilege('authenticated', 'members', 'insert'));
select t.chk('إعادة التشغيل: lock_hours عمود واحد وقيد واحد', (select count(*) from pg_constraint where conname = 'orgs_lock_hours_ok') = 1);
select t.chk('دوال الترقيم فيها فحص num_ok (التعريف الكامل)', (select bool_and(prosrc like '%num_ok%') from pg_proc where proname in ('reserve_nos','fix_temp_nos','apply_temp_no','max_used_no')));

-- ========== 2) الترحيل: لا شيء كُتب، والقيم الافتراضية ==========
select t.chk('الأعضاء الحاليون بلا تخصيص (perms/title/الخياران = null)', not exists (select 1 from members where perms is not null or title_id is not null or need_reason is not null or lock_own is not null));
select t.chk('lock_hours = 12 افتراضياً', (select lock_hours from orgs where id = :'oa') = 12);
select t.chk('my_perms للموظف = الافتراضي', t.val(:'D', format('select my_perms(%L)->>''grid''', :'oa'))::jsonb = '{"stock":"vaed","sales":"aed","dmg":"aed","ord":"vaed","names":"va"}'::jsonb,
  t.val(:'D', format('select my_perms(%L)::text', :'oa')));
select t.chk('...الموظف: قفل نعم، سبب لا', t.val(:'D', format('select (my_perms(%L)->>''lock'') || (my_perms(%1$L)->>''reason'')', :'oa')) = 'truefalse');
select t.chk('my_perms للمحاسب = عرض+تعديل+حذف بلا إضافة، سبب نعم', t.val(:'C', format('select my_perms(%L)->''grid''->>''sales'' || (my_perms(%1$L)->>''reason'') || (my_perms(%1$L)->>''lock'')', :'oa')) = 'vedtruefalse');
select t.chk('my_perms للمالك = كل شيء', t.val(:'O2', format('select my_perms(%L)->''grid''->>''vch''', :'oa')) = 'vaed');
select t.chk('my_perms لغير العضو مرفوضة', t.st(:'E', format('select my_perms(%L)', :'oa')) = '42501');
select t.chk('عمليات ما قبل التحديث باقية بأصحابها', (select count(*) from sales where org_id = :'oa') = 3
  and (select created_by from sales where app_id = 'd1') = :'D');

-- ========== 3) العرض (ع) ==========
select t.chk('المالك يرى كل المبيعات', t.cnt(:'O', 'select 1 from sales') = 3);
select t.chk('المحاسب يرى كل المبيعات (ع)', t.cnt(:'C', 'select 1 from sales') = 3);
select t.chk('الموظف يرى فواتيره هو فقط (لا ع للبيع)', t.cnt(:'D', 'select 1 from sales') = 1 and t.val(:'D', 'select app_id from sales') = 'd1');
select t.chk('الموظف الثاني لا يرى فواتير الأول', t.cnt(:'D2', 'select 1 from sales where app_id = ''d1''') = 0);
select t.chk('الموظف يرى دفعات المخزون (ع للمخزون)', t.cnt(:'D', 'select 1 from stock') = 1);
select t.chk('الموظف لا يرى السندات ولا المصاريف', t.cnt(:'D', 'select 1 from vouchers') = 0 and t.cnt(:'D', 'select 1 from expenses') = 0);
select t.chk('الموظف يرى الطلبات (ع)', t.cnt(:'D', 'select 1 from orders') = 1);
select t.chk('الأسماء والأصناف يقرؤها كل عضو', t.cnt(:'D', 'select 1 from parties') >= 0 and t.st(:'D', 'select * from parties') = 'ok');
select t.chk('عزل: مالك منشأة أخرى لا يرى شيئاً', t.cnt(:'B', format('select 1 from sales where org_id = %L', :'oa')) = 0
  and t.cnt(:'B', format('select 1 from stock where org_id = %L', :'oa')) = 0);
select t.chk('عزل: غير العضو لا يرى شيئاً', t.cnt(:'E', 'select 1 from sales') = 0 and t.cnt(:'E', 'select 1 from orders') = 0);

-- ========== 4) الإضافة (إ) ==========
select t.chk('الموظف يضيف فاتورة بيع (إ)', t.st(:'D', t.up('sales', 'd2', '{"id":"d2","inv":101,"d":"2026-12-02","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"src":"stock","bid":"b1","x":0}')) = 'ok');
select t.chk('الموظف يضيف سند القبض المولّد من فاتورته', t.st(:'D', t.up('vouchers', 'dv2', '{"id":"dv2","k":"q","no":30,"d":"2026-12-02","w":"محل","a":7,"m":"cash","si":101,"auto":1,"x":0}')) = 'ok');
select t.chk('الموظف لا يضيف سنداً عاماً (لا إ للسندات) — 42501', t.st(:'D', t.up('vouchers', 'dv3', '{"id":"dv3","k":"s","no":31,"d":"2026-12-02","w":"مكتب","a":500,"m":"cash","x":0}')) = '42501');
select t.chk('ثغرة: سند بربط وهمي بفاتورة غير موجودة مرفوض', t.st(:'D', t.up('vouchers', 'dv4', '{"id":"dv4","k":"s","no":32,"d":"2026-12-02","w":"مكتب","a":500,"m":"cash","si":99999,"x":0}')) = '42501');
select t.chk('ثغرة: سند مربوط بفاتورة موظف آخر مرفوض', t.st(:'D', t.up('vouchers', 'dv5', '{"id":"dv5","k":"q","no":33,"d":"2026-12-02","w":"بقالة","a":5,"m":"cash","si":200,"x":0}')) = '42501');
select t.chk('الموظف لا يضيف بنداً على فاتورة موظف آخر (نفس رقم الفاتورة)', t.st(:'D', t.up('sales', 'd3', '{"id":"d3","inv":200,"d":"2026-12-02","shop":"بقالة","item":"طماطم","q":1,"b":5,"s":7,"src":"stock","bid":"b1","x":0}')) = '42501');
select t.chk('المحاسب لا يضيف (الإضافة مغلقة افتراضياً)', t.st(:'C', t.up('sales', 'c1', '{"id":"c1","inv":300,"d":"2026-12-02","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"x":0}')) = '42501');
select t.chk('المحاسب لا يحجز أرقاماً بدون إضافة', t.st(:'C', format('select reserve_nos(%L, ''i'', 5)', :'oa')) = '42501');
select t.chk('الموظف يحجز أرقاماً', t.st(:'D', format('select reserve_nos(%L, ''i'', 5)', :'oa')) = 'ok');
select t.chk('الموظف يضيف اسماً جديداً (الأسماء: ع إ)', t.st(:'D', format($q$insert into parties(org_id, kind, name) values (%L, 'shop', 'عميل الموظف')$q$, :'oa')) = 'ok');
select t.chk('المحاسب لا يضيف اسماً (لا إ)', t.st(:'C', format($q$insert into parties(org_id, kind, name) values (%L, 'shop', 'عميل المحاسب')$q$, :'oa')) = '42501');
select t.chk('الموظف لا يضيف رصيداً افتتاحياً', t.st(:'D', t.up('opening_bals', 'ob1', '{"id":"ob1","t":"shop","n":"محل","a":10,"x":0}')) = '42501');
select t.chk('الموظف لا يضيف تحويل صندوق', t.st(:'D', t.up('box_transfers', 'bt1', '{"id":"bt1","d":"2026-12-02","a":10,"x":0}')) = '42501');

-- ========== 5) created_at من الخادم لا من الجهاز ==========
select t.chk('الموظف يرسل created_at قديماً و created_by لغيره: يُتجاهلان', t.st(:'D',
  format($q$insert into sales(org_id, app_id, rec, created_at, created_by) values (%L, 'd9', '{"id":"d9","inv":109,"d":"2026-12-02","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"x":0}', now() - interval '30 days', %L)$q$, :'oa', :'O')) = 'ok');
select t.chk('...المخزَّن: created_at = الآن و created_by = الموظف', (select created_at > now() - interval '1 minute' and created_by = :'D' from sales where app_id = 'd9'));
select t.chk('...ولا يتغيّر created_at بالتعديل حتى لو أُرسل', t.st(:'D', format($q$update sales set created_at = now() + interval '5 days', rec = rec || '{"q":2}' where app_id = 'd9'$q$)) = 'ok');
select t.chk('...created_at بعد التعديل كما هو', (select created_at < now() + interval '1 minute' from sales where app_id = 'd9'));

-- ========== 6) التعديل (ت) والحذف (ح) للموظف: سجله فقط ==========
select t.chk('الموظف يعدّل فاتورته', t.st(:'D', t.up('sales', 'd1', '{"id":"d1","inv":100,"d":"2026-12-01","shop":"محل","item":"طماطم","q":3,"b":5,"s":7,"src":"stock","bid":"b1","x":0}')) = 'ok');
select t.chk('الموظف لا يعدّل فاتورة المالك (upsert مرفوض)', t.st(:'D', t.up('sales', 'o1', '{"id":"o1","inv":90,"q":1,"x":0}')) <> 'ok');
select t.chk('...ولا بـ update مباشر (0 صفوف، لا يراها)', t.cnt(:'D', 'select 1 from sales where app_id = ''o1''') = 0
  and t.st(:'D', $q$update sales set rec = rec || '{"q":1}' where app_id = 'o1'$q$) = 'ok' and (t.recof('sales', 'o1') ->> 'q') = '3');
select t.chk('الموظف لا يعدّل فاتورة موظف آخر', t.st(:'D2', t.up('sales', 'd1', '{"id":"d1","inv":100,"q":9,"x":0}')) <> 'ok' and (t.recof('sales', 'd1') ->> 'q') = '3');
select t.chk('الموظف يحذف (يلغي) فاتورته (ح)', t.st(:'D', t.up('sales', 'd2', '{"id":"d2","inv":101,"d":"2026-12-02","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"src":"stock","bid":"b1","x":1}')) = 'ok');
select t.chk('الطلبات مشتركة: الموظف يعدّل طلب المالك (المتوفر)', t.st(:'D', t.up('orders', 'r1', '{"id":"r1","d":"2026-12-01","shop":"محل","L":[{"item":"طماطم","q":5,"a":4}],"x":0}')) = 'ok');

-- ========== 7) قفل N ساعة ==========
select t.age('sales', 'd1', 13);
select t.chk('بعد 13 ساعة: الموظف لا يعدّل فاتورته — TJLCK', t.st(:'D', t.up('sales', 'd1', '{"id":"d1","inv":100,"d":"2026-12-01","shop":"محل","item":"طماطم","q":4,"b":5,"s":7,"src":"stock","bid":"b1","x":0}')) = 'TJLCK');
select t.chk('...ولا يحذفها — TJLCK', t.st(:'D', t.up('sales', 'd1', '{"id":"d1","inv":100,"d":"2026-12-01","shop":"محل","item":"طماطم","q":3,"b":5,"s":7,"src":"stock","bid":"b1","x":1}')) = 'TJLCK');
select t.chk('...ولا يضيف بنداً عليها — TJLCK', t.st(:'D', t.up('sales', 'd4', '{"id":"d4","inv":100,"d":"2026-12-01","shop":"محل","item":"خيار","q":1,"b":5,"s":7,"x":0}')) = 'TJLCK');
select t.chk('...ولا يضيف سنداً مولّداً منها — TJLCK', t.st(:'D', t.up('vouchers', 'dv6', '{"id":"dv6","k":"q","no":34,"d":"2026-12-01","w":"محل","a":5,"m":"cash","si":100,"x":0}')) = 'TJLCK');
do $$ begin
  perform set_config('request.jwt.claim.sub', 'd0000000-0000-0000-0000-000000000003', false);
  set local role authenticated;
  perform 1 from sales; update sales set rec = rec || '{"q":5}' where app_id = 'd1';
  reset role; insert into t.res(name, ok, info) values ('...والرسالة عربية واضحة', false, 'نجحت');
exception when others then
  insert into t.res(name, ok, info) values ('...والرسالة عربية واضحة', sqlerrm like 'المستند مقفل: مضى أكثر من 12 ساعة على تسجيله%', sqlerrm);
end $$;
reset role;
select t.age('sales', 'd9', 11);
select t.chk('قبل انتهاء المدة (11 ساعة): يعدّل', t.st(:'D', t.up('sales', 'd9', '{"id":"d9","inv":109,"d":"2026-12-02","shop":"محل","item":"طماطم","q":3,"b":5,"s":7,"x":0}')) = 'ok');
select t.chk('المالك يعدّل فاتورة الموظف المقفلة', t.st(:'O', t.up('sales', 'd1', '{"id":"d1","inv":100,"d":"2026-12-01","shop":"محل","item":"طماطم","q":4,"b":5,"s":7,"src":"stock","bid":"b1","x":0}')) = 'ok');
select t.chk('الموظف لا يغيّر المدة', t.st(:'D', format('select set_lock_hours(%L, 48)', :'oa')) = '42501');
select t.chk('المحاسب لا يغيّر المدة', t.st(:'C', format('select set_lock_hours(%L, 48)', :'oa')) = '42501');
select t.chk('مدة غير صالحة مرفوضة', t.st(:'O', format('select set_lock_hours(%L, 0)', :'oa')) <> 'ok' and t.st(:'O', format('select set_lock_hours(%L, 721)', :'oa')) <> 'ok');
select t.chk('المالك يجعل المدة 24 ساعة', t.st(:'O', format('select set_lock_hours(%L, 24)', :'oa')) = 'ok');
select t.chk('...فيسري فوراً: فاتورة عمرها 13 ساعة صارت قابلة للتعديل', t.st(:'D', t.up('sales', 'd1', '{"id":"d1","inv":100,"d":"2026-12-01","shop":"محل","item":"طماطم","q":5,"b":5,"s":7,"src":"stock","bid":"b1","x":0}')) = 'ok');
select t.chk('...وسُجّل التغيير في التدقيق (قبل ← بعد)', exists (select 1 from audit_log where action = 'lock_hours' and note like '%12 ← 24%' and user_id = :'O'));
select t.age('sales', 'd1', 25);
select t.chk('بعد 25 ساعة (والمدة 24): مقفل', t.st(:'D', t.up('sales', 'd1', '{"id":"d1","inv":100,"q":6,"x":0}')) = 'TJLCK');
select t.chk('المالك يلغي القفل لهذا الموظف (lock_own=false)', t.st(:'O', format('select perm_set(%L, %L, null, null, null, false)', :'oa', :'D')) = 'ok');
select t.chk('...فيعدّل سجله القديم', t.st(:'D', t.up('sales', 'd1', '{"id":"d1","inv":100,"d":"2026-12-01","shop":"محل","item":"طماطم","q":5,"b":5,"s":7,"src":"stock","bid":"b1","x":0}')) = 'ok');
select t.chk('...لكن يبقى «سجله فقط» (فاتورة المالك مرفوضة)', t.st(:'D', t.up('sales', 'o1', '{"id":"o1","inv":90,"q":1,"x":0}')) <> 'ok');
select t.chk('المالك يرجع القفل (lock_own = يرث)', t.st(:'O', format('select perm_set(%L, %L, null, null, null, null)', :'oa', :'D')) = 'ok');
select t.chk('عملية أوفلاين رُفعت الآن: المدة تبدأ من وصولها (تُعدَّل فوراً)', t.st(:'D', t.up('sales', 'd10', '{"id":"d10","inv":110,"d":"2026-11-01","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"bt":1700000000000,"x":0}')) = 'ok'
  and t.st(:'D', t.up('sales', 'd10', '{"id":"d10","inv":110,"d":"2026-11-01","shop":"محل","item":"طماطم","q":2,"b":5,"s":7,"bt":1700000000000,"x":0}')) = 'ok');
select t.chk('رقم مؤقت (بدون اتصال) يُرفع', t.st(:'D', t.up('sales', 'dt1', '{"id":"dt1","inv":-100001,"d":"2026-12-02","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"x":0}')) = 'ok');
select t.age('sales', 'dt1', 30);
select t.chk('تثبيت الرقم المؤقت لسجل مقفل يعمل (يغيّر الرقم فقط)', t.st(:'D', format('select fix_temp_nos(%L, ''i'', array[-100001]::bigint[])', :'oa')) = 'ok'
  and (t.recof('sales', 'dt1') ->> 'inv')::bigint > 0);
select t.chk('...لكن تعديل غير الرقم بعدها مقفل', t.st(:'D', format($q$update sales set rec = rec || '{"q":9}' where app_id = 'dt1'$q$)) = 'TJLCK');

-- ========== 7ب) إصلاح v84: نقل سجل لمستند/قسم آخر بالتعديل = إضافة على الجديد (نفس فحوص الإضافة) ==========
-- الحالة هنا: المدة 24 ساعة، d1 (فاتورة الموظف 100) عمرها 25 ساعة = مقفلة، e1 (فاتورة D2 رقم 200) حديثة
select t.chk('تجهيز: بنود حديثة للموظف (112، 113) — مقبولة', t.st(:'D', t.up('sales', 'd12', '{"id":"d12","inv":112,"d":"2026-12-03","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"x":0}')) = 'ok'
  and t.st(:'D', t.up('sales', 'd13', '{"id":"d13","inv":113,"d":"2026-12-03","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"x":0}')) = 'ok');
select t.chk('ثغرة (1): الموظف ينقل بنده الحديث إلى فاتورته المقفلة 100 بتغيير inv — TJLCK', t.st(:'D', t.up('sales', 'd12', '{"id":"d12","inv":100,"d":"2026-12-03","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"x":0}')) = 'TJLCK'
  and (t.recof('sales', 'd12') ->> 'inv') = '112');
select t.chk('...ولا بـ update مباشر — TJLCK', t.st(:'D', $q$update sales set rec = rec || '{"inv":100}' where app_id = 'd12'$q$) = 'TJLCK');
select t.chk('ثغرة (2): الموظف ينقل بنده إلى فاتورة موظف آخر (200) — 42501', t.st(:'D', t.up('sales', 'd12', '{"id":"d12","inv":200,"d":"2026-12-03","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"x":0}')) = '42501'
  and (t.recof('sales', 'd12') ->> 'inv') = '112');
select t.chk('قبل القفل: ينقل بنده إلى فاتورته الحديثة (113) — مقبول', t.st(:'D', t.up('sales', 'd12', '{"id":"d12","inv":113,"d":"2026-12-03","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"x":0}')) = 'ok');
select t.chk('...وإلى رقم فاتورة جديد فارغ — مقبول', t.st(:'D', t.up('sales', 'd12', '{"id":"d12","inv":114,"d":"2026-12-03","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"x":0}')) = 'ok');
select t.age('sales', 'd13', 30);
select t.chk('بعد القفل: نفس النقل إلى 113 (صارت مقفلة) — TJLCK', t.st(:'D', t.up('sales', 'd12', '{"id":"d12","inv":113,"d":"2026-12-03","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"x":0}')) = 'TJLCK');
select t.chk('المالك ينقل بنداً لفاتورة مقفلة — مقبول (لا قفل على المالك)', t.st(:'O', t.up('sales', 'd12', '{"id":"d12","inv":113,"d":"2026-12-03","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"x":0}')) = 'ok'
  and t.st(:'O', t.up('sales', 'd12', '{"id":"d12","inv":114,"d":"2026-12-03","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"x":0}')) = 'ok');
-- (3) السندات المولّدة
select t.chk('تجهيز: سند قبض للموظف مولّد من فاتورته 114 — مقبول', t.st(:'D', t.up('vouchers', 'dv7', '{"id":"dv7","k":"q","no":37,"d":"2026-12-03","w":"محل","a":7,"m":"cash","si":114,"x":0}')) = 'ok');
select t.chk('ثغرة (3): نقل السند (si) إلى فاتورة مقفلة — TJLCK', t.st(:'D', t.up('vouchers', 'dv7', '{"id":"dv7","k":"q","no":37,"d":"2026-12-03","w":"محل","a":7,"m":"cash","si":100,"x":0}')) = 'TJLCK'
  and (t.recof('vouchers', 'dv7') ->> 'si') = '114');
select t.chk('...إلى فاتورة موظف آخر — 42501', t.st(:'D', t.up('vouchers', 'dv7', '{"id":"dv7","k":"q","no":37,"d":"2026-12-03","w":"محل","a":7,"m":"cash","si":200,"x":0}')) = '42501');
select t.chk('...بـ inv بدل si إلى فاتورة موظف آخر — 42501', t.st(:'D', t.up('vouchers', 'dv7', '{"id":"dv7","k":"q","no":37,"d":"2026-12-03","w":"محل","a":7,"m":"cash","inv":200,"x":0}')) = '42501');
select t.chk('...إلى فاتورة غير موجودة — 42501 (كما في الإضافة)', t.st(:'D', t.up('vouchers', 'dv7', '{"id":"dv7","k":"q","no":37,"d":"2026-12-03","w":"محل","a":7,"m":"cash","si":9999,"x":0}')) = '42501'
  and (t.recof('vouchers', 'dv7') ->> 'si') = '114');
-- (4) فواتير المشتريات (pi) في stock
select t.chk('تجهيز: دفعات للموظف (م-70، م-71) ولموظف آخر (م-80)', t.st(:'D', t.up('stock', 'ds1', '{"id":"ds1","no":70,"pi":70,"d":"2026-12-03","item":"خيار","off":"مكتب","q":10,"b":3,"x":0}')) = 'ok'
  and t.st(:'D', t.up('stock', 'ds2', '{"id":"ds2","no":71,"pi":71,"d":"2026-12-03","item":"خيار","off":"مكتب","q":10,"b":3,"x":0}')) = 'ok'
  and t.st(:'D2', t.up('stock', 'es1', '{"id":"es1","no":80,"pi":80,"d":"2026-12-03","item":"بصل","off":"مكتب","q":10,"b":3,"x":0}')) = 'ok');
select t.age('stock', 'ds1', 30);
select t.chk('ثغرة (4): نقل دفعة (pi) إلى فاتورة مشتريات مقفلة — TJLCK', t.st(:'D', t.up('stock', 'ds2', '{"id":"ds2","no":71,"pi":70,"d":"2026-12-03","item":"خيار","off":"مكتب","q":10,"b":3,"x":0}')) = 'TJLCK'
  and (t.recof('stock', 'ds2') ->> 'pi') = '71');
select t.chk('...إلى فاتورة مشتريات موظف آخر — 42501', t.st(:'D', t.up('stock', 'ds2', '{"id":"ds2","no":71,"pi":80,"d":"2026-12-03","item":"خيار","off":"مكتب","q":10,"b":3,"x":0}')) = '42501');
select t.chk('...إلى رقم مشتريات جديد — مقبول', t.st(:'D', t.up('stock', 'ds2', '{"id":"ds2","no":71,"pi":72,"d":"2026-12-03","item":"خيار","off":"مكتب","q":10,"b":3,"x":0}')) = 'ok');
select t.chk('تجهيز: سند صرف مولّد من مشترياته م-72', t.st(:'D', t.up('vouchers', 'dv8', '{"id":"dv8","k":"s","no":38,"d":"2026-12-03","w":"مكتب","a":30,"m":"cash","pi":72,"x":0}')) = 'ok');
select t.chk('...نقل السند (pi) إلى مشتريات مقفلة — TJLCK، وموظف آخر — 42501', t.st(:'D', t.up('vouchers', 'dv8', '{"id":"dv8","k":"s","no":38,"d":"2026-12-03","w":"مكتب","a":30,"m":"cash","pi":70,"x":0}')) = 'TJLCK'
  and t.st(:'D', t.up('vouchers', 'dv8', '{"id":"dv8","k":"s","no":38,"d":"2026-12-03","w":"مكتب","a":30,"m":"cash","pi":80,"x":0}')) = '42501');
-- (ج) مسارات مشابهة: تغيير القسم، ومنشئ السجل
select t.chk('مسار مشابه: المحاسب (بلا «إ» في البيع) يحوّل سنداً عاماً إلى سند فاتورة بيع بإضافة si — 42501', t.st(:'C', t.up('vouchers', 'v1', '{"id":"v1","k":"s","no":5,"d":"2026-12-01","w":"مكتب","a":100,"m":"cash","si":90,"x":0,"_why":{"t":"ربط","n":"w7"}}')) = '42501'
  and not (t.recof('vouchers', 'v1') ? 'si'));
select t.chk('...وبدون si يعدّل السند نفسه بسبب — مقبول', t.st(:'C', t.up('vouchers', 'v1', '{"id":"v1","k":"s","no":5,"d":"2026-12-01","w":"مكتب","a":101,"m":"cash","x":0,"_why":{"t":"تصحيح","n":"w8"}}')) = 'ok');
select t.chk('مسار مشابه: الموظف يغيّر created_by لسجله بالتعديل — يُتجاهل (يبقى منشئه)', t.st(:'D', format($q$update sales set created_by = %L, rec = rec || '{"q":2}' where app_id = 'd12'$q$, :'D2')) = 'ok'
  and (select created_by from sales where app_id = 'd12') = :'D');
-- (د) perm_set: الرجوع للافتراضي (g = null) لا يرفع الموظف فوق المحاسب
select t.chk('تجهيز: المحاسب يسحب «إ» المخزون من الموظف (تخصيص)', t.st(:'C', format('select perm_set(%L, %L, null, ''{"stock":"ved","sales":"aed","dmg":"aed","ord":"vaed","names":"va"}'', null, null)', :'oa', :'D')) = 'ok');
select t.chk('(د) المحاسب يرجع الموظف للافتراضي (g = null) وفيه «إ» المخزون الذي لا يملكه — 42501', t.st(:'C', format('select perm_set(%L, %L, null, null, null, null)', :'oa', :'D')) = '42501'
  and (select perms ->> 'stock' from members where org_id = :'oa' and user_id = :'D') = 'ved');
select t.chk('...المالك يرجعه للافتراضي — مقبول', t.st(:'O', format('select perm_set(%L, %L, null, null, null, null)', :'oa', :'D')) = 'ok');
select t.chk('...والمحاسب يرسل g = null والافتراضي ⊆ الحالية — مقبول', t.st(:'C', format('select perm_set(%L, %L, null, null, null, null)', :'oa', :'D')) = 'ok');

-- ========== 7ج) إصلاح 2: شكل رقم المستند (inv/pi/si) — أي شكل لا يفهمه jn() مرفوض عند الإضافة والتعديل ==========
-- قبل الإصلاح: inv=100.0 أو " 100" يظهر في الفاتورة 100 عند التطبيق (مساواة JavaScript) لكن jn() ترجع null فلا يُفحص القفل/المستند
-- t.bad: الكتابة تُرفض بالرسالة نفسها «رقم المستند غير صالح» (لا برفض آخر من القفل أو المستند)
create function t.bad(u uuid, q text) returns boolean language sql as $$ select t.val(u, q || ' returning ''ok''') = 'ERR:42501:رقم المستند غير صالح' $$;
select t.chk('تجهيز: سجلات حديثة للموظف (بيع 115، دفعة م-73، سند للفاتورة 115)', t.st(:'D', t.up('sales', 'dq1', '{"id":"dq1","inv":115,"d":"2026-12-03","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"x":0}')) = 'ok'
  and t.st(:'D', t.up('stock', 'dq2', '{"id":"dq2","no":73,"pi":73,"d":"2026-12-03","item":"خيار","off":"مكتب","q":5,"b":3,"x":0}')) = 'ok'
  and t.st(:'D', t.up('vouchers', 'dq3', '{"id":"dq3","k":"q","no":39,"d":"2026-12-03","w":"محل","a":7,"m":"cash","si":115,"x":0}')) = 'ok'
  and t.st(:'D', t.up('vouchers', 'dq4', '{"id":"dq4","k":"s","no":41,"d":"2026-12-03","w":"مكتب","a":15,"m":"cash","pi":73,"x":0}')) = 'ok');
select t.chk('INSERT sales.inv بالأشكال 100.0 و" 100" و"1e2" و"0x64" و[100] و["100"] و{} و true — كلها 42501', t.bad(:'D', t.up('sales', 'bq1', '{"id":"bq1","inv":100.0,"d":"2026-12-03","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"x":0}')) and t.bad(:'D', t.up('sales', 'bq2', '{"id":"bq2","inv":" 100","d":"2026-12-03","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"x":0}')) and t.bad(:'D', t.up('sales', 'bq3', '{"id":"bq3","inv":"1e2","d":"2026-12-03","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"x":0}')) and t.bad(:'D', t.up('sales', 'bq4', '{"id":"bq4","inv":"0x64","d":"2026-12-03","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"x":0}')) and t.bad(:'D', t.up('sales', 'bq5', '{"id":"bq5","inv":[100],"d":"2026-12-03","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"x":0}')) and t.bad(:'D', t.up('sales', 'bq6', '{"id":"bq6","inv":["100"],"d":"2026-12-03","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"x":0}')) and t.bad(:'D', t.up('sales', 'bq7', '{"id":"bq7","inv":{},"d":"2026-12-03","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"x":0}')) and t.bad(:'D', t.up('sales', 'bq8', '{"id":"bq8","inv":true,"d":"2026-12-03","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"x":0}')),
  (select count(*)::text from sales where app_id like 'bq%'));
select t.chk('UPDATE sales.inv لسجل حديث إلى نفس الأشكال — كلها 42501 والسجل كما هو', t.bad(:'D', $q$update sales set rec = jsonb_set(rec, '{inv}', '100.0'::jsonb) where app_id = 'dq1'$q$) and t.bad(:'D', $q$update sales set rec = jsonb_set(rec, '{inv}', '" 100"'::jsonb) where app_id = 'dq1'$q$) and t.bad(:'D', $q$update sales set rec = jsonb_set(rec, '{inv}', '"1e2"'::jsonb) where app_id = 'dq1'$q$) and t.bad(:'D', $q$update sales set rec = jsonb_set(rec, '{inv}', '"0x64"'::jsonb) where app_id = 'dq1'$q$) and t.bad(:'D', $q$update sales set rec = jsonb_set(rec, '{inv}', '[100]'::jsonb) where app_id = 'dq1'$q$) and t.bad(:'D', $q$update sales set rec = jsonb_set(rec, '{inv}', '["100"]'::jsonb) where app_id = 'dq1'$q$) and t.bad(:'D', $q$update sales set rec = jsonb_set(rec, '{inv}', '{}'::jsonb) where app_id = 'dq1'$q$) and t.bad(:'D', $q$update sales set rec = jsonb_set(rec, '{inv}', 'true'::jsonb) where app_id = 'dq1'$q$)
  and doc_no_ok(t.recof('sales', 'dq1') -> 'inv'));
select t.chk('INSERT stock.pi بالأشكال 100.0 و" 100" و"1e2" و"0x64" و[100] و["100"] و{} و true — كلها 42501', t.bad(:'D', t.up('stock', 'bq9', '{"id":"bq9","no":74,"pi":100.0,"d":"2026-12-03","item":"خيار","off":"مكتب","q":1,"b":3,"x":0}')) and t.bad(:'D', t.up('stock', 'bq10', '{"id":"bq10","no":74,"pi":" 100","d":"2026-12-03","item":"خيار","off":"مكتب","q":1,"b":3,"x":0}')) and t.bad(:'D', t.up('stock', 'bq11', '{"id":"bq11","no":74,"pi":"1e2","d":"2026-12-03","item":"خيار","off":"مكتب","q":1,"b":3,"x":0}')) and t.bad(:'D', t.up('stock', 'bq12', '{"id":"bq12","no":74,"pi":"0x64","d":"2026-12-03","item":"خيار","off":"مكتب","q":1,"b":3,"x":0}')) and t.bad(:'D', t.up('stock', 'bq13', '{"id":"bq13","no":74,"pi":[100],"d":"2026-12-03","item":"خيار","off":"مكتب","q":1,"b":3,"x":0}')) and t.bad(:'D', t.up('stock', 'bq14', '{"id":"bq14","no":74,"pi":["100"],"d":"2026-12-03","item":"خيار","off":"مكتب","q":1,"b":3,"x":0}')) and t.bad(:'D', t.up('stock', 'bq15', '{"id":"bq15","no":74,"pi":{},"d":"2026-12-03","item":"خيار","off":"مكتب","q":1,"b":3,"x":0}')) and t.bad(:'D', t.up('stock', 'bq16', '{"id":"bq16","no":74,"pi":true,"d":"2026-12-03","item":"خيار","off":"مكتب","q":1,"b":3,"x":0}')),
  (select count(*)::text from stock where app_id like 'bq%'));
select t.chk('UPDATE stock.pi لسجل حديث إلى نفس الأشكال — كلها 42501 والسجل كما هو', t.bad(:'D', $q$update stock set rec = jsonb_set(rec, '{pi}', '100.0'::jsonb) where app_id = 'dq2'$q$) and t.bad(:'D', $q$update stock set rec = jsonb_set(rec, '{pi}', '" 100"'::jsonb) where app_id = 'dq2'$q$) and t.bad(:'D', $q$update stock set rec = jsonb_set(rec, '{pi}', '"1e2"'::jsonb) where app_id = 'dq2'$q$) and t.bad(:'D', $q$update stock set rec = jsonb_set(rec, '{pi}', '"0x64"'::jsonb) where app_id = 'dq2'$q$) and t.bad(:'D', $q$update stock set rec = jsonb_set(rec, '{pi}', '[100]'::jsonb) where app_id = 'dq2'$q$) and t.bad(:'D', $q$update stock set rec = jsonb_set(rec, '{pi}', '["100"]'::jsonb) where app_id = 'dq2'$q$) and t.bad(:'D', $q$update stock set rec = jsonb_set(rec, '{pi}', '{}'::jsonb) where app_id = 'dq2'$q$) and t.bad(:'D', $q$update stock set rec = jsonb_set(rec, '{pi}', 'true'::jsonb) where app_id = 'dq2'$q$)
  and doc_no_ok(t.recof('stock', 'dq2') -> 'pi'));
select t.chk('INSERT vouchers.si بالأشكال 100.0 و" 100" و"1e2" و"0x64" و[100] و["100"] و{} و true — كلها 42501', t.bad(:'D', t.up('vouchers', 'bq17', '{"id":"bq17","k":"q","no":42,"d":"2026-12-03","w":"محل","a":1,"m":"cash","si":100.0,"x":0}')) and t.bad(:'D', t.up('vouchers', 'bq18', '{"id":"bq18","k":"q","no":42,"d":"2026-12-03","w":"محل","a":1,"m":"cash","si":" 100","x":0}')) and t.bad(:'D', t.up('vouchers', 'bq19', '{"id":"bq19","k":"q","no":42,"d":"2026-12-03","w":"محل","a":1,"m":"cash","si":"1e2","x":0}')) and t.bad(:'D', t.up('vouchers', 'bq20', '{"id":"bq20","k":"q","no":42,"d":"2026-12-03","w":"محل","a":1,"m":"cash","si":"0x64","x":0}')) and t.bad(:'D', t.up('vouchers', 'bq21', '{"id":"bq21","k":"q","no":42,"d":"2026-12-03","w":"محل","a":1,"m":"cash","si":[100],"x":0}')) and t.bad(:'D', t.up('vouchers', 'bq22', '{"id":"bq22","k":"q","no":42,"d":"2026-12-03","w":"محل","a":1,"m":"cash","si":["100"],"x":0}')) and t.bad(:'D', t.up('vouchers', 'bq23', '{"id":"bq23","k":"q","no":42,"d":"2026-12-03","w":"محل","a":1,"m":"cash","si":{},"x":0}')) and t.bad(:'D', t.up('vouchers', 'bq24', '{"id":"bq24","k":"q","no":42,"d":"2026-12-03","w":"محل","a":1,"m":"cash","si":true,"x":0}')),
  (select count(*)::text from vouchers where app_id like 'bq%'));
select t.chk('UPDATE vouchers.si لسجل حديث إلى نفس الأشكال — كلها 42501 والسجل كما هو', t.bad(:'D', $q$update vouchers set rec = jsonb_set(rec, '{si}', '100.0'::jsonb) where app_id = 'dq3'$q$) and t.bad(:'D', $q$update vouchers set rec = jsonb_set(rec, '{si}', '" 100"'::jsonb) where app_id = 'dq3'$q$) and t.bad(:'D', $q$update vouchers set rec = jsonb_set(rec, '{si}', '"1e2"'::jsonb) where app_id = 'dq3'$q$) and t.bad(:'D', $q$update vouchers set rec = jsonb_set(rec, '{si}', '"0x64"'::jsonb) where app_id = 'dq3'$q$) and t.bad(:'D', $q$update vouchers set rec = jsonb_set(rec, '{si}', '[100]'::jsonb) where app_id = 'dq3'$q$) and t.bad(:'D', $q$update vouchers set rec = jsonb_set(rec, '{si}', '["100"]'::jsonb) where app_id = 'dq3'$q$) and t.bad(:'D', $q$update vouchers set rec = jsonb_set(rec, '{si}', '{}'::jsonb) where app_id = 'dq3'$q$) and t.bad(:'D', $q$update vouchers set rec = jsonb_set(rec, '{si}', 'true'::jsonb) where app_id = 'dq3'$q$)
  and doc_no_ok(t.recof('vouchers', 'dq3') -> 'si'));
select t.chk('INSERT vouchers.inv بالأشكال 100.0 و" 100" و"1e2" و"0x64" و[100] و["100"] و{} و true — كلها 42501', t.bad(:'D', t.up('vouchers', 'bq25', '{"id":"bq25","k":"q","no":43,"d":"2026-12-03","w":"محل","a":1,"m":"cash","inv":100.0,"x":0}')) and t.bad(:'D', t.up('vouchers', 'bq26', '{"id":"bq26","k":"q","no":43,"d":"2026-12-03","w":"محل","a":1,"m":"cash","inv":" 100","x":0}')) and t.bad(:'D', t.up('vouchers', 'bq27', '{"id":"bq27","k":"q","no":43,"d":"2026-12-03","w":"محل","a":1,"m":"cash","inv":"1e2","x":0}')) and t.bad(:'D', t.up('vouchers', 'bq28', '{"id":"bq28","k":"q","no":43,"d":"2026-12-03","w":"محل","a":1,"m":"cash","inv":"0x64","x":0}')) and t.bad(:'D', t.up('vouchers', 'bq29', '{"id":"bq29","k":"q","no":43,"d":"2026-12-03","w":"محل","a":1,"m":"cash","inv":[100],"x":0}')) and t.bad(:'D', t.up('vouchers', 'bq30', '{"id":"bq30","k":"q","no":43,"d":"2026-12-03","w":"محل","a":1,"m":"cash","inv":["100"],"x":0}')) and t.bad(:'D', t.up('vouchers', 'bq31', '{"id":"bq31","k":"q","no":43,"d":"2026-12-03","w":"محل","a":1,"m":"cash","inv":{},"x":0}')) and t.bad(:'D', t.up('vouchers', 'bq32', '{"id":"bq32","k":"q","no":43,"d":"2026-12-03","w":"محل","a":1,"m":"cash","inv":true,"x":0}')),
  (select count(*)::text from vouchers where app_id like 'bq%'));
select t.chk('UPDATE vouchers.inv لسجل حديث إلى نفس الأشكال — كلها 42501 والسجل كما هو', t.bad(:'D', $q$update vouchers set rec = jsonb_set(rec, '{inv}', '100.0'::jsonb) where app_id = 'dq3'$q$) and t.bad(:'D', $q$update vouchers set rec = jsonb_set(rec, '{inv}', '" 100"'::jsonb) where app_id = 'dq3'$q$) and t.bad(:'D', $q$update vouchers set rec = jsonb_set(rec, '{inv}', '"1e2"'::jsonb) where app_id = 'dq3'$q$) and t.bad(:'D', $q$update vouchers set rec = jsonb_set(rec, '{inv}', '"0x64"'::jsonb) where app_id = 'dq3'$q$) and t.bad(:'D', $q$update vouchers set rec = jsonb_set(rec, '{inv}', '[100]'::jsonb) where app_id = 'dq3'$q$) and t.bad(:'D', $q$update vouchers set rec = jsonb_set(rec, '{inv}', '["100"]'::jsonb) where app_id = 'dq3'$q$) and t.bad(:'D', $q$update vouchers set rec = jsonb_set(rec, '{inv}', '{}'::jsonb) where app_id = 'dq3'$q$) and t.bad(:'D', $q$update vouchers set rec = jsonb_set(rec, '{inv}', 'true'::jsonb) where app_id = 'dq3'$q$)
  and doc_no_ok(t.recof('vouchers', 'dq3') -> 'inv'));
select t.chk('INSERT vouchers.pi بالأشكال 100.0 و" 100" و"1e2" و"0x64" و[100] و["100"] و{} و true — كلها 42501', t.bad(:'D', t.up('vouchers', 'bq33', '{"id":"bq33","k":"s","no":44,"d":"2026-12-03","w":"مكتب","a":1,"m":"cash","pi":100.0,"x":0}')) and t.bad(:'D', t.up('vouchers', 'bq34', '{"id":"bq34","k":"s","no":44,"d":"2026-12-03","w":"مكتب","a":1,"m":"cash","pi":" 100","x":0}')) and t.bad(:'D', t.up('vouchers', 'bq35', '{"id":"bq35","k":"s","no":44,"d":"2026-12-03","w":"مكتب","a":1,"m":"cash","pi":"1e2","x":0}')) and t.bad(:'D', t.up('vouchers', 'bq36', '{"id":"bq36","k":"s","no":44,"d":"2026-12-03","w":"مكتب","a":1,"m":"cash","pi":"0x64","x":0}')) and t.bad(:'D', t.up('vouchers', 'bq37', '{"id":"bq37","k":"s","no":44,"d":"2026-12-03","w":"مكتب","a":1,"m":"cash","pi":[100],"x":0}')) and t.bad(:'D', t.up('vouchers', 'bq38', '{"id":"bq38","k":"s","no":44,"d":"2026-12-03","w":"مكتب","a":1,"m":"cash","pi":["100"],"x":0}')) and t.bad(:'D', t.up('vouchers', 'bq39', '{"id":"bq39","k":"s","no":44,"d":"2026-12-03","w":"مكتب","a":1,"m":"cash","pi":{},"x":0}')) and t.bad(:'D', t.up('vouchers', 'bq40', '{"id":"bq40","k":"s","no":44,"d":"2026-12-03","w":"مكتب","a":1,"m":"cash","pi":true,"x":0}')),
  (select count(*)::text from vouchers where app_id like 'bq%'));
select t.chk('UPDATE vouchers.pi لسجل حديث إلى نفس الأشكال — كلها 42501 والسجل كما هو', t.bad(:'D', $q$update vouchers set rec = jsonb_set(rec, '{pi}', '100.0'::jsonb) where app_id = 'dq4'$q$) and t.bad(:'D', $q$update vouchers set rec = jsonb_set(rec, '{pi}', '" 100"'::jsonb) where app_id = 'dq4'$q$) and t.bad(:'D', $q$update vouchers set rec = jsonb_set(rec, '{pi}', '"1e2"'::jsonb) where app_id = 'dq4'$q$) and t.bad(:'D', $q$update vouchers set rec = jsonb_set(rec, '{pi}', '"0x64"'::jsonb) where app_id = 'dq4'$q$) and t.bad(:'D', $q$update vouchers set rec = jsonb_set(rec, '{pi}', '[100]'::jsonb) where app_id = 'dq4'$q$) and t.bad(:'D', $q$update vouchers set rec = jsonb_set(rec, '{pi}', '["100"]'::jsonb) where app_id = 'dq4'$q$) and t.bad(:'D', $q$update vouchers set rec = jsonb_set(rec, '{pi}', '{}'::jsonb) where app_id = 'dq4'$q$) and t.bad(:'D', $q$update vouchers set rec = jsonb_set(rec, '{pi}', 'true'::jsonb) where app_id = 'dq4'$q$)
  and doc_no_ok(t.recof('vouchers', 'dq4') -> 'pi'));
select t.chk('لم يُكتب أي سجل بشكل غير صالح', (select count(*) from sales where app_id like 'bq%') + (select count(*) from stock where app_id like 'bq%') + (select count(*) from vouchers where app_id like 'bq%') = 0);
do $$ begin
  perform set_config('request.jwt.claim.sub', 'd0000000-0000-0000-0000-000000000003', false);
  set local role authenticated;
  update sales set rec = rec || '{"inv":100.0}' where app_id = 'dq1';
  reset role; insert into t.res(name, ok, info) values ('...والرسالة «رقم المستند غير صالح»', false, 'نجحت');
exception when others then
  insert into t.res(name, ok, info) values ('...والرسالة «رقم المستند غير صالح»', sqlerrm = 'رقم المستند غير صالح', sqlerrm);
end $$;
reset role;
-- الأشكال القانونية تعمل كما كانت
select t.chk('القانوني: رقم JSON (116) ونص أرقام ("117") والسالب المؤقت (-5 رقماً و"-6" نصاً) — مقبول', t.st(:'D', t.up('sales', 'dq5', '{"id":"dq5","inv":116,"d":"2026-12-03","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"x":0}')) = 'ok'
  and t.st(:'D', t.up('sales', 'dq6', '{"id":"dq6","inv":"117","d":"2026-12-03","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"x":0}')) = 'ok'
  and t.st(:'D', t.up('sales', 'dq7', '{"id":"dq7","inv":-5,"d":"2026-12-03","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"x":0}')) = 'ok'
  and t.st(:'D', t.up('sales', 'dq8', '{"id":"dq8","inv":"-6","d":"2026-12-03","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"x":0}')) = 'ok');
select t.chk('القانوني: دفعة pi نصاً ("75") والسالب، وسند si نصاً ("115") وpi رقماً (73) وبلا رقم (null) — مقبول', t.st(:'D', t.up('stock', 'dq9', '{"id":"dq9","no":75,"pi":"75","d":"2026-12-03","item":"خيار","off":"مكتب","q":1,"b":3,"x":0}')) = 'ok'
  and t.st(:'D', t.up('stock', 'dq10', '{"id":"dq10","no":-7,"pi":-7,"d":"2026-12-03","item":"خيار","off":"مكتب","q":1,"b":3,"x":0}')) = 'ok'
  and t.st(:'D', t.up('vouchers', 'dq11', '{"id":"dq11","k":"q","no":45,"d":"2026-12-03","w":"محل","a":1,"m":"cash","si":"115","x":0}')) = 'ok'
  and t.st(:'D', t.up('vouchers', 'dq12', '{"id":"dq12","k":"s","no":46,"d":"2026-12-03","w":"مكتب","a":1,"m":"cash","pi":73,"si":null,"x":0}')) = 'ok');
select t.chk('...وحتى بالشكل القانوني: نص "100" (فاتورة مقفلة) — TJLCK، و"200" (موظف آخر) — 42501', t.st(:'D', t.up('sales', 'dq13', '{"id":"dq13","inv":"100","d":"2026-12-03","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"x":0}')) = 'TJLCK'
  and t.st(:'D', t.up('sales', 'dq13', '{"id":"dq13","inv":"200","d":"2026-12-03","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"x":0}')) = '42501');
select t.chk('أصفار بادئة ("0115") وأكثر من 15 رقماً — مرفوضة', t.bad(:'D', t.up('sales', 'dq14', '{"id":"dq14","inv":"0115","d":"2026-12-03","x":0}'))
  and t.bad(:'D', t.up('sales', 'dq14', '{"id":"dq14","inv":1234567890123456,"d":"2026-12-03","x":0}')));
-- الحالة الصفرية: سجل موجود أصلاً بشكل غير قانوني لا يُمنع من التعديل ما دام حقل المستند لم يتغيّر
select t.st(:'D', t.up('sales', 'dq15', '{"id":"dq15","inv":118,"d":"2026-12-03","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"x":0}'));
do $$ begin perform set_config('session_replication_role', 'replica', true);
  update sales set rec = rec || '{"inv":118.0}' where app_id = 'dq15';
  perform set_config('session_replication_role', 'origin', true); end $$;
select t.chk('الحالة الصفرية: سجل قديم inv=118.0 — الموظف يعدّل كميته (الحقل لم يتغيّر) — مقبول', t.st(:'D', t.up('sales', 'dq15', '{"id":"dq15","inv":118.0,"d":"2026-12-03","shop":"محل","item":"طماطم","q":2,"b":5,"s":7,"x":0}')) = 'ok'
  and (t.recof('sales', 'dq15') ->> 'q') = '2');
select t.chk('...ولو غيّر الحقل لشكل غير قانوني آخر — 42501، ولشكل قانوني — مقبول', t.bad(:'D', t.up('sales', 'dq15', '{"id":"dq15","inv":" 118","d":"2026-12-03","shop":"محل","item":"طماطم","q":2,"b":5,"s":7,"x":0}'))
  and t.st(:'D', t.up('sales', 'dq15', '{"id":"dq15","inv":118,"d":"2026-12-03","shop":"محل","item":"طماطم","q":2,"b":5,"s":7,"x":0}')) = 'ok');
select t.chk('المالك بلا قيد (تجاوزه كما كان: يرفع بيانات قديمة كما هي)', t.st(:'O', t.up('sales', 'oq1', '{"id":"oq1","inv":119.0,"d":"2026-12-03","x":0}')) = 'ok');
select t.chk('المحاسب (بإضافة في البيع) أيضاً مقيّد بالشكل', t.st(:'O', format('select perm_set(%L, %L, null, %L, null, null)', :'oa', :'C', :'ALL')) = 'ok'
  and t.bad(:'C', t.up('sales', 'cq1', '{"id":"cq1","inv":"1e2","d":"2026-12-03","x":0}')));
select t.chk('...وإرجاع المحاسب لافتراضيه', t.st(:'O', format('select perm_set(%L, %L, null, null, null, null)', :'oa', :'C')) = 'ok');
select t.chk('doc_no_ok و doc_nos_ok داخليتان (بلا execute لأحد)', not has_function_privilege('authenticated', 'doc_no_ok(jsonb)', 'execute')
  and not has_function_privilege('authenticated', 'doc_nos_ok(text,jsonb,jsonb)', 'execute') and not has_function_privilege('anon', 'doc_no_ok(jsonb)', 'execute'));

-- ========== 8) المحاسب: التعديل والحذف بسبب إلزامي ==========
select t.chk('المحاسب يعدّل بلا سبب — TJWHY', t.st(:'C', t.up('sales', 'o1', '{"id":"o1","inv":90,"d":"2026-12-01","shop":"محل","item":"طماطم","q":2,"b":5,"s":7,"src":"stock","bid":"b1","x":0}')) = 'TJWHY');
select t.chk('...بسبب فارغ (مسافات) — TJWHY', t.st(:'C', t.up('sales', 'o1', '{"id":"o1","inv":90,"q":2,"x":0,"_why":{"t":"   ","n":"n1"}}')) = 'TJWHY');
select t.chk('...بسبب نصي غير كائن — TJWHY', t.st(:'C', t.up('sales', 'o1', '{"id":"o1","inv":90,"q":2,"x":0,"_why":"خطأ"}')) = 'TJWHY');
select t.chk('...بسبب صحيح: مقبول', t.st(:'C', t.up('sales', 'o1', '{"id":"o1","inv":90,"d":"2026-12-01","shop":"محل","item":"طماطم","q":2,"b":5,"s":7,"src":"stock","bid":"b1","x":0,"_why":{"t":"تصحيح الكمية","n":"n1"}}')) = 'ok');
select t.chk('...والسبب في سجل التدقيق باسم المحاسب ووقت الخادم', exists (select 1 from audit_log where tbl = 'sales' and ref = 'o1' and action = 'edit' and note = 'السبب: تصحيح الكمية' and user_id = :'C' and at > now() - interval '1 minute'));
select t.chk('ثغرة: إعادة نفس السبب القديم (نفس n) لتعديل جديد — TJWHY', t.st(:'C', t.up('sales', 'o1', '{"id":"o1","inv":90,"d":"2026-12-01","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"src":"stock","bid":"b1","x":0,"_why":{"t":"تصحيح الكمية","n":"n1"}}')) = 'TJWHY');
select t.chk('المحاسب يحذف بلا سبب — TJWHY', t.st(:'C', t.up('expenses', 'x1', '{"id":"x1","d":"2026-12-01","t":"كهرباء","a":50,"x":1}')) = 'TJWHY');
select t.chk('...وبسبب: مقبول (حذف = إلغاء)', t.st(:'C', t.up('expenses', 'x1', '{"id":"x1","d":"2026-12-01","t":"كهرباء","a":50,"x":1,"_why":{"t":"مكرر","n":"n2"}}')) = 'ok');
select t.chk('...والإلغاء وسببه في التدقيق', exists (select 1 from audit_log where tbl = 'expenses' and ref = 'x1' and action = 'cancel' and note = 'السبب: مكرر'));
select t.chk('المحاسب يعدّل فاتورة الموظف المقفلة (بسبب) في أي وقت', t.st(:'C', t.up('sales', 'd1', '{"id":"d1","inv":100,"d":"2026-12-01","shop":"محل","item":"طماطم","q":4,"b":5,"s":7,"src":"stock","bid":"b1","x":0,"_why":{"t":"مراجعة","n":"n3"}}')) = 'ok');
select t.chk('المالك يعدّل بلا سبب', t.st(:'O', t.up('sales', 'o1', '{"id":"o1","inv":90,"d":"2026-12-01","shop":"محل","item":"طماطم","q":3,"b":5,"s":7,"src":"stock","bid":"b1","x":0}')) = 'ok');
select t.chk('المحاسب يعدّل اسماً (الأسماء: ت) ولا الموظف', t.st(:'C', format($q$update parties set rec = '{"a":1}' where org_id = %L and name = 'عميل الموظف'$q$, :'oa')) = 'ok'
  and t.val(:'D', format($q$with u as (update parties set rec = '{"a":2}' where org_id = %L and name = 'عميل الموظف' returning 1) select count(*) from u$q$, :'oa')) = '0');
select t.chk('المحاسب يكتب مسودته هو فقط', t.st(:'C', format($q$insert into drafts(org_id, user_id, kind, rec) values (%L, %L, 'sd', '{}')$q$, :'oa', :'C')) = 'ok'
  and t.st(:'C', format($q$insert into drafts(org_id, user_id, kind, rec) values (%L, %L, 'sd', '{}')$q$, :'oa', :'D')) <> 'ok');

-- ========== 9) تعديل الصلاحيات ومنع الرفع ==========
select t.chk('المحاسب لا يعدّل صلاحيات المالك', t.st(:'C', format('select perm_set(%L, %L, null, ''{"sales":"v"}'', null, null)', :'oa', :'O')) = '42501');
select t.chk('المحاسب لا يعدّل صلاحيات المالك الثاني', t.st(:'C', format('select perm_set(%L, %L, null, ''{"sales":"v"}'', null, null)', :'oa', :'O2')) = '42501');
select t.chk('المحاسب لا يعدّل صلاحياته هو', t.st(:'C', format('select perm_set(%L, %L, null, ''{"sales":"vaed"}'', null, null)', :'oa', :'C')) = '42501');
select t.chk('المحاسب لا يعدّل محاسباً آخر', t.st(:'C', format('select perm_set(%L, %L, null, ''{"sales":"v"}'', null, null)', :'oa', :'C2')) = '42501');
select t.chk('المحاسب لا يمنح موظفاً حرفاً لا يملكه (إضافة سندات)', t.st(:'C', format('select perm_set(%L, %L, null, ''{"stock":"vaed","sales":"aed","dmg":"aed","ord":"vaed","names":"va","vch":"a"}'', null, null)', :'oa', :'D')) = '42501');
select t.chk('المحاسب لا يغيّر الخيارين (إيقاف القفل)', t.st(:'C', format('select perm_set(%L, %L, null, null, null, false)', :'oa', :'D')) = '42501');
select t.chk('المحاسب لا يغيّر الخيارين (السبب)', t.st(:'C', format('select perm_set(%L, %L, null, null, true, null)', :'oa', :'D')) = '42501');
select t.chk('المحاسب يقلّل صلاحية موظف (منع حذف البيع)', t.st(:'C', format('select perm_set(%L, %L, null, ''{"stock":"vaed","sales":"ae","dmg":"aed","ord":"vaed","names":"va"}'', null, null)', :'oa', :'D')) = 'ok');
select t.chk('...ويسري فوراً: الموظف لا يحذف فاتورته الجديدة', t.st(:'D', t.up('sales', 'd10', '{"id":"d10","inv":110,"d":"2026-11-01","shop":"محل","item":"طماطم","q":2,"b":5,"s":7,"x":1}')) = '42501');
select t.chk('...ويعدّلها (ت باقٍ)', t.st(:'D', t.up('sales', 'd10', '{"id":"d10","inv":110,"d":"2026-11-01","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"x":0}')) = 'ok');
select t.chk('...وسُجّل في التدقيق: من غيّر ولمن وقبل وبعد', exists (select 1 from audit_log where action = 'perm_set' and user_id = :'C' and ref = :'D'
  and note like 'سالم · قبل: %فواتير البيع: إتح% · بعد: %فواتير البيع: إت%'), (select note from audit_log where action = 'perm_set' and user_id = :'C' order by id desc limit 1));
select t.chk('المحاسب يرجع الحذف (حرف يملكه)', t.st(:'C', format('select perm_set(%L, %L, null, ''{"stock":"vaed","sales":"aed","dmg":"aed","ord":"vaed","names":"va"}'', null, null)', :'oa', :'D')) = 'ok');
select t.chk('الموظف لا يعدّل صلاحيات أحد ولا نفسه', t.st(:'D', format('select perm_set(%L, %L, null, ''{"vch":"vaed"}'', null, null)', :'oa', :'D')) = '42501'
  and t.st(:'D', format('select perm_set(%L, %L, null, ''{"vch":"vaed"}'', null, null)', :'oa', :'D2')) = '42501');
select t.chk('المالك لا يعدّل صلاحيات مالك آخر (كاملة)', t.st(:'O', format('select perm_set(%L, %L, null, ''{"sales":"v"}'', null, null)', :'oa', :'O2')) = '42501');
select t.chk('ثغرة: حرف غير معروف/قسم وهمي يُنظَّف', t.st(:'O', format('select perm_set(%L, %L, null, ''{"sales":"aedz","users":"vaed","acc":"vaed"}'', null, null)', :'oa', :'D2')) = 'ok');
select t.chk('...المخزَّن بعد التنظيف', (select perms from members where user_id = :'D2' and org_id = :'oa') = '{"sales":"aed","acc":"v"}'::jsonb, (select perms::text from members where user_id = :'D2' and org_id = :'oa'));
select t.chk('موظف مُنح «ع» للبيع يرى فواتير غيره', t.st(:'O', format('select perm_set(%L, %L, null, ''{"sales":"vaed"}'', null, null)', :'oa', :'D2')) = 'ok'
  and t.cnt(:'D2', 'select 1 from sales where app_id = ''d1''') = 1);
select t.chk('...لكنه لا يعدّلها ولا يحذفها (الموظف: سجله فقط، من المشغّل)', t.st(:'D2', t.up('sales', 'd1', '{"id":"d1","inv":100,"q":1,"x":0}')) = '42501'
  and t.st(:'D2', t.up('sales', 'o1', '{"id":"o1","inv":90,"q":1,"x":1}')) = '42501');
select t.chk('المالك يرجع D2 للافتراضي', t.st(:'O', format('select perm_set(%L, %L, null, null, null, null)', :'oa', :'D2')) = 'ok');

-- المالك يمنح المحاسب كل الصلاحيات في أقسام العمل
select t.chk('المالك يمنح المحاسب كل أقسام العمل (ع إ ت ح)', t.st(:'O', format('select perm_set(%L, %L, null, %L, null, null)', :'oa', :'C', :'ALL')) = 'ok');
select t.chk('...فيضيف فاتورة ويحجز رقماً', t.st(:'C', t.up('sales', 'c1', '{"id":"c1","inv":300,"d":"2026-12-02","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"x":0}')) = 'ok'
  and t.st(:'C', format('select reserve_nos(%L, ''q'', 2)', :'oa')) = 'ok');
select t.chk('...ويضيف سنداً عاماً', t.st(:'C', t.up('vouchers', 'cv1', '{"id":"cv1","k":"s","no":40,"d":"2026-12-02","w":"مكتب","a":10,"m":"cash","x":0}')) = 'ok');
select t.chk('...والسبب يبقى إلزامياً عليه', t.st(:'C', t.up('vouchers', 'cv1', '{"id":"cv1","k":"s","no":40,"d":"2026-12-02","w":"مكتب","a":11,"m":"cash","x":0}')) = 'TJWHY');
-- «التحكم بالمنشأة» لا يصل له المحاسب مهما مُنح
select t.chk('التحكم بالمنشأة: إضافة مستخدم مرفوضة', t.st(:'C', format('select add_member(%L, ''x9@x.com'', ''dallal'', ''س'')', :'oa')) = '42501');
select t.chk('...إزالة مستخدم مرفوضة', t.st(:'C', format('select remove_member(%L, %L)', :'oa', :'D')) = '42501');
select t.chk('...تغيير الأدوار مرفوض', t.st(:'C', format('select set_member_role(%L, %L, ''accountant'')', :'oa', :'D')) = '42501');
select t.chk('...قائمة المستخدمين بالإيميلات والدعوات مرفوضة', t.st(:'C', format('select list_members(%L)', :'oa')) = '42501' and t.st(:'C', format('select list_invites(%L)', :'oa')) = '42501');
select t.chk('...الاشتراك وأكواده مرفوض', t.st(:'C', format('select redeem_code(%L, ''TJ-XXXX-XXXX-XXXX'')', :'oa')) <> 'ok');
select t.chk('...لوحة المنصة مرفوضة', t.st(:'C', 'select plt_orgs()') <> 'ok' and t.st(:'C', 'select plt_make_codes(''y1'', 1, null)') <> 'ok');
select t.chk('...إعدادات المنشأة لا تتغيّر', t.val(:'C', format($q$with u as (update org_settings set data = '{"x":1}' where org_id = %L returning 1) select count(*) from u$q$, :'oa')) = '0');
select t.chk('...تثبيت الأشهر مرفوض', t.st(:'C', format($q$insert into pins(org_id, month) values (%L, '2026-10')$q$, :'oa')) = '42501');
select t.chk('...المسميات والمدة مرفوضة', t.st(:'C', format('select title_save(%L, null, ''مدير'', ''accountant'', %L, false, false)', :'oa', :'ALL')) = '42501'
  and t.st(:'C', format('select set_lock_hours(%L, 5)', :'oa')) = '42501');
select t.chk('...ولا يرفع نفسه ولا يعدّل مالكاً', t.st(:'C', format('select perm_set(%L, %L, null, null, false, null)', :'oa', :'C')) = '42501');
select t.chk('المالك يوقف السبب الإلزامي للمحاسب', t.st(:'O', format('select perm_set(%L, %L, null, %L, false, null)', :'oa', :'C', :'ALL')) = 'ok'
  and t.st(:'C', t.up('vouchers', 'cv1', '{"id":"cv1","k":"s","no":40,"d":"2026-12-02","w":"مكتب","a":11,"m":"cash","x":0}')) = 'ok');
select t.chk('المالك يرجع المحاسب للافتراضي', t.st(:'O', format('select perm_set(%L, %L, null, null, null, null)', :'oa', :'C')) = 'ok'
  and t.st(:'C', t.up('sales', 'c2', '{"id":"c2","inv":301,"d":"2026-12-02","x":0}')) = '42501');

-- ========== 10) المسميات الوظيفية ==========
select t.chk('مسمى بدور مالك مرفوض', t.st(:'O', format('select title_save(%L, null, ''شريك'', ''owner'', %L, false, false)', :'oa', :'ALL')) = '42501');
select t.chk('المالك ينشئ «مدير عام» (محاسب، كل أقسام العمل، سبب إلزامي)', t.val(:'O', format('select title_save(%L, null, ''مدير عام'', ''accountant'', %L, true, false)', :'oa', :'ALL')) ~ '^\d+$');
select id as tm from job_titles where name = 'مدير عام' \gset
select t.chk('اسم مكرر مرفوض', t.st(:'O', format('select title_save(%L, null, '' مدير عام '', ''dallal'', ''{}'', false, false)', :'oa')) <> 'ok');
select t.chk('المحاسب يقرأ المسميات ولا يكتبها', t.cnt(:'C', format('select * from perm_titles(%L)', :'oa')) = 1 and t.st(:'C', format('select title_del(%L, %s)', :'oa', :'tm')) = '42501');
select t.chk('الموظف لا يقرأ المسميات', t.st(:'D', format('select perm_titles(%L)', :'oa')) = '42501');
select t.chk('المالك يعطي D2 (موظف) مسمى «مدير عام» ⇒ يصير محاسباً', t.st(:'O', format('select perm_set(%L, %L, %s, null, null, null)', :'oa', :'D2', :'tm')) = 'ok');
select t.chk('...صار دوره محاسباً', (select role from members where user_id = :'D2' and org_id = :'oa') = 'accountant');
select t.chk('...يضيف سنداً عاماً (فرض المسمى من الخادم)', t.st(:'D2', t.up('vouchers', 'mv1', '{"id":"mv1","k":"s","no":41,"d":"2026-12-02","w":"مكتب","a":10,"m":"cash","x":0}')) = 'ok');
select t.chk('...يعدّل سجل غيره بسبب فقط', t.st(:'D2', t.up('vouchers', 'v1', '{"id":"v1","k":"s","no":5,"d":"2026-12-01","w":"مكتب","a":99,"m":"cash","x":0}')) = 'TJWHY'
  and t.st(:'D2', t.up('vouchers', 'v1', '{"id":"v1","k":"s","no":5,"d":"2026-12-01","w":"مكتب","a":99,"m":"cash","x":0,"_why":{"t":"تصحيح","n":"m1"}}')) = 'ok');
select t.chk('...ولا يصل للتحكم بالمنشأة', t.st(:'D2', format('select add_member(%L, ''x8@x.com'', ''dallal'', ''س'')', :'oa')) = '42501'
  and t.st(:'D2', format('select perm_set(%L, %L, null, null, null, null)', :'oa', :'O')) = '42501'
  and t.st(:'D2', format('select title_save(%L, null, ''x'', ''accountant'', %L, false, false)', :'oa', :'ALL')) = '42501');
select t.chk('...ويظهر المسمى في my_perms', t.val(:'D2', format('select my_perms(%L)->>''title''', :'oa')) = 'مدير عام');
select t.chk('المسمى المخصص من المالك «أمين مخزن» (موظف، المخزون فقط)', t.val(:'O', format('select title_save(%L, null, ''أمين مخزن'', ''dallal'', ''{"stock":"vaed","dmg":"vaed"}'', false, true)', :'oa')) ~ '^\d+$');
select id as tk from job_titles where name = 'أمين مخزن' \gset
select t.chk('...إسناده لموظف (D) والتحقق من الفرض: لا يضيف بيعاً', t.st(:'O', format('select perm_set(%L, %L, %s, null, null, null)', :'oa', :'D', :'tk')) = 'ok'
  and t.st(:'D', t.up('sales', 'd11', '{"id":"d11","inv":111,"d":"2026-12-02","x":0}')) = '42501'
  and t.st(:'D', t.up('stock', 'db1', '{"id":"db1","no":60,"pi":41,"d":"2026-12-02","item":"خيار","off":"مكتب","q":10,"b":3,"x":0}')) = 'ok');
select t.chk('...تعديل المسمى يسري فوراً على من يحمله', t.st(:'O', format('select title_save(%L, %s, ''أمين مخزن'', ''dallal'', ''{"stock":"v"}'', false, true)', :'oa', :'tk')) = 'ok'
  and t.st(:'D', t.up('stock', 'db2', '{"id":"db2","no":61,"pi":42,"d":"2026-12-02","item":"خيار","off":"مكتب","q":10,"b":3,"x":0}')) = '42501');
select t.chk('...لا يُغيَّر دور مسمى عليه مستخدمون', t.st(:'O', format('select title_save(%L, %s, ''أمين مخزن'', ''accountant'', ''{}'', false, false)', :'oa', :'tk')) <> 'ok');
select t.chk('المحاسب لا يغيّر مسمى موظف', t.st(:'C', format('select perm_set(%L, %L, null, null, null, null)', :'oa', :'D')) = '42501');
select t.chk('ثغرة: لا مسمى يصل للتحكم بالمنشأة — أقصى مسمى = perm_secs() بلا أقسام تحكم', not exists (select 1 from jsonb_object_keys(perm_secs()) k where k in ('users','sub','plt','settings','pins','titles','roles')));
select t.chk('حذف المسمى: يرجع حامله للافتراضي ويُسجَّل', t.st(:'O', format('select title_del(%L, %s)', :'oa', :'tk')) = 'ok');
select t.chk('...حامله رجع للافتراضي والحذف في التدقيق', (select title_id from members where user_id = :'D' and org_id = :'oa') is null
  and exists (select 1 from audit_log where action = 'title_del' and note like '%أمين مخزن%'));
select t.chk('ثغرة: مسمى منشأة أخرى لا يُسند', t.val(:'B', format('select title_save(%L, null, ''غريب'', ''dallal'', ''{}'', false, false)', :'ob')) ~ '^\d+$'
  and t.st(:'O', format('select perm_set(%L, %L, (select max(id) from job_titles where name = ''غريب''), null, null, null)', :'oa', :'D')) <> 'ok');
select t.chk('تغيير الدور بـ set_member_role يعيد الافتراضي (لا تبقى صلاحيات الدور القديم)', t.st(:'O', format('select set_member_role(%L, %L, ''dallal'')', :'oa', :'D2')) = 'ok');
select t.chk('...المسمى والتخصيص صُفّرا', (select title_id is null and perms is null from members where user_id = :'D2' and org_id = :'oa'));
select t.chk('تغييرات المسميات في التدقيق', (select count(*) from audit_log where action = 'title_save') >= 3);

-- ========== 11) إيميل المالك عن المحاسب (داخل الخادم) ==========
-- أسطر أعضاء كما يكتبها الخادم (v70): إضافة المالك الثاني والموظف + دعوة مالك جديد
insert into audit_log(org_id, tbl, ref, action, note) values
 (:'oa', 'members', :'O2', 'mem_add', 'سعد · owner2@x.com · مالك'),
 (:'oa', 'members', :'D', 'mem_add', 'سالم · dallal@x.com · موظف'),
 (:'oa', 'members', :'O2', 'pwreset', 'سعد · owner2@x.com');
-- دعوة معلّقة بدور مالك لشخص غير عضو (يصير مالكاً بعد القبول): إيميله يُخفى أيضاً
insert into invites(org_id, user_id, role, display_name) values (:'oa', :'E', 'owner', 'خالد');
insert into audit_log(org_id, tbl, ref, action, note) values (:'oa', 'members', :'E', 'inv_send', 'خالد · outsider@x.com · مالك');
select t.chk('المحاسب لا يقرأ audit_log مباشرة', t.cnt(:'C', 'select 1 from audit_log') = 0);
select t.chk('المحاسب يقرأ عبر audit_feed', t.cnt(:'C', format('select * from audit_feed(%L, null, 200)', :'oa')) > 10);
select t.chk('...بلا أي إيميل لمالك', t.cnt(:'C', format($q$select 1 from audit_feed(%L, null, 200) where note ilike '%%owner@x.com%%' or note ilike '%%owner2@x.com%%'$q$, :'oa')) = 0);
select t.chk('...ولا إيميل مدعو بدور مالك', t.cnt(:'C', format($q$select 1 from audit_feed(%L, null, 200) where note like '%%outsider@x.com%%'$q$, :'oa')) = 0);
select t.chk('...وإيميل الموظف يظهر', t.cnt(:'C', format($q$select 1 from audit_feed(%L, null, 200) where note like '%%dallal@x.com%%'$q$, :'oa')) > 0);
select t.chk('...واسم المالك «المالك» في أسطر الأعضاء', t.cnt(:'C', format($q$select 1 from audit_feed(%L, null, 200) where tbl = 'members' and ref = %L and note like 'المالك ·%%'$q$, :'oa', :'O2')) > 0);
select t.chk('المالك يرى الإيميلات كما هي', t.cnt(:'O', format($q$select 1 from audit_feed(%L, null, 200) where note like '%%owner2@x.com%%'$q$, :'oa')) > 0
  and t.cnt(:'O', 'select 1 from audit_log where note like ''%owner2@x.com%''') > 0);
select t.chk('audit_people للمحاسب: المالكان باسم «المالك»', t.val(:'C', format($q$select string_agg(display_name, ',') from audit_people(%L) where role = 'owner'$q$, :'oa')) = 'المالك,المالك');
select t.chk('audit_people للمالك: الأسماء الحقيقية', t.val(:'O', format($q$select string_agg(display_name, ',' order by display_name) from audit_people(%L) where role = 'owner'$q$, :'oa')) = 'سعد,غيث');
select t.chk('perm_members للمحاسب: الموظفون فقط، بلا مالك', t.cnt(:'C', format($q$select 1 from perm_members(%L) where role <> 'dallal'$q$, :'oa')) = 0
  and t.cnt(:'C', format('select 1 from perm_members(%L)', :'oa')) >= 1);
select t.chk('perm_members للمالك: الكل بالإيميلات', t.cnt(:'O', format($q$select 1 from perm_members(%L) where email = 'owner2@x.com'$q$, :'oa')) = 1);
select t.chk('الموظف لا يقرأ سجل التدقيق ولا القوائم', t.st(:'D', format('select audit_feed(%L)', :'oa')) = '42501'
  and t.st(:'D', format('select perm_members(%L)', :'oa')) = '42501' and t.st(:'D', format('select audit_people(%L)', :'oa')) = '42501');

-- ========== 12) عزل المنشآت والثغرات ==========
select t.chk('مالك منشأة أخرى: perm_set على عضو هنا مرفوض', t.st(:'B', format('select perm_set(%L, %L, null, null, null, null)', :'oa', :'D')) = '42501');
select t.chk('...my_perms و audit_feed و batch_used مرفوضة', t.st(:'B', format('select my_perms(%L)', :'oa')) = '42501'
  and t.st(:'B', format('select audit_feed(%L)', :'oa')) = '42501' and t.st(:'B', format('select batch_used(%L)', :'oa')) = '42501');
select t.chk('...op_exists و pc لا تكشف شيئاً', t.val(:'B', format('select op_exists(''sales'', %L, ''o1'')', :'oa')) = 'false'
  and t.val(:'B', format('select pc(%L, ''sales'', ''v'')', :'oa')) = 'false');
select t.chk('...لا يكتب في منشأة ليست له (حتى بمعرّف موجود)', t.st(:'B', t.up('sales', 'o1', '{"id":"o1","q":0,"x":0}')) <> 'ok' and (t.recof('sales', 'o1') ->> 'q') = '3');
select t.chk('pc بحرف فارغ لا يعطي صلاحية', t.val(:'D', format('select pc(%L, ''vch'', '''')', :'oa')) = 'false');
select t.chk('anon لا ينفّذ شيئاً', not has_function_privilege('anon', 'pc(uuid,text,text)', 'execute') and not has_function_privilege('anon', 'perm_set(uuid,uuid,bigint,jsonb,boolean,boolean)', 'execute'));
select t.chk('الدوال الداخلية بلا execute لأحد', not has_function_privilege('authenticated', 'perm_eff(uuid,uuid)', 'execute')
  and not has_function_privilege('authenticated', 'perm_guard()', 'execute') and not has_function_privilege('authenticated', 'doc_info(uuid,text,jsonb)', 'execute')
  and not has_function_privilege('authenticated', 'mask_owner(uuid,text,text,text)', 'execute') and not has_function_privilege('authenticated', 'perm_raise_ok(jsonb,jsonb,jsonb)', 'execute'));
select t.chk('قائمة الدوال المتاحة لـ authenticated بعد v84 (مقصودة بالكامل)',
  (select string_agg(p.proname, ',' order by p.proname) from pg_proc p join pg_namespace n on n.oid = p.pronamespace
    where n.nspname = 'public' and has_function_privilege('authenticated', p.oid, 'execute')) =
  'add_member,answer_invite,audit_feed,audit_people,audit_people_t,batch_used,cancel_invite,create_org,fix_temp_nos,is_platform_admin,jn,list_invites,list_members,my_invites,my_orgs,my_perms,my_pw_temp,my_role,my_sub,next_no,op_exists,pc,perm_members,perm_set,perm_titles,plt_codes,plt_make_codes,plt_orgs,plt_revoke_code,plt_set_sub,pw_changed,redeem_code,remove_member,reserve_nos,riyadh_today,row_sec,set_counter,set_lock_hours,set_member_role,title_del,title_save',
  (select string_agg(p.proname, ',' order by p.proname) from pg_proc p join pg_namespace n on n.oid = p.pronamespace
    where n.nspname = 'public' and has_function_privilege('authenticated', p.oid, 'execute')));
select t.chk('كل دالة security definer جديدة لها search_path ثابت',
  not exists (select 1 from pg_proc p join pg_namespace n on n.oid = p.pronamespace where n.nspname = 'public' and p.prosecdef
    and p.proname in ('perm_eff','perm_reason','perm_lock','perm_desc','pc','pany','op_exists','doc_info','perm_guard','guard_perm','num_ok','my_perms','perm_members','perm_titles','title_save','title_del','perm_set','set_lock_hours','mask_owner','audit_feed','audit_people','audit_people_t','batch_used')
    and not exists (select 1 from unnest(p.proconfig) c where c like 'search_path=%')));
select t.chk('ثغرة: الموظف لا يغيّر members مباشرة (رفع نفسه)', t.st(:'D', format($q$update members set perms = '{"vch":"vaed"}' where org_id = %L and user_id = %L$q$, :'oa', :'D')) <> 'ok'
  or (select perms is null from members where user_id = :'D' and org_id = :'oa'));
select t.chk('ثغرة: الموظف لا يكتب سطراً مزوّراً في التدقيق (perm_set)', t.st(:'D', format($q$insert into audit_log(org_id, action, note) values (%L, 'perm_set', 'x')$q$, :'oa')) <> 'ok');

-- ========== 13) المتوفر للموظف بدون رؤية فواتير غيره ==========
select t.chk('batch_used للموظف: مباع غيره من الدفعة b1 (كميات فقط)', (t.val(:'D', format('select batch_used(%L)', :'oa'))::jsonb -> 's' ->> 'b1')::numeric
  = (select sum((rec ->> 'q')::numeric) from sales where org_id = :'oa' and not x and rec ->> 'bid' = 'b1' and created_by <> :'D'),
  t.val(:'D', format('select batch_used(%L)::text', :'oa')));
select t.chk('...ولا تكشف أسعاراً ولا عملاء', t.val(:'D', format('select batch_used(%L)::text', :'oa')) !~ '(محل|بقالة|"s"\s*:\s*7)');

-- النتيجة
select count(*) filter (where ok) || '/' || count(*) from t.res;
select name, info from t.res where not ok;
