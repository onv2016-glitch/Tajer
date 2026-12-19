-- اختبارات v86: تغيير إيميل مستخدم من مدير المنصة (دوال الخادم staff_email_* + plt_org_owners) — الصلاحيات والثغرات والسجل.
-- تُشغَّل على قاعدة v84 + v86 (يجهّزها tests/sql/run_v86.sh). المستخدمون من tests_v70_pre/tests_v84_pre:
\set O  'a0000000-0000-0000-0000-000000000001'
\set O2 'a0000000-0000-0000-0000-000000000002'
\set D  'd0000000-0000-0000-0000-000000000003'
\set C  'c0000000-0000-0000-0000-000000000004'
\set B  'b0000000-0000-0000-0000-000000000005'
\set E  'e0000000-0000-0000-0000-000000000006'
\set F  'f0000000-0000-0000-0000-000000000007'
\set P2 'f0000000-0000-0000-0000-000000000099'
\set X  '99999999-9999-9999-9999-999999999999'
select id as oa from orgs where name = 'أ' \gset
insert into auth.users(id, email, encrypted_password) values (:'P2', 'platform2@x.com', 'h-p2') on conflict do nothing;
select platform_grant('platform@x.com');
select platform_grant('platform2@x.com');
-- قيمة ترجعها دالة بدور service_role ولكن مع جلسة مستخدم (محاولة تمرير الخادم وأنت مسجّل)
create function t.svas(u uuid, q text) returns text language plpgsql as $$
declare v text;
begin
 perform set_config('request.jwt.claim.sub', u::text, false);
 begin execute 'set local role service_role'; execute q into v; execute 'reset role'; return v;
 exception when others then return 'ERR:' || sqlstate; end;
end $$;
create function t.v2(u uuid, q text) returns text language plpgsql as $$
declare v text;
begin
 perform set_config('request.jwt.claim.sub', coalesce(u::text, ''), false);
 begin execute 'set local role authenticated'; execute q into v; execute 'reset role'; return v;
 exception when others then return 'ERR:' || sqlstate || ':' || sqlerrm; end;
end $$;
\set CK 'select staff_email_check(%L::uuid, %L::uuid, %L)::text'
\set DN 'select staff_email_done(%L::uuid, %L::uuid, %L, %L)'

-- ========== 1) البنية والامتيازات ==========
select t.chk('الدوال موجودة', (select count(*) from pg_proc where proname in ('plt_org_owners','staff_email_check','staff_email_done','email_mask')) = 4);
select t.chk('plt_org_owners: authenticated فقط (لا anon)', has_function_privilege('authenticated', 'plt_org_owners(uuid)', 'execute') and not has_function_privilege('anon', 'plt_org_owners(uuid)', 'execute'));
select t.chk('staff_email_check/done: service_role فقط (لا authenticated ولا anon)',
  has_function_privilege('service_role', 'staff_email_check(uuid,uuid,text)', 'execute') and has_function_privilege('service_role', 'staff_email_done(uuid,uuid,text,text)', 'execute')
  and not has_function_privilege('authenticated', 'staff_email_check(uuid,uuid,text)', 'execute') and not has_function_privilege('authenticated', 'staff_email_done(uuid,uuid,text,text)', 'execute')
  and not has_function_privilege('anon', 'staff_email_check(uuid,uuid,text)', 'execute') and not has_function_privilege('anon', 'staff_email_done(uuid,uuid,text,text)', 'execute'));
select t.chk('email_mask داخلية (بلا execute لأحد)', not has_function_privilege('authenticated', 'email_mask(text)', 'execute') and not has_function_privilege('anon', 'email_mask(text)', 'execute') and not has_function_privilege('service_role', 'email_mask(text)', 'execute'));
select t.chk('كل دالة security definer جديدة لها search_path ثابت',
  not exists (select 1 from pg_proc p join pg_namespace n on n.oid = p.pronamespace where n.nspname = 'public' and p.prosecdef
    and p.proname in ('plt_org_owners','staff_email_check','staff_email_done') and not exists (select 1 from unnest(p.proconfig) c where c like 'search_path=%')));
select t.chk('قائمة الدوال المتاحة لـ authenticated بعد v86 = قائمة v84 + plt_org_owners فقط',
  (select string_agg(p.proname, ',' order by p.proname) from pg_proc p join pg_namespace n on n.oid = p.pronamespace
    where n.nspname = 'public' and has_function_privilege('authenticated', p.oid, 'execute')) =
  'add_member,answer_invite,audit_feed,audit_people,audit_people_t,batch_used,cancel_invite,create_org,fix_temp_nos,is_platform_admin,jn,list_invites,list_members,my_invites,my_orgs,my_perms,my_pw_temp,my_role,my_sub,next_no,op_exists,pc,perm_members,perm_set,perm_titles,plt_codes,plt_make_codes,plt_org_owners,plt_orgs,plt_revoke_code,plt_set_sub,pw_changed,redeem_code,remove_member,reserve_nos,riyadh_today,row_sec,set_counter,set_lock_hours,set_member_role,title_del,title_save',
  (select string_agg(p.proname, ',' order by p.proname) from pg_proc p join pg_namespace n on n.oid = p.pronamespace
    where n.nspname = 'public' and has_function_privilege('authenticated', p.oid, 'execute')));
select t.chk('قائمة دوال service_role التي تبدأ بـ staff_ (مقصودة)',
  (select string_agg(p.proname, ',' order by p.proname) from pg_proc p join pg_namespace n on n.oid = p.pronamespace
    where n.nspname = 'public' and p.proname like 'staff\_%' and has_function_privilege('service_role', p.oid, 'execute')) =
  'staff_add,staff_as,staff_created,staff_email_check,staff_email_done,staff_owner,staff_reset_check,staff_reset_done,staff_reset_ok');  -- staff_as/owner/reset_ok من v70 (service_role يتجاوز كل شيء أصلاً)

-- ========== 2) plt_org_owners ==========
select t.chk('مدير المنصة يرى مالكي المنشأة (المعرّف والإيميل والمؤسس أولاً)',
  t.v2(:'F', format('select string_agg(email || '':'' || founder, '','' order by founder desc, email) from plt_org_owners(%L)', :'oa')) = 'owner@x.com:true,owner2@x.com:false',
  t.v2(:'F', format('select string_agg(email || '':'' || founder, '','' order by founder desc, email) from plt_org_owners(%L)', :'oa')));
select t.chk('المالك لا يستدعيها (42501)', t.v2(:'O', format('select count(*)::text from plt_org_owners(%L)', :'oa')) like 'ERR:42501%');
select t.chk('الموظف والمحاسب والغريب لا يستدعونها', t.v2(:'D', format('select count(*)::text from plt_org_owners(%L)', :'oa')) like 'ERR:42501%'
  and t.v2(:'C', format('select count(*)::text from plt_org_owners(%L)', :'oa')) like 'ERR:42501%' and t.v2(:'E', format('select count(*)::text from plt_org_owners(%L)', :'oa')) like 'ERR:42501%');
select t.chk('بلا تسجيل دخول (auth.uid فارغ) مرفوض', t.v2(null, format('select count(*)::text from plt_org_owners(%L)', :'oa')) like 'ERR:42501%');

-- ========== 3) staff_email_check: من يستطيع ==========
select t.chk('جلسة مستخدم (authenticated) لا تنفّذ staff_email_check حتى مدير المنصة', t.v2(:'F', format(:'CK', :'F', :'O', 'n1@x.com')) like 'ERR:42501%');
select t.chk('service_role مع جلسة مستخدم مرفوض (staff_as: للخادم فقط)', t.svas(:'F', format(:'CK', :'F', :'O', 'n1@x.com')) = 'ERR:42501');
select t.chk('المالك عبر الخادم: 42501 (لا يغيّر إيميل غيره)', t.svv(format(:'CK', :'O', :'O2', 'n1@x.com')) = 'ERR:42501');
select t.chk('المالك عبر الخادم لموظفه: 42501', t.svv(format(:'CK', :'O', :'D', 'n1@x.com')) = 'ERR:42501');
select t.chk('الموظف عبر الخادم (لنفسه أو للمالك): 42501', t.svv(format(:'CK', :'D', :'D', 'n1@x.com')) = 'ERR:42501' and t.svv(format(:'CK', :'D', :'O', 'n1@x.com')) = 'ERR:42501');
select t.chk('المحاسب والغريب عبر الخادم: 42501', t.svv(format(:'CK', :'C', :'O', 'n1@x.com')) = 'ERR:42501' and t.svv(format(:'CK', :'E', :'O', 'n1@x.com')) = 'ERR:42501');
select t.chk('متصل غير موجود أو فارغ: 42501', t.svv(format(:'CK', :'X', :'O', 'n1@x.com')) = 'ERR:42501' and t.svv(format('select staff_email_check(null, %L::uuid, %L)::text', :'O', 'n1@x.com')) = 'ERR:42501');
select t.chk('لم يُسجَّل شيء من المحاولات المرفوضة', (select count(*) from sub_log where action like 'set_email%') = 0);

-- ========== 4) staff_email_check: الفحوص لمدير المنصة ==========
select t.chk('مدير المنصة: إيميل جديد صالح ⇒ ok مع القديم مقنّعاً', t.svv(format(:'CK', :'F', :'O', 'New.Owner@X.com ')) = '{"s": "ok", "old": "ow***@x.com"}', t.svv(format(:'CK', :'F', :'O', 'New.Owner@X.com ')));
select t.chk('الفحص وحده لا يغيّر شيئاً', (select email from auth.users where id = :'O') = 'owner@x.com');
select t.chk('إيميل مستعمل لحساب آخر ⇒ used (لا خطأ يكشفه للمالك، والرد في الدالة محايد)', t.svv(format(:'CK', :'F', :'O', 'dallal@x.com')) = '{"s": "used"}' and t.svv(format(:'CK', :'F', :'O', '  DALLAL@X.COM')) = '{"s": "used"}');
select t.chk('…وتُسجَّل محاولة (set_email_x) بلا الإيميل كاملاً', (select count(*) from sub_log where action = 'set_email_x' and by_user = :'F') = 2
  and not exists (select 1 from sub_log where action = 'set_email_x' and note like '%dallal@%'));
select t.chk('إيميل غير صالح ⇒ 22023', t.svv(format(:'CK', :'F', :'O', 'abc')) = 'ERR:22023' and t.svv(format(:'CK', :'F', :'O', 'a@b')) = 'ERR:22023'
  and t.svv(format(:'CK', :'F', :'O', '')) = 'ERR:22023' and t.svv(format(:'CK', :'F', :'O', 'a b@x.com')) = 'ERR:22023' and t.svv(format(:'CK', :'F', :'O', repeat('a', 200) || '@x.com')) = 'ERR:22023');
select t.chk('نفس الإيميل الحالي (بأي حالة أحرف) ⇒ 22023', t.svv(format(:'CK', :'F', :'O', 'owner@x.com')) = 'ERR:22023' and t.svv(format(:'CK', :'F', :'O', 'OWNER@x.com')) = 'ERR:22023');
select t.chk('مدير منصة آخر ⇒ 42501', t.svv(format(:'CK', :'F', :'P2', 'n2@x.com')) = 'ERR:42501' and t.svv(format(:'CK', :'P2', :'F', 'n2@x.com')) = 'ERR:42501');
select t.chk('مدير المنصة لنفسه ⇒ مسموح', t.svv(format(:'CK', :'F', :'F', 'n3@x.com')) like '{"s": "ok"%');
select t.chk('مستخدم غير موجود ⇒ 42501', t.svv(format(:'CK', :'F', :'X', 'n4@x.com')) = 'ERR:42501');

-- ========== 5) staff_email_done والسجل ==========
select t.chk('done قبل أن يتغيّر الإيميل فعلاً ⇒ 42501 (لا سجل كاذب)', t.svv(format(:'DN', :'F', :'O', 'ow***@x.com', 'new.owner@x.com')) = 'ERR:42501');
update auth.users set email = 'new.owner@x.com' where id = :'O';      -- ما تفعله دالة الخادم: PUT /auth/v1/admin/users/{id}
select t.chk('done من غير مدير المنصة ⇒ 42501', t.svv(format(:'DN', :'O', :'O', 'ow***@x.com', 'new.owner@x.com')) = 'ERR:42501' and t.svv(format(:'DN', :'D', :'O', 'ow***@x.com', 'new.owner@x.com')) = 'ERR:42501');
select t.chk('done مع جلسة مستخدم ⇒ 42501', t.svas(:'F', format(:'DN', :'F', :'O', 'ow***@x.com', 'new.owner@x.com')) = 'ERR:42501');
select t.chk('done لمدير المنصة بعد التغيير ⇒ ok', t.svv(format(:'DN', :'F', :'O', 'ow***@x.com', 'New.Owner@x.com')) = 'ok');
select t.chk('السجل: set_email باسم المنفّذ، للمستخدم، القديم والجديد مقنّعين', exists (select 1 from sub_log where action = 'set_email' and by_user = :'F' and note = 'u:a0000000 · ow***@x.com ← ne***@x.com'),
  (select string_agg(note, ' | ') from sub_log where action = 'set_email'));
select t.chk('السجل لا يحوي أي إيميل كاملاً', not exists (select 1 from sub_log where action like 'set_email%' and (note like '%new.owner@%' or note like '%owner@x.com%')));
select t.chk('sub_log لا يقرؤه أحد من التطبيق (ولا مدير المنصة مباشرة)', t.v2(:'F', 'select count(*)::text from sub_log') like 'ERR:42501%' and t.v2(:'O', 'select count(*)::text from sub_log') like 'ERR:42501%');

-- ========== 6) البيانات تتبع user_id ==========
select t.chk('بعد التغيير: نفس العضوية والدور والمؤسس', (select role::text || ':' || founder from members where org_id = :'oa' and user_id = :'O') = 'owner:true');
select t.chk('list_members (للمالك الثاني) يعرض الإيميل الجديد حياً', t.v2(:'O2', format('select string_agg(email, '','' order by email) from list_members(%L)', :'oa')) like '%new.owner@x.com%'
  and t.v2(:'O2', format('select string_agg(email, '','' order by email) from list_members(%L)', :'oa')) not like '%,owner@x.com%');
select t.chk('plt_orgs يعرض الإيميل الجديد للمالك', t.v2(:'F', format('select owners from plt_orgs() where org_id = %L', :'oa')) like '%new.owner@x.com%');
select t.chk('المالك ما زال يكتب في منشأته (البيانات بالمعرّف لا بالإيميل)', t.st(:'O', format($q$insert into expenses(org_id, app_id, rec) values (%L, 'em1', '{"id":"em1","d":"2026-12-19","t":"اختبار","a":1,"x":0}')$q$, :'oa')) = 'ok');
select t.chk('الإيميل القديم صار متاحاً (لا يُعدّ مستعملاً)', t.svv(format(:'CK', :'F', :'O2', 'owner@x.com')) like '{"s": "ok"%');

-- ========== 7) الحد: 20 في الساعة لكل مدير منصة ==========
insert into sub_log(org_id, by_user, action, note) select null, :'F', 'set_email', 'x' from generate_series(1, 20);
select t.chk('الطلب 21 في الساعة ⇒ TJLIM', t.svv(format(:'CK', :'F', :'O2', 'n5@x.com')) = 'ERR:TJLIM');
select t.chk('مدير منصة آخر غير متأثر بحد غيره', t.svv(format(:'CK', :'P2', :'O2', 'n5@x.com')) like '{"s": "ok"%');
update sub_log set at = now() - interval '2 hours' where by_user = :'F';
select t.chk('بعد ساعة يعود مسموحاً', t.svv(format(:'CK', :'F', :'O2', 'n5@x.com')) like '{"s": "ok"%');

-- ========== 8) ثغرات ==========
select t.chk('ثغرة: authenticated لا يكتب في auth.users ولا sub_log', t.st(:'F', format($q$update auth.users set email = 'hack@x.com' where id = %L$q$, :'O2')) <> 'ok'
  and t.st(:'F', $q$insert into sub_log(action) values ('set_email')$q$) <> 'ok');
select t.chk('ثغرة: لا يُمرَّر متصل مزوّر عبر الخادم مع جلسة (staff_as)', t.svas(:'O', format(:'CK', :'F', :'O2', 'n6@x.com')) = 'ERR:42501');
select t.chk('ثغرة: حقن في الإيميل يُرفض كإيميل غير صالح', t.svv(format(:'CK', :'F', :'O2', $q$x'); delete from members; --@x.com$q$)) = 'ERR:22023' and (select count(*) from members) > 0);
