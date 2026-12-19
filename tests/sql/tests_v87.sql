-- اختبارات v87: حدود وضع التجربة (30 مستنداً من كل نوع) — الحد، عدم العدّ المزدوج، التراكم، العدّاد المشترك،
-- المدفوع والقديم بلا حد، مفتاح مدير المنصة، الأرقام المؤقتة، الثغرات. التزامن في run_v87.sh (جلستان) ثم tests_v87_post.sql.
-- تُشغَّل على قاعدة v84/v86 + v87 (يجهّزها tests/sql/run_v87.sh). المنشأة «أ» من قبل التحديث (بلا حد).
\set O  'a0000000-0000-0000-0000-000000000001'
\set D  'd0000000-0000-0000-0000-000000000003'
\set C  'c0000000-0000-0000-0000-000000000004'
\set E  'e0000000-0000-0000-0000-000000000006'
\set F  'f0000000-0000-0000-0000-000000000007'
\set T1 '70000000-0000-0000-0000-000000000001'
\set TD '70000000-0000-0000-0000-000000000002'
\set TC '70000000-0000-0000-0000-000000000003'
\set P1 '70000000-0000-0000-0000-000000000004'
\set T2 '70000000-0000-0000-0000-000000000005'
\set T3 '70000000-0000-0000-0000-000000000006'
\set T4 '70000000-0000-0000-0000-000000000007'
select id as oa from orgs where name = 'أ' \gset
create or replace function t.v2(u uuid, q text) returns text language plpgsql as $$
declare v text;
begin
 perform set_config('request.jwt.claim.sub', coalesce(u::text, ''), false);
 begin execute 'set local role authenticated'; execute q into v; execute 'reset role'; return v;
 exception when others then return 'ERR:' || sqlstate || ':' || sqlerrm; end;
end $$;
select platform_grant('platform@x.com');
insert into auth.users(id, email, encrypted_password) values
 (:'T1', 'trial@x.com', 'h'), (:'TD', 'tdal@x.com', 'h'), (:'TC', 'tacc@x.com', 'h'), (:'P1', 'paid@x.com', 'h'),
 (:'T2', 'trial2@x.com', 'h'), (:'T3', 'trial3@x.com', 'h'), (:'T4', 'trial4@x.com', 'h') on conflict do nothing;
insert into sub_codes(hash, hint, kind) values
 (code_hash('TJ-T871-AAAA-0001'), '0001', 'trial'), (code_hash('TJ-T872-AAAA-0002'), '0002', 'trial'),
 (code_hash('TJ-T873-AAAA-0003'), '0003', 'trial'), (code_hash('TJ-T874-AAAA-0004'), '0004', 'trial'),
 (code_hash('TJ-P871-BBBB-0001'), 'B001', 'y1'), (code_hash('TJ-M871-CCCC-0001'), 'C001', 'm3') on conflict do nothing;
select t.chk('تجهيز: منشأة تجريبية جديدة', t.st(:'T1', $q$select create_org('ت','تاجر','TJ-T871-AAAA-0001')$q$) = 'ok');
select t.chk('تجهيز: منشأة بكود سنة', t.st(:'P1', $q$select create_org('م','دافع','TJ-P871-BBBB-0001')$q$) = 'ok');
select t.chk('تجهيز: منشأة تجريبية ثانية (أرقام مؤقتة)', t.st(:'T2', $q$select create_org('ت2','ب','TJ-T872-AAAA-0002')$q$) = 'ok');
select t.chk('تجهيز: منشأة تجريبية ثالثة (التزامن)', t.st(:'T3', $q$select create_org('ت3','ج','TJ-T873-AAAA-0003')$q$) = 'ok');
select t.chk('تجهيز: منشأة تجريبية رابعة (تحويل الطلب)', t.st(:'T4', $q$select create_org('ت4','د','TJ-T874-AAAA-0004')$q$) = 'ok');
select id as ot from orgs where name = 'ت' \gset
select id as op from orgs where name = 'م' \gset
select id as ot2 from orgs where name = 'ت2' \gset
select id as ot3 from orgs where name = 'ت3' \gset
select id as ot4 from orgs where name = 'ت4' \gset
insert into members(org_id, user_id, role, display_name) values (:'ot', :'TD', 'dallal', 'موظف ت'), (:'ot', :'TC', 'accountant', 'محاسب ت');
insert into t.ids values ('ot', :'ot'), ('ot3', :'ot3') on conflict do nothing;
-- مولّدات: فاتورة بيع (رقم، معرّف، x)، دفعة مخزون (pi)، سند
create function t.sale(o uuid, inv text, a text, x int default 0) returns text language sql as $$
  select format('insert into sales(org_id, app_id, rec) values (%L, %L, %L::jsonb)', o, a,
    format('{"id":"%s","inv":%s,"d":"2026-12-19","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"src":"direct","x":%s}', a, inv, x)) $$;
create function t.buy(o uuid, pi text, a text) returns text language sql as $$
  select format('insert into stock(org_id, app_id, rec) values (%L, %L, %L::jsonb)', o, a,
    format('{"id":"%s","no":1,"pi":%s,"d":"2026-12-19","item":"طماطم","off":"مزرعة","q":10,"b":5,"x":0}', a, pi)) $$;
create function t.vch(o uuid, k text, a text, extra text default '') returns text language sql as $$
  select format('insert into vouchers(org_id, app_id, rec) values (%L, %L, %L::jsonb)', o, a,
    format('{"id":"%s","k":"%s","no":1,"d":"2026-12-19","w":"محل","a":10,"m":"cash","x":0%s}', a, k, extra)) $$;
create function t.n(o uuid, k text) returns int language sql as $$ select coalesce((select n from trial_cnt where org_id = o and trial_cnt.k = $2), 0) $$;
create function t.all(u uuid, qs text[]) returns text language sql as $$
  select coalesce(string_agg(distinct t.st(u, q), ','), 'ok') from unnest(qs) q $$;

-- ========== 1) البنية والامتيازات ==========
select t.chk('الجداول الثلاثة موجودة وعليها RLS',
  (select count(*) from pg_class where relname in ('org_trial','trial_cnt','trial_docs') and relrowsecurity) = 3);
select t.chk('الجداول بلا أي صلاحية مباشرة لـ authenticated و anon',
  not exists (select 1 from unnest(array['org_trial','trial_cnt','trial_docs']) tb, unnest(array['select','insert','update','delete']) pr
    where has_table_privilege('authenticated', tb, pr) or has_table_privilege('anon', tb, pr)));
select t.chk('my_trial / plt_trial_list / plt_trial_set لـ authenticated فقط (لا anon)',
  has_function_privilege('authenticated', 'my_trial(uuid)', 'execute') and has_function_privilege('authenticated', 'plt_trial_list()', 'execute')
  and has_function_privilege('authenticated', 'plt_trial_set(uuid,boolean)', 'execute')
  and not has_function_privilege('anon', 'my_trial(uuid)', 'execute') and not has_function_privilege('anon', 'plt_trial_set(uuid,boolean)', 'execute'));
select t.chk('الدوال الداخلية بلا execute لأحد',
  not exists (select 1 from unnest(array['trial_limit()','trial_no(text)','trial_k(text,jsonb)','trial_vlinked(uuid,jsonb)','trial_doc(text,jsonb,text)','trial_on(uuid)','trial_snapshot(uuid)','trial_guard()','trial_new_org()']) f
    where has_function_privilege('authenticated', f, 'execute') or has_function_privilege('anon', f, 'execute')));
select t.chk('كل دالة security definer جديدة لها search_path ثابت',
  not exists (select 1 from pg_proc p join pg_namespace n on n.oid = p.pronamespace where n.nspname = 'public' and p.prosecdef
    and p.proname like any(array['trial\_%','my_trial','plt_trial\_%']) and not exists (select 1 from unnest(p.proconfig) c where c like 'search_path=%')));
select t.chk('قائمة الدوال المتاحة لـ authenticated بعد v87 = قائمة v86 + my_trial, plt_trial_list, plt_trial_set',
  (select string_agg(p.proname, ',' order by p.proname) from pg_proc p join pg_namespace n on n.oid = p.pronamespace
    where n.nspname = 'public' and has_function_privilege('authenticated', p.oid, 'execute')) =
  'add_member,answer_invite,audit_feed,audit_people,audit_people_t,batch_used,cancel_invite,create_org,fix_temp_nos,is_platform_admin,jn,list_invites,list_members,my_invites,my_orgs,my_perms,my_pw_temp,my_role,my_sub,my_trial,next_no,op_exists,pc,perm_members,perm_set,perm_titles,plt_codes,plt_make_codes,plt_org_owners,plt_orgs,plt_revoke_code,plt_set_sub,plt_trial_list,plt_trial_set,pw_changed,redeem_code,remove_member,reserve_nos,riyadh_today,row_sec,set_counter,set_lock_hours,set_member_role,title_del,title_save',
  (select string_agg(p.proname, ',' order by p.proname) from pg_proc p join pg_namespace n on n.oid = p.pronamespace
    where n.nspname = 'public' and has_function_privilege('authenticated', p.oid, 'execute')));
select t.chk('المشغّل b_trial على sales/stock/vouchers فقط وبعد b_perm',
  (select string_agg(c.relname, ',' order by c.relname) from pg_trigger g join pg_class c on c.oid = g.tgrelid where g.tgname = 'b_trial') = 'sales,stock,vouchers'
  and 'b_perm' < 'b_trial');
select t.chk('الحد = 30', trial_limit() = 30);

-- ========== 2) المنشآت القديمة والجديدة ==========
select t.chk('المنشأة القديمة «أ»: لا صف تجربة (بلا حد)', not exists (select 1 from org_trial where org_id = :'oa'));
select t.chk('my_trial للقديمة: on=false', t.v2(:'O', format('select my_trial(%L)->>''on''', :'oa')) = 'false');
select t.chk('القديمة: 35 فاتورة جديدة تُقبل كلها',
  t.all(:'O', array(select t.sale(:'oa', (5000 + i)::text, 'old' || i) from generate_series(1, 35) i)) = 'ok');
select t.chk('القديمة: لا عدّاد', t.n(:'oa', 'sale') = 0);
select t.chk('الجديدة تدخل وضع التجربة تلقائياً', (select "on" from org_trial where org_id = :'ot'));
select t.chk('my_trial للجديدة (المالك): on=true و lim=30 والعدّادات صفر',
  t.v2(:'T1', format('select my_trial(%L)::text', :'ot')) = '{"on": true, "vq": 0, "vs": 0, "buy": 0, "lim": 30, "sale": 0}',
  t.v2(:'T1', format('select my_trial(%L)::text', :'ot')));
select t.chk('my_trial للموظف والمحاسب (نفس العدّاد)', t.v2(:'TD', format('select my_trial(%L)->>''on''', :'ot')) = 'true' and t.v2(:'TC', format('select my_trial(%L)->>''lim''', :'ot')) = '30');
select t.chk('my_trial لغير العضو مرفوض (42501)', t.v2(:'E', format('select my_trial(%L)::text', :'ot')) like 'ERR:42501%');
select t.chk('my_trial بلا دخول مرفوض', t.v2(null, format('select my_trial(%L)::text', :'ot')) like 'ERR:%');

-- ========== 3) فواتير البيع: الحد والعدّ مرة واحدة ==========
select t.chk('29 فاتورة للمالك، كل واحدة بسطرين ⇒ 29 (لا 58)',
  t.all(:'T1', array(select t.sale(:'ot', i::text, 'a' || i || '_' || j) from generate_series(1, 29) i, generate_series(1, 2) j)) = 'ok' and t.n(:'ot', 'sale') = 29,
  t.n(:'ot', 'sale')::text);
select t.chk('الفاتورة الثلاثون من الموظف تُقبل (العدّاد مشترك) ⇒ 30', t.st(:'TD', t.sale(:'ot', '30', 'd30')) = 'ok' and t.n(:'ot', 'sale') = 30);
select t.chk('الحادية والثلاثون من المالك مرفوضة TJTRL', t.st(:'T1', t.sale(:'ot', '31', 'a31')) = 'TJTRL');
select t.chk('الحادية والثلاثون من الموظف مرفوضة TJTRL', t.st(:'TD', t.sale(:'ot', '32', 'd32')) = 'TJTRL');
select t.chk('رسالة الرفض عربية وفيها الحد', t.v2(:'T1', t.sale(:'ot', '31', 'a31') || ' returning 1') like 'ERR:TJTRL:انتهت فواتير البيع المجانية في التجربة (30)%',
  t.v2(:'T1', t.sale(:'ot', '31', 'a31') || ' returning 1'));
select t.chk('المحاسب لا يكتب أصلاً (الرفض من الصلاحيات لا من التجربة)', t.st(:'TC', t.sale(:'ot', '33', 'c33')) not in ('ok', 'TJTRL'));
select t.chk('بعد الحد: سطر إضافي في فاتورة موجودة يُقبل ولا يُحسب', t.st(:'T1', t.sale(:'ot', '5', 'a5_3')) = 'ok' and t.n(:'ot', 'sale') = 30);
select t.chk('بعد الحد: إعادة إرسال نفس السجل (upsert بعد انقطاع) تُقبل ولا تُحسب',
  t.st(:'T1', t.sale(:'ot', '7', 'a7_1') || ' on conflict (org_id, app_id) do update set rec = excluded.rec') = 'ok' and t.n(:'ot', 'sale') = 30);
select t.chk('بعد الحد: التعديل يُقبل', t.st(:'T1', format($q$update sales set rec = rec || '{"s":9}' where org_id = %L and app_id = 'a8_1'$q$, :'ot')) = 'ok');
select t.chk('بعد الحد: الإلغاء (حذف) يُقبل', t.st(:'T1', format($q$update sales set rec = rec || '{"x":1}' where org_id = %L and app_id in ('a9_1','a9_2')$q$, :'ot')) = 'ok');
select t.chk('الحذف لا يعيد الرصيد (تراكمي): ما زال 30 والجديدة مرفوضة', t.n(:'ot', 'sale') = 30 and t.st(:'T1', t.sale(:'ot', '31', 'a31')) = 'TJTRL');
select t.chk('بعد الحد: إرجاع سطر ملغى لنفس الفاتورة يُقبل (المستند محسوب)', t.st(:'T1', format($q$update sales set rec = rec || '{"x":0}' where org_id = %L and app_id = 'a9_1'$q$, :'ot')) = 'ok' and t.n(:'ot', 'sale') = 30);
select t.chk('ثغرة: نقل سطر لرقم فاتورة جديد بالتعديل = مستند جديد ⇒ مرفوض',
  t.st(:'T1', format($q$update sales set rec = rec || '{"inv":777}' where org_id = %L and app_id = 'a10_2'$q$, :'ot')) = 'TJTRL');
select t.chk('نقل سطر إلى فاتورة محسوبة يُقبل', t.st(:'T1', format($q$update sales set rec = rec || '{"inv":11}' where org_id = %L and app_id = 'a10_2'$q$, :'ot')) = 'ok' and t.n(:'ot', 'sale') = 30);
select t.chk('سجل مُضاف ملغى من البداية (رُفع بعد حذفه) يُقبل ولا يُحسب', t.st(:'T1', t.sale(:'ot', '880', 'gone', 1)) = 'ok' and t.n(:'ot', 'sale') = 30);
select t.chk('ثغرة: إرجاعه (إلغاء الحذف) = مستند جديد ⇒ مرفوض', t.st(:'T1', format($q$update sales set rec = rec || '{"x":0}' where org_id = %L and app_id = 'gone'$q$, :'ot')) = 'TJTRL');
select t.chk('ثغرة: رقم فاتورة كنص "12" = نفس الفاتورة 12 (لا مستند جديد)', t.st(:'T1', t.sale(:'ot', '"12"', 'a12s')) = 'ok' and t.n(:'ot', 'sale') = 30);
select t.chk('ثغرة: رقم فاتورة بشكل غريب (12.0) من المالك يُعامل كمستند مستقل ⇒ مرفوض', t.st(:'T1', t.sale(:'ot', '12.0', 'a12f')) = 'TJTRL');
select t.chk('ثغرة: بلا رقم فاتورة ⇒ مستند مستقل ⇒ مرفوض', t.st(:'T1', t.sale(:'ot', 'null', 'a_null')) = 'TJTRL');
select t.chk('كل فاتورة محسوبة مسجّلة مرة واحدة', (select count(*) from trial_docs where org_id = :'ot' and k = 'sale' and not legacy) = 30);

-- ========== 4) المشتريات (فاتورة م-) ==========
select t.chk('30 فاتورة مشتريات بدفعتين لكل واحدة ⇒ 30',
  t.all(:'T1', array(select t.buy(:'ot', i::text, 'b' || i || '_' || j) from generate_series(1, 30) i, generate_series(1, 2) j)) = 'ok' and t.n(:'ot', 'buy') = 30);
select t.chk('فاتورة المشتريات 31 مرفوضة TJTRL', t.st(:'T1', t.buy(:'ot', '31', 'b31')) = 'TJTRL');
select t.chk('دفعة إضافية في فاتورة م- موجودة تُقبل', t.st(:'T1', t.buy(:'ot', '3', 'b3_3')) = 'ok' and t.n(:'ot', 'buy') = 30);
select t.chk('دفعة بلا رقم فاتورة = مستند مستقل ⇒ مرفوضة بعد الحد', t.st(:'T1', t.buy(:'ot', 'null', 'bnull')) = 'TJTRL');
select t.chk('نفاد البيع لا يمس المشتريات والعكس (عدّادات مستقلة)', t.n(:'ot', 'vq') = 0 and t.n(:'ot', 'vs') = 0);

-- ========== 5) السندات: قبض وصرف كلٌ على حدة، والمولّد من فاتورة لا يُحسب ==========
select t.chk('30 سند قبض ⇒ 30', t.all(:'T1', array(select t.vch(:'ot', 'q', 'q' || i) from generate_series(1, 30) i)) = 'ok' and t.n(:'ot', 'vq') = 30);
select t.chk('سند القبض 31 مرفوض TJTRL', t.st(:'T1', t.vch(:'ot', 'q', 'q31')) = 'TJTRL');
select t.chk('سند الصرف ما زال متاحاً (نوع مستقل)', t.st(:'T1', t.vch(:'ot', 's', 's1')) = 'ok' and t.n(:'ot', 'vs') = 1);
select t.chk('29 صرفاً أخرى ⇒ 30 والحادي والثلاثون مرفوض',
  t.all(:'T1', array(select t.vch(:'ot', 's', 's' || i) from generate_series(2, 30) i)) = 'ok' and t.n(:'ot', 'vs') = 30 and t.st(:'T1', t.vch(:'ot', 's', 's31')) = 'TJTRL');
select t.chk('رسالة سند الصرف', t.v2(:'T1', t.vch(:'ot', 's', 's31') || ' returning 1') like 'ERR:TJTRL:انتهت سندات الصرف المجانية%');
select t.chk('سند قبض مرتبط بفاتورة بيع موجودة (si) يُقبل بعد الحد ولا يُحسب', t.st(:'T1', t.vch(:'ot', 'q', 'qsi', ',"si":3')) = 'ok' and t.n(:'ot', 'vq') = 30);
select t.chk('سند صرف مرتبط بفاتورة مشتريات (pi) يُقبل ولا يُحسب', t.st(:'T1', t.vch(:'ot', 's', 'spi', ',"pi":3')) = 'ok' and t.n(:'ot', 'vs') = 30);
select t.chk('سند قبض مرتبط بسطر بيع موجود (sid) يُقبل ولا يُحسب', t.st(:'T1', t.vch(:'ot', 'q', 'qsid', ',"sid":"a4_1"')) = 'ok' and t.n(:'ot', 'vq') = 30);
select t.chk('ثغرة: ربط السند بفاتورة غير موجودة (si) لا يعفيه ⇒ مرفوض', t.st(:'T1', t.vch(:'ot', 'q', 'qfake', ',"si":99999')) = 'TJTRL');
select t.chk('ثغرة: ربط بسطر بيع غير موجود (sid) لا يعفيه ⇒ مرفوض', t.st(:'T1', t.vch(:'ot', 'q', 'qfsid', ',"sid":"nope"')) = 'TJTRL');
select t.chk('ثغرة: ربط بفاتورة مشتريات غير موجودة (pi) لا يعفيه ⇒ مرفوض', t.st(:'T1', t.vch(:'ot', 's', 'sfpi', ',"pi":88888')) = 'TJTRL');
select t.chk('ثغرة: فك ربط السند بالفاتورة بالتعديل = سند مستقل جديد ⇒ مرفوض',
  t.st(:'T1', format($q$update vouchers set rec = rec - 'si' where org_id = %L and app_id = 'qsi'$q$, :'ot')) = 'TJTRL');
select t.chk('ثغرة: تغيير نوع سند قبض إلى صرف = سند صرف جديد ⇒ مرفوض', t.st(:'T1', format($q$update vouchers set rec = rec || '{"k":"s"}' where org_id = %L and app_id = 'q5'$q$, :'ot')) = 'TJTRL');
select t.chk('تعديل مبلغ سند محسوب بعد الحد يُقبل', t.st(:'T1', format($q$update vouchers set rec = rec || '{"a":99}' where org_id = %L and app_id = 'q5'$q$, :'ot')) = 'ok');
select t.chk('المصاريف والتالف والطلبات لا تُحسب ولا تُمنع', t.st(:'T1', format($q$insert into expenses(org_id, app_id, rec) values (%L, 'ex1', '{"id":"ex1","d":"2026-12-19","t":"كهرباء","a":5,"x":0}')$q$, :'ot')) = 'ok'
  and t.st(:'T1', format($q$insert into orders(org_id, app_id, rec) values (%L, 'or1', '{"id":"or1","d":"2026-12-19","shop":"محل","L":[{"item":"طماطم","q":5}],"x":0}')$q$, :'ot')) = 'ok');

-- ========== 6) الطلب لا يُحسب حتى يتحول لفاتورة ==========
select t.chk('طلبات في منشأة تجريبية لا تُحسب', t.all(:'T4', array(select format($q$insert into orders(org_id, app_id, rec) values (%L, %L, '{"d":"2026-12-19","shop":"محل","L":[{"item":"طماطم","q":5}],"x":0}')$q$, :'ot4', 'r' || i) from generate_series(1, 40) i)) = 'ok'
  and t.n(:'ot4', 'sale') = 0);
select t.chk('تحويل الطلب لفاتورة بيع ⇒ تُحسب فاتورة واحدة', t.st(:'T4', t.sale(:'ot4', '1', 'r1s1')) = 'ok' and t.st(:'T4', t.sale(:'ot4', '1', 'r1s2')) = 'ok' and t.n(:'ot4', 'sale') = 1);

-- ========== 7) الأرقام المؤقتة: التثبيت لا يحسب مرة ثانية ولا يُفلت من العدّ ==========
select t.chk('فاتورة برقم مؤقت (سطران) ⇒ تُحسب مرة', t.all(:'T2', array[t.sale(:'ot2', '-100001', 'm1'), t.sale(:'ot2', '-100001', 'm2')]) = 'ok' and t.n(:'ot2', 'sale') = 1);
select t.chk('فاتورة عادية ⇒ 2', t.st(:'T2', t.sale(:'ot2', '1', 'n1')) = 'ok' and t.n(:'ot2', 'sale') = 2);
select t.chk('تثبيت الرقم المؤقت (fix_temp_nos) ينجح', t.v2(:'T2', format('select fix_temp_nos(%L, ''i'', array[-100001]::bigint[])::text', :'ot2')) like '{"-100001": %}',
  t.v2(:'T2', format('select fix_temp_nos(%L, ''i'', array[-100001]::bigint[])::text', :'ot2')));
select (rec ->> 'inv') as fixed from sales where org_id = :'ot2' and app_id = 'm1' \gset
select t.chk('بعد التثبيت: العدّاد كما هو (2) والفاتورة مسجّلة برقمها النهائي',
  t.n(:'ot2', 'sale') = 2 and exists (select 1 from trial_docs where org_id = :'ot2' and k = 'sale' and doc = 'i:' || :'fixed'), :'fixed');
select t.chk('سطر جديد في الفاتورة المثبّتة (من جهاز آخر) لا يُحسب', t.st(:'T2', t.sale(:'ot2', :'fixed', 'm3')) = 'ok' and t.n(:'ot2', 'sale') = 2);
select t.chk('إعادة التثبيت (نفس المؤقت = نفس النهائي) لا تحسب شيئاً', t.v2(:'T2', format('select fix_temp_nos(%L, ''i'', array[-100001]::bigint[])::text', :'ot2')) like '{"-100001": %}' and t.n(:'ot2', 'sale') = 2);
select t.chk('فاتورة مشتريات برقم مؤقت + تثبيت ⇒ تُحسب مرة', t.all(:'T2', array[t.buy(:'ot2', '-100002', 'pb1'), t.buy(:'ot2', '-100002', 'pb2')]) = 'ok'
  and t.v2(:'T2', format('select fix_temp_nos(%L, ''p'', array[-100002]::bigint[])::text', :'ot2')) like '{"-100002": %}' and t.n(:'ot2', 'buy') = 1);
-- ثغرة: تزوير tj.fixno من الجلسة لتجاوز العدّ
select t.chk('ثغرة: ضبط tj.fixno يدوياً لا يتجاوز العدّ في الإضافة',
  t.st(:'T2', 'select set_config(''tj.fixno'', ''1'', true); ' || t.sale(:'ot2', '501', 'fx1')) in ('ok') and t.n(:'ot2', 'sale') = 3);
select t.chk('ثغرة: ضبط tj.fixno يدوياً ثم نقل سطر لرقم جديد (ليس تثبيتاً حقيقياً) يُحسب مستنداً جديداً',
  t.st(:'T2', 'select set_config(''tj.fixno'', ''1'', true); ' || format($q$update sales set rec = rec || '{"inv":9001}' where org_id = %L and app_id = 'n1'$q$, :'ot2')) = 'ok'
  and t.n(:'ot2', 'sale') = 4, t.n(:'ot2', 'sale')::text);

-- ========== 8) الاشتراك المدفوع بلا حد ==========
select t.chk('منشأة أُنشئت بكود سنة: ليست في وضع التجربة', not (select "on" from org_trial where org_id = :'op') and t.v2(:'P1', format('select my_trial(%L)->>''on''', :'op')) = 'false');
select t.chk('المدفوعة: 31 فاتورة بيع تُقبل', t.all(:'P1', array(select t.sale(:'op', i::text, 'p' || i) from generate_series(1, 31) i)) = 'ok');
select t.chk('المدفوعة: لا عدّاد', t.n(:'op', 'sale') = 0);

-- ========== 9) مفتاح مدير المنصة ==========
select t.chk('plt_trial_set: المالك مرفوض (42501)', t.st(:'T1', format('select plt_trial_set(%L, false)', :'ot')) = '42501');
select t.chk('plt_trial_set: الموظف مرفوض', t.st(:'TD', format('select plt_trial_set(%L, false)', :'ot')) = '42501');
select t.chk('plt_trial_set: المحاسب مرفوض', t.st(:'TC', format('select plt_trial_set(%L, false)', :'ot')) = '42501');
select t.chk('plt_trial_set: غير العضو مرفوض', t.st(:'E', format('select plt_trial_set(%L, false)', :'ot')) = '42501');
select t.chk('plt_trial_set: بلا دخول مرفوض', t.st(null, format('select plt_trial_set(%L, false)', :'ot')) <> 'ok');
select t.chk('plt_trial_set: anon بلا execute', not has_function_privilege('anon', 'plt_trial_set(uuid,boolean)', 'execute'));
select t.chk('plt_trial_list: لمدير المنصة فقط', t.st(:'T1', 'select * from plt_trial_list()') = '42501' and t.st(:'F', 'select * from plt_trial_list()') = 'ok');
select t.chk('plt_trial_list: عدّادات المنشأة التجريبية',
  t.v2(:'F', format('select concat_ws(''/'', trial, sale, buy, vq, vs) from plt_trial_list() where org_id = %L', :'ot')) = 't/30/30/30/30',
  t.v2(:'F', format('select concat_ws(''/'', trial, sale, buy, vq, vs) from plt_trial_list() where org_id = %L', :'ot')));
select t.chk('plt_trial_list: القديمة trial=false', t.v2(:'F', format('select trial::text from plt_trial_list() where org_id = %L', :'oa')) = 'false');
select t.chk('مدير المنصة يلغي وضع التجربة ⇒ الفاتورة 31 تُقبل', t.st(:'F', format('select plt_trial_set(%L, false)', :'ot')) = 'ok' and t.st(:'T1', t.sale(:'ot', '31', 'a31')) = 'ok');
select t.chk('أثناء الإلغاء لا يُحسب شيء', t.n(:'ot', 'sale') = 30);
select t.chk('سجل sub_log: trial_off', exists (select 1 from sub_log where org_id = :'ot' and action = 'trial_off' and by_user = :'F'));
select t.chk('إعادة التفعيل: العدّاد تراكمي (30) والفاتورة 31 صارت «سابقة» تُعدَّل وتُضاف لها بنود',
  t.st(:'F', format('select plt_trial_set(%L, true)', :'ot')) = 'ok' and t.n(:'ot', 'sale') = 30 and t.st(:'T1', t.sale(:'ot', '31', 'a31_2')) = 'ok'
  and t.st(:'T1', t.sale(:'ot', '32', 'a32')) = 'TJTRL');
select t.chk('سجل sub_log: trial_on', exists (select 1 from sub_log where org_id = :'ot' and action = 'trial_on'));
-- تفعيل وضع التجربة لمنشأة قديمة: مستنداتها السابقة لا تُحسب ولا تُمنع
select t.chk('تفعيل التجربة على القديمة «أ»', t.st(:'F', format('select plt_trial_set(%L, true)', :'oa')) = 'ok' and t.v2(:'O', format('select my_trial(%L)->>''on''', :'oa')) = 'true');
select t.chk('القديمة بعد التفعيل: العدّاد صفر (السابقة «سابقة»)', t.n(:'oa', 'sale') = 0 and (select count(*) from trial_docs where org_id = :'oa' and legacy) > 30);
select t.chk('القديمة: بند في فاتورة سابقة (90) وتعديل سابقة يُقبلان ولا يُحسبان',
  t.st(:'O', t.sale(:'oa', '90', 'o1b')) = 'ok' and t.st(:'O', format($q$update sales set rec = rec || '{"s":8}' where org_id = %L and app_id = 'old3'$q$, :'oa')) = 'ok' and t.n(:'oa', 'sale') = 0);
select t.chk('القديمة: 30 فاتورة جديدة ثم الحادية والثلاثون مرفوضة',
  t.all(:'O', array(select t.sale(:'oa', (7000 + i)::text, 'nw' || i) from generate_series(1, 30) i)) = 'ok' and t.st(:'O', t.sale(:'oa', '7031', 'nw31')) = 'TJTRL');
select t.chk('القديمة: سند الصرف السابق (v1) يُعدَّل', t.st(:'O', format($q$update vouchers set rec = rec || '{"a":101}' where org_id = %L and app_id = 'v1'$q$, :'oa')) = 'ok');
select t.chk('إلغاء التجربة عن القديمة يعيدها بلا حد', t.st(:'F', format('select plt_trial_set(%L, false)', :'oa')) = 'ok' and t.st(:'O', t.sale(:'oa', '7031', 'nw31')) = 'ok');

-- ========== 10) الاشتراك المدفوع يرفع الحد ==========
select t.chk('«تمديد» من اللوحة (custom) لا يلغي وضع التجربة', t.st(:'F', format('select plt_set_sub(%L, ''extend'', 30)', :'ot')) = 'ok' and (select "on" from org_trial where org_id = :'ot'));
select t.chk('المالك يجدد بكود 3 شهور ⇒ يُلغى وضع التجربة', t.st(:'T1', format($q$select redeem_code(%L, 'TJ-M871-CCCC-0001')$q$, :'ot')) = 'ok'
  and t.v2(:'T1', format('select my_trial(%L)->>''on''', :'ot')) = 'false');
select t.chk('بعد الاشتراك: فاتورة بيع وسندان جديدة تُقبل', t.st(:'T1', t.sale(:'ot', '40', 'a40')) = 'ok' and t.st(:'T1', t.vch(:'ot', 'q', 'q40')) = 'ok' and t.st(:'T1', t.vch(:'ot', 's', 's40')) = 'ok');

-- ========== 11) ثغرات مباشرة ==========
select t.chk('ثغرة: authenticated لا يكتب في trial_cnt', t.st(:'T1', format('update trial_cnt set n = 0 where org_id = %L', :'ot3')) = '42501');
select t.chk('ثغرة: authenticated لا يحذف من trial_docs', t.st(:'T1', format('delete from trial_docs where org_id = %L', :'ot3')) = '42501');
select t.chk('ثغرة: authenticated لا يعدّل org_trial', t.st(:'T3', format('update org_trial set "on" = false where org_id = %L', :'ot3')) = '42501');
select t.chk('ثغرة: authenticated لا يقرأ trial_docs', t.st(:'T1', 'select * from trial_docs') = '42501');
select t.chk('ثغرة: لا يستدعي trial_snapshot / trial_on مباشرة', t.st(:'T3', format('select trial_snapshot(%L)', :'ot3')) = '42501' and t.st(:'T3', format('select trial_on(%L)', :'ot3')) = '42501');
select t.chk('ثغرة: لا يحذف صفاً من جداول العمليات لاسترجاع الرصيد', t.st(:'T1', format($q$delete from sales where org_id = %L and app_id = 'a1_1'$q$, :'ot')) <> 'ok');

-- ========== 12) تجهيز التزامن: منشأة ت3 عند 29 ==========
select t.chk('ت3: 29 فاتورة', t.all(:'T3', array(select t.sale(:'ot3', i::text, 'c' || i) from generate_series(1, 29) i)) = 'ok' and t.n(:'ot3', 'sale') = 29);
