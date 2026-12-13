-- اختبارات v74: حد 50 عضواً للمنشأة (الأعضاء + الدعوات المعلّقة) برمز TJCAP، ومنع إلغاء دفعة مخزون عليها مبيعات
-- (مشغّل c_sold برمز TJSLD)، وإعادة التشغيل بعد ملف أقدم، وصلاحيات execute — مع اختبارات الثغرات.
-- تُشغَّل على: prelude + schema + v67 + v68 + v69 + tests_v70_pre.sql + v70 + v71 + v74 + v71 (ملف أقدم بعده) + v74 ثم هذا الملف
\set O  'a0000000-0000-0000-0000-000000000001'
\set O2 'a0000000-0000-0000-0000-000000000002'
\set D  'd0000000-0000-0000-0000-000000000003'
\set C  'c0000000-0000-0000-0000-000000000004'
\set B  'b0000000-0000-0000-0000-000000000005'
\set E  'e0000000-0000-0000-0000-000000000006'
select id as oa from orgs where name = 'أ' \gset
select id as ob from orgs where name = 'ب' \gset

-- ========== 1) الثابت والدوال بعد إعادة التشغيل ==========
select t.chk('org_member_cap() = 50', org_member_cap() = 50);
select t.chk('إعادة تشغيل v74 بعد v71: invite_upsert فيها حد الأعضاء', (select prosrc from pg_proc where proname = 'invite_upsert') like '%member_cap_check%');
select t.chk('إعادة تشغيل v74 بعد v71: staff_add فيها حد الأعضاء', (select prosrc from pg_proc where proname = 'staff_add') like '%member_cap_check%');
select t.chk('...والحد اليومي باقٍ فيهما', (select bool_and(prosrc like '%staff_quota%') from pg_proc where proname in ('invite_upsert', 'staff_add')));
select t.chk('مشغّل واحد c_sold على stock', (select count(*) from pg_trigger where tgrelid = 'stock'::regclass and tgname = 'c_sold') = 1);
select t.chk('مشغّلات stock بالترتيب: a0_sub,a1_pw,a_prep,b_pin,c_sold,z_audit (x يُستخرج قبل الفحص)',
  (select string_agg(tgname, ',' order by tgname) from pg_trigger where tgrelid = 'stock'::regclass and not tgisinternal) = 'a0_sub,a1_pw,a_prep,b_pin,c_sold,z_audit',
  (select string_agg(tgname, ',' order by tgname) from pg_trigger where tgrelid = 'stock'::regclass and not tgisinternal));

-- ========== 2) حد الأعضاء ==========
-- المنشأة «أ» فيها 4 أعضاء (مالكان + موظف + محاسب). نضيف 40 عضواً و5 دعوات معلّقة مباشرة (SQL Editor) = 49
insert into auth.users(email, encrypted_password) select 'm' || i || '@x.com', 'h' from generate_series(1, 60) i;
insert into members(org_id, user_id, role, display_name) select :'oa', id, 'dallal', 'عضو ' || email from auth.users where email ~ '^m([1-9]|[1-3][0-9]|40)@x\.com$';
insert into invites(org_id, user_id, role, display_name) select :'oa', id, 'dallal', 'مدعو' from auth.users where email ~ '^m4[1-5]@x\.com$';
-- دعوات منتهية (مرفوضة/ملغاة/مقبولة) لا تُحسب
insert into invites(org_id, user_id, role, status) select :'oa', id, 'dallal', 'rejected' from auth.users where email = 'm51@x.com';
insert into invites(org_id, user_id, role, status) select :'oa', id, 'dallal', 'cancelled' from auth.users where email = 'm52@x.com';
select t.chk('التجهيز: 44 عضواً + 5 دعوات معلّقة = 49', (select count(*) from members where org_id = :'oa') = 44
  and (select count(*) from invites where org_id = :'oa' and status = 'pending') = 5);
select t.chk('الدعوة رقم 50 (add_member) مقبولة', t.st(:'O', format($q$select add_member(%L,'m46@x.com','dallal','خمسون')$q$, :'oa')) = 'ok');
select t.chk('الدعوة 51 (add_member) مرفوضة برمز TJCAP', t.st(:'O', format($q$select add_member(%L,'m47@x.com','dallal','x')$q$, :'oa')) = 'TJCAP');
do $$
begin
  perform set_config('request.jwt.claim.sub', 'a0000000-0000-0000-0000-000000000001', false);
  set local role authenticated;
  perform add_member((select id from orgs where name = 'أ'), 'm48@x.com', 'dallal', 'x');
  reset role; insert into t.res(name, ok, info) values ('...ورسالتها عربية واضحة', false, 'نجحت');
exception when others then
  insert into t.res(name, ok, info) values ('...ورسالتها عربية واضحة', sqlerrm like 'وصلت للحد الأقصى: 50 مستخدماً للمنشأة%', sqlerrm);
end $$;
reset role;
select t.chk('لم تُنشأ دعوة زائدة', (select count(*) from invites where org_id = :'oa' and status = 'pending') = 6);
select t.chk('إعادة دعوة شخص عنده دعوة معلّقة لا تُحسب مرتين (تُقبل وهي ممتلئة)', t.st(:'O', format($q$select add_member(%L,'m41@x.com','accountant','مدعو 41')$q$, :'oa')) = 'ok');
select t.chk('...وتبقى دعوة واحدة له بالدور الجديد', (select count(*) = 1 and bool_and(role = 'accountant') from invites i join auth.users u on u.id = i.user_id where u.email = 'm41@x.com' and i.status = 'pending'));
select t.chk('الخادم (staff_add): إيميل جديد والمنشأة ممتلئة → TJCAP قبل إنشاء الحساب', t.svst(format($q$select staff_add(%L,%L,'cap-new@x.com','dallal','س')$q$, :'O', :'oa')) = 'TJCAP');
select t.chk('...ولم يُنشأ حساب', not exists (select 1 from auth.users where email = 'cap-new@x.com'));
select t.chk('الخادم (staff_add): إيميل مسجّل غير عضو → TJCAP', t.svst(format($q$select staff_add(%L,%L,'m49@x.com','dallal','س')$q$, :'O', :'oa')) = 'TJCAP');
select t.chk('الخادم (staff_add): عضو موجود → member (لا يُحسب)', t.svv(format($q$select staff_add(%L,%L,'dallal@x.com','dallal','سالم')$q$, :'O', :'oa')) = 'member');
select t.chk('الخادم (staff_add): صاحب دعوة معلّقة → ok (تحديث الدعوة لا يزيد العدد)', t.svv(format($q$select staff_add(%L,%L,'m42@x.com','dallal','س')$q$, :'O', :'oa')) = 'ok');
-- staff_created (بعد إنشاء حساب جديد) تمر على invite_upsert: محكومة بالحد أيضاً
insert into auth.users(id, email, encrypted_password) values ('99999999-0000-0000-0000-000000000001', 'cap-made@x.com', 'h');
select t.chk('الخادم (staff_created): ممتلئة → TJCAP', t.svst(format($q$select staff_created(%L,%L,'99999999-0000-0000-0000-000000000001','dallal','س')$q$, :'O', :'oa')) = 'TJCAP');
select t.chk('...ولا كلمة مؤقتة معلّقة بلا دعوة (أُلغيت المعاملة كلها)', not exists (select 1 from pw_temp where user_id = '99999999-0000-0000-0000-000000000001'));
select t.chk('تغيير دور عضو والمنشأة ممتلئة مسموح', t.st(:'O', format($q$select set_member_role(%L,%L,'accountant')$q$, :'oa', :'D')) = 'ok');
select t.chk('...وإرجاعه موظفاً', t.st(:'O', format($q$select set_member_role(%L,%L,'dallal')$q$, :'oa', :'D')) = 'ok');
select t.chk('قبول دعوة معلّقة والمنشأة ممتلئة مسموح (العدد لا يتغير)',
  t.st((select user_id from invites i join auth.users u on u.id = i.user_id where u.email = 'm43@x.com' and status = 'pending'),
       format($q$select answer_invite(%s, true)$q$, (select i.id from invites i join auth.users u on u.id = i.user_id where u.email = 'm43@x.com' and status = 'pending'))) = 'ok');
select t.chk('...صار عضواً والمجموع ما زال 50', (select count(*) from members where org_id = :'oa') = 45
  and (select count(*) from invites where org_id = :'oa' and status = 'pending') = 5);
select t.chk('ثغرة: الحد لكل منشأة — منشأة ب غير متأثرة', t.st(:'B', format($q$select add_member(%L,'m50@x.com','dallal','x')$q$, :'ob')) = 'ok');
select t.chk('ثغرة: مالك منشأة ب لا يدعو في منشأة أ (ليس مالكها)', t.st(:'B', format($q$select add_member(%L,'m53@x.com','dallal','x')$q$, :'oa')) <> 'ok');
-- إلغاء دعوة معلّقة يفسح مكاناً
select t.chk('إلغاء دعوة معلّقة', t.st(:'O', format($q$select cancel_invite(%L,%s)$q$, :'oa', (select i.id from invites i join auth.users u on u.id = i.user_id where u.email = 'm44@x.com' and status = 'pending'))) = 'ok');
select t.chk('...ثم دعوة جديدة مقبولة (49 → 50)', t.st(:'O', format($q$select add_member(%L,'m47@x.com','dallal','x')$q$, :'oa')) = 'ok');
select t.chk('...والتالية مرفوضة TJCAP', t.st(:'O', format($q$select add_member(%L,'m48@x.com','dallal','x')$q$, :'oa')) = 'TJCAP');
-- حذف عضو يفسح مكاناً
select t.chk('حذف عضو', t.st(:'O', format($q$select remove_member(%L,%L)$q$, :'oa', (select id from auth.users where email = 'm1@x.com'))) = 'ok');
select t.chk('...ثم staff_add بإيميل جديد → create', t.svv(format($q$select staff_add(%L,%L,'cap-new@x.com','dallal','س')$q$, :'O', :'oa')) = 'create');
-- عضو له دعوة معلّقة قديمة في نفس المنشأة لا يُحسب مرتين
insert into invites(org_id, user_id, role) values (:'oa', :'C', 'accountant');
select t.chk('عضو عنده دعوة معلّقة قديمة يُحسب مرة واحدة (ما زال مكان واحد)', t.st(:'O', format($q$select add_member(%L,'m48@x.com','dallal','x')$q$, :'oa')) = 'ok');
update invites set status = 'cancelled' where org_id = :'oa' and user_id = :'C';
-- الحد اليومي (20) يبقى كما هو ويُفحص قبل حد الأعضاء
select t.chk('عدد دعوات اليوم في أ تحت 20 حتى الآن', (select count(*) from audit_log where org_id = :'oa' and action = 'inv_send' and (at at time zone 'Asia/Riyadh')::date = riyadh_today()) < 20);
do $$
declare k int := 0; s text;
begin
  for i in 1..25 loop
    k := i;
    s := t.st('b0000000-0000-0000-0000-000000000005', format($q$select add_member(%L,'m%s@x.com','dallal','x')$q$, (select id from orgs where name = 'ب'), i));
    exit when s <> 'ok';
  end loop;
  insert into t.res(name, ok, info) values ('الحد اليومي في منشأة ب: يتوقف عند 20 برمز TJLIM (لا TJCAP)', coalesce(s = 'TJLIM' and k = 20, false), s || ' عند ' || k);
end $$;
select t.chk('...دعوات ب المعلّقة 20 (التي قبلها + 19)', (select count(*) from invites where org_id = :'ob' and status = 'pending') = 20);

-- ========== 3) منع إلغاء دفعة عليها مبيعات (c_sold) ==========
select t.run('إعداد: المالك يضيف دفعتين', :'O', format($q$insert into stock(org_id,app_id,rec) values
  (%1$L,'7001','{"id":7001,"no":1,"pi":1,"d":"2026-12-13","item":"طماطم","off":"مزرعة","q":100,"b":10}'),
  (%1$L,'7002','{"id":7002,"no":2,"pi":1,"d":"2026-12-13","item":"خيار","off":"مزرعة","q":50,"b":8}')$q$, :'oa'));
select t.run('إعداد: بيع 50 من الدفعة 7001', :'O', format($q$insert into sales(org_id,app_id,rec) values
  (%L,'8001','{"id":8001,"inv":1,"d":"2026-12-13","shop":"ع","item":"طماطم","q":50,"s":12,"b":10,"src":"s","bid":7001}')$q$, :'oa'));
select t.chk('المالك: إلغاء دفعة عليها بيع مرفوض TJSLD', t.st(:'O', $q$update stock set rec = rec || '{"x":1}' where app_id = '7001'$q$) = 'TJSLD');
do $$
begin
  perform set_config('request.jwt.claim.sub', 'a0000000-0000-0000-0000-000000000001', false);
  set local role authenticated;
  update stock set rec = rec || '{"x":1}' where app_id = '7001';
  reset role; insert into t.res(name, ok, info) values ('...ورسالتها كما في الواجهة', false, 'نجحت');
exception when others then
  insert into t.res(name, ok, info) values ('...ورسالتها كما في الواجهة', sqlerrm = 'لا يمكن حذف سطر عليه مبيعات. عدّل العدد أو ألغِ المبيعات أولاً', sqlerrm);
end $$;
reset role;
select t.chk('...الدفعة ما زالت فعّالة', (select not x from stock where app_id = '7001'));
select t.run('المالك: تعديل العدد (لا إلغاء) على دفعة عليها بيع مسموح', :'O', $q$update stock set rec = rec || '{"q":80,"ea":[{"r":"فرز","q":[100,80]}]}' where app_id = '7001'$q$, 'rows:1');
select t.run('المالك: تعديل السعر على دفعة عليها بيع مسموح', :'O', $q$update stock set rec = rec || '{"b":9}' where app_id = '7001'$q$, 'rows:1');
select t.run('المالك: إلغاء دفعة بلا مبيعات مسموح', :'O', $q$update stock set rec = rec || '{"x":1}' where app_id = '7002'$q$, 'rows:1');
select t.run('...وإعادة حفظ دفعة ملغاة أصلاً (x باقٍ) لا تُرفض', :'O', $q$update stock set rec = rec || '{"note":"س"}' where app_id = '7002'$q$, 'rows:1');
select t.chk('سجل التدقيق: الإلغاء المسموح فقط', exists (select 1 from audit_log where tbl = 'stock' and ref = '7002' and action = 'cancel')
  and not exists (select 1 from audit_log where tbl = 'stock' and ref = '7001' and action = 'cancel'));
-- بيع في منشأة أخرى بنفس رقم الدفعة لا يمنع (الفحص داخل المنشأة نفسها)
select t.run('إعداد: منشأة ب فيها بيع bid=7003', :'B', format($q$insert into sales(org_id,app_id,rec) values (%L,'8101','{"id":8101,"inv":1,"d":"2026-12-13","shop":"ع","item":"س","q":1,"s":1,"b":1,"bid":7003}')$q$, :'ob'));
select t.run('إعداد: دفعة 7003 في منشأة أ بلا مبيعات', :'O', format($q$insert into stock(org_id,app_id,rec) values (%L,'7003','{"id":7003,"no":3,"pi":2,"d":"2026-12-13","item":"بصل","off":"م","q":5,"b":1}')$q$, :'oa'));
select t.run('ثغرة: بيع منشأة أخرى بنفس الرقم لا يمنع إلغاء دفعتي', :'O', $q$update stock set rec = rec || '{"x":1}' where app_id = '7003' and org_id = (select id from orgs where name = 'أ')$q$, 'rows:1');
-- بيع ملغى لا يمنع
select t.run('إلغاء البيع', :'O', $q$update sales set rec = rec || '{"x":1}' where app_id = '8001'$q$, 'rows:1');
select t.run('بعد إلغاء البيع: إلغاء الدفعة مسموح', :'O', $q$update stock set rec = rec || '{"x":1}' where app_id = '7001'$q$, 'rows:1');
-- الموظف: دفعته في نفس اليوم
select t.run('إعداد: الموظف يضيف دفعة ويبيع منها', :'D', format($q$insert into stock(org_id,app_id,rec) values (%1$L,'7004','{"id":7004,"no":4,"pi":3,"d":"2026-12-13","item":"جزر","off":"م","q":20,"b":3}');
  insert into sales(org_id,app_id,rec) values (%1$L,'8002','{"id":8002,"inv":2,"d":"2026-12-13","shop":"ع","item":"جزر","q":5,"s":4,"b":3,"bid":7004}')$q$, :'oa'));
select t.chk('الموظف: إلغاء دفعته وعليها بيع مرفوض TJSLD', t.st(:'D', $q$update stock set rec = rec || '{"x":1}' where app_id = '7004'$q$) = 'TJSLD');
select t.run('الموظف: تعديل عدد دفعته (نفس اليوم) مسموح', :'D', $q$update stock set rec = rec || '{"q":15}' where app_id = '7004'$q$, 'rows:1');
select t.run('ثغرة: المحاسب لا يلغي (0 صفوف)', :'C', $q$update stock set rec = rec || '{"x":1}' where app_id = '7004'$q$, 'rows:0');
-- البيع والإلغاء في نفس المعاملة بالترتيب الذي يرفعه التطبيق (المبيعات أولاً ثم المخزون)
select t.run('المالك: إلغاء البيع ثم الدفعة في دفعة رفع واحدة', :'O', $q$update sales set rec = rec || '{"x":1}' where app_id = '8002'; update stock set rec = rec || '{"x":1}' where app_id = '7004'$q$);
select t.chk('...الدفعة 7004 ملغاة', (select x from stock where app_id = '7004'));
-- إضافة دفعة جديدة ملغاة أصلاً (insert) لا يمر على المشغّل (before update فقط)
select t.run('إضافة دفعة ملغاة أصلاً (insert) مسموحة', :'O', format($q$insert into stock(org_id,app_id,rec) values (%L,'7005','{"id":7005,"no":5,"pi":3,"d":"2026-12-13","item":"ثوم","off":"م","q":1,"b":1,"x":1}')$q$, :'oa'));
-- تثبيت الرقم المؤقت لدفعة عليها بيع لا يتأثر
select t.run('إعداد: دفعة برقم مؤقت وعليها بيع', :'O', format($q$insert into stock(org_id,app_id,rec) values (%1$L,'7006','{"id":7006,"no":-300001,"pi":-300002,"d":"2026-12-13","item":"ليمون","off":"م","q":10,"b":2}');
  insert into sales(org_id,app_id,rec) values (%1$L,'8003','{"id":8003,"inv":3,"d":"2026-12-13","shop":"ع","item":"ليمون","q":2,"s":3,"b":2,"bid":7006}')$q$, :'oa'));
select t.run('fix_temp_nos يثبّت رقم الدفعة وعليها بيع', :'O', format($q$select fix_temp_nos(%L,'d',array[-300001]::bigint[])$q$, :'oa'));
select t.chk('...الرقم صار نهائياً والدفعة فعّالة', (select (rec->>'no')::bigint > 0 and not x from stock where app_id = '7006'));

-- ========== 4) الصلاحيات ==========
select t.chk('authenticated ينفّذ فقط القائمة المقصودة (بلا جديد في v74)',
  (select coalesce(string_agg(p.proname, ',' order by p.proname), '') from pg_proc p
    where p.pronamespace = 'public'::regnamespace and has_function_privilege('authenticated', p.oid, 'execute'))
  = 'add_member,answer_invite,audit_people,cancel_invite,create_org,fix_temp_nos,is_platform_admin,jn,list_invites,list_members,my_invites,my_orgs,my_pw_temp,my_role,my_sub,next_no,plt_codes,plt_make_codes,plt_orgs,plt_revoke_code,plt_set_sub,pw_changed,redeem_code,remove_member,reserve_nos,riyadh_today,set_counter,set_member_role',
  (select string_agg(p.proname, ',' order by p.proname) from pg_proc p where p.pronamespace = 'public'::regnamespace and has_function_privilege('authenticated', p.oid, 'execute')));
select t.chk('anon لا ينفّذ أي دالة في public', not exists (select 1 from pg_proc p where p.pronamespace = 'public'::regnamespace and has_function_privilege('anon', p.oid, 'execute')));
select t.chk('الدوال الداخلية الجديدة لا ينفّذها authenticated ولا anon ولا service_role',
  not exists (select 1 from unnest(array['org_member_cap()','member_cap_check(uuid,uuid)','stock_sold_guard()','invite_upsert(uuid,uuid,app_role,text)','staff_quota(uuid)']) f,
    unnest(array['anon','authenticated','service_role']) r where has_function_privilege(r, f, 'execute')));
select t.chk('staff_add لـ service_role فقط', has_function_privilege('service_role', 'staff_add(uuid,uuid,text,app_role,text)', 'execute')
  and not has_function_privilege('authenticated', 'staff_add(uuid,uuid,text,app_role,text)', 'execute')
  and not has_function_privilege('anon', 'staff_add(uuid,uuid,text,app_role,text)', 'execute'));
select t.run('ثغرة: member_cap_check داخلية', :'O', format($q$select member_cap_check(%L, null)$q$, :'oa'), 'fail');
select t.run('ثغرة: org_member_cap داخلية', :'O', $q$select org_member_cap()$q$, 'fail');
select t.run('ثغرة: invite_upsert داخلية (تجاوز الحد مباشرة)', :'O', format($q$select invite_upsert(%L,%L,'dallal','x')$q$, :'oa', (select id from auth.users where email='m55@x.com')), 'fail');
select t.run('ثغرة: staff_add من جلسة مستخدم', :'O', format($q$select staff_add(%L,%L,'zz@x.com','dallal','x')$q$, :'O', :'oa'), 'fail');
select t.chk('member_cap_check و stock_sold_guard: security definer ومسار بحث ثابت',
  (select bool_and(prosecdef and array_to_string(proconfig, ',') like '%search_path=public%') from pg_proc where proname in ('member_cap_check', 'stock_sold_guard')));

-- ========== 5) إعادة تشغيل v74 مرة ثالثة لا تغيّر شيئاً ==========
\ir ../../db/supabase_patch_v74.sql
select t.chk('إعادة التشغيل: مشغّل c_sold واحد وفهرس واحد', (select count(*) from pg_trigger where tgrelid = 'stock'::regclass and tgname = 'c_sold') = 1
  and (select count(*) from pg_indexes where indexname = 'sales_bid') = 1);
select t.chk('إعادة التشغيل لا تمس الأعضاء والدعوات والدفعات', (select count(*) from members where org_id = :'oa') = 44
  and (select count(*) from stock where org_id = :'oa') = 6);
select t.chk('إعادة التشغيل: الصلاحيات كما هي', not has_function_privilege('authenticated', 'member_cap_check(uuid,uuid)', 'execute')
  and has_function_privilege('service_role', 'staff_add(uuid,uuid,text,app_role,text)', 'execute'));
select 'done';
