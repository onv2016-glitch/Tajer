-- اختبارات v71: جدول الطلبات (الصلاحيات، الاشتراك، الكلمة المؤقتة، التدقيق)، org_settings للمالك فقط،
-- والحد اليومي لإضافة المستخدمين — مع اختبارات الثغرات.
-- تُشغَّل على: prelude + schema + v67 + v68 + v69 + tests_v70_pre.sql + v70 + v71 (مرتين) ثم هذا الملف
\set O  'a0000000-0000-0000-0000-000000000001'
\set O2 'a0000000-0000-0000-0000-000000000002'
\set D  'd0000000-0000-0000-0000-000000000003'
\set C  'c0000000-0000-0000-0000-000000000004'
\set B  'b0000000-0000-0000-0000-000000000005'
\set E  'e0000000-0000-0000-0000-000000000006'
select id as oa from orgs where name = 'أ' \gset
select id as ob from orgs where name = 'ب' \gset
\set R1 '{"id":1,"d":"2026-12-13","shop":"محل الأمانة","st":"n","L":[{"item":"طماطم","q":200,"u":"فلين"},{"item":"خيار","q":100,"u":"فلين","p":12}]}'

-- ========== 1) الجدول والمشغّلات ==========
select t.chk('جدول orders موجود وعليه RLS', (select relrowsecurity from pg_class where relname = 'orders' and relnamespace = 'public'::regnamespace));
select t.chk('مشغّلات الطلبات: a0_sub, a1_pw, a_prep, z_audit (بلا قفل الأشهر)',
  (select string_agg(tgname, ',' order by tgname) from pg_trigger where tgrelid = 'orders'::regclass and not tgisinternal) = 'a0_sub,a1_pw,a_prep,z_audit',
  (select string_agg(tgname, ',' order by tgname) from pg_trigger where tgrelid = 'orders'::regclass and not tgisinternal));
select t.chk('ثلاث سياسات فقط (قراءة/إضافة/تعديل) ولا حذف', (select string_agg(polname, ',' order by polname) from pg_policy where polrelid = 'orders'::regclass) = 'orders_ins,orders_sel,orders_upd');

-- ========== 2) من يكتب ومن يقرأ ==========
select t.run('المالك يضيف طلباً', :'O', format($q$insert into orders(org_id, app_id, rec) values (%L, '1', %L)$q$, :'oa', :'R1'));
select t.chk('تاريخ التسليم يُستخرج من rec.d وcreated_by = المالك', (select d = '2026-12-13' and created_by = :'O' from orders where app_id = '1'));
select t.run('الموظف يضيف طلباً', :'D', format($q$insert into orders(org_id, app_id, rec) values (%L, '2', '{"id":2,"d":"2026-12-13","shop":"محل النور","st":"n","L":[{"item":"بصل","q":300,"u":"كيس"}]}')$q$, :'oa'));
select t.run('ثغرة: الموظف لا يزوّر created_by', :'D', format($q$insert into orders(org_id, app_id, rec, created_by) values (%L, '3', '{"id":3,"d":"2026-12-13","shop":"س","L":[]}', %L)$q$, :'oa', :'O'));
select t.chk('...created_by صار الموظف نفسه', (select created_by = :'D' from orders where app_id = '3'));
-- طلب المالك أُنشئ قبل يومين: الموظف يعدّله (الطلبات بلا قيد «نفس اليوم»)
select set_config('request.jwt.claim.sub', '', false);
set session_replication_role = replica;   -- بلا مشغّلات: نرجّع تاريخ الإنشاء فقط
update orders set created_at = now() - interval '2 days' where app_id = '1';
set session_replication_role = origin;
select t.chk('طلب المالك صار قديماً (قبل يومين)', (select created_at < now() - interval '1 day' from orders where app_id = '1'));
select t.run('الموظف يعدّل طلب المالك القديم (بلا قيد نفس اليوم)', :'D', $q$update orders set rec = jsonb_set(rec, '{st}', '"r"') where app_id = '1'$q$, 'rows:1');
select t.run('الموظف يحذف (وسم x) طلباً', :'D', $q$update orders set rec = rec || '{"x":1}' where app_id = '3'$q$, 'rows:1');
select t.chk('...x صار true و updated_by = الموظف', (select x and updated_by = :'D' from orders where app_id = '3'));
select t.run('المحاسب يقرأ الطلبات', :'C', format($q$select * from orders where org_id = %L$q$, :'oa'), 'rows:3');
select t.run('ثغرة: المحاسب لا يضيف طلباً', :'C', format($q$insert into orders(org_id, app_id, rec) values (%L, '9', '{"id":9,"d":"2026-12-13"}')$q$, :'oa'), 'fail');
select t.run('ثغرة: المحاسب لا يعدّل طلباً (0 صفوف)', :'C', $q$update orders set rec = rec || '{"st":"s"}' where app_id = '1'$q$, 'rows:0');
select t.run('ثغرة: لا أحد يحذف فعلياً (ولا المالك)', :'O', $q$delete from orders where app_id = '2'$q$, 'fail');
select t.run('ثغرة: غير العضو لا يرى طلبات المنشأة', :'E', $q$select * from orders$q$, 'rows:0');
select t.run('ثغرة: مالك منشأة أخرى لا يرى طلباتي', :'B', format($q$select * from orders where org_id = %L$q$, :'oa'), 'rows:0');
select t.run('ثغرة: مالك منشأة أخرى لا يضيف طلباً لمنشأتي', :'B', format($q$insert into orders(org_id, app_id, rec) values (%L, '8', '{"id":8,"d":"2026-12-13"}')$q$, :'oa'), 'fail');
select t.run('ثغرة: مالك منشأة أخرى لا يعدّل طلباتي (0 صفوف)', :'B', $q$update orders set rec = rec || '{"x":1}' where app_id = '1'$q$, 'rows:0');
select t.run('ثغرة: الموظف يحاول نقل طلب لمنشأة أخرى', :'D', format($q$update orders set org_id = %L where app_id = '2'$q$, :'ob'));
select t.chk('...الطلب ما زال في منشأته', (select org_id = :'oa' from orders where app_id = '2'));
select t.run('ثغرة: تاريخ بصيغة خاطئة يُرفض', :'O', format($q$insert into orders(org_id, app_id, rec) values (%L, '7', '{"id":7,"d":"13/12/2026"}')$q$, :'oa'), 'fail');
select t.run('ثغرة: rec ليس كائناً يُرفض', :'O', format($q$insert into orders(org_id, app_id, rec) values (%L, '6', '[1,2]')$q$, :'oa'), 'fail');
select t.run('ثغرة: طلب ضخم (أكثر من 64KB) يُرفض', :'O', format($q$insert into orders(org_id, app_id, rec) values (%L, '5', jsonb_build_object('id',5,'d','2026-12-13','note',(select string_agg(md5(i::text), '') from generate_series(1, 5000) i)))$q$, :'oa'), 'fail');
select t.run('ثغرة: لا تكرار لنفس الطلب (org_id, app_id)', :'O', format($q$insert into orders(org_id, app_id, rec) values (%L, '1', %L)$q$, :'oa', :'R1'), 'fail');

-- ========== 3) سجل التدقيق ==========
select t.chk('سجل التدقيق: إضافة الطلبات باسم من أضافها', (select count(*) from audit_log where tbl = 'orders' and action = 'add' and org_id = :'oa') = 3
  and exists (select 1 from audit_log where tbl = 'orders' and action = 'add' and ref = '2' and user_id = :'D'));
select t.chk('سجل التدقيق: تعديل الطلب وحذفه باسم الموظف', exists (select 1 from audit_log where tbl = 'orders' and action = 'edit' and ref = '1' and user_id = :'D')
  and exists (select 1 from audit_log where tbl = 'orders' and action = 'cancel' and ref = '3' and user_id = :'D'));
select t.run('ثغرة: الموظف لا يزوّر سطر تدقيق للطلبات', :'D', format($q$insert into audit_log(org_id, tbl, ref, action) values (%L, 'orders', '1', 'cancel')$q$, :'oa'), 'fail');
select t.run('المحاسب يقرأ سجل تدقيق الطلبات', :'C', $q$select 1 from audit_log where tbl = 'orders'$q$, 'rows:6');
select t.run('الموظف لا يقرأ سجل التدقيق', :'D', $q$select 1 from audit_log where tbl = 'orders'$q$, 'rows:0');

-- ========== 4) الاشتراك المنتهي = قراءة فقط ==========
update org_subs set ends = now() - interval '1 day', kind = 'y1' where org_id = :'oa';
select t.chk('المنتهية: إضافة طلب مرفوضة (TJEXP)', t.st(:'O', format($q$insert into orders(org_id, app_id, rec) values (%L, '20', '{"id":20,"d":"2026-12-13"}')$q$, :'oa')) = 'TJEXP');
select t.chk('المنتهية: تعديل طلب مرفوض (TJEXP)', t.st(:'D', $q$update orders set rec = rec || '{"st":"s"}' where app_id = '2'$q$) = 'TJEXP');
select t.run('المنتهية: القراءة مسموحة', :'O', format($q$select * from orders where org_id = %L$q$, :'oa'), 'rows:3');
update org_subs set ends = null, kind = 'lifetime' where org_id = :'oa';
select t.run('بعد التجديد: الإضافة تعمل', :'O', format($q$insert into orders(org_id, app_id, rec) values (%L, '20', '{"id":20,"d":"2026-12-14"}')$q$, :'oa'));

-- ========== 5) الكلمة المؤقتة = لا كتابة ==========
insert into pw_temp(user_id, org_id, set_by, pw_hash) values (:'D', :'oa', :'O', 'h-d');
select t.chk('بكلمة مؤقتة: الموظف لا يضيف طلباً (TJPWD)', t.st(:'D', format($q$insert into orders(org_id, app_id, rec) values (%L, '21', '{"id":21,"d":"2026-12-13"}')$q$, :'oa')) = 'TJPWD');
select t.chk('بكلمة مؤقتة: الموظف لا يعدّل طلباً (TJPWD)', t.st(:'D', $q$update orders set rec = rec || '{"st":"s"}' where app_id = '2'$q$) = 'TJPWD');
select t.run('بكلمة مؤقتة: القراءة مسموحة', :'D', format($q$select * from orders where org_id = %L$q$, :'oa'), 'rows:4');
delete from pw_temp where user_id = :'D';

-- ========== 6) بيانات المنشأة (org_settings) للمالك فقط ==========
select t.run('الموظف لا يغيّر بيانات المنشأة (0 صفوف)', :'D', format($q$update org_settings set data = '{"me":{"name":"hack"}}' where org_id = %L$q$, :'oa'), 'rows:0');
select t.run('المحاسب لا يغيّر بيانات المنشأة (0 صفوف)', :'C', format($q$update org_settings set data = '{"me":{"name":"hack"}}' where org_id = %L$q$, :'oa'), 'rows:0');
select t.run('ثغرة: الموظف لا يضيف صف إعدادات', :'D', format($q$insert into org_settings(org_id, data) values (%L, '{}')$q$, :'oa'), 'fail');
select t.chk('...بيانات المنشأة لم تتغير', not exists (select 1 from org_settings where data::text like '%hack%'));
select t.run('المالك يغيّر بيانات المنشأة', :'O', format($q$update org_settings set data = data || '{"me":{"name":"مؤسسة أ"}}' where org_id = %L$q$, :'oa'), 'rows:1');

-- ========== 7) الحد اليومي: 20 إضافة/دعوة لكل منشأة ==========
insert into auth.users(email, encrypted_password) select 'q' || i || '@x.com', 'h' from generate_series(1, 25) i;
select t.chk('قبل الحد: لا دعوات اليوم', (select count(*) from audit_log where org_id = :'oa' and action = 'inv_send') = 0);
do $$
declare i int; s text;
begin
  for i in 1..20 loop
    s := t.st('a0000000-0000-0000-0000-000000000001', format($q$select add_member(%L,'q%s@x.com','dallal','موظف %s')$q$, (select id from orgs where name = 'أ'), i, i));
    if s <> 'ok' then insert into t.res(name, ok, info) values ('الدعوة رقم ' || i || ' مقبولة', false, s); end if;
  end loop;
end $$;
select t.chk('20 دعوة في اليوم مقبولة', (select count(*) from audit_log where org_id = :'oa' and action = 'inv_send') = 20);
select t.chk('الدعوة 21 (add_member) مرفوضة برمز TJLIM', t.st(:'O', format($q$select add_member(%L,'q21@x.com','dallal','x')$q$, :'oa')) = 'TJLIM');
do $$
begin
  perform set_config('request.jwt.claim.sub', 'a0000000-0000-0000-0000-000000000001', false);
  set local role authenticated;
  perform add_member((select id from orgs where name = 'أ'), 'q22@x.com', 'dallal', 'x');
  reset role; insert into t.res(name, ok, info) values ('...ورسالتها عربية واضحة', false, 'نجحت');
exception when others then
  insert into t.res(name, ok, info) values ('...ورسالتها عربية واضحة', sqlerrm like 'وصلت للحد اليومي: 20 إضافة%', sqlerrm);
end $$;
reset role;
select t.chk('الخادم (staff_add): إيميل جديد بعد الحد مرفوض قبل إنشاء الحساب (TJLIM)', t.svst(format($q$select staff_add(%L,%L,'brand-new@x.com','dallal','س')$q$, :'O', :'oa')) = 'TJLIM');
select t.chk('الخادم (staff_add): إيميل مسجّل بعد الحد مرفوض (TJLIM)', t.svst(format($q$select staff_add(%L,%L,'q23@x.com','dallal','س')$q$, :'O', :'oa')) = 'TJLIM');
select t.chk('الخادم (staff_add): عضو موجود → member (ليس إضافة، لا يُحسب)', t.svv(format($q$select staff_add(%L,%L,'dallal@x.com','dallal','سالم')$q$, :'O', :'oa')) = 'member');
select t.chk('ثغرة: إعادة دعوة نفس الشخص لا تتجاوز الحد', t.st(:'O', format($q$select add_member(%L,'q1@x.com','accountant','x')$q$, :'oa')) = 'TJLIM');
select t.chk('لم تُنشأ دعوات زائدة', (select count(*) from invites where org_id = :'oa' and status = 'pending') = 20);
select t.chk('الحد لكل منشأة: منشأة ب غير متأثرة', t.st(:'B', format($q$select add_member(%L,'q24@x.com','dallal','x')$q$, :'ob')) = 'ok');
select t.chk('تغيير دور عضو موجود غير محسوب', t.st(:'O', format($q$select set_member_role(%L,%L,'accountant')$q$, :'oa', :'D')) = 'ok');
-- يوم جديد بتوقيت الرياض: الدعوات السابقة صارت أمس
update audit_log set at = at - interval '1 day' where org_id = :'oa' and action = 'inv_send';
select t.chk('يوم جديد: الإضافة تعمل من جديد', t.st(:'O', format($q$select add_member(%L,'q25@x.com','dallal','x')$q$, :'oa')) = 'ok');
select t.chk('الخادم (staff_add) يوم جديد: إيميل جديد → create', t.svv(format($q$select staff_add(%L,%L,'brand-new@x.com','dallal','س')$q$, :'O', :'oa')) = 'create');

-- ========== 8) إعادة التشغيل والصلاحيات ==========
\ir ../../db/supabase_patch_v71.sql
select t.chk('إعادة التشغيل: نفس المشغّلات والسياسات والقيد', (select count(*) from pg_trigger where tgrelid = 'orders'::regclass and not tgisinternal) = 4
  and (select count(*) from pg_policy where polrelid = 'orders'::regclass) = 3
  and (select count(*) from pg_constraint where conname = 'orders_rec_ok') = 1);
select t.chk('إعادة التشغيل لا تمس الطلبات', (select count(*) from orders) = 4);
select t.chk('authenticated ينفّذ فقط القائمة المقصودة (بلا جديد في v71)',
  (select coalesce(string_agg(p.proname, ',' order by p.proname), '') from pg_proc p
    where p.pronamespace = 'public'::regnamespace and has_function_privilege('authenticated', p.oid, 'execute'))
  = 'add_member,answer_invite,audit_people,cancel_invite,create_org,fix_temp_nos,is_platform_admin,jn,list_invites,list_members,my_invites,my_orgs,my_pw_temp,my_role,my_sub,next_no,plt_codes,plt_make_codes,plt_orgs,plt_revoke_code,plt_set_sub,pw_changed,redeem_code,remove_member,reserve_nos,riyadh_today,set_counter,set_member_role',
  (select string_agg(p.proname, ',' order by p.proname) from pg_proc p where p.pronamespace = 'public'::regnamespace and has_function_privilege('authenticated', p.oid, 'execute')));
select t.chk('anon لا ينفّذ أي دالة في public', not exists (select 1 from pg_proc p where p.pronamespace = 'public'::regnamespace and has_function_privilege('anon', p.oid, 'execute')));
select t.run('ثغرة: staff_quota داخلية', :'O', format($q$select staff_quota(%L)$q$, :'oa'), 'fail');
select t.chk('staff_add لـ service_role فقط', has_function_privilege('service_role', 'staff_add(uuid,uuid,text,app_role,text)', 'execute')
  and not has_function_privilege('authenticated', 'staff_add(uuid,uuid,text,app_role,text)', 'execute'));
select t.chk('orders: anon بلا أي صلاحية', not exists (select 1 from unnest(array['select','insert','update','delete','truncate']) pr where has_table_privilege('anon', 'orders', pr)));
select t.chk('orders: authenticated قراءة/إضافة/تعديل فقط (لا حذف ولا truncate)',
  has_table_privilege('authenticated', 'orders', 'select') and has_table_privilege('authenticated', 'orders', 'insert') and has_table_privilege('authenticated', 'orders', 'update')
  and not has_table_privilege('authenticated', 'orders', 'delete') and not has_table_privilege('authenticated', 'orders', 'truncate'));
do $$
begin
  set local role anon;
  perform 1 from orders;
  reset role; insert into t.res(name, ok, info) values ('ثغرة: anon لا يقرأ الطلبات', false, 'قرأ');
exception when others then
  insert into t.res(name, ok, info) values ('ثغرة: anon لا يقرأ الطلبات', sqlstate = '42501', sqlstate);
end $$;
reset role;
select 'done';
