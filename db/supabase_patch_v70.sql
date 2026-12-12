-- =====================================================================
-- التاجر الحر — تحديث قاعدة البيانات للنسخة 70 (حسابات الموظفين والدعوات والمالك المؤسس)
-- المتطلب: supabase_schema.sql ← v67 ← v68 ← v69 ثم هذا الملف.
-- طريقة التشغيل: Supabase → SQL Editor → New query → الصق الملف كاملاً → Run
-- آمن لإعادة التشغيل.
--
-- يحتاج أيضاً نشر الدالة supabase/functions/tj-admin (انظر docs/EDGE_FUNCTION_v70.md):
-- إنشاء حساب الموظف بكلمة مرور مؤقتة وإعادة تعيينها يحتاج مفتاح الخدمة، وهو موجود فقط داخل بيئة Supabase.
--
-- ماذا يفعل:
--  · members: عمود founder (المالك المؤسس) + عمود perms (jsonb فارغ = صلاحيات الدور، للمرحلة v71).
--  · المؤسس يُعلَّم تلقائياً (أول عضو في المنشأة). للمنشآت الموجودة: أقدم مالك.
--  · حماية المؤسس من الخادم: لا يُحذف ولا يُخفَّض دوره، والمؤسس وحده يحذف مالكاً أو يخفّض دوره أو يعيد تعيين كلمة مروره.
--  · الإضافة دائماً بدعوة يقبلها المستخدم أو يرفضها (لا يُضاف أحد لمنشأة بدون قبوله).
--    الرسالة للمالك واحدة سواء كان الإيميل مسجلاً أو لا (لا يُكشف من هو مسجّل).
--  · كلمة المرور المؤقتة: الخادم يرفض أي كتابة من صاحبها حتى يغيّرها (رمز TJPWD)، ويتحقق أنها تغيّرت فعلاً.
--  · سجل التدقيق: إضافة/إزالة مستخدم، تغيير دور، دعوة، قبول/رفض/إلغاء دعوة، إعادة تعيين وتغيير كلمة المرور
--    — يكتبها الخادم وحده، والعضو لا يستطيع إضافة سطر يدوي إلا «other» أو «export».
--  · لا يغيّر أي عملية أو رقم أو اشتراك.
-- =====================================================================

-- ---------- 1) أعمدة members ----------
alter table members add column if not exists founder boolean not null default false;
alter table members add column if not exists perms jsonb;   -- v71: null = صلاحيات الدور الافتتاحية

-- المؤسس للمنشآت الموجودة: أقدم مالك (مرة واحدة فقط لكل منشأة)
update members m set founder = true
 where m.role = 'owner'
   and not exists (select 1 from members f where f.org_id = m.org_id and f.founder)
   and m.user_id = (select x.user_id from members x where x.org_id = m.org_id and x.role = 'owner'
                    order by x.created_at, x.user_id limit 1);
create unique index if not exists members_one_founder on members (org_id) where founder;

-- ---------- 2) جداول جديدة (لا صلاحية مباشرة لأي مستخدم) ----------
create table if not exists invites (                -- دعوات الانضمام لمنشأة
  id bigint generated always as identity primary key,
  org_id uuid not null references orgs(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  role app_role not null,
  display_name text,
  invited_by uuid,
  created_at timestamptz not null default now(),
  status text not null default 'pending' check (status in ('pending', 'accepted', 'rejected', 'cancelled')),
  decided_at timestamptz
);
create unique index if not exists invites_one_pending on invites (org_id, user_id) where status = 'pending';
create index if not exists invites_user on invites (user_id) where status = 'pending';

create table if not exists pw_temp (                -- كلمات مرور مؤقتة لم تُغيَّر بعد
  user_id uuid primary key references auth.users(id) on delete cascade,
  org_id uuid references orgs(id) on delete set null,   -- المنشأة التي عيّنتها
  set_by uuid,
  set_at timestamptz not null default now(),
  pw_hash text                                          -- بصمة كلمة المرور وقت التعيين (للتحقق أنها تغيّرت)
);

alter table invites enable row level security;
alter table pw_temp enable row level security;
revoke all on invites, pw_temp from public, anon, authenticated;

-- ---------- 3) دوال داخلية (لا execute لأي مستخدم) ----------
create or replace function rn_ar(r text) returns text language sql immutable as
$$ select case r when 'owner' then 'مالك' when 'dallal' then 'موظف' when 'accountant' then 'محاسب' else coalesce(r, '') end $$;

-- هل على المستخدم الحالي كلمة مرور مؤقتة لم يغيّرها؟
create or replace function pw_is_temp() returns boolean
language sql stable security definer set search_path = public as
$$ select auth.uid() is not null and exists (select 1 from pw_temp where user_id = auth.uid()) $$;

create or replace function pw_block() returns void language plpgsql security definer set search_path = public as $$
begin
  if pw_is_temp() then raise exception 'غيّر كلمة المرور المؤقتة أولاً' using errcode = 'TJPWD'; end if;
end $$;

-- للدوال التي يستدعيها الخادم (Edge Function) بمفتاح الخدمة نيابةً عن المستخدم:
-- ترفض أي جلسة مستخدم، ثم تجعل auth.uid() = المستخدم المتصل حتى تعمل كل الفحوص والسجل باسمه
create or replace function staff_as(caller uuid) returns void language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is not null then raise exception 'للخادم فقط' using errcode = '42501'; end if;
  if caller is null or not exists (select 1 from auth.users where id = caller) then
    raise exception 'مستخدم غير معروف' using errcode = '42501';
  end if;
  perform set_config('request.jwt.claim.sub', caller::text, true);
end $$;

create or replace function staff_owner(o uuid) returns void language plpgsql security definer set search_path = public as $$
begin
  if my_role(o) is distinct from 'owner' then raise exception 'للمالك فقط' using errcode = '42501'; end if;
  perform pw_block();
end $$;

-- دعوة (أو تحديث دعوة معلّقة) + سطر في سجل التدقيق
create or replace function invite_upsert(o uuid, u uuid, r app_role, who text) returns void
language plpgsql security definer set search_path = public as $$
declare e text;
begin
  update invites set role = r, display_name = nullif(btrim(coalesce(who, '')), ''), invited_by = auth.uid(), created_at = now()
   where org_id = o and user_id = u and status = 'pending';
  if not found then
    insert into invites(org_id, user_id, role, display_name, invited_by) values (o, u, r, nullif(btrim(coalesce(who, '')), ''), auth.uid());
  end if;
  select email into e from auth.users where id = u;
  insert into audit_log(org_id, tbl, ref, action, note)
  values (o, 'members', u::text, 'inv_send', coalesce(nullif(btrim(coalesce(who, '')), ''), '—') || ' · ' || coalesce(e, '') || ' · ' || rn_ar(r::text));
end $$;

-- هل يجوز للمتصل (مالك المنشأة o) إعادة تعيين كلمة مرور u؟
-- ترجع 'member' (عضو)، أو 'inv' (حساب أنشأته المنشأة ودعوته معلّقة ولم يُستخدم بعد)، أو 'skip' (دعوة معلّقة لحساب
-- مسجّل من قبل: لا يُغيَّر شيء، والرد للمالك نفسه مثل 'inv' حتى لا يُكشف من هو مسجّل)
drop function if exists staff_reset_ok(uuid, uuid);
create function staff_reset_ok(o uuid, u uuid) returns text language plpgsql security definer set search_path = public as $$
declare m members; fnd boolean; k text := 'member';
begin
  if u is null or u = auth.uid() then raise exception 'لتغيير كلمة مرورك استخدم «تغيير كلمة المرور»'; end if;
  if exists (select 1 from platform_admins where user_id = u) then raise exception 'غير مسموح' using errcode = '42501'; end if;
  select * into m from members where org_id = o and user_id = u;
  if found then
    select coalesce(bool_or(founder), false) into fnd from members where org_id = o and user_id = auth.uid();
    if m.founder then raise exception 'لا يمكن إعادة تعيين كلمة مرور المالك المؤسس' using errcode = '42501'; end if;
    if m.role = 'owner' and not fnd then raise exception 'المؤسس وحده يعيد تعيين كلمة مرور مالك' using errcode = '42501'; end if;
  elsif not exists (select 1 from invites where org_id = o and user_id = u and status = 'pending') then
    raise exception 'المستخدم ليس عضواً في منشأتك' using errcode = '42501';
  elsif exists (select 1 from pw_temp where user_id = u and org_id = o)
        and not exists (select 1 from members where user_id = u) then
    k := 'inv';    -- حساب أنشأته هذه المنشأة ولم يُستخدم بعد
  else
    return 'skip'; -- مسجّل من قبل (أو غيّر كلمة مروره): لا يُمس
  end if;
  if exists (select 1 from members where user_id = u and org_id <> o) then
    raise exception 'هذا المستخدم عضو في منشأة أخرى، يغيّر كلمة مروره بنفسه' using errcode = '42501';
  end if;
  return k;
end $$;

-- ---------- 4) المشغّلات ----------
-- حماية الأعضاء والمؤسس (الفرض من الخادم)
create or replace function guard_members() returns trigger language plpgsql security definer set search_path = public as $$
declare me uuid := auth.uid(); fnd boolean;
begin
  if tg_op = 'INSERT' then
    -- أول عضو في المنشأة = المؤسس، ولا مؤسس غيره
    if not exists (select 1 from members where org_id = new.org_id) then
      new.founder := (new.role = 'owner');
    elsif new.founder then
      raise exception 'لا يمكن تعيين مؤسس ثانٍ' using errcode = '42501';
    end if;
    if me is not null and exists (select 1 from pw_temp where user_id = me) then
      raise exception 'غيّر كلمة المرور المؤقتة أولاً' using errcode = 'TJPWD';
    end if;
    return new;
  end if;
  if me is null then return case when tg_op = 'DELETE' then old else new end; end if;   -- SQL Editor / حذف منشأة أو حساب
  if exists (select 1 from pw_temp where user_id = me) then
    raise exception 'غيّر كلمة المرور المؤقتة أولاً' using errcode = 'TJPWD';
  end if;
  select coalesce(bool_or(founder), false) into fnd from members where org_id = old.org_id and user_id = me;
  if tg_op = 'DELETE' then
    if old.founder then raise exception 'لا يمكن إزالة المالك المؤسس' using errcode = '42501'; end if;
    if old.role = 'owner' and not fnd then raise exception 'المؤسس وحده يزيل مالكاً' using errcode = '42501'; end if;
    return old;
  end if;
  if new.founder is distinct from old.founder or new.user_id <> old.user_id or new.org_id <> old.org_id then
    raise exception 'غير مسموح' using errcode = '42501';
  end if;
  if old.role = 'owner' and new.role <> 'owner' then
    if old.founder then raise exception 'لا يمكن تغيير دور المالك المؤسس' using errcode = '42501'; end if;
    if not fnd then raise exception 'المؤسس وحده يغيّر دور مالك' using errcode = '42501'; end if;
  end if;
  return new;
end $$;
drop trigger if exists guard_members on members;
create trigger guard_members before insert or update or delete on members for each row execute function guard_members();

-- سجل تدقيق الأعضاء (يكتبه الخادم وحده، باسم من فعل)
create or replace function audit_members() returns trigger language plpgsql security definer set search_path = public as $$
declare e text;
begin
  if tg_op = 'INSERT' then
    select email into e from auth.users where id = new.user_id;
    insert into audit_log(org_id, tbl, ref, action, note)
    values (new.org_id, 'members', new.user_id::text, 'mem_add', coalesce(new.display_name, '—') || ' · ' || coalesce(e, '') || ' · ' || rn_ar(new.role::text));
  elsif tg_op = 'DELETE' then
    if not exists (select 1 from orgs where id = old.org_id) then return null; end if;   -- حذف المنشأة كاملة
    select email into e from auth.users where id = old.user_id;
    insert into audit_log(org_id, tbl, ref, action, note)
    values (old.org_id, 'members', old.user_id::text, 'mem_del', coalesce(old.display_name, '—') || ' · ' || coalesce(e, '') || ' · ' || rn_ar(old.role::text));
  elsif new.role is distinct from old.role or new.display_name is distinct from old.display_name then
    insert into audit_log(org_id, tbl, ref, action, note)
    values (new.org_id, 'members', new.user_id::text, 'mem_role', coalesce(new.display_name, '—') || ' · '
            || case when new.role is distinct from old.role then rn_ar(old.role::text) || ' ← ' || rn_ar(new.role::text)
                    else 'تغيير الاسم من ' || coalesce(old.display_name, '—') end);
  end if;
  return null;
end $$;
drop trigger if exists audit_members on members;
create trigger audit_members after insert or update or delete on members for each row execute function audit_members();

-- كلمة مرور مؤقتة لم تُغيَّر = لا كتابة في بيانات المنشأة
create or replace function enforce_pw() returns trigger language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is not null and exists (select 1 from pw_temp where user_id = auth.uid()) then
    raise exception 'غيّر كلمة المرور المؤقتة أولاً' using errcode = 'TJPWD';
  end if;
  return case when tg_op = 'DELETE' then old else new end;
end $$;

do $$
declare t text;
begin
  foreach t in array array['sales','stock','vouchers','expenses','damages','journals',
                           'opening_bals','box_transfers','box_deposits','box_counts',
                           'parties','pins','org_settings','drafts']
  loop
    execute format('drop trigger if exists a1_pw on %I', t);
    execute format('create trigger a1_pw before insert or update or delete on %I for each row execute function enforce_pw()', t);
  end loop;
end $$;

-- سجل التدقيق: العضو يضيف سطراً يدوياً من نوع «other» أو «export» فقط (كل الأنواع الأخرى يكتبها الخادم)
drop policy if exists audit_ins on audit_log;
create policy audit_ins on audit_log for insert to authenticated
  with check (my_role(org_id) is not null and action in ('other', 'export'));

-- ---------- 5) دوال يستدعيها التطبيق (authenticated) ----------
-- منشآتي (لشاشة «أي منشأة تفتح؟»)
create or replace function my_orgs() returns table(org_id uuid, name text, role app_role, display_name text, founder boolean)
language sql stable security definer set search_path = public as
$$ select m.org_id, o.name, m.role, m.display_name, m.founder
     from members m join orgs o on o.id = m.org_id
    where m.user_id = auth.uid() order by m.created_at, o.name $$;

-- دعواتي المعلّقة
create or replace function my_invites() returns table(id bigint, org_name text, role app_role, display_name text, inviter text, created_at timestamptz)
language sql stable security definer set search_path = public as
$$ select i.id, o.name, i.role, i.display_name, coalesce(im.display_name, ''), i.created_at
     from invites i join orgs o on o.id = i.org_id
     left join members im on im.org_id = i.org_id and im.user_id = i.invited_by
    where i.user_id = auth.uid() and i.status = 'pending' order by i.id $$;

-- قبول أو رفض دعوة (من المدعو نفسه فقط)
create or replace function answer_invite(i bigint, ok boolean) returns void
language plpgsql security definer set search_path = public as $$
declare v invites; e text;
begin
  if auth.uid() is null then raise exception 'سجّل الدخول أولاً' using errcode = '42501'; end if;
  select * into v from invites where id = i for update;
  if not found or v.user_id <> auth.uid() or v.status <> 'pending' then
    raise exception 'الدعوة غير موجودة أو انتهت' using errcode = '42501';   -- نفس الرسالة دائماً
  end if;
  perform pw_block();
  select email into e from auth.users where id = auth.uid();
  if ok then
    insert into members(org_id, user_id, role, display_name) values (v.org_id, v.user_id, v.role, v.display_name)
    on conflict (org_id, user_id) do nothing;
    update invites set status = 'accepted', decided_at = now() where id = i;
    insert into audit_log(org_id, tbl, ref, action, note)
    values (v.org_id, 'members', v.user_id::text, 'inv_accept', coalesce(v.display_name, '—') || ' · ' || coalesce(e, '') || ' · ' || rn_ar(v.role::text));
  else
    update invites set status = 'rejected', decided_at = now() where id = i;
    insert into audit_log(org_id, tbl, ref, action, note)
    values (v.org_id, 'members', v.user_id::text, 'inv_reject', coalesce(v.display_name, '—') || ' · ' || coalesce(e, ''));
  end if;
end $$;

-- الدعوات المعلّقة في منشأتي (للمالك) — تظهر كلها «بانتظار القبول» سواء كان الحساب جديداً أو قديماً
drop function if exists list_invites(uuid);
create function list_invites(o uuid) returns table(id bigint, user_id uuid, email text, role app_role, display_name text, created_at timestamptz)
language plpgsql stable security definer set search_path = public as $$
begin
  if my_role(o) is distinct from 'owner' then raise exception 'للمالك فقط' using errcode = '42501'; end if;
  return query select i.id, i.user_id, u.email::text, i.role, i.display_name, i.created_at
    from invites i join auth.users u on u.id = i.user_id
   where i.org_id = o and i.status = 'pending' order by i.id;
end $$;

create or replace function cancel_invite(o uuid, i bigint) returns void
language plpgsql security definer set search_path = public as $$
declare v invites; e text;
begin
  if my_role(o) is distinct from 'owner' then raise exception 'للمالك فقط' using errcode = '42501'; end if;
  perform pw_block();
  update invites set status = 'cancelled', decided_at = now() where id = i and org_id = o and status = 'pending' returning * into v;
  if not found then raise exception 'الدعوة غير موجودة أو انتهت'; end if;
  select email into e from auth.users where id = v.user_id;
  insert into audit_log(org_id, tbl, ref, action, note)
  values (o, 'members', v.user_id::text, 'inv_cancel', coalesce(v.display_name, '—') || ' · ' || coalesce(e, ''));
end $$;

-- تغيير دور عضو (حماية المؤسس في المشغّل)
create or replace function set_member_role(o uuid, u uuid, r app_role) returns void
language plpgsql security definer set search_path = public as $$
begin
  if my_role(o) is distinct from 'owner' then raise exception 'للمالك فقط' using errcode = '42501'; end if;
  perform pw_block();
  update members set role = r where org_id = o and user_id = u;
  if not found then raise exception 'ليس عضواً في المنشأة'; end if;
end $$;

-- الإضافة القديمة بالإيميل (تطبيقات v67–v69): لا تكشف هل الإيميل مسجّل، وتحوّل الإضافة لدعوة
create or replace function add_member(o uuid, em text, r app_role, who text default null) returns void
language plpgsql security definer set search_path = public as $$
declare u uuid;
begin
  if my_role(o) is distinct from 'owner' then raise exception 'للمالك فقط' using errcode = '42501'; end if;
  perform pw_block();
  select id into u from auth.users where lower(email) = lower(btrim(em));
  if u is null then return; end if;                       -- نفس النتيجة للمسجّل وغير المسجّل
  if exists (select 1 from members where org_id = o and user_id = u) then
    update members set role = r, display_name = coalesce(nullif(btrim(coalesce(who, '')), ''), display_name)
     where org_id = o and user_id = u;                    -- تغيير دور عضو موجود (حماية المؤسس في المشغّل)
    return;
  end if;
  perform invite_upsert(o, u, r, who);                    -- لا إضافة مباشرة: دعوة يقبلها أو يرفضها
end $$;

create or replace function remove_member(o uuid, u uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  if my_role(o) is distinct from 'owner' then raise exception 'للمالك فقط' using errcode = '42501'; end if;
  perform pw_block();
  delete from members where org_id = o and user_id = u;   -- حماية المؤسس في المشغّل
end $$;

drop function if exists list_members(uuid);
create function list_members(o uuid)
returns table(user_id uuid, email text, role app_role, display_name text, founder boolean)
language plpgsql stable security definer set search_path = public as $$
begin
  if my_role(o) is distinct from 'owner' then raise exception 'للمالك فقط' using errcode = '42501'; end if;
  return query
    select m.user_id, u.email::text, m.role, m.display_name, m.founder
    from members m join auth.users u on u.id = m.user_id
    where m.org_id = o order by m.created_at;
end $$;

create or replace function my_pw_temp() returns boolean
language sql stable security definer set search_path = public as
$$ select auth.uid() is not null and exists (select 1 from pw_temp where user_id = auth.uid()) $$;

-- بعد أن يغيّر المستخدم كلمة مروره (من Supabase Auth): يُزال القيد إذا تغيّرت فعلاً
create or replace function pw_changed() returns void
language plpgsql security definer set search_path = public as $$
declare p pw_temp; h text;
begin
  if auth.uid() is null then raise exception 'سجّل الدخول أولاً' using errcode = '42501'; end if;
  select * into p from pw_temp where user_id = auth.uid() for update;
  if not found then return; end if;
  select encrypted_password into h from auth.users where id = auth.uid();
  if h is not distinct from p.pw_hash then raise exception 'لم تتغير كلمة المرور بعد' using errcode = 'TJPWD'; end if;
  delete from pw_temp where user_id = auth.uid();
  insert into audit_log(org_id, tbl, ref, action, note)
  select m.org_id, 'members', auth.uid()::text, 'pwchange', 'غيّر كلمة المرور المؤقتة' from members m where m.user_id = auth.uid();
end $$;

-- ---------- 6) دوال الخادم (Edge Function بمفتاح الخدمة فقط — لا execute لأي مستخدم) ----------
-- إضافة: ترجع 'create' (حساب جديد ينشئه الخادم) أو 'ok' (أُرسلت دعوة) أو 'member' (عضو بالفعل).
-- الدالة على الخادم ترجع للمالك نفس الرسالة في 'create' و 'ok'.
create or replace function staff_add(caller uuid, o uuid, em text, r app_role, who text) returns text
language plpgsql security definer set search_path = public as $$
declare u uuid; e text := lower(btrim(coalesce(em, '')));
begin
  perform staff_as(caller);
  perform staff_owner(o);
  if e !~ '^[^@[:space:]]+@[^@[:space:]]+\.[^@[:space:]]+$' then raise exception 'الإيميل غير صحيح'; end if;
  if nullif(btrim(coalesce(who, '')), '') is null then raise exception 'اكتب الاسم'; end if;
  select id into u from auth.users where lower(email) = e;
  if u is null then return 'create'; end if;
  if exists (select 1 from members where org_id = o and user_id = u) then return 'member'; end if;
  perform invite_upsert(o, u, r, who);
  return 'ok';
end $$;

-- بعد إنشاء الحساب الجديد في Supabase Auth: كلمة مرور مؤقتة + دعوة
create or replace function staff_created(caller uuid, o uuid, u uuid, r app_role, who text) returns text
language plpgsql security definer set search_path = public as $$
begin
  perform staff_as(caller);
  perform staff_owner(o);
  if not exists (select 1 from auth.users where id = u) then raise exception 'الحساب غير موجود'; end if;
  if exists (select 1 from members where user_id = u) or exists (select 1 from invites where user_id = u) then
    raise exception 'الحساب ليس جديداً' using errcode = '42501';
  end if;
  insert into pw_temp(user_id, org_id, set_by, pw_hash)
    select u, o, caller, encrypted_password from auth.users where id = u
  on conflict (user_id) do update set org_id = excluded.org_id, set_by = excluded.set_by, set_at = now(), pw_hash = excluded.pw_hash;
  perform invite_upsert(o, u, r, who);
  return 'ok';
end $$;

create or replace function staff_reset_check(caller uuid, o uuid, u uuid) returns text
language plpgsql security definer set search_path = public as $$
begin
  perform staff_as(caller);
  perform staff_owner(o);
  return staff_reset_ok(o, u);
end $$;

-- بعد تعيين كلمة المرور المؤقتة في Supabase Auth
create or replace function staff_reset_done(caller uuid, o uuid, u uuid) returns text
language plpgsql security definer set search_path = public as $$
declare nm text; e text;
begin
  perform staff_as(caller);
  perform staff_owner(o);
  if staff_reset_ok(o, u) = 'skip' then raise exception 'لا يمكن تعيين كلمة مرور لهذا الحساب' using errcode = '42501'; end if;
  insert into pw_temp(user_id, org_id, set_by, pw_hash)
    select u, o, caller, encrypted_password from auth.users where id = u
  on conflict (user_id) do update set org_id = excluded.org_id, set_by = excluded.set_by, set_at = now(), pw_hash = excluded.pw_hash;
  select coalesce(m.display_name, i.display_name), au.email into nm, e
    from auth.users au left join members m on m.org_id = o and m.user_id = au.id
    left join invites i on i.org_id = o and i.user_id = au.id and i.status = 'pending'
   where au.id = u;
  insert into audit_log(org_id, tbl, ref, action, note)
  values (o, 'members', u::text, 'pwreset', coalesce(nm, '—') || ' · ' || coalesce(e, ''));
  return 'ok';
end $$;

-- ---------- 7) الامتيازات ----------
-- Supabase يعطي anon و authenticated صلاحية execute تلقائياً على كل دالة جديدة: نسحبها ثم نمنح المقصود فقط
revoke execute on function rn_ar(text), pw_is_temp(), pw_block(), staff_as(uuid), staff_owner(uuid),
  invite_upsert(uuid, uuid, app_role, text), staff_reset_ok(uuid, uuid), guard_members(), audit_members(), enforce_pw(),
  my_orgs(), my_invites(), answer_invite(bigint, boolean), list_invites(uuid), cancel_invite(uuid, bigint),
  set_member_role(uuid, uuid, app_role), add_member(uuid, text, app_role, text), remove_member(uuid, uuid),
  list_members(uuid), my_pw_temp(), pw_changed(),
  staff_add(uuid, uuid, text, app_role, text), staff_created(uuid, uuid, uuid, app_role, text),
  staff_reset_check(uuid, uuid, uuid), staff_reset_done(uuid, uuid, uuid)
  from public, anon, authenticated;
-- ما يستدعيه التطبيق مباشرة (كلها تفحص الدور أو المستخدم بنفسها)
grant execute on function my_orgs(), my_invites(), answer_invite(bigint, boolean), list_invites(uuid),
  cancel_invite(uuid, bigint), set_member_role(uuid, uuid, app_role), add_member(uuid, text, app_role, text),
  remove_member(uuid, uuid), list_members(uuid), my_pw_temp(), pw_changed()
  to authenticated;
-- ما تستدعيه الدالة على الخادم (tj-admin) بمفتاح الخدمة فقط
grant execute on function staff_add(uuid, uuid, text, app_role, text), staff_created(uuid, uuid, uuid, app_role, text),
  staff_reset_check(uuid, uuid, uuid), staff_reset_done(uuid, uuid, uuid)
  to service_role;
