-- تثبيت v78 من الصفر (schema → v67 … v74 → v78): القيود والدوال والصلاحيات وإنشاء منشأة بكود m6
create schema t;
create table t.res(n serial, name text, ok boolean, info text);
create function t.chk(nm text, ok boolean, info text default '') returns void language sql as $$ insert into t.res(name, ok, info) values (nm, coalesce(ok, false), info) $$;
create function t.st(u uuid, q text) returns text language plpgsql as $$
begin perform set_config('request.jwt.claim.sub', coalesce(u::text,''), false);
 begin execute 'set local role authenticated'; execute q; execute 'reset role'; return 'ok'; exception when others then return sqlstate; end; end $$;
select t.chk('من الصفر: قيدا الأنواع فيهما m6', (select count(*) from pg_constraint where conname in ('org_subs_kind_check','sub_codes_kind_check') and pg_get_constraintdef(oid) like '%m6%') = 2);
select t.chk('من الصفر: sub_iv(m6) = 6 شهور', sub_iv('m6') = interval '6 months');
insert into auth.users(id, email, encrypted_password) values ('a6000000-0000-0000-0000-000000000001', 'n@x.com', 'h');
insert into sub_codes(hash, hint, kind) values (code_hash('TJ-SIXM-6666-6666'), '6666', 'm6');
select t.chk('من الصفر: create_org بكود m6', t.st('a6000000-0000-0000-0000-000000000001', $q$select create_org('جديدة','نور','TJ-SIXM-6666-6666')$q$) = 'ok');
select t.chk('من الصفر: اشتراكها m6 لستة شهور', (select kind = 'm6' and abs(extract(epoch from (ends - (now() + interval '6 months')))) < 5 from org_subs));
select t.chk('من الصفر: anon بلا execute، و plt_make_codes لـ authenticated فقط', not exists (select 1 from pg_proc p where p.pronamespace = 'public'::regnamespace and has_function_privilege('anon', p.oid, 'execute'))
  and has_function_privilege('authenticated', 'plt_make_codes(text,integer,text)', 'execute') and not has_function_privilege('authenticated', 'sub_iv(text)', 'execute'));
