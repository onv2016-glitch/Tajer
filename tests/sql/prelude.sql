do $$ begin create role anon nologin; exception when duplicate_object then null; end $$; do $$ begin create role authenticated nologin; exception when duplicate_object then null; end $$;
create schema auth;
create table auth.users(id uuid primary key default gen_random_uuid(), email text);
create function auth.uid() returns uuid language sql stable as $$ select nullif(current_setting('request.jwt.claim.sub',true),'')::uuid $$;
grant usage on schema public to anon, authenticated;
grant usage on schema auth to authenticated;
-- محاكاة سلوك Supabase: كل جدول/تسلسل/دالة جديدة في public تأخذ صلاحيات anon و authenticated تلقائياً
-- (لذلك يجب على كل patch أن يسحب صراحةً ما لا يلزم)
alter default privileges in schema public grant all on tables to anon, authenticated;
alter default privileges in schema public grant all on sequences to anon, authenticated;
alter default privileges in schema public grant execute on functions to anon, authenticated;
