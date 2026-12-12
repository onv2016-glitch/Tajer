-- تجهيز اختبارات v69: يُشغَّل على قاعدة فيها schema + v67 + v68 **قبل** تطبيق patch v69
-- (منشأة «قديمة» موجودة قبل التحديث، يجب أن تأخذ اشتراكاً دائماً ولا تتأثر)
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

insert into auth.users(id,email) values
 ('a0000000-0000-0000-0000-000000000001','owner@x.com'),
 ('d0000000-0000-0000-0000-000000000002','dallal@x.com'),
 ('c0000000-0000-0000-0000-000000000003','acc@x.com'),
 ('b0000000-0000-0000-0000-000000000004','newowner@x.com'),
 ('e0000000-0000-0000-0000-000000000005','trial@x.com'),
 ('f0000000-0000-0000-0000-000000000006','platform@x.com'),
 ('90000000-0000-0000-0000-000000000007','late@x.com');

select t.run('قبل v69: منشأة قديمة', 'a0000000-0000-0000-0000-000000000001', $q$select create_org('القديمة','المالك')$q$);
select id as oa from orgs where name = 'القديمة' \gset
select t.run('قبل v69: الدلال', 'a0000000-0000-0000-0000-000000000001', format($q$select add_member(%L,'dallal@x.com','dallal','سالم')$q$, :'oa'));
select t.run('قبل v69: المحاسب', 'a0000000-0000-0000-0000-000000000001', format($q$select add_member(%L,'acc@x.com','accountant','فهد')$q$, :'oa'));
select t.run('قبل v69: فواتير قديمة', 'a0000000-0000-0000-0000-000000000001', format($q$insert into sales(org_id,app_id,rec) select %L, 'old'||g, jsonb_build_object('id',g,'inv',g,'d','2026-12-01','shop','ع','q',1,'s',1,'b',1) from generate_series(1,5) g$q$, :'oa'));
