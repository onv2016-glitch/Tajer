-- اختبارات v69: الاشتراكات بالأكواد، الفرض من الخادم، لوحة المنصة، والثغرات
-- تُشغَّل على: prelude + schema + v67 + v68 + tests_v69_pre.sql + v69 (مرتين) ثم هذا الملف
\set O 'a0000000-0000-0000-0000-000000000001'
\set D 'd0000000-0000-0000-0000-000000000002'
\set C 'c0000000-0000-0000-0000-000000000003'
\set B 'b0000000-0000-0000-0000-000000000004'
\set E 'e0000000-0000-0000-0000-000000000005'
\set P 'f0000000-0000-0000-0000-000000000006'
\set L '90000000-0000-0000-0000-000000000007'
select id as oa from orgs where name = 'القديمة' \gset

-- ========== 1) المنشأة الموجودة قبل التحديث ==========
select t.chk('المنشأة القديمة أخذت اشتراكاً دائماً', (select kind = 'lifetime' and ends is null from org_subs where org_id = :'oa'));
select t.run('المالك يقرأ حالة اشتراكه', :'O', format($q$select my_sub(%L)$q$, :'oa'));
set request.jwt.claim.sub = 'd0000000-0000-0000-0000-000000000002'; set role authenticated;
select my_sub(:'oa') as sd \gset
reset role;
select t.chk('الدلال يقرأ حالة الاشتراك: دائم وساري', (:'sd'::jsonb->>'kind') = 'lifetime' and (:'sd'::jsonb->>'active')::boolean and (:'sd'::jsonb->'ends') = 'null'::jsonb, :'sd');
select t.run('الغريب لا يقرأ اشتراك منشأة غيره', :'E', format($q$select my_sub(%L)$q$, :'oa'), 'fail');
select t.run('الدلال يضيف فاتورة في المنشأة القديمة', :'D', format($q$insert into sales(org_id,app_id,rec) values (%L,'d1','{"id":101,"inv":6,"d":"2026-12-12","shop":"ع","q":1,"s":1,"b":1}')$q$, :'oa'));
select t.chk('الفواتير القديمة لم تتغير', (select string_agg(rec->>'inv', ',' order by app_id) from sales where app_id like 'old%') = '1,2,3,4,5');

-- ========== 2) لا وصول مباشر لجداول الاشتراك ==========
select t.run('لا قراءة مباشرة لـ org_subs', :'O', $q$select * from org_subs$q$, 'fail');
select t.run('لا كتابة مباشرة في org_subs', :'O', format($q$update org_subs set ends = null, kind = 'lifetime' where org_id = %L$q$, :'oa'), 'fail');
select t.run('لا إدراج مباشر في org_subs', :'E', format($q$insert into org_subs(org_id,kind,ends) values (%L,'lifetime',null)$q$, :'oa'), 'fail');
select t.run('لا قراءة لجدول الأكواد', :'O', $q$select * from sub_codes$q$, 'fail');
select t.run('لا كتابة في جدول الأكواد', :'E', $q$insert into sub_codes(hash,hint,kind) values ('x','x','y1')$q$, 'fail');
select t.run('لا يجعل نفسه مدير منصة مباشرة', :'E', $q$insert into platform_admins(user_id) values ('e0000000-0000-0000-0000-000000000005')$q$, 'fail');
select t.run('لا قراءة لسجل الاشتراكات', :'O', $q$select * from sub_log$q$, 'fail');
select t.run('لا قراءة لإعدادات المنصة', :'O', $q$select * from platform_meta$q$, 'fail');
select t.run('لا إنشاء منشأة مباشرة في orgs', :'E', $q$insert into orgs(name) values ('مباشر')$q$, 'fail');

-- ========== 3) مدير المنصة ==========
select t.run('المستخدم لا يستدعي platform_grant', :'E', $q$select platform_grant('trial@x.com')$q$, 'fail');
select t.run('المستخدم لا يستدعي platform_revoke', :'E', $q$select platform_revoke('platform@x.com')$q$, 'fail');
do $$ begin
  perform set_config('request.jwt.claim.sub', 'e0000000-0000-0000-0000-000000000005', false);
  begin perform platform_grant('trial@x.com'); insert into t.res(name,ok,info) values ('platform_grant ترفض جلسة مستخدم (حتى بامتياز المالك)', false, 'نجحت');
  exception when others then insert into t.res(name,ok,info) values ('platform_grant ترفض جلسة مستخدم (حتى بامتياز المالك)', sqlstate = '42501', sqlstate); end;
end $$;
set request.jwt.claim.sub = '';
select t.chk('platform_grant من SQL Editor', platform_grant('PLATFORM@x.com ') like 'تم%');
do $$ begin
  begin perform platform_grant('nobody@x.com'); insert into t.res(name,ok,info) values ('الإيميل غير المسجّل يُرفض', false, 'نجحت');
  exception when others then insert into t.res(name,ok,info) values ('الإيميل غير المسجّل يُرفض', sqlerrm like '%سجّل في التطبيق%', sqlerrm); end;
end $$;
select t.run('is_platform_admin لمدير المنصة', :'P', $q$select 1 where is_platform_admin()$q$, 'rows:1');
select t.run('is_platform_admin لغيره = لا', :'O', $q$select 1 where is_platform_admin()$q$, 'rows:0');

-- توليد الأكواد
select t.run('المالك العادي لا يولّد أكواداً', :'O', $q$select plt_make_codes('y1',1,null)$q$, 'fail');
select t.run('الغريب لا يولّد أكواداً', :'E', $q$select plt_make_codes('trial',5,null)$q$, 'fail');
select t.run('نوع كود غير معروف يُرفض', :'P', $q$select plt_make_codes('lifetime',1,null)$q$, 'fail');
select t.run('أكثر من 50 كوداً يُرفض', :'P', $q$select plt_make_codes('m3',51,null)$q$, 'fail');
set request.jwt.claim.sub = 'f0000000-0000-0000-0000-000000000006'; set role authenticated;
select plt_make_codes('trial', 3, 'تجربة') as ct \gset
select plt_make_codes('m3', 3, null) as cm \gset
select plt_make_codes('y1', 2, 'عميل') as cy \gset
reset role;
insert into t.ids select 't'||i, :'ct'::jsonb->>(i-1) from generate_series(1,3) i;
insert into t.ids select 'm'||i, :'cm'::jsonb->>(i-1) from generate_series(1,3) i;
insert into t.ids select 'y'||i, :'cy'::jsonb->>(i-1) from generate_series(1,2) i;
select t.chk('شكل الكود TJ-XXXX-XXXX-XXXX بلا أحرف ملتبسة', (select bool_and(v ~ '^TJ-[A-HJKMNP-Z2-9]{4}-[A-HJKMNP-Z2-9]{4}-[A-HJKMNP-Z2-9]{4}$') and count(distinct v) = 8 from t.ids where k ~ '^[tmy][0-9]$'), (select string_agg(v, ' ') from t.ids));
select t.chk('الكود لا يُحفظ نصاً: هاش فقط + آخر 4 أحرف', not exists (select 1 from sub_codes c, t.ids i where c.hash = i.v or c.hash = code_norm(i.v) or c.note = i.v)
  and (select count(*) from sub_codes c join t.ids i on c.hash = code_hash(i.v) and c.hint = right(code_norm(i.v), 4)) = 8);
select t.run('مدير المنصة يرى قائمة الأكواد', :'P', $q$select * from plt_codes()$q$, 'rows:8');
select t.chk('قائمة الأكواد لا تعرض الهاش', not exists (select 1 from pg_proc p where p.proname = 'plt_codes' and array_to_string(p.proargnames, ',') ~ 'hash'));
select t.run('غير المدير لا يرى الأكواد', :'O', $q$select * from plt_codes()$q$, 'fail');

-- ========== 4) التسجيل بكود ==========
select t.chk('بدون كود: رمز TJCOD', t.st(:'E', $q$select create_org('ج','x')$q$) = 'TJCOD');
select t.chk('كود خاطئ: رمز TJCOD', t.st(:'E', $q$select create_org('ج','x','TJ-AAAA-BBBB-CCCC')$q$) = 'TJCOD');
select t.chk('الاستدعاء القديم بوسيطين (تطبيق v68) يُرفض بلا كود', t.st(:'E', $q$select create_org(nm => 'ج', who => 'x')$q$) = 'TJCOD');
select t.chk('لم تُنشأ أي منشأة من المحاولات الفاشلة', not exists (select 1 from orgs where name in ('ج','مباشر')));
-- الكود يُقبل بأحرف صغيرة ومسافات وأرقام عربية
select t.run('التسجيل بكود تجريبي (أحرف صغيرة بلا شرطات)', :'E', format($q$select create_org('التجريبية','صاحب', %L)$q$,
  lower(replace(replace(translate(t.id('t1'), '23456789', '٢٣٤٥٦٧٨٩'), '-', ' '), 'TJ', 'tj'))));
select id as oe from orgs where name = 'التجريبية' \gset
select t.chk('اشتراك تجريبي 7 أيام', (select kind = 'trial' and abs(extract(epoch from ends - (now() + interval '7 days'))) < 60 from org_subs where org_id = :'oe'));
select t.chk('المسجّل صار مالكاً', (select role = 'owner' from members where org_id = :'oe' and user_id = :'E'));
select t.chk('الكود صار مستخدماً ومرتبطاً بالمنشأة', (select used_by = :'E' and used_org = :'oe' and used_at is not null from sub_codes where hash = code_hash(t.id('t1'))));
set request.jwt.claim.sub = 'e0000000-0000-0000-0000-000000000005'; set role authenticated;
select my_sub(:'oe') as se \gset
reset role;
select t.chk('my_sub: تجريبي، ساري، 7 أيام', (:'se'::jsonb->>'kind') = 'trial' and (:'se'::jsonb->>'active')::boolean and (:'se'::jsonb->>'days')::int = 7, :'se');
select t.chk('نفس الكود مرة ثانية يُرفض', t.st(:'B', format($q$select create_org('ثانية','x',%L)$q$, t.id('t1'))) = 'TJCOD');
select t.chk('مالك منشأة لا ينشئ منشأة ثانية', t.st(:'O', format($q$select create_org('ثانية','x',%L)$q$, t.id('t2'))) <> 'ok');
select t.chk('...والكود لم يُستهلك', (select used_at is null from sub_codes where hash = code_hash(t.id('t2'))));
-- إلغاء كود
select t.run('غير المدير لا يلغي كوداً', :'O', format($q$select plt_revoke_code(%s)$q$, (select id from sub_codes where hash = code_hash(t.id('m3')))), 'fail');
select t.run('مدير المنصة يلغي كوداً', :'P', format($q$select plt_revoke_code(%s)$q$, (select id from sub_codes where hash = code_hash(t.id('m3')))));
select t.run('لا يلغي كوداً مستخدماً', :'P', format($q$select plt_revoke_code(%s)$q$, (select id from sub_codes where hash = code_hash(t.id('t1')))), 'fail');
select t.chk('الكود الملغى لا يسجّل', t.st(:'B', format($q$select create_org('ثانية','x',%L)$q$, t.id('m3'))) = 'TJCOD');
select t.run('التسجيل بكود سنة', :'B', format($q$select create_org('السنوية','x',%L)$q$, t.id('y1')));
select id as ob from orgs where name = 'السنوية' \gset
select t.chk('اشتراك سنة', (select kind = 'y1' and abs(extract(epoch from ends - (now() + interval '1 year'))) < 60 from org_subs where org_id = :'ob'));

-- ========== 5) التجديد بكود ==========
select ends as e0 from org_subs where org_id = :'oe' \gset
select t.chk('الكود التجريبي لا يجدّد', t.st(:'E', format($q$select redeem_code(%L,%L)$q$, :'oe', t.id('t2'))) = 'TJCOD');
select t.chk('المنشأة الدائمة لا تحتاج كوداً', t.st(:'O', format($q$select redeem_code(%L,%L)$q$, :'oa', t.id('m1'))) = 'TJCOD');
select t.run('الدلال لا يجدّد', :'D', format($q$select redeem_code(%L,%L)$q$, :'oa', t.id('m1')), 'fail');
select t.run('الغريب لا يجدّد منشأة غيره', :'B', format($q$select redeem_code(%L,%L)$q$, :'oe', t.id('m1')), 'fail');
select t.chk('...والكود لم يُستهلك بالمحاولات المرفوضة', (select used_at is null from sub_codes where hash = code_hash(t.id('m1'))));
select t.run('المالك يجدّد بكود 3 شهور', :'E', format($q$select redeem_code(%L,%L)$q$, :'oe', t.id('m1')));
select t.chk('التجديد قبل الانتهاء يضاف على المدة المتبقية', (select kind = 'm3' and ends = :'e0'::timestamptz + interval '3 months' from org_subs where org_id = :'oe'));
select t.chk('سجل الاشتراك كتب التفعيل والتجديد', (select count(*) from sub_log where org_id = :'oe') = 2);
select t.run('المالك يرى أحداث الاشتراك في سجل التدقيق', :'E', format($q$select * from audit_log where org_id = %L and action = 'sub'$q$, :'oe'), 'rows:2');

-- ========== 6) الانتهاء: قراءة فقط من الخادم ==========
select t.run('غير المدير لا يوقف اشتراكاً', :'O', format($q$select plt_set_sub(%L,'stop')$q$, :'oe'), 'fail');
select t.run('صاحب المنشأة لا يمدّد لنفسه', :'E', format($q$select plt_set_sub(%L,'lifetime')$q$, :'oe'), 'fail');
select t.run('إعداد: فاتورة قبل الانتهاء', :'E', format($q$insert into sales(org_id,app_id,rec) values (%L,'e1','{"id":201,"inv":1,"d":"2026-12-12","shop":"ع","q":1,"s":1,"b":1}')$q$, :'oe'));
select t.run('إعداد: فاتورة برقم مؤقت', :'E', format($q$insert into sales(org_id,app_id,rec) values (%L,'e2','{"id":202,"inv":-100001,"d":"2026-12-12","shop":"ع","q":1,"s":1,"b":1}')$q$, :'oe'));
select t.run('إعداد: مسودة', :'E', format($q$insert into drafts(org_id,user_id,kind,rec) values (%L,%L,'inv','{}')$q$, :'oe', :'E'));
select t.run('مدير المنصة يوقف الاشتراك', :'P', format($q$select plt_set_sub(%L,'stop')$q$, :'oe'));
select t.chk('المنتهي: إضافة فاتورة ← TJEXP', t.st(:'E', format($q$insert into sales(org_id,app_id,rec) values (%L,'e3','{"id":203,"inv":2,"d":"2026-12-12"}')$q$, :'oe')) = 'TJEXP');
select t.chk('المنتهي: تعديل فاتورة ← TJEXP', t.st(:'E', format($q$update sales set rec = rec || '{"s":9}' where org_id = %L and app_id = 'e1'$q$, :'oe')) = 'TJEXP');
select t.chk('المنتهي: إلغاء فاتورة ← TJEXP', t.st(:'E', format($q$update sales set rec = rec || '{"x":1}' where org_id = %L and app_id = 'e1'$q$, :'oe')) = 'TJEXP');
select t.chk('المنتهي: سند ← TJEXP', t.st(:'E', format($q$insert into vouchers(org_id,app_id,rec) values (%L,'v1','{"id":1,"k":"q","no":1,"d":"2026-12-12","w":"ع","a":5}')$q$, :'oe')) = 'TJEXP');
select t.chk('المنتهي: مصروف/تالف/قيد/مخزون ← TJEXP', (select bool_and(t.st(:'E', format('insert into %I(org_id,app_id,rec) values (%L,''z'',''{"id":9,"d":"2026-12-12"}'')', tb, :'oe')) = 'TJEXP')
  from unnest(array['stock','expenses','damages','journals','box_transfers','box_deposits','box_counts']) tb));
select t.chk('المنتهي: الأطراف ← TJEXP', t.st(:'E', format($q$insert into parties(org_id,kind,name) values (%L,'shop','زبون')$q$, :'oe')) = 'TJEXP');
select t.chk('المنتهي: تثبيت شهر ← TJEXP', t.st(:'E', format($q$insert into pins(org_id,month,rec) values (%L,'2026-11','{}')$q$, :'oe')) = 'TJEXP');
select t.chk('المنتهي: الإعدادات ← TJEXP', t.st(:'E', format($q$update org_settings set data = '{"me":{"n":"x"}}' where org_id = %L$q$, :'oe')) = 'TJEXP');
select t.chk('المنتهي: المسودات (إضافة/حذف) ← TJEXP', t.st(:'E', format($q$insert into drafts(org_id,user_id,kind,rec) values (%L,%L,'vch','{}')$q$, :'oe', :'E')) = 'TJEXP'
  and t.st(:'E', format($q$delete from drafts where org_id = %L$q$, :'oe')) = 'TJEXP');
select t.chk('المنتهي: تثبيت الرقم المؤقت ← TJEXP', t.st(:'E', format($q$select fix_temp_nos(%L,'i','{-100001}')$q$, :'oe')) = 'TJEXP');
select t.chk('...والسجل لم يتغير', (select rec->>'inv' from sales where org_id = :'oe' and app_id = 'e2') = '-100001');
select t.run('المنتهي: القراءة مسموحة', :'E', format($q$select * from sales where org_id = %L$q$, :'oe'), 'rows:2');
select t.chk('المنتهي: لا شيء حُذف (الفواتير والمسودة باقية)', (select count(*) from sales where org_id = :'oe') = 2 and (select count(*) from drafts where org_id = :'oe') = 1);
set request.jwt.claim.sub = 'e0000000-0000-0000-0000-000000000005'; set role authenticated;
select my_sub(:'oe') as sx \gset
reset role;
select t.chk('my_sub: active=false بعد الإيقاف', not (:'sx'::jsonb->>'active')::boolean, :'sx');
select t.run('المنتهي: المالك ما زال يدير الأعضاء', :'E', format($q$select add_member(%L,'late@x.com','accountant','متأخر')$q$, :'oe'));
select t.run('المنتهي: المحاسب يقرأ', :'L', format($q$select * from sales where org_id = %L$q$, :'oe'), 'rows:2');
select t.chk('المنشأة الدائمة لم تتأثر', t.st(:'D', format($q$insert into sales(org_id,app_id,rec) values (%L,'d2','{"id":102,"inv":7,"d":"2026-12-12"}')$q$, :'oa')) = 'ok');
select t.chk('المنشأة السنوية لم تتأثر', t.st(:'B', format($q$insert into sales(org_id,app_id,rec) values (%L,'b1','{"id":1,"inv":1,"d":"2026-12-12"}')$q$, :'ob')) = 'ok');
-- التجديد بعد الانتهاء يبدأ من الآن
select t.run('المالك يجدّد بعد الانتهاء بكود سنة', :'E', format($q$select redeem_code(%L,%L)$q$, :'oe', t.id('y2')));
select t.chk('التجديد بعد الانتهاء يبدأ من الآن', (select kind = 'y1' and abs(extract(epoch from ends - (now() + interval '1 year'))) < 60 from org_subs where org_id = :'oe'));
select t.chk('بعد التجديد: تثبيت الرقم المؤقت يعمل', t.st(:'E', format($q$select fix_temp_nos(%L,'i','{-100001}')$q$, :'oe')) = 'ok');
select t.chk('...والسجل أخذ رقمه النهائي', (select (rec->>'inv')::int > 0 from sales where org_id = :'oe' and app_id = 'e2'));
-- منشأة بلا صف اشتراك (لا يمكن إنشاؤها من التطبيق، لكن لو حصلت) = منتهية
insert into orgs(id, name) values ('00000000-0000-0000-0000-0000000000aa', 'بلا اشتراك');
insert into members(org_id, user_id, role) values ('00000000-0000-0000-0000-0000000000aa', :'L', 'owner');
select t.chk('منشأة بلا صف اشتراك لا تكتب', t.st(:'L', $q$insert into sales(org_id,app_id,rec) values ('00000000-0000-0000-0000-0000000000aa','x','{"id":1}')$q$) = 'TJEXP');

-- ========== 7) لوحة المنصة ==========
select t.run('مدير المنصة يرى المنشآت', :'P', $q$select * from plt_orgs()$q$, 'rows:4');
set request.jwt.claim.sub = 'f0000000-0000-0000-0000-000000000006'; set role authenticated;
select (select owners || '|' || kind || '|' || active || '|' || members from plt_orgs() where org_id = :'oa') as po \gset
reset role;
select t.chk('plt_orgs: إيميل المالك + دائم + ساري + 3 أعضاء', :'po' = 'owner@x.com|lifetime|true|3', :'po');
select t.run('غير المدير لا يرى المنشآت', :'O', $q$select * from plt_orgs()$q$, 'fail');
select t.run('الدلال لا يرى المنشآت', :'D', $q$select * from plt_orgs()$q$, 'fail');
select t.run('تمديد 10 أيام', :'P', format($q$select plt_set_sub(%L,'extend',10)$q$, :'ob'));
select t.chk('التمديد يضاف على المتبقي', (select kind = 'custom' and abs(extract(epoch from ends - (now() + interval '1 year' + interval '10 days'))) < 60 from org_subs where org_id = :'ob'));
select t.run('تمديد بعدد أيام غير صالح يُرفض', :'P', format($q$select plt_set_sub(%L,'extend',0)$q$, :'ob'), 'fail');
select t.run('حتى تاريخ', :'P', format($q$select plt_set_sub(%L,'until',null,'2030-01-31')$q$, :'ob'));
select t.chk('حتى تاريخ = نهاية اليوم بتوقيت الرياض', (select ends = '2030-02-01 00:00:00+03'::timestamptz from org_subs where org_id = :'ob'));
select t.run('اجعلها دائمة', :'P', format($q$select plt_set_sub(%L,'lifetime')$q$, :'ob'));
select t.chk('صارت دائمة', (select kind = 'lifetime' and ends is null from org_subs where org_id = :'ob'));
select t.run('إجراء غير معروف يُرفض', :'P', format($q$select plt_set_sub(%L,'hack')$q$, :'ob'), 'fail');
select t.chk('إجراءات المنصة في سجل تدقيق المنشأة', (select count(*) from audit_log where org_id = :'ob' and action = 'sub' and user_id = :'P') = 3);
select t.run('مدير المنصة (ليس عضواً) لا يرى بيانات المنشآت', :'P', $q$select * from sales$q$, 'rows:0');
select t.run('مدير المنصة لا يقرأ حالة منشأة عبر my_sub', :'P', format($q$select my_sub(%L)$q$, :'oa'), 'fail');

-- ========== 8) ثغرات: تزوير سجل التدقيق، الدوال الداخلية ==========
select t.run('الدلال لا يزوّر سطر اشتراك في السجل', :'D', format($q$insert into audit_log(org_id,action,note) values (%L,'sub','تجديد مزيف')$q$, :'oa'), 'fail');
select t.run('الدلال لا يزوّر سطر تثبيت رقم', :'D', format($q$insert into audit_log(org_id,action,tbl,ref) values (%L,'fixno','sales','1')$q$, :'oa'), 'fail');
select t.run('الدلال لا يزوّر سطر إلغاء', :'D', format($q$insert into audit_log(org_id,action,tbl,ref) values (%L,'cancel','sales','old1')$q$, :'oa'), 'fail');
select t.run('السطر اليدوي العادي ما زال مسموحاً', :'D', format($q$insert into audit_log(org_id,action,note) values (%L,'other','تصدير')$q$, :'oa'));
select t.run('org_active غير متاحة', :'E', format($q$select org_active(%L)$q$, :'oa'), 'fail');
select t.run('code_hash غير متاحة', :'E', $q$select code_hash('x')$q$, 'fail');
select t.run('new_code_text غير متاحة', :'E', $q$select new_code_text()$q$, 'fail');
select t.run('sub_note غير متاحة (لا تزوير سجل)', :'E', format($q$select sub_note(%L,'redeem','y1',null,null,null,null)$q$, :'oa'), 'fail');
select t.run('enforce_sub غير متاحة', :'E', $q$select enforce_sub()$q$, 'fail');
select t.run('sub_iv غير متاحة', :'E', $q$select sub_iv('y1')$q$, 'fail');
select t.chk('anon لا ينفّذ create_org ولا redeem_code', not has_function_privilege('anon', 'create_org(text,text,text)', 'execute') and not has_function_privilege('anon', 'redeem_code(uuid,text)', 'execute'));

-- ========== 9) إعادة تشغيل الملف لا تغيّر شيئاً ==========
select count(*) as nsub, count(*) filter (where kind = 'lifetime') as nlife from org_subs \gset
select count(*) as ncodes from sub_codes \gset
\ir ../../db/supabase_patch_v69.sql
select t.chk('إعادة التشغيل لا تجعل المنشآت الجديدة دائمة', (select count(*) filter (where kind = 'lifetime') from org_subs) = :nlife and (select count(*) from org_subs) = :nsub
  and (select kind from org_subs where org_id = :'oe') = 'y1');
select t.chk('إعادة التشغيل تحفظ الأكواد ومدير المنصة', (select count(*) from sub_codes) = :ncodes and exists (select 1 from platform_admins where user_id = :'P'));
select t.chk('مشغّل الفرض موجود مرة واحدة على كل جدول', (select count(*) from pg_trigger where tgname = 'a0_sub') = 14);

-- ========== 10) مراجعة شاملة: من ينفّذ ماذا في public ==========
select t.chk('authenticated ينفّذ فقط القائمة المقصودة',
  (select coalesce(string_agg(p.proname, ',' order by p.proname), '') from pg_proc p
    where p.pronamespace = 'public'::regnamespace and has_function_privilege('authenticated', p.oid, 'execute'))
  = 'add_member,audit_people,create_org,fix_temp_nos,is_platform_admin,jn,list_members,my_role,my_sub,next_no,plt_codes,plt_make_codes,plt_orgs,plt_revoke_code,plt_set_sub,redeem_code,remove_member,reserve_nos,riyadh_today,set_counter',
  (select string_agg(p.proname, ',' order by p.proname) from pg_proc p where p.pronamespace = 'public'::regnamespace and has_function_privilege('authenticated', p.oid, 'execute')));
select t.chk('نسخة واحدة فقط من create_org (القديمة حُذفت)', (select count(*) from pg_proc where proname = 'create_org' and pronamespace = 'public'::regnamespace) = 1);
select t.chk('anon لا ينفّذ أي دالة في public',
  not exists (select 1 from pg_proc p where p.pronamespace = 'public'::regnamespace and has_function_privilege('anon', p.oid, 'execute')),
  (select string_agg(p.proname, ',') from pg_proc p where p.pronamespace = 'public'::regnamespace and has_function_privilege('anon', p.oid, 'execute')));
select t.chk('كل دالة security definer متاحة لـ authenticated تفحص الدور بنفسها',
  not exists (select 1 from pg_proc p where p.pronamespace = 'public'::regnamespace and p.prosecdef
    and has_function_privilege('authenticated', p.oid, 'execute')
    and p.proname not in ('my_role')
    and p.prosrc !~ 'my_role\(' and p.prosrc !~ 'auth\.uid\(\)' and p.prosrc !~ 'is_platform_admin\(\)'),
  'يوجد دالة definer بلا فحص');
select t.chk('جداول الاشتراك: لا صلاحية لـ anon و authenticated', not exists (select 1 from unnest(array['platform_admins','platform_meta','org_subs','sub_codes','sub_log']) tb, unnest(array['anon','authenticated']) r, unnest(array['select','insert','update','delete']) pr where has_table_privilege(r, tb, pr)));
select t.chk('RLS مفعّل على جداول الاشتراك', (select bool_and(relrowsecurity) from pg_class where relname in ('platform_admins','platform_meta','org_subs','sub_codes','sub_log') and relnamespace = 'public'::regnamespace));
select 'done';
