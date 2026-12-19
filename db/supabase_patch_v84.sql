-- =====================================================================
-- التاجر الحر — تحديث قاعدة البيانات للنسخة 84 (صلاحيات لكل مستخدم مفروضة من الخادم)
-- المتطلب: supabase_schema.sql ← v67 ← v68 ← v69 ← v70 ← v71 ← v74 ← v78 ثم هذا الملف.
-- طريقة التشغيل: Supabase → SQL Editor → New query → الصق الملف كاملاً → Run
-- آمن لإعادة التشغيل. لا يحذف أي بيانات ولا يغيّر أي رقم أو مبلغ أو اشتراك.
-- (إذا أعدت تشغيل ملف أقدم بعده — v68 أو v70 أو v71 أو v74 — أعد تشغيل هذا الملف بعده: فيه التعريف الكامل لدوال الترقيم
--  و audit_op و audit_people وسياسة audit_sel، والملف الأقدم يرجع نسخها القديمة.)
--
-- ماذا يفعل (التفاصيل في docs/PERMS_v84.md):
--  · شبكة صلاحيات لكل عضو: لكل قسم v عرض · a إضافة · e تعديل · d حذف (الحذف = إلغاء x كما كان).
--    الفعلية = members.perms (تخصيص فردي) وإلا المسمى (job_titles) وإلا افتراضي الدور. المالك: كل شيء.
--  · المسميات الوظيفية job_titles (دورها موظف أو محاسب فقط) + خياران: سبب إلزامي، وقفل السجلات بعد N ساعة.
--  · orgs.lock_hours (افتراضي 12): مدة تعديل الموظف لسجلاته من أول وصول للمستند للخادم (created_at من الخادم).
--  · السياسات على جداول العمليات الأحد عشر و parties و drafts و audit_log، ومشغّل b_perm للفحوص الدقيقة.
--  · المالك وحده: إدارة المستخدمين والمسميات والخيارين و lock_hours والإعدادات والأشهر المثبّتة (كما كان).
--  · المحاسب يعدّل صلاحيات الموظفين فقط ولا يرفع أحداً فوق ما يملكه هو.
--  · سجل التدقيق: كل تغيير صلاحيات + سبب التعديل/الحذف، والقراءة لغير المالك عبر audit_feed بلا إيميل المالك.
--  · الترحيل: لا يُكتب شيء في الأعضاء؛ perms = null ⇒ القيم الافتراضية للدور.
-- =====================================================================

-- ---------- 1) الأعمدة والجداول ----------
alter table orgs add column if not exists lock_hours int not null default 12;
do $$
begin
  if not exists (select 1 from pg_constraint where conname = 'orgs_lock_hours_ok') then
    alter table orgs add constraint orgs_lock_hours_ok check (lock_hours between 1 and 720);
  end if;
end $$;

create table if not exists job_titles (                -- المسميات الوظيفية (قوالب صلاحيات)
  id bigint generated always as identity primary key,
  org_id uuid not null references orgs(id) on delete cascade,
  name text not null check (length(btrim(name)) between 1 and 40),
  role app_role not null check (role in ('dallal', 'accountant')),   -- لا مسمى بدور مالك
  perms jsonb not null default '{}'::jsonb,
  need_reason boolean not null default false,
  lock_own boolean not null default false,
  created_by uuid default auth.uid(),
  created_at timestamptz not null default now(),
  updated_at timestamptz
);
create unique index if not exists job_titles_name on job_titles (org_id, lower(btrim(name)));
alter table job_titles enable row level security;
revoke all on job_titles from public, anon, authenticated;

alter table members add column if not exists title_id bigint;
alter table members add column if not exists need_reason boolean;     -- null = من المسمى أو الدور
alter table members add column if not exists lock_own boolean;        -- null = من المسمى أو الدور
do $$
begin
  if not exists (select 1 from pg_constraint where conname = 'members_title_fk') then
    alter table members add constraint members_title_fk foreign key (title_id) references job_titles(id) on delete set null;
  end if;
end $$;

-- ---------- 2) تعريف الأقسام والشبكات (دوال ثابتة) ----------
-- الأقسام وما ينطبق عليها من الإجراءات
create or replace function perm_secs() returns jsonb language sql immutable as $$
  select '{"stock":"vaed","sales":"vaed","dmg":"vaed","ord":"vaed","vch":"vaed","exp":"vaed","box":"vaed","ob":"vaed","names":"vaed","acc":"v","rep":"v","aud":"v"}'::jsonb
$$;
create or replace function sec_ar(s text) returns text language sql immutable as $$
  select case s when 'stock' then 'المخزون والمشتريات' when 'sales' then 'فواتير البيع' when 'dmg' then 'التالف'
    when 'ord' then 'الطلبات' when 'vch' then 'السندات والقيود' when 'exp' then 'المصاريف' when 'box' then 'الصندوق'
    when 'ob' then 'الرصيد الافتتاحي' when 'names' then 'الأصناف والأسماء' when 'acc' then 'كشوف الحساب'
    when 'rep' then 'التقارير والأرباح' when 'aud' then 'سجل التدقيق' else coalesce(s, '') end
$$;
-- تنظيف شبكة: أقسام معروفة فقط، وحروف منطبقة فقط، بترتيب ثابت (v a e d)
create or replace function perm_clean(g jsonb) returns jsonb language sql immutable as $$
  select coalesce(jsonb_object_agg(k, v), '{}'::jsonb) from (
    select s.key as k, string_agg(c, '' order by strpos('vaed', c)) as v
      from jsonb_each_text(perm_secs()) s
      cross join lateral regexp_split_to_table(s.value, '') c
     where jsonb_typeof(g) = 'object' and jsonb_typeof(g -> s.key) = 'string' and strpos(g ->> s.key, c) > 0
     group by s.key) x
$$;
create or replace function perm_all() returns jsonb language sql immutable as $$ select perm_secs() $$;
-- القيم الافتراضية لكل دور (للأعضاء الحاليين وكل عضو بلا مسمى ولا تخصيص)
create or replace function perm_default(r app_role) returns jsonb language sql immutable as $$
  select case r
    when 'owner' then perm_secs()
    when 'dallal' then '{"stock":"vaed","sales":"aed","dmg":"aed","ord":"vaed","names":"va"}'::jsonb
    when 'accountant' then '{"stock":"ved","sales":"ved","dmg":"ved","ord":"ved","vch":"ved","exp":"ved","box":"ved","ob":"ved","names":"ved","acc":"v","rep":"v","aud":"v"}'::jsonb
    else '{}'::jsonb end
$$;
-- القسم الذي ينتمي له سجل: السند المولّد من فاتورة بيع (si/inv) يتبع البيع، ومن فاتورة مشتريات (pi) يتبع المخزون
create or replace function row_sec(t text, r jsonb) returns text language sql immutable as $$
  select case t
    when 'sales' then 'sales' when 'stock' then 'stock' when 'damages' then 'dmg' when 'orders' then 'ord'
    when 'journals' then 'vch' when 'expenses' then 'exp' when 'opening_bals' then 'ob'
    when 'box_transfers' then 'box' when 'box_deposits' then 'box' when 'box_counts' then 'box'
    when 'parties' then 'names'
    when 'vouchers' then case when coalesce(r ->> 'si', r ->> 'inv', '') <> '' then 'sales'
                              when coalesce(r ->> 'pi', '') <> '' then 'stock' else 'vch' end
    else null end
$$;
-- وصف عربي لشبكة (لسجل التدقيق)
create or replace function perm_txt(g jsonb) returns text language sql immutable as $$
  select coalesce(nullif(string_agg(sec_ar(k) || ': ' || translate(v, 'vaed', 'عإتح'), ' ، ' order by k), ''), 'لا شيء')
    from jsonb_each_text(perm_clean(g)) x(k, v) where v <> ''
$$;

-- ---------- 3) الصلاحية الفعلية (داخلية) ----------
create or replace function perm_eff(o uuid, u uuid) returns jsonb
language sql stable security definer set search_path = public as $$
  select case when m.role = 'owner' then perm_all()
              else perm_clean(coalesce(m.perms, t.perms, perm_default(m.role))) end
    from members m left join job_titles t on t.id = m.title_id and t.org_id = m.org_id
   where m.org_id = o and m.user_id = u
$$;
create or replace function perm_reason(o uuid, u uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select coalesce((select case when m.role = 'owner' then false
                               else coalesce(m.need_reason, t.need_reason, m.role = 'accountant') end
                     from members m left join job_titles t on t.id = m.title_id and t.org_id = m.org_id
                    where m.org_id = o and m.user_id = u), false)
$$;
create or replace function perm_lock(o uuid, u uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select coalesce((select case when m.role = 'owner' then false
                               else coalesce(m.lock_own, t.lock_own, m.role = 'dallal') end
                     from members m left join job_titles t on t.id = m.title_id and t.org_id = m.org_id
                    where m.org_id = o and m.user_id = u), false)
$$;
-- وصف كامل لصلاحية عضو (المسمى + الشبكة + الخياران) لسجل التدقيق
create or replace function perm_desc(o uuid, u uuid) returns text
language sql stable security definer set search_path = public as $$
  select coalesce('[' || t.name || '] ', '') || perm_txt(perm_eff(o, u))
         || case when perm_reason(o, u) then ' · سبب إلزامي' else '' end
         || case when perm_lock(o, u) then ' · قفل ' || (select lock_hours from orgs where id = o) || ' ساعة' else '' end
    from members m left join job_titles t on t.id = m.title_id and t.org_id = m.org_id
   where m.org_id = o and m.user_id = u
$$;
-- هل يملك المستخدم الحالي الإجراء act في القسم sec؟ (تستخدمها السياسات)
create or replace function pc(o uuid, sec text, act text) returns boolean
language plpgsql stable security definer set search_path = public as $$
declare r app_role;
begin
  if auth.uid() is null or act is null or act not in ('v', 'a', 'e', 'd') or sec is null then return false; end if;
  r := my_role(o);
  if r is null then return false; end if;
  if r = 'owner' then return true; end if;
  return strpos(coalesce(perm_eff(o, auth.uid()) ->> sec, ''), act) > 0;
end $$;
-- هل يملك إجراءً ما في أي قسم؟ (للترقيم)
create or replace function pany(o uuid, act text) returns boolean
language sql stable security definer set search_path = public as $$
  select my_role(o) = 'owner'
      or exists (select 1 from jsonb_each_text(coalesce(perm_eff(o, auth.uid()), '{}'::jsonb)) x(k, v) where strpos(v, act) > 0)
$$;
-- هل السجل موجود (للـ upsert: الإضافة بمعرّف موجود = تعديل يمر على فحوص التعديل)
create or replace function op_exists(t text, o uuid, k text) returns boolean
language plpgsql stable security definer set search_path = public as $$
declare b boolean;
begin
  if t not in ('sales','stock','vouchers','expenses','damages','journals','opening_bals','box_transfers','box_deposits','box_counts','orders')
     or my_role(o) is null then
    return false;                                   -- لا يكشف شيئاً عن منشأة لست عضواً فيها
  end if;
  execute format('select exists (select 1 from %I where org_id = $1 and app_id = $2)', t) into b using o, k;
  return b;
end $$;
-- المستند الذي ينتمي له سجل: فاتورة البيع (inv) أو فاتورة المشتريات (pi)، والسند المولّد منهما
-- t0 = أول وصول لأي بند منه للخادم، oth = فيه بند أنشأه غير المستخدم الحالي، n = عدد البنود
create or replace function doc_info(o uuid, t text, r jsonb, out t0 timestamptz, out oth boolean, out n int)
language plpgsql stable security definer set search_path = public as $$
declare k bigint; dt text;
begin
  n := 0; oth := false;
  if t = 'sales' then dt := 'sales'; k := jn(r ->> 'inv');
  elsif t = 'stock' then dt := 'stock'; k := jn(r ->> 'pi');
  elsif t = 'vouchers' and coalesce(r ->> 'si', r ->> 'inv', '') <> '' then dt := 'sales'; k := jn(coalesce(nullif(r ->> 'si', ''), r ->> 'inv'));
  elsif t = 'vouchers' and coalesce(r ->> 'pi', '') <> '' then dt := 'stock'; k := jn(r ->> 'pi');
  else return; end if;
  if k is null then return; end if;
  if dt = 'sales' then
    select min(s.created_at), coalesce(bool_or(s.created_by <> auth.uid()), false), count(*) into t0, oth, n
      from sales s where s.org_id = o and jn(s.rec ->> 'inv') = k;
  else
    select min(s.created_at), coalesce(bool_or(s.created_by <> auth.uid()), false), count(*) into t0, oth, n
      from stock s where s.org_id = o and jn(s.rec ->> 'pi') = k;
  end if;
end $$;

-- مفتاح المستند الذي ينتمي له سجل (نفس منطق doc_info): 'sales:<inv>' أو 'stock:<pi>' أو null
-- (إصلاح v84: تغيير المفتاح بالتعديل = نقل السجل لمستند آخر ⇒ فحوص الإضافة على المستند الجديد)
create or replace function doc_key(t text, r jsonb) returns text
language sql immutable set search_path = public as $$
  select case
    when t = 'sales' then 'sales:' || jn(r ->> 'inv')
    when t = 'stock' then 'stock:' || jn(r ->> 'pi')
    when t = 'vouchers' and coalesce(r ->> 'si', r ->> 'inv', '') <> '' then 'sales:' || jn(coalesce(nullif(r ->> 'si', ''), r ->> 'inv'))
    when t = 'vouchers' and coalesce(r ->> 'pi', '') <> '' then 'stock:' || jn(r ->> 'pi')
  end
$$;

-- (إصلاح 2) شكل رقم المستند: غائب/null، أو عدد صحيح في JSON، أو نص أرقام قانوني (بلا مسافة ولا أس ولا أصفار بادئة)، ≤ 15 رقماً، والسالب
-- للأرقام المؤقتة. أي شكل آخر (100.0، " 100"، "1e2"، "0x64"، مصفوفة، كائن، منطقي، نص فارغ) لا يفهمه jn() فيُفلت من فحوص المستند
create or replace function doc_no_ok(v jsonb) returns boolean
language sql immutable set search_path = public as $$
  select v is null or jsonb_typeof(v) = 'null'
      or (jsonb_typeof(v) = 'number' and v::text ~ '^-?[0-9]{1,15}$')
      or (jsonb_typeof(v) = 'string' and (v #>> '{}') ~ '^-?(0|[1-9][0-9]{0,14})$')
$$;
-- حقول رقم المستند لكل جدول (نفس doc_key): صالحة في الجديد؟ عند التعديل يُفحص الحقل الذي تغيّر فقط (سجل قديم بشكل غريب لا يُمنع من تعديل غيره)
create or replace function doc_nos_ok(t text, nw jsonb, od jsonb) returns boolean
language sql immutable set search_path = public as $$
  select coalesce(bool_and(doc_no_ok(nw -> f)), true)
    from unnest(case t when 'sales' then array['inv'] when 'stock' then array['pi'] when 'vouchers' then array['si', 'inv', 'pi'] else array[]::text[] end) f
   where od is null or (nw -> f) is distinct from (od -> f)
$$;

-- ---------- 4) المشغّل: فحوص الإضافة والتعديل والحذف والقفل والسبب ----------
create or replace function perm_guard() returns trigger
language plpgsql security definer set search_path = public as $$
declare me uuid := auth.uid(); r app_role; sec text; sec0 text; act text; h int; d record; t0 timestamptz; w text; tn text := tg_table_name;
begin
  if current_setting('tj.fixno', true) = '1' then return new; end if;    -- تثبيت رقم مؤقت فقط (v68)
  if me is null then return new; end if;                                  -- SQL Editor / الخادم
  r := my_role(new.org_id);
  if r = 'owner' then return new; end if;
  if r is null then raise exception 'غير مسموح' using errcode = '42501'; end if;
  sec := row_sec(tn, new.rec);
  select lock_hours into h from orgs where id = new.org_id;
  if tg_op = 'INSERT' then
    if op_exists(tn, new.org_id, new.app_id) then return new; end if;   -- upsert لسجل موجود: فحوص التعديل تأتي بعده
    if not doc_nos_ok(tn, new.rec, null) then
      raise exception 'رقم المستند غير صالح' using errcode = '42501';
    end if;
    if not pc(new.org_id, sec, 'a') then
      raise exception 'ليست لديك صلاحية الإضافة في «%»', sec_ar(sec) using errcode = '42501';
    end if;
    if tn = 'orders' then return new; end if;
    select * into d from doc_info(new.org_id, tn, new.rec);
    -- سند مولّد من فاتورة: الفاتورة يجب أن تكون موجودة (لا يُستعمل الربط لتجاوز صلاحية السندات)
    if tn = 'vouchers' and sec <> 'vch' and coalesce(d.n, 0) = 0 then
      raise exception 'الفاتورة المرتبطة بالسند غير موجودة' using errcode = '42501';
    end if;
    if coalesce(d.n, 0) > 0 then                                          -- بند يُضاف لمستند موجود
      if r = 'dallal' and d.oth then
        raise exception 'لا يمكنك الإضافة على مستند مستخدم آخر' using errcode = '42501';
      end if;
      if perm_lock(new.org_id, me) and now() - d.t0 > make_interval(hours => h) then
        raise exception 'المستند مقفل: مضى أكثر من % ساعة على تسجيله. التعديل للمحاسب أو المالك', h using errcode = 'TJLCK';
      end if;
    end if;
    return new;
  end if;
  -- تعديل
  if new.rec = old.rec then return new; end if;
  if not doc_nos_ok(tn, new.rec, old.rec) then
    raise exception 'رقم المستند غير صالح' using errcode = '42501';
  end if;
  act := case when new.x and not old.x then 'd' else 'e' end;
  sec0 := row_sec(tn, old.rec);
  if not pc(new.org_id, sec0, act) or not pc(new.org_id, sec, act) then
    raise exception 'ليست لديك صلاحية % هذا السجل', case act when 'd' then 'حذف' else 'تعديل' end using errcode = '42501';
  end if;
  -- إصلاح v84: نقل السجل لقسم آخر بالتعديل (مثل إضافة si/pi لسند عام) = إضافة في القسم الجديد ⇒ يحتاج «إ» فيه
  if sec is distinct from sec0 and not pc(new.org_id, sec, 'a') then
    raise exception 'ليست لديك صلاحية الإضافة في «%»', sec_ar(sec) using errcode = '42501';
  end if;
  if tn <> 'orders' then                                                  -- الطلبات مرجع مشترك (انظر docs/PERMS_v84.md)
    -- إصلاح v84: تغيير رقم المستند (inv/pi/si) بالتعديل = إضافة بند على المستند الجديد ⇒ نفس فحوص الإضافة عليه
    if doc_key(tn, new.rec) is distinct from doc_key(tn, old.rec) then
      select * into d from doc_info(new.org_id, tn, new.rec);
      if tn = 'vouchers' and sec <> 'vch' and coalesce(d.n, 0) = 0 then
        raise exception 'الفاتورة المرتبطة بالسند غير موجودة' using errcode = '42501';
      end if;
      if coalesce(d.n, 0) > 0 then
        if r = 'dallal' and d.oth then
          raise exception 'لا يمكنك الإضافة على مستند مستخدم آخر' using errcode = '42501';
        end if;
        if perm_lock(new.org_id, me) and now() - d.t0 > make_interval(hours => h) then
          raise exception 'المستند مقفل: مضى أكثر من % ساعة على تسجيله. التعديل للمحاسب أو المالك', h using errcode = 'TJLCK';
        end if;
      end if;
    end if;
    if r = 'dallal' and old.created_by <> me then
      raise exception 'لا يمكنك تعديل سجل مستخدم آخر' using errcode = '42501';
    end if;
    if old.created_by = me and (r = 'dallal' or perm_lock(new.org_id, me)) then
      select * into d from doc_info(new.org_id, tn, old.rec);
      if r = 'dallal' and coalesce(d.oth, false) then
        raise exception 'لا يمكنك تعديل مستند فيه بنود لمستخدم آخر' using errcode = '42501';
      end if;
      t0 := least(old.created_at, d.t0);
      if perm_lock(new.org_id, me) and now() - t0 > make_interval(hours => h) then
        raise exception 'المستند مقفل: مضى أكثر من % ساعة على تسجيله. التعديل للمحاسب أو المالك', h using errcode = 'TJLCK';
      end if;
    end if;
  end if;
  if perm_reason(new.org_id, me) then
    w := btrim(coalesce(case when jsonb_typeof(new.rec -> '_why') = 'object' then new.rec -> '_why' ->> 't' end, ''));
    if w = '' or (new.rec -> '_why' ->> 'n') is null
       or (new.rec -> '_why' ->> 'n') is not distinct from (case when jsonb_typeof(old.rec -> '_why') = 'object' then old.rec -> '_why' ->> 'n' end) then
      raise exception 'اكتب سبب التعديل أو الحذف' using errcode = 'TJWHY';
    end if;
    if length(w) > 300 then raise exception 'السبب طويل (300 حرف كحد أقصى)' using errcode = 'TJWHY'; end if;
  end if;
  return new;
end $$;

-- سجل تلقائي لكل إضافة وتعديل وإلغاء (+ السبب إن كُتب سبب جديد)
create or replace function audit_op() returns trigger language plpgsql security definer set search_path = public as $$
declare w text;
begin
  if tg_op = 'UPDATE' and jsonb_typeof(new.rec -> '_why') = 'object'
     and (new.rec -> '_why' ->> 'n') is distinct from (case when jsonb_typeof(old.rec -> '_why') = 'object' then old.rec -> '_why' ->> 'n' end) then
    w := nullif(btrim(coalesce(new.rec -> '_why' ->> 't', '')), '');
  end if;
  insert into audit_log(org_id, user_id, tbl, ref, action, note)
  values (new.org_id, auth.uid(), tg_table_name, new.app_id,
          case when tg_op = 'INSERT' then 'add'
               when new.x and not old.x then 'cancel'
               else 'edit' end,
          case when w is not null then 'السبب: ' || left(w, 300) end);
  return new;
end $$;

do $$
declare t text;
begin
  foreach t in array array['sales','stock','vouchers','expenses','damages','journals',
                           'opening_bals','box_transfers','box_deposits','box_counts','orders']
  loop
    execute format('drop trigger if exists b_perm on %I', t);
    execute format('create trigger b_perm before insert or update on %I for each row execute function perm_guard()', t);
    execute format('drop policy if exists %I on %I', t || '_sel', t);
    execute format('drop policy if exists %I on %I', t || '_ins', t);
    execute format('drop policy if exists %I on %I', t || '_upd', t);
    -- العرض: المالك، أو «ع» للقسم، أو سجلي أنا
    execute format($f$create policy %I on %I for select to authenticated
      using (my_role(org_id) is not null and (created_by = auth.uid() or pc(org_id, row_sec(%L, rec), 'v')))$f$, t || '_sel', t, t);
    -- الإضافة: «إ» للقسم (أو upsert لسجل موجود، فتُطبَّق سياسة التعديل والمشغّل)
    execute format($f$create policy %I on %I for insert to authenticated
      with check (pc(org_id, row_sec(%L, rec), 'a') or (my_role(org_id) is not null and op_exists(%L, org_id, app_id)))$f$, t || '_ins', t, t, t);
    -- التعديل والحذف (الإلغاء): «ت» أو «ح» — والتمييز بينهما والقفل والسبب في المشغّل b_perm
    execute format($f$create policy %I on %I for update to authenticated
      using (pc(org_id, row_sec(%L, rec), 'e') or pc(org_id, row_sec(%L, rec), 'd'))
      with check (pc(org_id, row_sec(%L, rec), 'e') or pc(org_id, row_sec(%L, rec), 'd'))$f$, t || '_upd', t, t, t, t, t);
  end loop;
end $$;

-- الأسماء والأصناف: القراءة لكل عضو (كل الشاشات تحتاجها)، والكتابة حسب قسم names
drop policy if exists parties_ins on parties;
drop policy if exists parties_upd on parties;
drop policy if exists parties_del on parties;
create policy parties_ins on parties for insert to authenticated with check (pc(org_id, 'names', 'a'));
create policy parties_upd on parties for update to authenticated using (pc(org_id, 'names', 'e')) with check (pc(org_id, 'names', 'e'));
create policy parties_del on parties for delete to authenticated using (pc(org_id, 'names', 'd'));

-- المسودات: كل عضو لمسوداته هو فقط (المحاسب يحتاجها إن مُنح الإضافة)
drop policy if exists drafts_all on drafts;
create policy drafts_all on drafts for all to authenticated
  using (user_id = auth.uid() and my_role(org_id) is not null)
  with check (user_id = auth.uid() and my_role(org_id) is not null);

-- سجل التدقيق: القراءة المباشرة للمالك فقط؛ غيره عبر audit_feed (بلا إيميل المالك)
drop policy if exists audit_sel on audit_log;
create policy audit_sel on audit_log for select to authenticated using (my_role(org_id) = 'owner');

-- ---------- 5) حماية members: المسمى من نفس المنشأة وبنفس الدور، وتغيير الدور يعيد الافتراضي ----------
create or replace function guard_perm() returns trigger language plpgsql security definer set search_path = public as $$
begin
  if tg_op = 'UPDATE' and new.role is distinct from old.role then
    new.title_id := null; new.perms := null; new.need_reason := null; new.lock_own := null;
  end if;
  if new.title_id is not null
     and not exists (select 1 from job_titles j where j.id = new.title_id and j.org_id = new.org_id and j.role = new.role) then
    raise exception 'المسمى لا يطابق المنشأة أو الدور' using errcode = '42501';
  end if;
  if new.perms is not null then new.perms := perm_clean(new.perms); end if;
  return new;
end $$;
drop trigger if exists guard_perm on members;
create trigger guard_perm before insert or update on members for each row execute function guard_perm();

-- ---------- 6) الترقيم: المحاسب يحجز أرقاماً إن مُنح الإضافة (نفس دوال v68 + الفحص الجديد) ----------
create or replace function num_ok(o uuid) returns boolean
language sql stable security definer set search_path = public as
$$ select coalesce(my_role(o)::text, '') = 'owner' or (my_role(o) is not null and pany(o, 'a')) $$;

create or replace function max_used_no(o uuid, k text) returns bigint
language plpgsql stable security definer set search_path = public as $$
declare v bigint;
begin
  if not num_ok(o) then raise exception 'غير مسموح' using errcode = '42501'; end if;
  if k = 'i' then select max(jn(rec ->> 'inv')) into v from sales where org_id = o;
  elsif k = 'd' then select max(jn(rec ->> 'no')) into v from stock where org_id = o;
  elsif k = 'p' then select max(jn(rec ->> 'pi')) into v from stock where org_id = o;
  elsif k in ('q', 's') then select max(jn(rec ->> 'no')) into v from vouchers where org_id = o and rec ->> 'k' = k;
  elsif k = 'j' then select max(jn(rec ->> 'no')) into v from journals where org_id = o;
  end if;
  return coalesce(v, 0);
end $$;

create or replace function reserve_nos(o uuid, k text, n int default 10, fl bigint default 0) returns bigint
language plpgsql security definer set search_path = public as $$
declare cur bigint; base bigint; v bigint;
begin
  if not num_ok(o) then raise exception 'غير مسموح' using errcode = '42501'; end if;
  if k not in ('i', 'q', 's', 'j', 'd', 'p') then raise exception 'نوع ترقيم غير معروف: %', k; end if;
  if n is null or n < 1 or n > 200 then raise exception 'عدد غير صالح'; end if;
  if fl is null or fl < 0 or fl > 999999999999 then fl := 0; end if;
  insert into counters(org_id, key, val) values (o, k, 0) on conflict (org_id, key) do nothing;
  select val into cur from counters where org_id = o and key = k for update;
  base := greatest(cur, max_used_no(o, k), fl);
  v := base + n;
  update counters set val = v where org_id = o and key = k;
  return v;
end $$;

create or replace function apply_temp_no(o uuid, k text, t bigint, v bigint) returns void
language plpgsql security definer set search_path = public as $$
declare tt text := tmp_txt(t); vs text := v::text; ts text := t::text;
begin
  if not num_ok(o) then raise exception 'غير مسموح' using errcode = '42501'; end if;
  if t is null or t >= 0 or v is null or v <= 0
     or not exists (select 1 from temp_nos m where m.org_id = o and m.k = apply_temp_no.k and m.tmp = t and m.val = v) then
    raise exception 'تثبيت غير صالح';
  end if;
  perform set_config('tj.fixno', '1', true);
  if k = 'i' then
    update sales set rec = jsonb_set(rec, '{inv}', to_jsonb(v)) where org_id = o and rec ->> 'inv' = ts;
    update vouchers set rec = rec
        || case when rec ->> 'si'  = ts then jsonb_build_object('si', v)  else '{}'::jsonb end
        || case when rec ->> 'inv' = ts then jsonb_build_object('inv', v) else '{}'::jsonb end
        || case when position(tt in coalesce(rec ->> 'note', '')) > 0 then jsonb_build_object('note', replace(rec ->> 'note', tt, vs)) else '{}'::jsonb end
      where org_id = o and (rec ->> 'si' = ts or rec ->> 'inv' = ts
        or (rec ->> 'sid' in (select app_id from sales where org_id = o and jn(rec ->> 'inv') = v)
            and position(tt in coalesce(rec ->> 'note', '')) > 0));
  elsif k = 'p' then
    update stock set rec = jsonb_set(rec, '{pi}', to_jsonb(v)) where org_id = o and rec ->> 'pi' = ts;
    update vouchers set rec = jsonb_set(rec, '{pi}', to_jsonb(v))
        || case when position(tt in coalesce(rec ->> 'note', '')) > 0 then jsonb_build_object('note', replace(rec ->> 'note', tt, vs)) else '{}'::jsonb end
      where org_id = o and rec ->> 'pi' = ts;
  elsif k = 'd' then
    update stock set rec = jsonb_set(rec, '{no}', to_jsonb(v)) where org_id = o and rec ->> 'no' = ts;
  elsif k in ('q', 's') then
    update vouchers set rec = jsonb_set(rec, '{no}', to_jsonb(v)) where org_id = o and rec ->> 'k' = k and rec ->> 'no' = ts;
  elsif k = 'j' then
    update journals set rec = jsonb_set(rec, '{no}', to_jsonb(v)) where org_id = o and rec ->> 'no' = ts;
  end if;
  perform set_config('tj.fixno', '', true);
end $$;

create or replace function fix_temp_nos(o uuid, k text, tmps bigint[], fl bigint default 0) returns jsonb
language plpgsql security definer set search_path = public as $$
declare t bigint; v bigint; nw bigint[] := '{}'; res jsonb := '{}'::jsonb; last bigint; i int;
begin
  if not num_ok(o) then raise exception 'غير مسموح' using errcode = '42501'; end if;
  if k not in ('i', 'q', 's', 'j', 'd', 'p') then raise exception 'نوع ترقيم غير معروف: %', k; end if;
  if tmps is null or cardinality(tmps) > 500 then raise exception 'قائمة غير صالحة'; end if;
  perform pg_advisory_xact_lock(hashtext(o::text || ':' || k));
  foreach t in array tmps loop
    if t is null or t >= 0 then continue; end if;
    if not exists (select 1 from temp_nos where org_id = o and temp_nos.k = fix_temp_nos.k and tmp = t) and not (t = any(nw)) then
      nw := nw || t;
    end if;
  end loop;
  if cardinality(nw) > 0 then
    last := reserve_nos(o, k, cardinality(nw), fl);
    for i in 1 .. cardinality(nw) loop
      insert into temp_nos(org_id, k, tmp, val) values (o, k, nw[i], last - cardinality(nw) + i);
    end loop;
  end if;
  foreach t in array tmps loop
    if t is null or t >= 0 then continue; end if;
    select val into v from temp_nos where org_id = o and temp_nos.k = fix_temp_nos.k and tmp = t;
    perform apply_temp_no(o, k, t, v);
    if t = any(nw) then
      insert into audit_log(org_id, tbl, ref, action, note)
      values (o, 'numbers', k, 'fixno', tmp_txt(t) || ' ← ' || v);
    end if;
    res := res || jsonb_build_object(t::text, v);
  end loop;
  return res;
end $$;

-- ---------- 7) دوال يستدعيها التطبيق ----------
-- صلاحياتي في منشأة (للواجهة)
create or replace function my_perms(o uuid) returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare m members; tn text;
begin
  select * into m from members where org_id = o and user_id = auth.uid();
  if not found then raise exception 'غير مسموح' using errcode = '42501'; end if;
  select name into tn from job_titles where id = m.title_id and org_id = o;
  return jsonb_build_object('role', m.role, 'grid', perm_eff(o, auth.uid()), 'reason', perm_reason(o, auth.uid()),
    'lock', perm_lock(o, auth.uid()), 'lock_h', (select lock_hours from orgs where id = o), 'title', tn,
    'custom', m.perms is not null);
end $$;

-- أعضاء المنشأة لشاشة الصلاحيات: المالك يرى الكل، المحاسب يرى الموظفين فقط (والمالك لا يظهر إيميله لغير المالك)
create or replace function perm_members(o uuid)
returns table(user_id uuid, email text, role app_role, display_name text, founder boolean, title_id bigint, title text,
              grid jsonb, custom jsonb, need_reason boolean, lock_own boolean, need_reason_set boolean, lock_own_set boolean, editable boolean)
language plpgsql stable security definer set search_path = public as $$
declare cr app_role := my_role(o); me uuid := auth.uid();
begin
  if cr is null or cr not in ('owner', 'accountant') then raise exception 'غير مسموح' using errcode = '42501'; end if;
  return query
    select m.user_id, case when m.role = 'owner' and cr <> 'owner' then null else u.email::text end,
           m.role, case when m.role = 'owner' and cr <> 'owner' then 'المالك' else m.display_name end,
           m.founder, m.title_id, j.name, perm_eff(o, m.user_id), m.perms,
           perm_reason(o, m.user_id), perm_lock(o, m.user_id), m.need_reason is not null, m.lock_own is not null,
           case when cr = 'owner' then m.role <> 'owner' else m.role = 'dallal' and m.user_id <> me end
      from members m join auth.users u on u.id = m.user_id
      left join job_titles j on j.id = m.title_id and j.org_id = m.org_id
     where m.org_id = o and (cr = 'owner' or m.role = 'dallal')
     order by m.created_at;
end $$;

-- المسميات (المالك والمحاسب يقرآن، المالك وحده يكتب)
create or replace function perm_titles(o uuid)
returns table(id bigint, name text, role app_role, perms jsonb, need_reason boolean, lock_own boolean, users int)
language plpgsql stable security definer set search_path = public as $$
begin
  if coalesce(my_role(o)::text, '') not in ('owner', 'accountant') then raise exception 'غير مسموح' using errcode = '42501'; end if;
  return query select j.id, j.name, j.role, perm_clean(j.perms), j.need_reason, j.lock_own,
                      (select count(*)::int from members m where m.org_id = o and m.title_id = j.id)
                 from job_titles j where j.org_id = o order by j.id;
end $$;

create or replace function title_save(o uuid, i bigint, nm text, r app_role, g jsonb, nr boolean, lk boolean) returns bigint
language plpgsql security definer set search_path = public as $$
declare v bigint; n text := btrim(coalesce(nm, '')); old job_titles;
begin
  if my_role(o) is distinct from 'owner' then raise exception 'المسميات للمالك فقط' using errcode = '42501'; end if;
  perform pw_block();
  if length(n) < 1 or length(n) > 40 then raise exception 'اكتب اسم المسمى (حتى 40 حرفاً)'; end if;
  if r is null or r not in ('dallal', 'accountant') then raise exception 'دور المسمى: موظف أو محاسب فقط' using errcode = '42501'; end if;
  if exists (select 1 from job_titles where org_id = o and lower(btrim(name)) = lower(n) and id is distinct from i) then
    raise exception 'يوجد مسمى بهذا الاسم';
  end if;
  if i is null then
    insert into job_titles(org_id, name, role, perms, need_reason, lock_own)
    values (o, n, r, perm_clean(coalesce(g, '{}'::jsonb)), coalesce(nr, false), coalesce(lk, false)) returning id into v;
    insert into audit_log(org_id, tbl, ref, action, note)
    values (o, 'titles', v::text, 'title_save', 'مسمى جديد: ' || n || ' · ' || rn_ar(r::text) || ' · ' || perm_txt(g)
            || case when coalesce(nr, false) then ' · سبب إلزامي' else '' end || case when coalesce(lk, false) then ' · قفل' else '' end);
  else
    select * into old from job_titles where id = i and org_id = o for update;
    if not found then raise exception 'المسمى غير موجود'; end if;
    if old.role <> r and exists (select 1 from members m where m.org_id = o and m.title_id = i) then
      raise exception 'لا يمكن تغيير دور مسمى عليه مستخدمون';
    end if;
    update job_titles set name = n, role = r, perms = perm_clean(coalesce(g, '{}'::jsonb)), need_reason = coalesce(nr, false),
           lock_own = coalesce(lk, false), updated_at = now() where id = i;
    v := i;
    insert into audit_log(org_id, tbl, ref, action, note)
    values (o, 'titles', v::text, 'title_save', 'تعديل مسمى: ' || old.name || ' · قبل: ' || perm_txt(old.perms)
            || case when old.need_reason then ' · سبب إلزامي' else '' end || case when old.lock_own then ' · قفل' else '' end
            || ' · بعد: ' || n || ' · ' || perm_txt(g)
            || case when coalesce(nr, false) then ' · سبب إلزامي' else '' end || case when coalesce(lk, false) then ' · قفل' else '' end);
  end if;
  return v;
end $$;

create or replace function title_del(o uuid, i bigint) returns void
language plpgsql security definer set search_path = public as $$
declare n text;
begin
  if my_role(o) is distinct from 'owner' then raise exception 'المسميات للمالك فقط' using errcode = '42501'; end if;
  perform pw_block();
  delete from job_titles where id = i and org_id = o returning name into n;
  if n is null then raise exception 'المسمى غير موجود'; end if;
  insert into audit_log(org_id, tbl, ref, action, note) values (o, 'titles', i::text, 'title_del', 'حذف مسمى: ' || n);
end $$;

-- هل الشبكة الجديدة لا تضيف حرفاً لا يملكه المتصل؟ (الحروف الموجودة أصلاً عند العضو لا تُحسب رفعاً)
create or replace function perm_raise_ok(nw jsonb, cur jsonb, mine jsonb) returns boolean language sql immutable as $$
  select not exists (
    select 1 from jsonb_each_text(perm_clean(nw)) x(k, v), regexp_split_to_table(x.v, '') c
     where c <> '' and strpos(coalesce(perm_clean(cur) ->> x.k, ''), c) = 0 and strpos(coalesce(perm_clean(mine) ->> x.k, ''), c) = 0)
$$;

-- تعديل صلاحيات عضو: t المسمى، g التخصيص الفردي (null = يرث)، nr/lk الخياران (null = يرث)
create or replace function perm_set(o uuid, u uuid, t bigint, g jsonb, nr boolean, lk boolean) returns void
language plpgsql security definer set search_path = public as $$
declare cr app_role := my_role(o); me uuid := auth.uid(); m members; j job_titles; b text; a text; ng jsonb;
begin
  if cr is null or cr not in ('owner', 'accountant') then raise exception 'تعديل الصلاحيات للمالك والمحاسب فقط' using errcode = '42501'; end if;
  perform pw_block();
  select * into m from members where org_id = o and user_id = u for update;
  if not found then raise exception 'ليس عضواً في المنشأة' using errcode = '42501'; end if;
  if m.role = 'owner' then raise exception 'صلاحيات المالك كاملة ولا تُعدَّل' using errcode = '42501'; end if;
  ng := case when g is null then null else perm_clean(g) end;
  if cr = 'accountant' then
    if u = me then raise exception 'لا يمكنك تعديل صلاحياتك' using errcode = '42501'; end if;
    if m.role <> 'dallal' then raise exception 'المحاسب يعدّل صلاحيات الموظفين فقط' using errcode = '42501'; end if;
    if t is distinct from m.title_id then raise exception 'تغيير المسمى للمالك فقط' using errcode = '42501'; end if;
    if nr is distinct from m.need_reason or lk is distinct from m.lock_own then
      raise exception 'خيارا «السبب الإلزامي» و«القفل» للمالك فقط' using errcode = '42501';
    end if;
    if ng is not null and not perm_raise_ok(ng, perm_eff(o, u), perm_eff(o, me)) then
      raise exception 'لا يمكنك منح صلاحية لا تملكها' using errcode = '42501';
    end if;
    -- إصلاح v84: الرجوع للافتراضي (g = null) لا يرفع الموظف فوق المحاسب: صلاحية المسمى أو افتراضي الدور ⊆ الحالية ∪ صلاحيتي
    if ng is null and not perm_raise_ok(coalesce((select jt.perms from job_titles jt where jt.id = m.title_id and jt.org_id = o), perm_default(m.role)),
                                        perm_eff(o, u), perm_eff(o, me)) then
      raise exception 'لا يمكنك منح صلاحية لا تملكها' using errcode = '42501';
    end if;
  end if;
  if t is not null then
    select * into j from job_titles where id = t and org_id = o;
    if not found then raise exception 'المسمى غير موجود'; end if;
    if j.role <> m.role then                                   -- المالك فقط يصل هنا (المحاسب لا يغيّر المسمى)
      update members set role = j.role where org_id = o and user_id = u;   -- حماية المؤسس والمالك في guard_members
    end if;
  end if;
  b := perm_desc(o, u);
  update members set title_id = t, perms = ng, need_reason = nr, lock_own = lk where org_id = o and user_id = u;
  a := perm_desc(o, u);
  insert into audit_log(org_id, tbl, ref, action, note)
  values (o, 'members', u::text, 'perm_set', coalesce(m.display_name, '—') || ' · قبل: ' || coalesce(b, '') || ' · بعد: ' || coalesce(a, ''));
end $$;

-- مدة تعديل الموظف لسجلاته (بالساعات) — للمالك فقط
create or replace function set_lock_hours(o uuid, h int) returns void
language plpgsql security definer set search_path = public as $$
declare b int;
begin
  if my_role(o) is distinct from 'owner' then raise exception 'للمالك فقط' using errcode = '42501'; end if;
  perform pw_block();
  if h is null or h < 1 or h > 720 then raise exception 'المدة من 1 إلى 720 ساعة'; end if;
  select lock_hours into b from orgs where id = o for update;
  update orgs set lock_hours = h where id = o;
  insert into audit_log(org_id, tbl, ref, action, note) values (o, 'orgs', o::text, 'lock_hours', 'مدة تعديل الموظف: ' || b || ' ← ' || h || ' ساعة');
end $$;

-- إخفاء إيميل المالك (واسمه في أسطر الأعضاء) عن غير المالك — داخل الخادم
create or replace function mask_owner(o uuid, tbl text, ref text, note text) returns text
language plpgsql stable security definer set search_path = public as $$
declare e text; n text := note;
begin
  if n is null then return null; end if;
  for e in select distinct u.email::text from auth.users u
            where u.email is not null and (u.id in (select m.user_id from members m where m.org_id = o and m.role = 'owner')
               or u.id in (select i.user_id from invites i where i.org_id = o and i.role = 'owner'))
  loop
    n := replace(n, e, 'المالك');
  end loop;
  if tbl = 'members' and exists (select 1 from members m where m.org_id = o and m.role = 'owner' and m.user_id::text = ref) then
    n := regexp_replace(n, '^[^·]*·', 'المالك ·');
  end if;
  return n;
end $$;

-- سجل التدقيق لمن يملك «ع» في سجل التدقيق (المالك يرى النص كما هو)
create or replace function audit_feed(o uuid, before bigint default null, lim int default 100)
returns table(id bigint, user_id uuid, at timestamptz, tbl text, ref text, action text, note text)
language plpgsql stable security definer set search_path = public as $$
declare own boolean := my_role(o) = 'owner';
begin
  if not pc(o, 'aud', 'v') then raise exception 'غير مسموح' using errcode = '42501'; end if;
  return query select a.id, a.user_id, a.at, a.tbl, a.ref, a.action,
                      case when own then a.note else mask_owner(o, a.tbl, a.ref, a.note) end
                 from audit_log a where a.org_id = o and (before is null or a.id < before)
                order by a.id desc limit least(greatest(coalesce(lim, 100), 1), 200);
end $$;

-- أسماء الأعضاء لسجل التدقيق (نفس شكل v68 حتى لا يتعطل تشغيل ملف أقدم بعده) — المالك يظهر «المالك» لغير المالك
create or replace function audit_people(o uuid)
returns table(user_id uuid, display_name text, role app_role)
language plpgsql stable security definer set search_path = public as $$
declare own boolean := my_role(o) = 'owner';
begin
  if not pc(o, 'aud', 'v') then raise exception 'غير مسموح' using errcode = '42501'; end if;
  return query select m.user_id, case when m.role = 'owner' and not own then 'المالك' else m.display_name end, m.role
                 from members m where m.org_id = o order by m.created_at;
end $$;
-- ...ومعها المسمى الوظيفي (يظهر بجانب الاسم في سجل التدقيق)
create or replace function audit_people_t(o uuid)
returns table(user_id uuid, display_name text, role app_role, title text)
language plpgsql stable security definer set search_path = public as $$
declare own boolean := my_role(o) = 'owner';
begin
  if not pc(o, 'aud', 'v') then raise exception 'غير مسموح' using errcode = '42501'; end if;
  return query select m.user_id, case when m.role = 'owner' and not own then 'المالك' else m.display_name end, m.role, j.name
                 from members m left join job_titles j on j.id = m.title_id and j.org_id = m.org_id
                where m.org_id = o order by m.created_at;
end $$;

-- كميات المباع والتالف من كل دفعة بواسطة غيري (كميات فقط) — ليبقى «المتوفر» صحيحاً لمن لا يرى فواتير غيره
create or replace function batch_used(o uuid) returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare s jsonb; d jsonb;
begin
  if my_role(o) is null then raise exception 'غير مسموح' using errcode = '42501'; end if;
  select coalesce(jsonb_object_agg(b, q), '{}'::jsonb) into s from (
    select rec ->> 'bid' b, sum(coalesce((rec ->> 'q')::numeric, 0)) q from sales
     where org_id = o and not x and created_by <> auth.uid() and coalesce(rec ->> 'bid', '') <> '' and (rec ->> 'q') ~ '^-?[0-9.]+$'
     group by 1) z;
  select coalesce(jsonb_object_agg(b, q), '{}'::jsonb) into d from (
    select rec ->> 'bid' b, sum(coalesce((rec ->> 'q')::numeric, 0)) q from damages
     where org_id = o and not x and created_by <> auth.uid() and coalesce(rec ->> 'bid', '') <> '' and (rec ->> 'q') ~ '^-?[0-9.]+$'
     group by 1) z;
  return jsonb_build_object('s', s, 'd', d);
end $$;

-- ---------- 8) الامتيازات ----------
-- Supabase يعطي anon و authenticated صلاحية execute تلقائياً على كل دالة جديدة: نسحبها ثم نمنح المقصود فقط
revoke execute on function doc_no_ok(jsonb), doc_nos_ok(text, jsonb, jsonb), doc_key(text, jsonb), perm_secs(), sec_ar(text), perm_clean(jsonb), perm_all(), perm_default(app_role),
  row_sec(text, jsonb), perm_txt(jsonb), perm_eff(uuid, uuid), perm_reason(uuid, uuid), perm_lock(uuid, uuid),
  perm_desc(uuid, uuid), pc(uuid, text, text), pany(uuid, text), op_exists(text, uuid, text),
  doc_info(uuid, text, jsonb), perm_guard(), audit_op(), guard_perm(), num_ok(uuid),
  max_used_no(uuid, text), reserve_nos(uuid, text, int, bigint), apply_temp_no(uuid, text, bigint, bigint),
  fix_temp_nos(uuid, text, bigint[], bigint), my_perms(uuid), perm_members(uuid), perm_titles(uuid),
  title_save(uuid, bigint, text, app_role, jsonb, boolean, boolean), title_del(uuid, bigint),
  perm_raise_ok(jsonb, jsonb, jsonb), perm_set(uuid, uuid, bigint, jsonb, boolean, boolean), set_lock_hours(uuid, int),
  mask_owner(uuid, text, text, text), audit_feed(uuid, bigint, int), audit_people(uuid), audit_people_t(uuid), batch_used(uuid)
  from public, anon, authenticated;
revoke execute on function doc_no_ok(jsonb), doc_nos_ok(text, jsonb, jsonb), doc_key(text, jsonb), perm_eff(uuid, uuid), perm_reason(uuid, uuid), perm_lock(uuid, uuid), perm_desc(uuid, uuid),
  doc_info(uuid, text, jsonb), perm_guard(), guard_perm(), mask_owner(uuid, text, text, text), op_exists(text, uuid, text)
  from service_role;
-- تستخدمها السياسات (RLS تنفّذ الدوال بصلاحية المستخدم): تكشف صلاحيات المستخدم نفسه فقط، ولا تقرأ بيانات أحد
grant execute on function pc(uuid, text, text), row_sec(text, jsonb), op_exists(text, uuid, text) to authenticated;
-- يستدعيها التطبيق مباشرة (كلها تفحص الدور بنفسها)
grant execute on function reserve_nos(uuid, text, int, bigint), fix_temp_nos(uuid, text, bigint[], bigint),
  my_perms(uuid), perm_members(uuid), perm_titles(uuid), title_save(uuid, bigint, text, app_role, jsonb, boolean, boolean),
  title_del(uuid, bigint), perm_set(uuid, uuid, bigint, jsonb, boolean, boolean), set_lock_hours(uuid, int),
  audit_feed(uuid, bigint, int), audit_people(uuid), audit_people_t(uuid), batch_used(uuid)
  to authenticated;
