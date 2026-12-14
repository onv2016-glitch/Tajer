-- تجهيز اختبارات v78: يُشغَّل على قاعدة v74 (فيها منشأتا tests_v70_pre) **قبل** تطبيق patch v78
-- اشتراكات قائمة بأنواع مختلفة + أكواد قديمة، ولقطة منها للتأكد أن التحديث لا يغيّر أي صف
insert into platform_admins(user_id) values ('f0000000-0000-0000-0000-000000000007') on conflict do nothing;
update org_subs set kind = 'm3', ends = now() + interval '10 days' where org_id = (select id from orgs where name = 'أ');
update org_subs set kind = 'y1', ends = now() - interval '1 day' where org_id = (select id from orgs where name = 'ب');
insert into sub_codes(hash, hint, kind) values (code_hash('TJ-OLDM-3333-3333'), '3333', 'm3'), (code_hash('TJ-OLDT-7777-7777'), '7777', 'trial');
create table t.snap_subs as select org_id, kind, starts, ends from org_subs;
create table t.snap_codes as select id, hash, kind, used_at, revoked_at from sub_codes;
select t.chk('قبل v78: m6 مرفوض في القيد القديم', t.st(null, $q$select 1$q$) = 'ok' and
  (select count(*) from pg_constraint where conname = 'sub_codes_kind_check' and pg_get_constraintdef(oid) like '%m6%') = 0);
