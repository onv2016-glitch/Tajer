-- تجهيز اختبارات v70: يُشغَّل على قاعدة فيها schema + v67 + v68 + v69 **قبل** تطبيق patch v70
-- منشأة «أ» قديمة فيها مالكان (الأقدم يجب أن يصير المؤسس) ودلال ومحاسب، ومنشأة «ب» لمالك آخر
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
create function t.chk(nm text, ok boolean, info text default '') returns void language sql as
$$ insert into t.res(name, ok, info) values (nm, coalesce(ok, false), info) $$;
-- يرجع رمز الخطأ (sqlstate) أو ok
create function t.st(u uuid, q text) returns text language plpgsql as $$
begin
 perform set_config('request.jwt.claim.sub', coalesce(u::text,''), false);
 begin
   execute 'set local role authenticated';
   execute q;
   execute 'reset role';
   return 'ok';
 exception when others then return sqlstate;
 end;
end $$;

-- كمستخدم الخادم (مفتاح الخدمة): role service_role وبلا مستخدم
-- قيمة ترجعها دالة خادم (بدور service_role وبلا جلسة مستخدم)، أو رمز الخطأ
create function t.svv(q text) returns text language plpgsql as $$
declare v text;
begin
 perform set_config('request.jwt.claim.sub', '', false);
 begin
   execute 'set local role service_role';
   execute q into v;
   execute 'reset role';
   return v;
 exception when others then return 'ERR:' || sqlstate;
 end;
end $$;
create function t.svc(nm text, q text, expect text default 'ok') returns void language plpgsql as $$
declare n bigint;
begin
 perform set_config('request.jwt.claim.sub', '', false);
 begin
   execute 'set local role service_role';
   execute q; get diagnostics n = row_count;
   execute 'reset role';
   if expect='fail' then insert into t.res(name,ok,info) values(nm,false,'نجحت وهي مفروض تفشل n='||n);
   else insert into t.res(name,ok,info) values(nm,true,'rows='||n); end if;
 exception when others then
   insert into t.res(name,ok,info) values(nm, expect='fail', left(sqlerrm,70));
 end;
end $$;
create function t.svst(q text) returns text language plpgsql as $$
begin
 perform set_config('request.jwt.claim.sub', '', false);
 begin execute 'set local role service_role'; execute q; execute 'reset role'; return 'ok';
 exception when others then return sqlstate; end;
end $$;

insert into auth.users(id,email,encrypted_password) values
 ('a0000000-0000-0000-0000-000000000001','owner@x.com','h-o'),
 ('a0000000-0000-0000-0000-000000000002','owner2@x.com','h-o2'),
 ('d0000000-0000-0000-0000-000000000003','dallal@x.com','h-d'),
 ('c0000000-0000-0000-0000-000000000004','acc@x.com','h-c'),
 ('b0000000-0000-0000-0000-000000000005','bowner@x.com','h-b'),
 ('e0000000-0000-0000-0000-000000000006','outsider@x.com','h-e'),
 ('f0000000-0000-0000-0000-000000000007','platform@x.com','h-p');
insert into sub_codes(hash, hint, kind) values (code_hash('TJ-PREA-AAAA-AAAA'), 'AAAA', 'y1'), (code_hash('TJ-PREB-BBBB-BBBB'), 'BBBB', 'y1');
select t.run('قبل v70: منشأة أ', 'a0000000-0000-0000-0000-000000000001', $q$select create_org('أ','غيث','TJ-PREA-AAAA-AAAA')$q$);
select t.run('قبل v70: منشأة ب', 'b0000000-0000-0000-0000-000000000005', $q$select create_org('ب','بدر','TJ-PREB-BBBB-BBBB')$q$);
select id as oa from orgs where name = 'أ' \gset
select pg_sleep(0.01);
select t.run('قبل v70: مالك ثانٍ', 'a0000000-0000-0000-0000-000000000001', format($q$select add_member(%L,'owner2@x.com','owner','سعد')$q$, :'oa'));
select t.run('قبل v70: دلال', 'a0000000-0000-0000-0000-000000000001', format($q$select add_member(%L,'dallal@x.com','dallal','سالم')$q$, :'oa'));
select t.run('قبل v70: محاسب', 'a0000000-0000-0000-0000-000000000001', format($q$select add_member(%L,'acc@x.com','accountant','فهد')$q$, :'oa'));
