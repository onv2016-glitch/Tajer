-- =====================================================================
-- التاجر الحر — تحديث قاعدة البيانات للنسخة 69 (الاشتراكات بالأكواد)
-- المتطلب: supabase_schema.sql ثم supabase_patch_v67.sql ثم supabase_patch_v68.sql.
-- طريقة التشغيل: Supabase → SQL Editor → New query → الصق الملف كاملاً → Run
-- آمن لإعادة التشغيل (يمكن تشغيله أكثر من مرة).
--
-- بعد التشغيل لأول مرة فقط: اجعل نفسك مدير المنصة بسطر واحد في SQL Editor (بإيميل حسابك في التطبيق):
--     select platform_grant('إيميلك@example.com');
-- (هذه الدالة لا يستطيع أي مستخدم استدعاءها من التطبيق، فقط من SQL Editor.)
--
-- ماذا يفعل:
--  · كل منشأة موجودة وقت أول تشغيل لهذا الملف تأخذ اشتراكاً «دائماً» (منشأتك الحالية مفتوحة دائماً).
--  · المنشآت الجديدة لا تُنشأ إلا بكود اشتراك: تجريبي 7 أيام / 3 شهور / سنة.
--  · عند انتهاء الاشتراك: الخادم يرفض أي إضافة أو تعديل (قراءة وتصدير فقط). لا يُحذف شيء.
--  · المالك يجدّد بكود جديد، ومدير المنصة يمدّد أو يجعلها دائمة من لوحة المنصة.
--  · لا يغيّر أي فاتورة أو سند أو رقم موجود.
-- =====================================================================

-- ---------- الجداول ----------
create table if not exists platform_admins (       -- مدير(و) المنصة
  user_id uuid primary key references auth.users(id) on delete cascade,
  created_at timestamptz not null default now()
);

create table if not exists platform_meta (k text primary key, v text not null);

create table if not exists org_subs (               -- اشتراك كل منشأة
  org_id uuid primary key references orgs(id) on delete cascade,
  kind text not null check (kind in ('lifetime', 'trial', 'm3', 'y1', 'custom')),
  starts timestamptz not null default now(),
  ends timestamptz,                                  -- null = دائم
  updated_by uuid,
  updated_at timestamptz not null default now(),
  check ((kind = 'lifetime') = (ends is null))
);

create table if not exists sub_codes (              -- أكواد الاشتراك (يُحفظ هاش الكود فقط وآخر 4 أحرف)
  id bigint generated always as identity primary key,
  hash text not null unique,
  hint text not null,
  kind text not null check (kind in ('trial', 'm3', 'y1')),
  note text,
  created_by uuid,
  created_at timestamptz not null default now(),
  used_by uuid,
  used_org uuid references orgs(id) on delete set null,
  used_at timestamptz,
  revoked_at timestamptz
);

create table if not exists sub_log (                -- تاريخ كل تفعيل وتجديد وتعديل
  id bigint generated always as identity primary key,
  org_id uuid references orgs(id) on delete cascade,
  at timestamptz not null default now(),
  by_user uuid,
  action text not null,
  kind text,
  old_ends timestamptz,
  new_ends timestamptz,
  code_id bigint,
  note text
);

alter table platform_admins enable row level security;
alter table platform_meta   enable row level security;
alter table org_subs        enable row level security;
alter table sub_codes       enable row level security;
alter table sub_log         enable row level security;
-- لا قراءة ولا كتابة مباشرة لأي مستخدم: كل شيء عبر الدوال أدناه
revoke all on platform_admins, platform_meta, org_subs, sub_codes, sub_log from public, anon, authenticated;

-- ---------- المنشآت الحالية: اشتراك دائم ----------
insert into platform_meta(k, v) values ('v69_installed_at', now()::text) on conflict (k) do nothing;
insert into org_subs(org_id, kind, starts, ends)
  select o.id, 'lifetime', o.created_at, null from orgs o
  where o.created_at <= (select v::timestamptz from platform_meta where k = 'v69_installed_at')
on conflict (org_id) do nothing;

-- ---------- دوال داخلية (لا execute لأي مستخدم) ----------
create or replace function sub_iv(k text) returns interval
language sql immutable as
$$ select case k when 'trial' then interval '7 days' when 'm3' then interval '3 months' when 'y1' then interval '1 year' end $$;

-- توحيد الكود المُدخل: أرقام عربية → لاتينية، حذف الشرطات والمسافات، أحرف كبيرة
create or replace function code_norm(c text) returns text
language sql immutable as
$$ select upper(regexp_replace(translate(coalesce(c, ''), '٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹', '01234567890123456789'), '[^A-Za-z0-9]', '', 'g')) $$;

create or replace function code_hash(c text) returns text
language sql immutable as
$$ select encode(sha256(convert_to(code_norm(c), 'UTF8')), 'hex') $$;

-- هل اشتراك المنشأة ساري؟ (لا صف = غير ساري)
create or replace function org_active(o uuid) returns boolean
language sql stable security definer set search_path = public as
$$ select exists (select 1 from org_subs s where s.org_id = o and (s.ends is null or s.ends > now())) $$;

-- كود عشوائي: TJ-XXXX-XXXX-XXXX (بدون أحرف ملتبسة مثل O/0 و I/1)
create or replace function new_code_text() returns text
language plpgsql volatile as $$
declare a text := 'ABCDEFGHJKMNPQRSTUVWXYZ23456789'; b bytea := uuid_send(gen_random_uuid()) || uuid_send(gen_random_uuid());
        s text := ''; i int; idx int[] := array[0,1,2,3,4,5,9,10,11,12,13,14,16,17,18,19,20,21];
begin
  -- البايتات 6 و 7 و 8 و 15 من كل uuid فيها بتات ثابتة (الإصدار/النوع) فنتجنبها
  for i in 1 .. 12 loop
    s := s || substr(a, (get_byte(b, idx[i]) % length(a)) + 1, 1);
  end loop;
  return 'TJ-' || substr(s, 1, 4) || '-' || substr(s, 5, 4) || '-' || substr(s, 9, 4);
end $$;

-- تسجيل حدث اشتراك (في سجل المنصة وفي سجل تدقيق المنشأة)
create or replace function sub_note(o uuid, act text, k text, oe timestamptz, ne timestamptz, cid bigint, nt text) returns void
language plpgsql security definer set search_path = public as $$
begin
  insert into sub_log(org_id, by_user, action, kind, old_ends, new_ends, code_id, note) values (o, auth.uid(), act, k, oe, ne, cid, nt);
  insert into audit_log(org_id, tbl, ref, action, note)
  values (o, 'subscription', k, 'sub',
          case act when 'create' then 'تفعيل اشتراك' when 'redeem' then 'تجديد بكود' else 'تعديل من إدارة المنصة' end
          || ' · ' || case k when 'trial' then 'تجريبي 7 أيام' when 'm3' then '3 شهور' when 'y1' then 'سنة' when 'lifetime' then 'دائم' else 'مخصص' end
          || case when ne is null then '' else ' · حتى ' || to_char(ne at time zone 'Asia/Riyadh', 'YYYY-MM-DD') end);
end $$;

-- ---------- الفرض من الخادم: منشأة منتهية الاشتراك = قراءة فقط ----------
create or replace function enforce_sub() returns trigger
language plpgsql security definer set search_path = public as $$
declare o uuid;
begin
  o := case when tg_op = 'DELETE' then old.org_id else new.org_id end;
  if not org_active(o) then
    raise exception 'انتهى اشتراك المنشأة: البرنامج للعرض والتصدير فقط حتى التجديد' using errcode = 'TJEXP';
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
    execute format('drop trigger if exists a0_sub on %I', t);
    execute format('create trigger a0_sub before insert or update or delete on %I for each row execute function enforce_sub()', t);
  end loop;
end $$;

-- ---------- دوال يستدعيها التطبيق ----------
-- هل أنا مدير المنصة؟ (ترجع حالة المستخدم نفسه فقط)
create or replace function is_platform_admin() returns boolean
language sql stable security definer set search_path = public as
$$ select auth.uid() is not null and exists (select 1 from platform_admins where user_id = auth.uid()) $$;

-- حالة اشتراك منشأتي (لأي عضو فيها)
create or replace function my_sub(o uuid) returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare s org_subs;
begin
  if my_role(o) is null then raise exception 'غير مسموح' using errcode = '42501'; end if;
  select * into s from org_subs where org_id = o;
  if not found then return jsonb_build_object('kind', null, 'active', false, 'now', now()); end if;
  return jsonb_build_object('kind', s.kind, 'starts', s.starts, 'ends', s.ends, 'now', now(),
    'active', s.ends is null or s.ends > now(),
    'days', case when s.ends is null then null else ceil(extract(epoch from (s.ends - now())) / 86400) end);
end $$;

-- إنشاء منشأة جديدة: لا تتم إلا بكود اشتراك صالح غير مستخدم
drop function if exists create_org(text, text);
create or replace function create_org(nm text, who text default null, code text default null) returns uuid
language plpgsql security definer set search_path = public as $$
declare o uuid; c sub_codes; e timestamptz;
begin
  if auth.uid() is null then raise exception 'سجّل الدخول أولاً'; end if;
  if exists (select 1 from members where user_id = auth.uid() and role = 'owner') then
    raise exception 'لديك منشأة بالفعل';
  end if;
  if nm is null or btrim(nm) = '' then raise exception 'اكتب اسم المنشأة'; end if;
  if code_norm(code) = '' then raise exception 'أدخل كود الاشتراك' using errcode = 'TJCOD'; end if;
  select * into c from sub_codes where hash = code_hash(code) for update;
  if not found or c.used_at is not null or c.revoked_at is not null then
    raise exception 'كود الاشتراك غير صالح أو مستخدم من قبل' using errcode = 'TJCOD';
  end if;
  insert into orgs(name) values (btrim(nm)) returning id into o;
  insert into members(org_id, user_id, role, display_name) values (o, auth.uid(), 'owner', who);
  e := now() + sub_iv(c.kind);
  insert into org_subs(org_id, kind, starts, ends, updated_by) values (o, c.kind, now(), e, auth.uid());
  insert into org_settings(org_id) values (o);
  update sub_codes set used_by = auth.uid(), used_org = o, used_at = now() where id = c.id;
  perform sub_note(o, 'create', c.kind, null, e, c.id, null);
  return o;
end $$;

-- تجديد اشتراك منشأتي بكود (المالك فقط). الكود التجريبي للتسجيل الجديد فقط.
create or replace function redeem_code(o uuid, code text) returns jsonb
language plpgsql security definer set search_path = public as $$
declare c sub_codes; s org_subs; e timestamptz;
begin
  if my_role(o) is distinct from 'owner' then raise exception 'للمالك فقط' using errcode = '42501'; end if;
  if code_norm(code) = '' then raise exception 'أدخل كود الاشتراك' using errcode = 'TJCOD'; end if;
  select * into s from org_subs where org_id = o for update;
  if found and s.kind = 'lifetime' then raise exception 'اشتراك منشأتك دائم ولا يحتاج كوداً' using errcode = 'TJCOD'; end if;
  select * into c from sub_codes where hash = code_hash(code) for update;
  if not found or c.used_at is not null or c.revoked_at is not null then
    raise exception 'كود الاشتراك غير صالح أو مستخدم من قبل' using errcode = 'TJCOD';
  end if;
  if c.kind = 'trial' then raise exception 'الكود التجريبي لتسجيل منشأة جديدة فقط' using errcode = 'TJCOD'; end if;
  e := greatest(coalesce(s.ends, now()), now()) + sub_iv(c.kind);
  insert into org_subs(org_id, kind, starts, ends, updated_by, updated_at) values (o, c.kind, now(), e, auth.uid(), now())
  on conflict (org_id) do update set kind = excluded.kind, ends = excluded.ends, updated_by = excluded.updated_by, updated_at = now();
  update sub_codes set used_by = auth.uid(), used_org = o, used_at = now() where id = c.id;
  perform sub_note(o, 'redeem', c.kind, s.ends, e, c.id, null);
  return my_sub(o);
end $$;

-- ---------- لوحة المنصة (لمدير المنصة فقط) ----------
create or replace function plt_make_codes(kind text, n int default 1, note text default null) returns jsonb
language plpgsql security definer set search_path = public as $$
declare out jsonb := '[]'::jsonb; c text; i int := 0; tries int := 0;
begin
  if not is_platform_admin() then raise exception 'لمدير المنصة فقط' using errcode = '42501'; end if;
  if kind not in ('trial', 'm3', 'y1') then raise exception 'نوع غير معروف'; end if;
  if n is null or n < 1 or n > 50 then raise exception 'العدد من 1 إلى 50'; end if;
  while i < n loop
    tries := tries + 1; if tries > n * 10 then raise exception 'تعذر توليد الأكواد'; end if;
    c := new_code_text();
    begin
      insert into sub_codes(hash, hint, kind, note, created_by) values (code_hash(c), right(code_norm(c), 4), kind, nullif(btrim(note), ''), auth.uid());
      out := out || to_jsonb(c); i := i + 1;
    exception when unique_violation then null;
    end;
  end loop;
  return out;
end $$;

create or replace function plt_codes() returns table(id bigint, hint text, kind text, note text, created_at timestamptz,
  used_at timestamptz, org_name text, revoked_at timestamptz)
language plpgsql stable security definer set search_path = public as $$
begin
  if not is_platform_admin() then raise exception 'لمدير المنصة فقط' using errcode = '42501'; end if;
  return query select c.id, c.hint, c.kind, c.note, c.created_at, c.used_at, o.name, c.revoked_at
    from sub_codes c left join orgs o on o.id = c.used_org order by c.id desc limit 300;
end $$;

create or replace function plt_revoke_code(cid bigint) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not is_platform_admin() then raise exception 'لمدير المنصة فقط' using errcode = '42501'; end if;
  update sub_codes set revoked_at = now() where id = cid and used_at is null and revoked_at is null;
  if not found then raise exception 'الكود مستخدم أو ملغى من قبل'; end if;
end $$;

create or replace function plt_orgs() returns table(org_id uuid, name text, created_at timestamptz, owners text,
  members int, kind text, ends timestamptz, active boolean)
language plpgsql stable security definer set search_path = public as $$
begin
  if not is_platform_admin() then raise exception 'لمدير المنصة فقط' using errcode = '42501'; end if;
  return query select o.id, o.name, o.created_at,
    (select string_agg(u.email::text, '، ' order by m.created_at) from members m join auth.users u on u.id = m.user_id where m.org_id = o.id and m.role = 'owner'),
    (select count(*)::int from members m where m.org_id = o.id),
    s.kind, s.ends, coalesce(s.ends is null or s.ends > now(), false)
    from orgs o left join org_subs s on s.org_id = o.id order by o.created_at desc;
end $$;

-- act: lifetime (دائم) · extend (تمديد بعدد أيام) · until (حتى تاريخ) · stop (إيقاف الآن)
create or replace function plt_set_sub(o uuid, act text, days int default null, until date default null) returns void
language plpgsql security definer set search_path = public as $$
declare s org_subs; e timestamptz; k text;
begin
  if not is_platform_admin() then raise exception 'لمدير المنصة فقط' using errcode = '42501'; end if;
  if not exists (select 1 from orgs where id = o) then raise exception 'منشأة غير موجودة'; end if;
  select * into s from org_subs where org_id = o for update;
  if act = 'lifetime' then k := 'lifetime'; e := null;
  elsif act = 'extend' then
    if days is null or days < 1 or days > 3660 then raise exception 'عدد أيام غير صالح'; end if;
    k := 'custom'; e := greatest(coalesce(s.ends, now()), now()) + make_interval(days => days);
  elsif act = 'until' then
    if until is null then raise exception 'اختر التاريخ'; end if;
    k := 'custom'; e := (until::timestamp + interval '1 day') at time zone 'Asia/Riyadh';
  elsif act = 'stop' then k := 'custom'; e := now();
  else raise exception 'إجراء غير معروف';
  end if;
  insert into org_subs(org_id, kind, starts, ends, updated_by, updated_at) values (o, k, now(), e, auth.uid(), now())
  on conflict (org_id) do update set kind = excluded.kind, ends = excluded.ends, updated_by = excluded.updated_by, updated_at = now();
  perform sub_note(o, 'platform:' || act, k, s.ends, e, null, null);
end $$;

-- تعيين مدير منصة: من SQL Editor فقط (لا execute لأي مستخدم، ويرفض أي جلسة مستخدم)
create or replace function platform_grant(em text) returns text
language plpgsql security definer set search_path = public as $$
declare u uuid;
begin
  if auth.uid() is not null then raise exception 'من SQL Editor فقط' using errcode = '42501'; end if;
  select id into u from auth.users where lower(email) = lower(btrim(em));
  if u is null then raise exception 'لا يوجد حساب بهذا الإيميل، سجّل في التطبيق أولاً'; end if;
  insert into platform_admins(user_id) values (u) on conflict do nothing;
  return 'تم: ' || em || ' مدير المنصة';
end $$;

create or replace function platform_revoke(em text) returns text
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is not null then raise exception 'من SQL Editor فقط' using errcode = '42501'; end if;
  delete from platform_admins where user_id in (select id from auth.users where lower(email) = lower(btrim(em)));
  return 'تم';
end $$;

-- ---------- تقوية سجل التدقيق ----------
-- العضو ما زال يستطيع إضافة سطر يدوي (مثل «تصدير») لكن لا يستطيع تزوير أسطر الخادم
-- (إضافة/تعديل/إلغاء/تثبيت رقم/اشتراك) — هذه يكتبها الخادم وحده عبر دواله.
drop policy if exists audit_ins on audit_log;
create policy audit_ins on audit_log for insert to authenticated
  with check (my_role(org_id) is not null and action not in ('add', 'edit', 'cancel', 'fixno', 'sub'));

-- ---------- الامتيازات ----------
-- Supabase يعطي anon و authenticated صلاحية execute تلقائياً على كل دالة جديدة: نسحبها من الجميع
revoke execute on function sub_iv(text), code_norm(text), code_hash(text), org_active(uuid), new_code_text(),
  sub_note(uuid, text, text, timestamptz, timestamptz, bigint, text), enforce_sub(),
  is_platform_admin(), my_sub(uuid), create_org(text, text, text), redeem_code(uuid, text),
  plt_make_codes(text, int, text), plt_codes(), plt_revoke_code(bigint), plt_orgs(),
  plt_set_sub(uuid, text, int, date), platform_grant(text), platform_revoke(text)
  from public, anon, authenticated;
-- ثم نعطي authenticated فقط ما يستدعيه التطبيق مباشرة (كلها تفحص الدور/الصلاحية بنفسها)
grant execute on function is_platform_admin(), my_sub(uuid), create_org(text, text, text), redeem_code(uuid, text),
  plt_make_codes(text, int, text), plt_codes(), plt_revoke_code(bigint), plt_orgs(), plt_set_sub(uuid, text, int, date)
  to authenticated;
