-- اختبارات v78: نوع الاشتراك «6 شهور» (m6) — القيود، المدة، الأكواد، الاسترداد (يمدّد من تاريخ الانتهاء)، التسمية، الصلاحيات،
-- والترقية من v74 بلا تغيير أي صف، وإعادة التشغيل مرتين. يُشغَّل بعد run_v78.sh
\set O  'a0000000-0000-0000-0000-000000000001'
\set D  'd0000000-0000-0000-0000-000000000003'
\set B  'b0000000-0000-0000-0000-000000000005'
\set E  'e0000000-0000-0000-0000-000000000006'
\set P  'f0000000-0000-0000-0000-000000000007'
select id as oa from orgs where name = 'أ' \gset
select id as ob from orgs where name = 'ب' \gset

-- ========== 1) الترقية: القيود والصفوف ==========
select t.chk('قيد org_subs يقبل m6 (والأنواع القديمة كلها)', (select pg_get_constraintdef(oid) from pg_constraint where conname = 'org_subs_kind_check') like all (array['%lifetime%','%trial%','%m3%','%m6%','%y1%','%custom%']));
select t.chk('قيد sub_codes يقبل m6 (والأنواع القديمة)', (select pg_get_constraintdef(oid) from pg_constraint where conname = 'sub_codes_kind_check') like all (array['%trial%','%m3%','%m6%','%y1%']));
select t.chk('إعادة التشغيل مرتين: قيد واحد لكل جدول', (select count(*) from pg_constraint where conname in ('org_subs_kind_check','sub_codes_kind_check')) = 2
  and (select count(*) from pg_constraint where conrelid = 'org_subs'::regclass and contype = 'c') = 2);
select t.chk('قيد «الدائم بلا تاريخ انتهاء» باقٍ', exists (select 1 from pg_constraint where conrelid = 'org_subs'::regclass and contype = 'c' and pg_get_constraintdef(oid) like '%lifetime%IS NULL%' ));
select t.chk('لا يتغيّر أي اشتراك قائم', (select count(*) from org_subs s join t.snap_subs x using (org_id) where s.kind = x.kind and s.ends is not distinct from x.ends and s.starts = x.starts) = (select count(*) from t.snap_subs)
  and (select count(*) from org_subs) = (select count(*) from t.snap_subs));
select t.chk('لا يتغيّر أي كود قائم', (select count(*) from sub_codes c join t.snap_codes x using (id) where c.hash = x.hash and c.kind = x.kind and c.used_at is not distinct from x.used_at) = (select count(*) from t.snap_codes));
select t.chk('القيد ما زال يرفض نوعاً مجهولاً', t.st(null, $q$insert into sub_codes(hash, hint, kind) values ('zz','zz','m9')$q$) <> 'ok' and
  (select count(*) from sub_codes where hash = 'zz') = 0);
do $$ begin insert into sub_codes(hash, hint, kind) values ('zz2','zz','m9'); insert into t.res(name, ok, info) values ('نوع m9 مرفوض بالقيد', false, 'قُبل');
exception when check_violation then insert into t.res(name, ok, info) values ('نوع m9 مرفوض بالقيد', true, ''); end $$;

-- ========== 2) المدة والتسمية ==========
select t.chk('sub_iv(m6) = 6 شهور والأنواع القديمة كما هي', sub_iv('m6') = interval '6 months' and sub_iv('m3') = interval '3 months' and sub_iv('y1') = interval '1 year' and sub_iv('trial') = interval '7 days');

-- ========== 3) توليد الأكواد ==========
select t.run('المالك العادي لا يولّد أكواد m6', :'O', $q$select plt_make_codes('m6',1,null)$q$, 'fail');
select t.run('الغريب لا يولّد أكواد m6', :'E', $q$select plt_make_codes('m6',1,null)$q$, 'fail');
select t.run('نوع غير معروف ما زال مرفوضاً', :'P', $q$select plt_make_codes('m9',1,null)$q$, 'fail');
create table t.c6(c text);
do $$ declare j jsonb; begin perform set_config('request.jwt.claim.sub', 'f0000000-0000-0000-0000-000000000007', false); set local role authenticated;
  j := plt_make_codes('m6', 4, 'ستة'); reset role; insert into t.c6 select jsonb_array_elements_text(j); end $$;
select t.chk('مدير المنصة يولّد 4 أكواد m6 (يُحفظ الهاش وآخر 4 فقط)', (select count(*) from t.c6) = 4
  and (select count(*) from sub_codes where kind = 'm6' and note = 'ستة' and length(hint) = 4) = 4
  and not exists (select 1 from sub_codes s join t.c6 on s.hash = t.c6.c));
select c as c1 from t.c6 order by c limit 1 \gset
select c as c2 from t.c6 order by c offset 1 limit 1 \gset
select c as c3 from t.c6 order by c offset 2 limit 1 \gset
select c as c4 from t.c6 order by c offset 3 limit 1 \gset
select t.chk('plt_codes يعرض الكود بنوعه m6', t.st(:'P', $q$select 1 from plt_codes() where kind = 'm6'$q$) = 'ok');
do $$ declare n int; begin perform set_config('request.jwt.claim.sub', 'f0000000-0000-0000-0000-000000000007', false); set local role authenticated;
  select count(*) into n from plt_codes() where kind = 'm6'; reset role; insert into t.res(name, ok, info) values ('...أربعة أكواد m6 في القائمة', n = 4, 'n=' || n); end $$;

-- ========== 4) الاسترداد ==========
create table t.e0 as select ends from org_subs where org_id = :'oa';
select t.chk('الموظف لا يسترد كوداً', t.st(:'D', format($q$select redeem_code(%L,%L)$q$, :'oa', :'c1')) = '42501');
select t.chk('الغريب لا يسترد كوداً لمنشأة غيره', t.st(:'E', format($q$select redeem_code(%L,%L)$q$, :'oa', :'c1')) = '42501');
select t.chk('المالك يسترد m6', t.st(:'O', format($q$select redeem_code(%L,%L)$q$, :'oa', :'c1')) = 'ok');
select t.chk('m6 يمدّد من تاريخ الانتهاء (المتبقي 10 أيام + 6 شهور)', (select abs(extract(epoch from (s.ends - (e.ends + interval '6 months')))) < 5 from org_subs s, t.e0 e where s.org_id = :'oa'));
select t.chk('نوع الاشتراك صار m6', (select kind from org_subs where org_id = :'oa') = 'm6');
select t.chk('الكود صار مستخدماً ولا يُعاد', (select used_at is not null and used_org = :'oa' from sub_codes where hash = code_hash(:'c1'))
  and t.st(:'O', format($q$select redeem_code(%L,%L)$q$, :'oa', :'c1')) = 'TJCOD');
select t.chk('سجل الاشتراكات: redeem بنوع m6', exists (select 1 from sub_log where org_id = :'oa' and action = 'redeem' and kind = 'm6'));
select t.chk('سجل التدقيق: «تجديد بكود · 6 شهور · حتى …»', exists (select 1 from audit_log where org_id = :'oa' and action = 'sub' and note like 'تجديد بكود · 6 شهور · حتى %'));
create table t.e1 as select ends from org_subs where org_id = :'oa';
select t.chk('كود m6 ثانٍ مقبول', t.st(:'O', format($q$select redeem_code(%L,%L)$q$, :'oa', :'c2')) = 'ok');
select t.chk('...ويُضاف على المتبقي (+6 شهور أخرى)', (select abs(extract(epoch from (s.ends - (e.ends + interval '6 months')))) < 5 from org_subs s, t.e1 e where s.org_id = :'oa'));
-- منشأة منتهية: من الآن
select t.chk('منشأة منتهية: المالك يسترد m6', t.st(:'B', format($q$select redeem_code(%L,%L)$q$, :'ob', :'c3')) = 'ok');
select t.chk('...ويبدأ من الآن (+6 شهور)', (select abs(extract(epoch from (ends - (now() + interval '6 months')))) < 5 and kind = 'm6' from org_subs where org_id = :'ob'));
select t.chk('my_sub يرجع kind = m6 وساري', (select (my_sub(:'ob')->>'kind') = 'm6' from (select set_config('request.jwt.claim.sub', :'B', false)) x));
-- إنشاء منشأة جديدة بكود m6
insert into auth.users(id, email, encrypted_password) values ('a6000000-0000-0000-0000-000000000006', 'six@x.com', 'h6');
select t.chk('create_org بكود m6 مقبول', t.st('a6000000-0000-0000-0000-000000000006', format($q$select create_org('ستة','سعد',%L)$q$, :'c4')) = 'ok');
select t.chk('...والمنشأة الجديدة اشتراكها 6 شهور', (select abs(extract(epoch from (s.ends - (now() + interval '6 months')))) < 5 and s.kind = 'm6' from org_subs s join orgs o on o.id = s.org_id where o.name = 'ستة'));
select t.chk('سجل التدقيق للمنشأة الجديدة: «تفعيل اشتراك · 6 شهور»', exists (select 1 from audit_log a join orgs o on o.id = a.org_id where o.name = 'ستة' and a.action = 'sub' and a.note like 'تفعيل اشتراك · 6 شهور%'));
-- السلوك القديم كما هو
select t.chk('الكود التجريبي ما زال لا يجدّد', t.st(:'O', format($q$select redeem_code(%L,%L)$q$, :'oa', 'TJ-OLDT-7777-7777')) = 'TJCOD');
create table t.e2 as select ends from org_subs where org_id = :'oa';
select t.chk('كود m3 القديم ما زال مقبولاً', t.st(:'O', format($q$select redeem_code(%L,%L)$q$, :'oa', 'TJ-OLDM-3333-3333')) = 'ok');
select t.chk('...ويمدّد 3 شهور فقط', (select s.kind = 'm3' and abs(extract(epoch from (s.ends - (e.ends + interval '3 months')))) < 5 from org_subs s, t.e2 e where s.org_id = :'oa'));
select t.chk('plt_set_sub (دائم) ما زال يعمل لمدير المنصة', t.st(:'P', format($q$select plt_set_sub(%L,'lifetime')$q$, :'ob')) = 'ok');
select t.chk('...والمنشأة صارت دائمة', (select kind = 'lifetime' and ends is null from org_subs where org_id = :'ob'));

-- ========== 5) الصلاحيات (بلا جديد في v78) ==========
select t.chk('authenticated ينفّذ فقط القائمة المقصودة (بلا جديد في v78)',
  (select coalesce(string_agg(p.proname, ',' order by p.proname), '') from pg_proc p
    where p.pronamespace = 'public'::regnamespace and has_function_privilege('authenticated', p.oid, 'execute'))
  = 'add_member,answer_invite,audit_people,cancel_invite,create_org,fix_temp_nos,is_platform_admin,jn,list_invites,list_members,my_invites,my_orgs,my_pw_temp,my_role,my_sub,next_no,plt_codes,plt_make_codes,plt_orgs,plt_revoke_code,plt_set_sub,pw_changed,redeem_code,remove_member,reserve_nos,riyadh_today,set_counter,set_member_role',
  (select string_agg(p.proname, ',' order by p.proname) from pg_proc p where p.pronamespace = 'public'::regnamespace and has_function_privilege('authenticated', p.oid, 'execute')));
select t.chk('anon لا ينفّذ أي دالة في public', not exists (select 1 from pg_proc p where p.pronamespace = 'public'::regnamespace and has_function_privilege('anon', p.oid, 'execute')));
select t.chk('sub_iv و sub_note داخليتان (لا authenticated ولا anon)', not has_function_privilege('authenticated', 'sub_iv(text)', 'execute') and not has_function_privilege('anon', 'sub_iv(text)', 'execute')
  and not has_function_privilege('authenticated', 'sub_note(uuid,text,text,timestamptz,timestamptz,bigint,text)', 'execute'));
select t.chk('plt_make_codes لـ authenticated (تفحص مدير المنصة بنفسها) لا لـ anon', has_function_privilege('authenticated', 'plt_make_codes(text,integer,text)', 'execute') and not has_function_privilege('anon', 'plt_make_codes(text,integer,text)', 'execute'));
select t.chk('plt_make_codes security definer وفيها فحص الدور', (select prosecdef and prosrc like '%is_platform_admin()%' from pg_proc where proname = 'plt_make_codes'));
select t.chk('لا صلاحية مباشرة على جداول الاشتراكات', not has_table_privilege('authenticated', 'org_subs', 'select') and not has_table_privilege('authenticated', 'sub_codes', 'insert') and not has_table_privilege('anon', 'sub_codes', 'select'));
-- ثغرة: إدخال كود m6 مباشرة في الجدول من مستخدم
select t.chk('ثغرة: المستخدم لا يُدخل كود m6 بنفسه في sub_codes', t.st(:'O', $q$insert into sub_codes(hash, hint, kind) values ('hack','hack','m6')$q$) = '42501');
select t.chk('ثغرة: المستخدم لا يغيّر نوع اشتراكه مباشرة', t.st(:'O', format($q$update org_subs set kind='m6', ends=now()+interval '9 years' where org_id=%L$q$, :'oa')) = '42501');
