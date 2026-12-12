-- اختبارات v70: المؤسس، الدعوات، كلمة المرور المؤقتة، سجل تدقيق الأعضاء، والثغرات
-- تُشغَّل على: prelude + schema + v67 + v68 + v69 + tests_v70_pre.sql + v70 (مرتين) ثم هذا الملف
\set O  'a0000000-0000-0000-0000-000000000001'
\set O2 'a0000000-0000-0000-0000-000000000002'
\set D  'd0000000-0000-0000-0000-000000000003'
\set C  'c0000000-0000-0000-0000-000000000004'
\set B  'b0000000-0000-0000-0000-000000000005'
\set E  'e0000000-0000-0000-0000-000000000006'
\set P  'f0000000-0000-0000-0000-000000000007'
select id as oa from orgs where name = 'أ' \gset
select id as ob from orgs where name = 'ب' \gset

-- ========== 1) المؤسس والأعمدة الجديدة ==========
select t.chk('المؤسس للمنشأة القديمة = أقدم مالك', (select founder from members where org_id = :'oa' and user_id = :'O') and not (select founder from members where org_id = :'oa' and user_id = :'O2'));
select t.chk('مؤسس واحد لكل منشأة', (select count(*) from members where founder) = 2);
select t.chk('عمود perms موجود (jsonb، فارغ = صلاحيات الدور)', (select data_type from information_schema.columns where table_name = 'members' and column_name = 'perms') = 'jsonb' and not exists (select 1 from members where perms is not null));
select t.run('my_orgs للمالك', :'O', $q$select * from my_orgs()$q$, 'rows:1');
select t.run('my_orgs للغريب = لا شيء', :'E', $q$select * from my_orgs()$q$, 'rows:0');
select t.run('list_members للمالك فيها المؤسس', :'O', format($q$select 1 from list_members(%L) where founder$q$, :'oa'), 'rows:1');

-- ========== 2) حماية المؤسس (من الخادم) ==========
select t.run('المالك الثاني لا يزيل المؤسس', :'O2', format($q$select remove_member(%L,%L)$q$, :'oa', :'O'), 'fail');
select t.run('المالك الثاني لا يخفّض دور المؤسس', :'O2', format($q$select set_member_role(%L,%L,'dallal')$q$, :'oa', :'O'), 'fail');
select t.run('...ولا عبر add_member القديمة', :'O2', format($q$select add_member(%L,'owner@x.com','dallal')$q$, :'oa'), 'fail');
select t.run('المالك الثاني لا يخفّض دوره هو (المؤسس وحده يخفّض مالكاً)', :'O2', format($q$select set_member_role(%L,%L,'accountant')$q$, :'oa', :'O2'), 'fail');
select t.run('المالك الثاني لا يزيل نفسه (المؤسس وحده يزيل مالكاً)', :'O2', format($q$select remove_member(%L,%L)$q$, :'oa', :'O2'), 'fail');
select t.run('المؤسس لا يخفّض دوره', :'O', format($q$select set_member_role(%L,%L,'dallal')$q$, :'oa', :'O'), 'fail');
select t.run('المؤسس لا يزيل نفسه', :'O', format($q$select remove_member(%L,%L)$q$, :'oa', :'O'), 'fail');
select t.chk('المؤسس ما زال مالكاً', (select role = 'owner' and founder from members where org_id = :'oa' and user_id = :'O'));
select t.run('المالك الثاني يغيّر دور الدلال (غير مالك)', :'O2', format($q$select set_member_role(%L,%L,'accountant')$q$, :'oa', :'D'));
select t.run('...ويرجعه', :'O2', format($q$select set_member_role(%L,%L,'dallal')$q$, :'oa', :'D'));
select t.run('المؤسس يخفّض المالك الثاني', :'O', format($q$select set_member_role(%L,%L,'accountant')$q$, :'oa', :'O2'));
select t.run('أي مالك يرقّي لمالك (المؤسس يعيده)', :'O', format($q$select set_member_role(%L,%L,'owner')$q$, :'oa', :'O2'));
select t.run('لا تعديل مباشر على members (لا صلاحية)', :'O', format($q$update members set founder = true where org_id = %L$q$, :'oa'), 'fail');
select t.chk('المؤسس لا يتغير بالتعديل المباشر حتى بامتياز الدالة', (select count(*) from members where org_id = :'oa' and founder) = 1);
select t.run('الدلال لا يغيّر الأدوار', :'D', format($q$select set_member_role(%L,%L,'owner')$q$, :'oa', :'D'), 'fail');
select t.run('الدلال لا يزيل أحداً', :'D', format($q$select remove_member(%L,%L)$q$, :'oa', :'C'), 'fail');
select t.run('المحاسب لا يزيل أحداً', :'C', format($q$select remove_member(%L,%L)$q$, :'oa', :'D'), 'fail');
select t.run('مالك منشأة أخرى لا يغيّر أدوار منشأتي', :'B', format($q$select set_member_role(%L,%L,'owner')$q$, :'oa', :'D'), 'fail');

-- ========== 3) دوال الخادم: مفتاح الخدمة فقط ==========
select t.run('المالك لا يستدعي staff_add مباشرة', :'O', format($q$select staff_add(%L,%L,'x@x.com','dallal','س')$q$, :'O', :'oa'), 'fail');
select t.run('المالك لا يستدعي staff_created مباشرة', :'O', format($q$select staff_created(%L,%L,%L,'dallal','س')$q$, :'O', :'oa', :'E'), 'fail');
select t.run('المالك لا يستدعي staff_reset_done مباشرة', :'O', format($q$select staff_reset_done(%L,%L,%L)$q$, :'O', :'oa', :'D'), 'fail');
select t.run('الموظف لا يستدعي staff_reset_check', :'D', format($q$select staff_reset_check(%L,%L,%L)$q$, :'O', :'oa', :'C'), 'fail');
select t.chk('anon لا ينفّذ دوال الخادم', not has_function_privilege('anon', 'staff_add(uuid,uuid,text,app_role,text)', 'execute') and not has_function_privilege('anon', 'staff_reset_done(uuid,uuid,uuid)', 'execute'));
select t.chk('service_role ينفّذ دوال الخادم', has_function_privilege('service_role', 'staff_add(uuid,uuid,text,app_role,text)', 'execute') and has_function_privilege('service_role', 'staff_reset_done(uuid,uuid,uuid)', 'execute'));
-- حتى بمفتاح الخدمة: جلسة فيها مستخدم مرفوضة (لا يمكن انتحال caller من جلسة مستخدم)
do $$ begin
  perform set_config('request.jwt.claim.sub', 'd0000000-0000-0000-0000-000000000003', false);
  begin perform staff_add('a0000000-0000-0000-0000-000000000001', (select id from orgs where name='أ'), 'y@x.com', 'owner', 'س');
        insert into t.res(name,ok,info) values ('دوال الخادم ترفض أي جلسة مستخدم', false, 'نجحت');
  exception when others then insert into t.res(name,ok,info) values ('دوال الخادم ترفض أي جلسة مستخدم', sqlstate = '42501', sqlstate); end;
  perform set_config('request.jwt.claim.sub', '', false);
end $$;
select t.svc('الخادم: الدلال لا يضيف (caller ليس مالكاً)', format($q$select staff_add(%L,%L,'z@x.com','dallal','ز')$q$, :'D', :'oa'), 'fail');
select t.svc('الخادم: مالك منشأة أخرى لا يضيف لمنشأتي', format($q$select staff_add(%L,%L,'z@x.com','dallal','ز')$q$, :'B', :'oa'), 'fail');
select t.svc('الخادم: caller غير موجود مرفوض', format($q$select staff_add('99999999-9999-9999-9999-999999999999',%L,'z@x.com','dallal','ز')$q$, :'oa'), 'fail');
select t.svc('الخادم: إيميل غير صحيح', format($q$select staff_add(%L,%L,'bad-email','dallal','ز')$q$, :'O', :'oa'), 'fail');

-- ========== 4) الإضافة = دعوة دائماً، وبلا كشف للمسجّلين ==========
create temp table rr(k text, v text);
grant all on rr to service_role;
set role service_role;
select set_config('request.jwt.claim.sub', '', false);
insert into rr select 'reg', staff_add(:'O', :'oa', 'Outsider@X.com ', 'dallal', 'خالد');
reset role; select set_config('request.jwt.claim.sub', '', false); set role service_role;
insert into rr select 'new', staff_add(:'O', :'oa', 'new@x.com', 'dallal', 'نادر');
reset role; select set_config('request.jwt.claim.sub', '', false); set role service_role;
insert into rr select 'mem', staff_add(:'O', :'oa', 'dallal@x.com', 'dallal', 'سالم');
reset role; select set_config('request.jwt.claim.sub', '', false);
select t.chk('مسجّل → دعوة، جديد → إنشاء حساب، عضو → member (للخادم فقط)', (select string_agg(k || '=' || v, ',' order by k) from rr) = 'mem=member,new=create,reg=ok', (select string_agg(k || '=' || v, ',' order by k) from rr));
select t.chk('المسجّل لم يُضف مباشرة (دعوة فقط)', not exists (select 1 from members where org_id = :'oa' and user_id = :'E') and exists (select 1 from invites where org_id = :'oa' and user_id = :'E' and status = 'pending'));
-- الخادم ينشئ الحساب في Supabase Auth ثم يستدعي staff_created
insert into auth.users(id, email, encrypted_password) values ('70000000-0000-0000-0000-000000000008', 'new@x.com', 'h-n1');
select t.svc('الخادم: حساب جديد بكلمة مرور مؤقتة', format($q$select staff_created(%L,%L,'70000000-0000-0000-0000-000000000008','dallal','نادر')$q$, :'O', :'oa'));
select t.chk('الحساب الجديد: كلمة مؤقتة + دعوة معلّقة (ليس عضواً بعد)', exists (select 1 from pw_temp where user_id = '70000000-0000-0000-0000-000000000008' and org_id = :'oa' and pw_hash = 'h-n1')
  and exists (select 1 from invites where user_id = '70000000-0000-0000-0000-000000000008' and status = 'pending') and not exists (select 1 from members where user_id = '70000000-0000-0000-0000-000000000008'));
select t.svc('staff_created يرفض حساباً ليس جديداً', format($q$select staff_created(%L,%L,%L,'dallal','خ')$q$, :'O', :'oa', :'E'), 'fail');
select t.run('المالك يرى الدعوتين بنفس الشكل (لا فرق بين جديد ومسجّل)', :'O', format($q$select 1 from list_invites(%L) where display_name in ('خالد','نادر')$q$, :'oa'), 'rows:2');
select t.chk('سطرا السجل للدعوتين بنفس الصيغة وباسم المالك', (select count(*) from audit_log where org_id = :'oa' and action = 'inv_send' and user_id = :'O') = 2
  and (select bool_and(note ~ '^[^·]+ · [^·]+@x\.com · موظف$') from audit_log where org_id = :'oa' and action = 'inv_send'));
-- add_member القديمة لا تكشف المسجّل: نفس النتيجة (بلا خطأ) للإيميل غير المسجّل والمسجّل
select t.chk('add_member: إيميل غير مسجّل → بلا خطأ (لا كشف)', t.st(:'O', format($q$select add_member(%L,'ghost@x.com','dallal','شبح')$q$, :'oa')) = 'ok');
select t.chk('add_member: إيميل مسجّل → بلا خطأ أيضاً', t.st(:'O', format($q$select add_member(%L,'bowner@x.com','owner','بدر')$q$, :'oa')) = 'ok');
select t.chk('مالك منشأة أخرى لم يُضف بدون قبوله (دعوة فقط)', not exists (select 1 from members where org_id = :'oa' and user_id = :'B') and exists (select 1 from invites where org_id = :'oa' and user_id = :'B' and status = 'pending' and role = 'owner'));
select t.chk('الإيميل غير المسجّل لم يترك أثراً', not exists (select 1 from invites i join auth.users u on u.id = i.user_id where u.email = 'ghost@x.com'));
select t.run('الدلال لا يرى الدعوات', :'D', format($q$select * from list_invites(%L)$q$, :'oa'), 'fail');
select t.run('مالك منشأة أخرى لا يرى دعوات منشأتي', :'B', format($q$select * from list_invites(%L)$q$, :'oa'), 'fail');

-- ========== 5) قبول ورفض الدعوة ==========
select t.run('المدعو يرى دعوته', :'E', $q$select * from my_invites()$q$, 'rows:1');
select t.run('غيره لا يرى دعوته', :'D', $q$select * from my_invites()$q$, 'rows:0');
select id as ie from invites where user_id = :'E' and status = 'pending' \gset
select id as ib from invites where user_id = :'B' and status = 'pending' \gset
select t.run('ثغرة: غير المدعو لا يقبل دعوة غيره', :'D', format($q$select answer_invite(%s, true)$q$, :ie), 'fail');
select t.run('ثغرة: مالك منشأة لا يقبل دعوة نيابة عن المدعو', :'O', format($q$select answer_invite(%s, true)$q$, :ie), 'fail');
select t.chk('...والدعوة ما زالت معلّقة والغريب ليس عضواً', (select status from invites where id = :ie) = 'pending' and not exists (select 1 from members where org_id = :'oa' and user_id in (:'E', :'D') and role <> 'dallal'));
select t.run('المدعو يقبل', :'E', format($q$select answer_invite(%s, true)$q$, :ie));
select t.chk('صار عضواً بالدور المدعو به', (select role = 'dallal' and display_name = 'خالد' and not founder from members where org_id = :'oa' and user_id = :'E'));
select t.run('لا يقبل الدعوة مرتين', :'E', format($q$select answer_invite(%s, true)$q$, :ie), 'fail');
select t.run('مالك المنشأة الأخرى يرفض', :'B', format($q$select answer_invite(%s, false)$q$, :ib));
select t.chk('الرفض: ليس عضواً والحالة rejected', not exists (select 1 from members where org_id = :'oa' and user_id = :'B') and (select status from invites where id = :ib) = 'rejected');
select t.chk('سجل: قبول ورفض باسم المدعو + إضافة العضو', exists (select 1 from audit_log where action = 'inv_accept' and user_id = :'E' and org_id = :'oa')
  and exists (select 1 from audit_log where action = 'inv_reject' and user_id = :'B' and org_id = :'oa')
  and exists (select 1 from audit_log where action = 'mem_add' and ref = :'E' and org_id = :'oa'));
-- إلغاء دعوة
select t.run('دعوة جديدة لمالك المنشأة الأخرى', :'O', format($q$select add_member(%L,'bowner@x.com','dallal','بدر')$q$, :'oa'));
select id as ib2 from invites where user_id = :'B' and status = 'pending' \gset
select t.run('الدلال لا يلغي دعوة', :'D', format($q$select cancel_invite(%L,%s)$q$, :'oa', :ib2), 'fail');
select t.run('المالك يلغي الدعوة', :'O', format($q$select cancel_invite(%L,%s)$q$, :'oa', :ib2));
select t.run('الدعوة الملغاة لا تُقبل', :'B', format($q$select answer_invite(%s, true)$q$, :ib2), 'fail');
select t.chk('سجل: إلغاء الدعوة باسم المالك', exists (select 1 from audit_log where action = 'inv_cancel' and user_id = :'O'));

-- ========== 6) كلمة المرور المؤقتة ==========
\set N '70000000-0000-0000-0000-000000000008'
select t.run('الحساب الجديد يعرف أن عليه كلمة مؤقتة', :'N', $q$select 1 where my_pw_temp()$q$, 'rows:1');
select id as inn from invites where user_id = :'N' and status = 'pending' \gset
select t.chk('بكلمة مؤقتة: لا يقبل الدعوة قبل التغيير (TJPWD)', t.st(:'N', format($q$select answer_invite(%s, true)$q$, :inn)) = 'TJPWD');
select t.chk('pw_changed بلا تغيير فعلي مرفوضة (TJPWD)', t.st(:'N', $q$select pw_changed()$q$) = 'TJPWD');
update auth.users set encrypted_password = 'h-n2' where id = :'N';     -- غيّرها من Supabase Auth
select t.run('بعد التغيير: pw_changed تزيل القيد', :'N', $q$select pw_changed()$q$);
select t.chk('القيد زال', not exists (select 1 from pw_temp where user_id = :'N'));
select t.run('...ثم يقبل الدعوة', :'N', format($q$select answer_invite(%s, true)$q$, :inn));
-- إعادة التعيين
select t.svc('المالك يعيد تعيين كلمة مرور الدلال (فحص)', format($q$select staff_reset_check(%L,%L,%L)$q$, :'O', :'oa', :'D'));
select t.svc('المالك يعيد تعيين كلمة مرور الدلال (بعد التعيين)', format($q$select staff_reset_done(%L,%L,%L)$q$, :'O', :'oa', :'D'));
select t.chk('الدلال صار عليه كلمة مؤقتة + سطر سجل باسم المالك', exists (select 1 from pw_temp where user_id = :'D' and set_by = :'O')
  and exists (select 1 from audit_log where action = 'pwreset' and ref = :'D' and user_id = :'O'));
select t.chk('بكلمة مؤقتة: الخادم يرفض كتابته (TJPWD)', t.st(:'D', format($q$insert into sales(org_id,app_id,rec) values (%L,'p1','{"id":1,"inv":1,"d":"2026-12-12"}')$q$, :'oa')) = 'TJPWD');
select t.run('بكلمة مؤقتة: القراءة مسموحة', :'D', format($q$select * from sales where org_id = %L$q$, :'oa'));
update auth.users set encrypted_password = 'h-d2' where id = :'D';
select t.run('الدلال يغيّرها', :'D', $q$select pw_changed()$q$);
select t.chk('بعد التغيير: الكتابة تعمل', t.st(:'D', format($q$insert into sales(org_id,app_id,rec) values (%L,'p1','{"id":1,"inv":1,"d":"2026-12-12"}')$q$, :'oa')) = 'ok');
select t.chk('سجل: تغيير كلمة المرور باسم الدلال', exists (select 1 from audit_log where action = 'pwchange' and user_id = :'D' and org_id = :'oa'));
-- ثغرات إعادة التعيين
select t.svc('ثغرة: مالك يعيد تعيين كلمة مستخدم ليس في منشأته', format($q$select staff_reset_check(%L,%L,%L)$q$, :'O', :'oa', :'B'), 'fail');
select t.svc('ثغرة: مالك منشأة أخرى يعيد تعيين كلمة عضو عندي (بمنشأته)', format($q$select staff_reset_check(%L,%L,%L)$q$, :'B', :'ob', :'D'), 'fail');
select t.svc('ثغرة: مالك منشأة أخرى يمرّر منشأتي', format($q$select staff_reset_check(%L,%L,%L)$q$, :'B', :'oa', :'D'), 'fail');
select t.svc('ثغرة: المالك الثاني يعيد تعيين كلمة المؤسس', format($q$select staff_reset_check(%L,%L,%L)$q$, :'O2', :'oa', :'O'), 'fail');
select t.svc('ثغرة: المالك الثاني يعيد تعيين كلمة مالك (للمؤسس وحده)', format($q$select staff_reset_done(%L,%L,%L)$q$, :'O2', :'oa', :'O'), 'fail');
select t.svc('المالك الثاني يعيد تعيين كلمة موظف', format($q$select staff_reset_check(%L,%L,%L)$q$, :'O2', :'oa', :'E'));
select t.svc('المؤسس يعيد تعيين كلمة المالك الثاني', format($q$select staff_reset_check(%L,%L,%L)$q$, :'O', :'oa', :'O2'));
select t.svc('لا يعيد تعيين كلمته هو بهذه الطريقة', format($q$select staff_reset_check(%L,%L,%L)$q$, :'O', :'oa', :'O'), 'fail');
-- عضو في منشأتين: لا يعيد تعيينه مالك أي منهما (حماية حسابه في المنشأة الأخرى)
select t.run('ب تدعو الموظف خالد', :'B', format($q$select add_member(%L,'outsider@x.com','accountant','خالد')$q$, :'ob'));
select t.run('خالد يقبل دعوة ب', :'E', $q$select answer_invite((select id from my_invites() where org_name = 'ب'), true)$q$);
select t.run('خالد يرى منشأتين', :'E', $q$select * from my_orgs()$q$, 'rows:2');
select t.svc('ثغرة: لا إعادة تعيين لعضو في منشأة أخرى', format($q$select staff_reset_check(%L,%L,%L)$q$, :'O', :'oa', :'E'), 'fail');
select t.svc('...ولا من مالك المنشأة الأخرى', format($q$select staff_reset_check(%L,%L,%L)$q$, :'B', :'ob', :'E'), 'fail');
-- مدير المنصة لا تُعاد كلمته
select platform_grant('acc@x.com');
select t.svc('ثغرة: لا إعادة تعيين لكلمة مدير المنصة', format($q$select staff_reset_check(%L,%L,%L)$q$, :'O', :'oa', :'C'), 'fail');
select platform_revoke('acc@x.com');
-- حساب أنشأته المنشأة ولم يُستخدم بعد (دعوته معلّقة): يجوز إعادة تعيينه
insert into auth.users(id, email, encrypted_password) values ('70000000-0000-0000-0000-000000000009', 'new2@x.com', 'h-m1');
select t.svc('حساب جديد ثانٍ', format($q$select staff_created(%L,%L,'70000000-0000-0000-0000-000000000009','accountant','منى')$q$, :'O', :'oa'));
select t.svc('إعادة تعيين حساب جديد لم يقبل الدعوة بعد', format($q$select staff_reset_check(%L,%L,'70000000-0000-0000-0000-000000000009')$q$, :'O', :'oa'));
select t.svc('...لكن ليس من منشأة أخرى', format($q$select staff_reset_check(%L,%L,'70000000-0000-0000-0000-000000000009')$q$, :'B', :'ob'), 'fail');
select t.chk('فحص الإعادة: حساب أنشأته المنشأة → inv', t.svv(format($q$select staff_reset_check(%L,%L,'70000000-0000-0000-0000-000000000009')$q$, :'O', :'oa')) = 'inv');
select t.chk('فحص الإعادة: عضو → member', t.svv(format($q$select staff_reset_check(%L,%L,%L)$q$, :'O', :'oa', :'D')) = 'member');
-- ثغرة كشف: دعوة معلّقة لحساب مسجّل من قبل → 'skip' (الدالة تعطي المالك نفس رد 'inv' ولا تغيّر شيئاً)
select t.run('دعوة معلّقة لحساب مسجّل', :'O', format($q$select add_member(%L,'bowner@x.com','dallal','بدر')$q$, :'oa'));
select t.chk('فحص الإعادة: دعوة لحساب مسجّل → skip (بلا خطأ يكشفه)', t.svv(format($q$select staff_reset_check(%L,%L,%L)$q$, :'O', :'oa', :'B')) = 'skip');
select t.svc('ثغرة: لا تُغيَّر كلمة مرور حساب مسجّل مدعو', format($q$select staff_reset_done(%L,%L,%L)$q$, :'O', :'oa', :'B'), 'fail');
select t.chk('...ولا سطر pwreset ولا كلمة مؤقتة له', not exists (select 1 from audit_log where action = 'pwreset' and ref = :'B') and not exists (select 1 from pw_temp where user_id = :'B'));
select t.run('إلغاء الدعوة', :'O', format($q$select cancel_invite(%L,(select id from list_invites(%L) where email='bowner@x.com'))$q$, :'oa', :'oa'));
update auth.users set encrypted_password = 'h-o2b' where id = :'O2';
select t.svc('مالك بكلمة مؤقتة', format($q$select staff_reset_done(%L,%L,%L)$q$, :'O', :'oa', :'O2'));
select t.chk('مالك بكلمة مؤقتة: لا يغيّر الأدوار (TJPWD)', t.st(:'O2', format($q$select set_member_role(%L,%L,'accountant')$q$, :'oa', :'D')) = 'TJPWD');
select t.chk('مالك بكلمة مؤقتة: لا يضيف عبر الخادم (TJPWD)', t.svst(format($q$select staff_add(%L,%L,'q2@x.com','dallal','ق')$q$, :'O2', :'oa')) = 'TJPWD');
update auth.users set encrypted_password = 'h-o2c' where id = :'O2';
select t.run('المالك الثاني يغيّر كلمته', :'O2', $q$select pw_changed()$q$);

-- ========== 7) سجل التدقيق: يكتبه الخادم وحده ==========
select t.chk('سجل: تغيير دور باسم من فعله', exists (select 1 from audit_log where action = 'mem_role' and ref = :'D' and user_id = :'O2' and note like '%موظف ← محاسب%'));
select t.run('إزالة عضو (المؤسس يزيل المالك الثاني)', :'O', format($q$select remove_member(%L,%L)$q$, :'oa', :'O2'));
select t.chk('سجل: إزالة مستخدم باسم المؤسس', exists (select 1 from audit_log where action = 'mem_del' and ref = :'O2' and user_id = :'O'));
select t.run('ثغرة: الدلال لا يزوّر «إضافة مستخدم»', :'D', format($q$insert into audit_log(org_id,action,tbl,ref,note) values (%L,'mem_add','members','x','مزور')$q$, :'oa'), 'fail');
select t.run('ثغرة: الدلال لا يزوّر «إعادة تعيين كلمة»', :'D', format($q$insert into audit_log(org_id,action,tbl,ref) values (%L,'pwreset','members','x')$q$, :'oa'), 'fail');
select t.run('ثغرة: الدلال لا يزوّر «قبول دعوة»', :'D', format($q$insert into audit_log(org_id,action) values (%L,'inv_accept')$q$, :'oa'), 'fail');
select t.run('ثغرة: لا يزوّر «اشتراك» ولا «إضافة عملية»', :'D', format($q$insert into audit_log(org_id,action) values (%L,'sub'),(%L,'add')$q$, :'oa', :'oa'), 'fail');
select t.run('السطر اليدوي «other» ما زال مسموحاً', :'D', format($q$insert into audit_log(org_id,action,note) values (%L,'other','ملاحظة')$q$, :'oa'));
select t.run('السطر اليدوي «export» مسموح', :'C', format($q$insert into audit_log(org_id,action,note) values (%L,'export','تصدير')$q$, :'oa'));
select t.chk('كل أسطر الأعضاء لها فاعل (لا يوجد user_id فارغ)', not exists (select 1 from audit_log where tbl = 'members' and user_id is null));
select t.run('المحاسب يقرأ أسطر الأعضاء', :'C', format($q$select * from audit_log where org_id = %L and tbl = 'members'$q$, :'oa'));
select t.run('الدلال لا يقرأ سجل التدقيق', :'D', format($q$select * from audit_log where org_id = %L$q$, :'oa'), 'rows:0');

-- ========== 8) منشأة منتهية الاشتراك: المالك يدير الأعضاء ==========
update org_subs set kind = 'custom', ends = now() - interval '1 day' where org_id = :'oa';
select t.chk('المنتهية: الكتابة مرفوضة (TJEXP)', t.st(:'O', format($q$insert into sales(org_id,app_id,rec) values (%L,'z1','{"id":9}')$q$, :'oa')) = 'TJEXP');
select t.run('المنتهية: المالك يغيّر الأدوار', :'O', format($q$select set_member_role(%L,%L,'accountant')$q$, :'oa', :'E'));
select t.run('المنتهية: المالك يرسل دعوة', :'O', format($q$select add_member(%L,'bowner@x.com','accountant','بدر')$q$, :'oa'));
select t.svc('المنتهية: الإضافة عبر الخادم', format($q$select staff_add(%L,%L,'brand-new@x.com','dallal','جديد')$q$, :'O', :'oa'));
select t.svc('المنتهية: إعادة تعيين كلمة مرور', format($q$select staff_reset_check(%L,%L,%L)$q$, :'O', :'oa', '70000000-0000-0000-0000-000000000008'));
select t.run('المنتهية: المدعو يقبل', :'B', $q$select answer_invite((select id from my_invites() where org_name = 'أ'), true)$q$);
select t.run('المنتهية: المالك يزيل عضواً', :'O', format($q$select remove_member(%L,%L)$q$, :'oa', :'B'));
update org_subs set kind = 'lifetime', ends = null where org_id = :'oa';

-- ========== 9) إعادة تشغيل الملف لا تغيّر شيئاً ==========
select count(*) as nf from members where founder \gset
select count(*) as ni from invites \gset
\ir ../../db/supabase_patch_v70.sql
select t.chk('إعادة التشغيل: المؤسسون والدعوات كما هي', (select count(*) from members where founder) = :nf and (select count(*) from invites) = :ni);
select t.chk('المشغّلات مرة واحدة', (select count(*) from pg_trigger where tgname = 'a1_pw') = 14 and (select count(*) from pg_trigger where tgname = 'guard_members') = 1 and (select count(*) from pg_trigger where tgname = 'audit_members') = 1);
select t.chk('مؤسس المنشأة الجديدة يُعلَّم تلقائياً عند إنشائها', (select founder from members where org_id = :'ob' and user_id = :'B'));

-- ========== 10) مراجعة شاملة: من ينفّذ ماذا في public ==========
select t.chk('authenticated ينفّذ فقط القائمة المقصودة',
  (select coalesce(string_agg(p.proname, ',' order by p.proname), '') from pg_proc p
    where p.pronamespace = 'public'::regnamespace and has_function_privilege('authenticated', p.oid, 'execute'))
  = 'add_member,answer_invite,audit_people,cancel_invite,create_org,fix_temp_nos,is_platform_admin,jn,list_invites,list_members,my_invites,my_orgs,my_pw_temp,my_role,my_sub,next_no,plt_codes,plt_make_codes,plt_orgs,plt_revoke_code,plt_set_sub,pw_changed,redeem_code,remove_member,reserve_nos,riyadh_today,set_counter,set_member_role',
  (select string_agg(p.proname, ',' order by p.proname) from pg_proc p where p.pronamespace = 'public'::regnamespace and has_function_privilege('authenticated', p.oid, 'execute')));
select t.chk('anon لا ينفّذ أي دالة في public',
  not exists (select 1 from pg_proc p where p.pronamespace = 'public'::regnamespace and has_function_privilege('anon', p.oid, 'execute')),
  (select string_agg(p.proname, ',') from pg_proc p where p.pronamespace = 'public'::regnamespace and has_function_privilege('anon', p.oid, 'execute')));
select t.chk('كل دالة security definer متاحة لـ authenticated تفحص الدور بنفسها',
  not exists (select 1 from pg_proc p where p.pronamespace = 'public'::regnamespace and p.prosecdef
    and has_function_privilege('authenticated', p.oid, 'execute')
    and p.proname not in ('my_role')
    and p.prosrc !~ 'my_role\(' and p.prosrc !~ 'auth\.uid\(\)' and p.prosrc !~ 'is_platform_admin\(\)'),
  'يوجد دالة definer بلا فحص');
select t.chk('دوال الخادم تبدأ برفض جلسة المستخدم (staff_as)', (select bool_and(p.prosrc ~ 'staff_as\(caller\)') from pg_proc p where p.proname in ('staff_add','staff_created','staff_reset_check','staff_reset_done')));
select t.chk('نسخة واحدة من list_members (فيها founder)', (select count(*) from pg_proc where proname = 'list_members' and pronamespace = 'public'::regnamespace) = 1);
select t.chk('جداول v70: لا صلاحية لـ anon و authenticated', not exists (select 1 from unnest(array['invites','pw_temp']) tb, unnest(array['anon','authenticated']) r, unnest(array['select','insert','update','delete']) pr where has_table_privilege(r, tb, pr)));
select t.run('ثغرة: لا قراءة مباشرة للدعوات', :'O', $q$select * from invites$q$, 'fail');
select t.run('ثغرة: لا يمسح قيد الكلمة المؤقتة مباشرة', :'D', $q$delete from pw_temp$q$, 'fail');
select t.run('ثغرة: الدوال الداخلية غير متاحة (invite_upsert)', :'O', format($q$select invite_upsert(%L,%L,'owner','x')$q$, :'oa', :'B'), 'fail');
select t.run('ثغرة: الدوال الداخلية غير متاحة (staff_as)', :'O', format($q$select staff_as(%L)$q$, :'O'), 'fail');
select t.run('ثغرة: الدوال الداخلية غير متاحة (staff_reset_ok)', :'O', format($q$select staff_reset_ok(%L,%L)$q$, :'oa', :'D'), 'fail');
select 'done';
