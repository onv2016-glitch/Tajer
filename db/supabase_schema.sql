-- =====================================================================
-- التاجر الحر — الجداول والصلاحيات على Supabase (المرحلة 1)
-- الأدوار: owner (المالك) · dallal (الدلال) · accountant (المحاسب)
-- طريقة التشغيل: Supabase → SQL Editor → New query → الصق الملف كاملاً → Run
-- آمن لإعادة التشغيل؟ لا. شغّله مرة واحدة على مشروع جديد.
-- =====================================================================

create type app_role as enum ('owner','dallal','accountant');

-- ---------- المنشآت والأعضاء ----------
create table orgs (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  created_at timestamptz not null default now()
);

create table members (
  org_id uuid not null references orgs(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  role app_role not null,
  display_name text,
  created_at timestamptz not null default now(),
  primary key (org_id, user_id)
);

-- دور المستخدم الحالي في منشأة (security definer حتى لا تتكرر قراءة members داخل سياساتها)
create function my_role(o uuid) returns app_role
language sql stable security definer set search_path = public as
$$ select role from members where org_id = o and user_id = auth.uid() $$;

create function riyadh_today() returns date
language sql stable as
$$ select (now() at time zone 'Asia/Riyadh')::date $$;

-- ---------- الإعدادات والقوائم ----------
create table org_settings (          -- بيانات المنشأة، الرصيد الافتتاحي للصندوق، تفضيلات: المالك فقط يكتب
  org_id uuid primary key references orgs(id) on delete cascade,
  data jsonb not null default '{}'::jsonb,
  updated_by uuid, updated_at timestamptz
);

create table parties (               -- العملاء والموردون والعهد والأصناف
  id uuid primary key default gen_random_uuid(),
  org_id uuid not null references orgs(id) on delete cascade,
  kind text not null check (kind in ('shop','off','cus','item')),
  name text not null check (length(btrim(name)) > 0),
  rec jsonb not null default '{}'::jsonb,
  created_by uuid not null default auth.uid(),
  created_at timestamptz not null default now(),
  unique (org_id, kind, name)
);

create table pins (                  -- الأشهر المقفلة
  org_id uuid not null references orgs(id) on delete cascade,
  month text not null check (month ~ '^\d{4}-\d{2}$'),
  rec jsonb not null default '{}'::jsonb,
  created_by uuid not null default auth.uid(),
  created_at timestamptz not null default now(),
  primary key (org_id, month)
);

create table counters (              -- أرقام الفواتير والسندات تتسلسل في الخادم فلا تتكرر بين الأجهزة
  org_id uuid not null references orgs(id) on delete cascade,
  key text not null,
  val bigint not null default 0,
  primary key (org_id, key)
);

create table drafts (                -- مسودة كل مستخدم الخاصة به
  id uuid primary key default gen_random_uuid(),
  org_id uuid not null references orgs(id) on delete cascade,
  user_id uuid not null default auth.uid(),
  kind text not null,
  rec jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now(),
  unique (org_id, user_id, kind)
);

create table audit_log (             -- سجل لا يُعدَّل ولا يُحذف
  id bigint generated always as identity primary key,
  org_id uuid not null references orgs(id) on delete cascade,
  user_id uuid,
  at timestamptz not null default now(),
  tbl text, ref text,
  action text not null,
  note text
);

-- ---------- جداول العمليات (كل سجل = عملية بسجلها الكامل كما في التطبيق) ----------
do $$
declare t text;
begin
  foreach t in array array['sales','stock','vouchers','expenses','damages','journals',
                           'opening_bals','box_transfers','box_deposits','box_counts']
  loop
    execute format($f$
      create table %I (
        id uuid primary key default gen_random_uuid(),
        org_id uuid not null references orgs(id) on delete cascade,
        app_id text not null,                       -- معرّف العملية من التطبيق (يسمح بالإدخال دون إنترنت وإعادة المحاولة)
        rec jsonb not null,                         -- سجل العملية
        d date,                                     -- تاريخ العملية (يُستخرج تلقائياً من rec.d)
        x boolean not null default false,           -- ملغاة (تُستخرج من rec.x)
        created_by uuid not null default auth.uid() references auth.users(id),
        created_at timestamptz not null default now(),
        updated_by uuid, updated_at timestamptz,
        unique (org_id, app_id)
      )$f$, t);
    execute format('create index on %I (org_id, d)', t);
  end loop;
end $$;

-- ---------- المشغّلات (يفرضها الخادم مهما أرسل التطبيق) ----------
create function row_prep() returns trigger language plpgsql as $$
begin
  if tg_op = 'INSERT' then
    new.created_by := auth.uid(); new.created_at := now();
    new.updated_by := null;       new.updated_at := null;
  else
    new.org_id := old.org_id; new.app_id := old.app_id;
    new.created_by := old.created_by; new.created_at := old.created_at;
    new.updated_by := auth.uid(); new.updated_at := now();
  end if;
  if new.rec ->> 'd' is not null and new.rec ->> 'd' !~ '^\d{4}-\d{2}-\d{2}$' then
    raise exception 'صيغة التاريخ غير صحيحة: %', new.rec ->> 'd';
  end if;
  new.d := nullif(new.rec ->> 'd', '')::date;
  new.x := coalesce(new.rec ->> 'x', '0') in ('1', 'true');
  return new;
end $$;

-- الأشهر المقفلة: غير المالك لا يضيف ولا يعدّل داخلها
create function enforce_pin() returns trigger language plpgsql security definer set search_path = public as $$
declare r app_role := my_role(new.org_id);
begin
  if r is distinct from 'owner' then
    if new.d is not null and exists (select 1 from pins p where p.org_id = new.org_id and p.month = to_char(new.d, 'YYYY-MM')) then
      raise exception 'الشهر % مقفل، التعديل للمالك فقط', to_char(new.d, 'YYYY-MM');
    end if;
    if tg_op = 'UPDATE' and old.d is not null and exists (select 1 from pins p where p.org_id = old.org_id and p.month = to_char(old.d, 'YYYY-MM')) then
      raise exception 'الشهر % مقفل، التعديل للمالك فقط', to_char(old.d, 'YYYY-MM');
    end if;
  end if;
  return new;
end $$;

-- سجل تلقائي لكل إضافة وتعديل وإلغاء
create function audit_op() returns trigger language plpgsql security definer set search_path = public as $$
begin
  insert into audit_log(org_id, user_id, tbl, ref, action)
  values (new.org_id, auth.uid(), tg_table_name, new.app_id,
          case when tg_op = 'INSERT' then 'add'
               when new.x and not old.x then 'cancel'
               else 'edit' end);
  return new;
end $$;

create function audit_stamp() returns trigger language plpgsql as $$
begin new.user_id := auth.uid(); new.at := now(); return new; end $$;
create trigger audit_stamp before insert on audit_log for each row execute function audit_stamp();

do $$
declare t text;
begin
  foreach t in array array['sales','stock','vouchers','expenses','damages','journals',
                           'opening_bals','box_transfers','box_deposits','box_counts']
  loop
    execute format('create trigger a_prep before insert or update on %I for each row execute function row_prep()', t);
    execute format('create trigger b_pin  before insert or update on %I for each row execute function enforce_pin()', t);
    execute format('create trigger z_audit after insert or update on %I for each row execute function audit_op()', t);
  end loop;
end $$;

-- لا يُحذف آخر مالك ولا يُنزَّل دوره
create function keep_one_owner() returns trigger language plpgsql security definer set search_path = public as $$
begin
  if old.role = 'owner' and (tg_op = 'DELETE' or new.role <> 'owner')
     and exists (select 1 from orgs where id = old.org_id)
     and not exists (select 1 from members where org_id = old.org_id and role = 'owner' and user_id <> old.user_id) then
    raise exception 'لا يمكن حذف آخر مالك أو تغيير دوره';
  end if;
  return case when tg_op = 'DELETE' then old else new end;
end $$;
create trigger keep_one_owner before update or delete on members for each row execute function keep_one_owner();

-- ---------- الدوال (الطريقة الوحيدة لإدارة المنشآت والأعضاء والأرقام) ----------
create function create_org(nm text, who text default null) returns uuid
language plpgsql security definer set search_path = public as $$
declare o uuid;
begin
  if auth.uid() is null then raise exception 'سجّل الدخول أولاً'; end if;
  if exists (select 1 from members where user_id = auth.uid() and role = 'owner') then
    raise exception 'لديك منشأة بالفعل';
  end if;
  insert into orgs(name) values (nm) returning id into o;
  insert into members(org_id, user_id, role, display_name) values (o, auth.uid(), 'owner', who);
  insert into org_settings(org_id) values (o);
  return o;
end $$;

create function add_member(o uuid, em text, r app_role, who text default null) returns void
language plpgsql security definer set search_path = public as $$
declare u uuid;
begin
  if my_role(o) is distinct from 'owner' then raise exception 'للمالك فقط'; end if;
  select id into u from auth.users where lower(email) = lower(btrim(em));
  if u is null then raise exception 'هذا الإيميل غير مسجّل، اطلب منه إنشاء حساب أولاً'; end if;
  insert into members(org_id, user_id, role, display_name) values (o, u, r, who)
  on conflict (org_id, user_id) do update
    set role = excluded.role, display_name = coalesce(excluded.display_name, members.display_name);
end $$;

create function remove_member(o uuid, u uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  if my_role(o) is distinct from 'owner' then raise exception 'للمالك فقط'; end if;
  delete from members where org_id = o and user_id = u;
end $$;

-- رقم تالٍ للفاتورة أو السند (i, q, s, d, p, j ...) لا يتكرر بين الأجهزة
create function next_no(o uuid, k text) returns bigint
language plpgsql security definer set search_path = public as $$
declare v bigint;
begin
  if coalesce(my_role(o)::text, '') not in ('owner', 'dallal') then raise exception 'غير مسموح'; end if;
  insert into counters(org_id, key, val) values (o, k, 1)
  on conflict (org_id, key) do update set val = counters.val + 1
  returning val into v;
  return v;
end $$;

-- عند نقل البيانات القديمة: ضبط العدّاد على أكبر رقم موجود (يرتفع فقط ولا ينزل)
create function set_counter(o uuid, k text, v bigint) returns void
language plpgsql security definer set search_path = public as $$
begin
  if my_role(o) is distinct from 'owner' then raise exception 'للمالك فقط'; end if;
  insert into counters(org_id, key, val) values (o, k, v)
  on conflict (org_id, key) do update set val = greatest(counters.val, excluded.val);
end $$;

-- ---------- الصلاحيات (RLS) ----------
alter table orgs         enable row level security;
alter table members      enable row level security;
alter table org_settings enable row level security;
alter table parties      enable row level security;
alter table pins         enable row level security;
alter table counters     enable row level security;
alter table drafts       enable row level security;
alter table audit_log    enable row level security;

create policy orgs_sel     on orgs         for select to authenticated using (my_role(id) is not null);
create policy members_sel  on members      for select to authenticated using (my_role(org_id) is not null);
create policy counters_sel on counters     for select to authenticated using (my_role(org_id) is not null);
create policy audit_sel    on audit_log    for select to authenticated using (my_role(org_id) is not null);
create policy audit_ins    on audit_log    for insert to authenticated with check (my_role(org_id) is not null);

create policy settings_sel on org_settings for select to authenticated using (my_role(org_id) is not null);
create policy settings_upd on org_settings for update to authenticated
  using (my_role(org_id) = 'owner') with check (my_role(org_id) = 'owner');

create policy parties_sel on parties for select to authenticated using (my_role(org_id) is not null);
create policy parties_ins on parties for insert to authenticated
  with check (my_role(org_id) in ('owner', 'dallal'));
create policy parties_upd on parties for update to authenticated
  using (my_role(org_id) = 'owner') with check (my_role(org_id) = 'owner');
create policy parties_del on parties for delete to authenticated using (my_role(org_id) = 'owner');

create policy pins_sel on pins for select to authenticated using (my_role(org_id) is not null);
create policy pins_ins on pins for insert to authenticated with check (my_role(org_id) = 'owner');
create policy pins_del on pins for delete to authenticated using (my_role(org_id) = 'owner');

create policy drafts_all on drafts for all to authenticated
  using (user_id = auth.uid() and my_role(org_id) in ('owner', 'dallal'))
  with check (user_id = auth.uid() and my_role(org_id) in ('owner', 'dallal'));

do $$
declare t text;
begin
  foreach t in array array['sales','stock','vouchers','expenses','damages','journals',
                           'opening_bals','box_transfers','box_deposits','box_counts']
  loop
    execute format('alter table %I enable row level security', t);
    -- الجميع يقرأ (المالك والدلال والمحاسب)
    execute format($f$create policy %I on %I for select to authenticated
                      using (my_role(org_id) is not null)$f$, t || '_sel', t);
    -- المالك والدلال يضيفان
    execute format($f$create policy %I on %I for insert to authenticated
                      with check (my_role(org_id) in ('owner','dallal'))$f$, t || '_ins', t);
    -- المالك يعدّل أي شيء، والدلال عمليته هو وفي نفس اليوم فقط (بتوقيت الرياض)
    execute format($f$create policy %I on %I for update to authenticated
      using (my_role(org_id) = 'owner'
             or (my_role(org_id) = 'dallal' and created_by = auth.uid()
                 and (created_at at time zone 'Asia/Riyadh')::date = riyadh_today()))
      with check (my_role(org_id) = 'owner'
             or (my_role(org_id) = 'dallal' and created_by = auth.uid()
                 and (created_at at time zone 'Asia/Riyadh')::date = riyadh_today()))$f$, t || '_upd', t);
    -- لا يوجد حذف: الإلغاء يتم بوسم x
  end loop;
end $$;

-- ---------- الامتيازات ----------
revoke all on all tables in schema public from anon, authenticated;
grant select on all tables in schema public to authenticated;
grant insert on audit_log to authenticated;
grant insert, update, delete on drafts to authenticated;
grant insert, update, delete on parties to authenticated;
grant insert, delete on pins to authenticated;
grant update on org_settings to authenticated;
do $$
declare t text;
begin
  foreach t in array array['sales','stock','vouchers','expenses','damages','journals',
                           'opening_bals','box_transfers','box_deposits','box_counts']
  loop execute format('grant insert, update on %I to authenticated', t); end loop;
end $$;

revoke execute on all functions in schema public from public, anon;
grant execute on function create_org(text, text), add_member(uuid, text, app_role, text),
  remove_member(uuid, uuid), next_no(uuid, text), set_counter(uuid, text, bigint), my_role(uuid), riyadh_today()
  to authenticated;

-- ---------- التحديث الفوري بين الأجهزة (Realtime) ----------
do $$
declare t text;
begin
  if exists (select 1 from pg_publication where pubname = 'supabase_realtime') then
    foreach t in array array['sales','stock','vouchers','expenses','damages','journals',
                             'opening_bals','box_transfers','box_deposits','box_counts','parties','pins','org_settings']
    loop execute format('alter publication supabase_realtime add table %I', t); end loop;
  end if;
end $$;
