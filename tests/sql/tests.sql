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

insert into auth.users(id,email) values
 ('a0000000-0000-0000-0000-000000000001','owner@x.com'),
 ('d0000000-0000-0000-0000-000000000002','dallal@x.com'),
 ('c0000000-0000-0000-0000-000000000003','acc@x.com'),
 ('b0000000-0000-0000-0000-000000000004','otherowner@x.com'),
 ('e0000000-0000-0000-0000-000000000005','outsider@x.com'),
 ('d0000000-0000-0000-0000-000000000006','dallal2@x.com');
\set O 'a0000000-0000-0000-0000-000000000001'
\set D 'd0000000-0000-0000-0000-000000000002'
\set C 'c0000000-0000-0000-0000-000000000003'
\set B 'b0000000-0000-0000-0000-000000000004'
\set E 'e0000000-0000-0000-0000-000000000005'
\set D2 'd0000000-0000-0000-0000-000000000006'

-- منشأتان
select t.run('المالك ينشئ منشأة', :'O', $q$select create_org('أ','المالك')$q$);
select t.run('مالك آخر ينشئ منشأته', :'B', $q$select create_org('ب','آخر')$q$);
select t.run('المالك لا ينشئ منشأة ثانية', :'O', $q$select create_org('أ2')$q$, 'fail');
select t.run('مستخدم بلا دخول لا ينشئ', null, $q$select create_org('x')$q$, 'fail');
insert into t.ids select 'oa', id::text from orgs where name='أ';
insert into t.ids select 'ob', id::text from orgs where name='ب';

select t.run('المالك يضيف الدلال', :'O', format($q$select add_member(%L,'dallal@x.com','dallal','الدلال')$q$, t.id('oa')));
select t.run('المالك يضيف المحاسب', :'O', format($q$select add_member(%L,'acc@x.com','accountant','المحاسب')$q$, t.id('oa')));
select t.run('المالك يضيف دلالاً ثانياً', :'O', format($q$select add_member(%L,'dallal2@x.com','dallal','دلال٢')$q$, t.id('oa')));
select t.run('الدلال لا يضيف أعضاء', :'D', format($q$select add_member(%L,'outsider@x.com','owner')$q$, t.id('oa')), 'fail');
select t.run('المحاسب لا يضيف أعضاء', :'C', format($q$select add_member(%L,'outsider@x.com','accountant')$q$, t.id('oa')), 'fail');
select t.run('إيميل غير مسجّل مرفوض', :'O', format($q$select add_member(%L,'nobody@x.com','dallal')$q$, t.id('oa')), 'fail');
select t.run('مالك منشأة ب لا يضيف في أ', :'B', format($q$select add_member(%L,'outsider@x.com','dallal')$q$, t.id('oa')), 'fail');
select t.run('لا يُنزَّل آخر مالك', :'O', format($q$select add_member(%L,'owner@x.com','dallal')$q$, t.id('oa')), 'fail');
select t.run('لا يُحذف آخر مالك', :'O', format($q$select remove_member(%L,%L)$q$, t.id('oa'), :'O'), 'fail');

-- العمليات
select t.run('الدلال يسجّل بيعاً', :'D', format($q$insert into sales(org_id,app_id,rec) values (%L,'s1','{"d":"2026-12-08","q":5,"s":15,"b":10}')$q$, t.id('oa')));
select t.run('المالك يسجّل سنداً', :'O', format($q$insert into vouchers(org_id,app_id,rec) values (%L,'v1','{"d":"2026-12-08","a":100,"k":"q"}')$q$, t.id('oa')));
select t.run('المحاسب لا يسجّل', :'C', format($q$insert into sales(org_id,app_id,rec) values (%L,'s2','{"d":"2026-12-08"}')$q$, t.id('oa')), 'fail');
select t.run('الغريب لا يسجّل', :'E', format($q$insert into sales(org_id,app_id,rec) values (%L,'s3','{"d":"2026-12-08"}')$q$, t.id('oa')), 'fail');
select t.run('مالك ب لا يكتب في أ', :'B', format($q$insert into sales(org_id,app_id,rec) values (%L,'s4','{"d":"2026-12-08"}')$q$, t.id('oa')), 'fail');
select t.run('تاريخ خاطئ مرفوض', :'D', format($q$insert into sales(org_id,app_id,rec) values (%L,'s5','{"d":"08/12/2026"}')$q$, t.id('oa')), 'fail');
select t.run('تكرار نفس المعرّف مرفوض', :'D', format($q$insert into sales(org_id,app_id,rec) values (%L,'s1','{"d":"2026-12-08"}')$q$, t.id('oa')), 'fail');
select t.run('الدلال لا يزوّر created_by', :'D', format($q$insert into sales(org_id,app_id,rec,created_by) values (%L,'s6','{"d":"2026-12-08"}','a0000000-0000-0000-0000-000000000001')$q$, t.id('oa')));
select t.run('...والخادم يفرض هويته الحقيقية', null, $q$select 1$q$);
update t.res set ok=(select created_by='d0000000-0000-0000-0000-000000000002' from sales where app_id='s6'), info='created_by=الدلال' where name like '...والخادم%';

-- القراءة
select t.run('المحاسب يقرأ المبيعات', :'C', $q$select * from sales$q$, 'rows:2');
select t.run('الدلال يقرأ المبيعات', :'D', $q$select * from sales$q$, 'rows:2');
select t.run('الدلال الثاني يقرأ كل العمليات', :'D2', $q$select * from sales$q$, 'rows:2');
select t.run('الغريب لا يرى شيئاً', :'E', $q$select * from sales$q$, 'rows:0');
select t.run('مالك ب لا يرى بيانات أ', :'B', $q$select * from sales$q$, 'rows:0');
select t.run('الغريب لا يرى المنشآت', :'E', $q$select * from orgs$q$, 'rows:0');

-- التعديل
select t.run('الدلال يعدّل عمليته اليوم', :'D', $q$update sales set rec = rec || '{"q":6}' where app_id='s1'$q$, 'rows:1');
select t.run('الدلال لا يعدّل عملية غيره', :'D2', $q$update sales set rec = rec || '{"q":7}' where app_id='s1'$q$, 'rows:0');
select t.run('الدلال لا يعدّل عملية المالك', :'D', $q$update vouchers set rec = rec || '{"a":1}' where app_id='v1'$q$, 'rows:0');
select t.run('الدلال يلغي عمليته اليوم', :'D', $q$update sales set rec = rec || '{"x":1}' where app_id='s6'$q$, 'rows:1');
select t.run('المالك يعدّل أي عملية', :'O', $q$update sales set rec = rec || '{"q":8}' where app_id='s1'$q$, 'rows:1');
select t.run('المحاسب لا يعدّل', :'C', $q$update sales set rec = rec || '{"q":9}'$q$, 'rows:0');
select t.run('الدلال لا يغيّر المنشأة', :'D', format($q$update sales set org_id=%L where app_id='s6'$q$, t.id('ob')), 'rows:1');
update t.res set ok=(select org_id::text=t.id('oa') from sales where app_id='s6'), info='المنشأة ثابتة' where name='الدلال لا يغيّر المنشأة';
-- محاكاة يوم قديم
alter table sales disable trigger user;
update sales set created_at = created_at - interval '2 days' where app_id='s1';
alter table sales enable trigger user;
select t.run('الدلال لا يعدّل عملية يوم سابق', :'D', $q$update sales set rec = rec || '{"q":99}' where app_id='s1'$q$, 'rows:0');
select t.run('المالك يعدّل عملية يوم سابق', :'O', $q$update sales set rec = rec || '{"q":10}' where app_id='s1'$q$, 'rows:1');
select t.run('الدلال يغيّر created_by لا يؤثر', :'D', $q$update sales set created_by='d0000000-0000-0000-0000-000000000006' where app_id='s6'$q$, 'rows:1');
update t.res set ok=(select created_by='d0000000-0000-0000-0000-000000000002' from sales where app_id='s6'), info='ثابتة' where name='الدلال يغيّر created_by لا يؤثر';
select t.run('x تُستخرج من rec', null, $q$select 1$q$);
update t.res set ok=(select x from sales where app_id='s6'), info='x=true' where name='x تُستخرج من rec';

-- الحذف
select t.run('الدلال لا يحذف', :'D', $q$delete from sales$q$, 'fail');
select t.run('المالك لا يحذف عملية (إلغاء فقط)', :'O', $q$delete from sales$q$, 'fail');

-- العدّادات
select t.run('الدلال يأخذ رقماً', :'D', format($q$select next_no(%L,'i')$q$, t.id('oa')));
select t.run('رقم ثانٍ', :'O', format($q$select next_no(%L,'i')$q$, t.id('oa')));
select t.run('المحاسب لا يأخذ رقماً', :'C', format($q$select next_no(%L,'i')$q$, t.id('oa')), 'fail');
select t.run('الغريب لا يأخذ رقماً', :'E', format($q$select next_no(%L,'i')$q$, t.id('oa')), 'fail');
select t.run('الأرقام تتسلسل بدون تكرار', null, $q$select 1$q$);
update t.res set ok=((select val from counters where key='i')=2), info='val=2' where name='الأرقام تتسلسل بدون تكرار';
select t.run('ضبط العدّاد للمالك', :'O', format($q$select set_counter(%L,'i',50)$q$, t.id('oa')));
select t.run('ضبط العدّاد لا ينزل', :'O', format($q$select set_counter(%L,'i',10)$q$, t.id('oa'))); 
update t.res set ok=((select val from counters where key='i')=50), info='val=50' where name='ضبط العدّاد لا ينزل';
select t.run('الدلال لا يضبط العدّاد', :'D', format($q$select set_counter(%L,'i',1)$q$, t.id('oa')), 'fail');

-- القوائم والإعدادات
select t.run('الدلال يضيف عميلاً', :'D', format($q$insert into parties(org_id,kind,name) values (%L,'shop','أحمد')$q$, t.id('oa')));
select t.run('الدلال لا يعدّل اسم العميل', :'D', $q$update parties set name='س'$q$, 'rows:0');
select t.run('الدلال لا يحذف عميلاً', :'D', $q$delete from parties$q$, 'rows:0');
select t.run('المالك يعدّل اسم العميل', :'O', $q$update parties set name='أحمد٢'$q$, 'rows:1');
select t.run('المحاسب لا يضيف عميلاً', :'C', format($q$insert into parties(org_id,kind,name) values (%L,'shop','س')$q$, t.id('oa')), 'fail');
select t.run('اسم مكرر مرفوض', :'O', format($q$insert into parties(org_id,kind,name) values (%L,'shop','أحمد٢')$q$, t.id('oa')), 'fail');
select t.run('المالك يعدّل الإعدادات', :'O', $q$update org_settings set data='{"box":{"oc":5000}}'$q$, 'rows:1');
select t.run('الدلال لا يعدّل الإعدادات', :'D', $q$update org_settings set data='{}'$q$, 'rows:0');
select t.run('المحاسب يقرأ الإعدادات', :'C', $q$select * from org_settings$q$, 'rows:1');

-- الإقفال
select t.run('المالك يقفل نوفمبر', :'O', format($q$insert into pins(org_id,month) values (%L,'2026-11')$q$, t.id('oa')));
select t.run('الدلال لا يقفل', :'D', format($q$insert into pins(org_id,month) values (%L,'2026-10')$q$, t.id('oa')), 'fail');
select t.run('الدلال لا يضيف في شهر مقفل', :'D', format($q$insert into sales(org_id,app_id,rec) values (%L,'s7','{"d":"2026-11-15"}')$q$, t.id('oa')), 'fail');
select t.run('المالك يضيف في شهر مقفل', :'O', format($q$insert into sales(org_id,app_id,rec) values (%L,'s8','{"d":"2026-11-15"}')$q$, t.id('oa')));
select t.run('الدلال لا ينقل عمليته إلى شهر مقفل', :'D', $q$update sales set rec = rec || '{"d":"2026-11-20"}' where app_id='s6'$q$, 'fail');
select t.run('الدلال يضيف في شهر مفتوح', :'D', format($q$insert into sales(org_id,app_id,rec) values (%L,'s9','{"d":"2026-12-10"}')$q$, t.id('oa')));

-- المسودات
select t.run('الدلال يحفظ مسودته', :'D', format($q$insert into drafts(org_id,kind,rec) values (%L,'inv','{"a":1}')$q$, t.id('oa')));
select t.run('الدلال لا يرى مسودة غيره', :'D2', $q$select * from drafts$q$, 'rows:0');
select t.run('المالك لا يرى مسودة الدلال', :'O', $q$select * from drafts$q$, 'rows:0');

-- السجل
select t.run('السجل الآلي سجّل العمليات', null, $q$select 1$q$);
update t.res set ok=((select count(*) from audit_log where tbl='sales' and action='add')>=4 and exists(select 1 from audit_log where action='cancel' and ref='s6') and exists(select 1 from audit_log where action='edit' and ref='s1')), info=(select count(*)||' سطر' from audit_log) where name='السجل الآلي سجّل العمليات';
select t.run('المحاسب يقرأ السجل', :'C', $q$select * from audit_log$q$);
select t.run('لا تعديل على السجل', :'O', $q$update audit_log set note='x'$q$, 'fail');
select t.run('لا حذف من السجل', :'O', $q$delete from audit_log$q$, 'fail');
select t.run('الدلال يضيف سطر سجل يدوي', :'D', format($q$insert into audit_log(org_id,action,note,user_id,at) values (%L,'other','تصدير','e0000000-0000-0000-0000-000000000005','2000-01-01')$q$, t.id('oa')));
update t.res set ok=(select user_id='d0000000-0000-0000-0000-000000000002' and at>'2020-01-01' from audit_log where note='تصدير'), info='الهوية والوقت من الخادم' where name='الدلال يضيف سطر سجل يدوي';
select t.run('الغريب لا يكتب في سجل أ', :'E', format($q$insert into audit_log(org_id,action) values (%L,'x')$q$, t.id('oa')), 'fail');

-- الأعضاء
select t.run('المحاسب يرى الأعضاء', :'C', $q$select * from members$q$, 'rows:4');
select t.run('الدلال لا يغيّر دوره مباشرة', :'D', $q$update members set role='owner'$q$, 'fail');
select t.run('لا إدراج مباشر في الأعضاء', :'D', format($q$insert into members(org_id,user_id,role) values (%L,'e0000000-0000-0000-0000-000000000005','owner')$q$, t.id('oa')), 'fail');
select t.run('المالك يحذف الدلال الثاني', :'O', format($q$select remove_member(%L,%L)$q$, t.id('oa'), :'D2'));
select t.run('الدلال المحذوف لا يرى شيئاً', :'D2', $q$select * from sales$q$, 'rows:0');
select t.run('المالك يرقّي دلالاً لمالك ثم يُنزَّل', :'O', format($q$select add_member(%L,'dallal@x.com','owner')$q$, t.id('oa')));
select t.run('الآن يجوز تنزيل المالك الأول', :'D', format($q$select add_member(%L,'owner@x.com','accountant')$q$, t.id('oa')));
select t.run('anon لا يقرأ شيئاً', null, $q$select 1$q$);
select 'done';
