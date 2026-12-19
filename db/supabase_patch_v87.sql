-- =====================================================================
-- التاجر الحر — تحديث v87: حدود وضع التجربة (يُشغَّل بعد v86 أو v84)
-- آمن لإعادة التشغيل. لا يُشغَّل في Supabase قبل مراجعة المالك.
--
-- القاعدة:
--   * المنشأة في «وضع التجربة» (org_trial.on) يُسمح لها بـ 30 مستنداً من كل نوع:
--       sale = فاتورة بيع (رقم inv)، buy = فاتورة مشتريات/مخزون (رقم pi، أو الدفعة نفسها إن لم يكن لها رقم)،
--       vq = سند قبض مستقل، vs = سند صرف مستقل (السند المولّد من فاتورة — si/inv/pi/sid لفاتورة أو سطر موجود فعلاً — جزء منها ولا يُحسب).
--     المستند يُحسب مرة واحدة مهما كان عدد بنوده، والعدّاد تراكمي (الإلغاء/الحذف لا يعيده).
--   * بعد الحد: يُرفض فقط إنشاء مستند جديد من النوع المستنفد برمز TJTRIAL. العرض والتقارير والتعديل والإلغاء تبقى.
--   * المنشآت الموجودة وقت التشغيل لا تدخل وضع التجربة (بلا حد). الجديدة تدخله تلقائياً (مشغّل على orgs).
--   * أي اشتراك مدفوع (m3 / m6 / y1 / lifetime) — عند الإنشاء بكود مدفوع، أو التجديد بكود، أو «دائم» من اللوحة — يلغي الوضع
--     (مشغّل على org_subs). مدير المنصة يفعّله أو يلغيه يدوياً (plt_trial_set)، وعند التفعيل تُسجَّل مستندات المنشأة
--     الموجودة كـ«سابقة» لا تُحسب ولا تُمنع من التعديل.
--   * الموظف والمحاسب والمالك يشتركون في عدّاد المنشأة. الطلبات لا تُحسب حتى تتحول لفاتورة.
--
-- الجداول: org_trial (الوضع لكل منشأة)، trial_cnt (عدّاد لكل منشأة/نوع، يُقفل for update)، trial_docs (كل مستند حُسب أو سُجّل
--          سابقاً، مفتاح فريد يمنع العدّ المزدوج: سطر إضافي، إعادة إرسال بعد انقطاع، تثبيت رقم مؤقت). بلا صلاحية مباشرة لأحد.
-- المشغّل: b_trial (بعد b_perm أبجدياً) قبل الإضافة والتعديل على sales / stock / vouchers.
-- الدوال: my_trial(o) لأي عضو، plt_trial_list() و plt_trial_set(o,on) لمدير المنصة. الباقي داخلي بلا execute.
-- =====================================================================

create table if not exists org_trial (
  org_id uuid primary key references orgs(id) on delete cascade,
  "on" boolean not null default true,
  since timestamptz not null default now(),
  by_user uuid,
  updated_at timestamptz not null default now()
);
create table if not exists trial_cnt (
  org_id uuid not null references orgs(id) on delete cascade,
  k text not null check (k in ('sale', 'buy', 'vq', 'vs')),
  n int not null default 0 check (n >= 0),
  primary key (org_id, k)
);
create table if not exists trial_docs (
  org_id uuid not null references orgs(id) on delete cascade,
  k text not null check (k in ('sale', 'buy', 'vq', 'vs')),
  doc text not null,
  legacy boolean not null default false,        -- موجود قبل تفعيل الوضع: لا يُحسب
  at timestamptz not null default now(),
  by_user uuid,
  primary key (org_id, k, doc)
);
alter table org_trial enable row level security;
alter table trial_cnt enable row level security;
alter table trial_docs enable row level security;
revoke all on org_trial, trial_cnt, trial_docs from public, anon, authenticated;

-- ---------- ثوابت ومفاتيح ----------
create or replace function trial_limit() returns int language sql immutable as $$ select 30 $$;

-- رقم مستند كعدد صحيح (يقبل السالب للأرقام المؤقتة)، وإلا null
create or replace function trial_no(t text) returns bigint language sql immutable as $$
  select case when t ~ '^-?[0-9]{1,15}$' then t::bigint end
$$;

-- نوع المستند لسجل: sale | buy | vq | vs (السند المرتبط بفاتورة يُستثنى في المشغّل بعد التحقق من وجود الفاتورة: trial_vlinked)
create or replace function trial_k(t text, r jsonb) returns text language sql immutable set search_path = public as $$
  select case
    when t = 'sales' then 'sale'
    when t = 'stock' then 'buy'
    when t = 'vouchers' then case when r ->> 'k' = 's' then 'vs' else 'vq' end
  end
$$;

-- سند مولّد من فاتورة: مرتبط بفاتورة بيع (si/inv) أو مشتريات (pi) أو سطر بيع (sid) **موجود فعلاً** في المنشأة.
-- ربط برقم لا وجود له لا يُعفي السند من العدّ.
create or replace function trial_vlinked(o uuid, r jsonb) returns boolean
language sql stable security definer set search_path = public as $$
  select (coalesce(nullif(r ->> 'si', ''), nullif(r ->> 'inv', '')) is not null
          and exists (select 1 from sales s where s.org_id = o and jn(s.rec ->> 'inv') = jn(coalesce(nullif(r ->> 'si', ''), r ->> 'inv'))))
      or (coalesce(r ->> 'pi', '') <> ''
          and exists (select 1 from stock s where s.org_id = o and jn(s.rec ->> 'pi') = jn(r ->> 'pi')))
      or (coalesce(r ->> 'sid', '') <> ''
          and exists (select 1 from sales s where s.org_id = o and s.app_id = r ->> 'sid'))
$$;

-- مفتاح المستند: الفاتورة برقمها (كل بنودها مستند واحد)، والسند والدفعة بلا رقم فاتورة بمعرّفها (app_id)
create or replace function trial_doc(t text, r jsonb, a text) returns text language sql immutable set search_path = public as $$
  select case
    when t = 'sales' then coalesce('i:' || trial_no(r ->> 'inv'), 'a:' || a)
    when t = 'stock' then coalesce('p:' || trial_no(r ->> 'pi'), 'a:' || a)
    else 'a:' || a
  end
$$;

-- هل المنشأة محدودة الآن؟ (وضع التجربة مفعّل)
create or replace function trial_on(o uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select coalesce((select t."on" from org_trial t where t.org_id = o), false)
$$;

-- تسجيل مستندات المنشأة الموجودة كـ«سابقة» (عند التفعيل اليدوي) — لا تُحسب ولا تُمنع من التعديل أو إضافة بنود لها
create or replace function trial_snapshot(o uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  insert into trial_docs(org_id, k, doc, legacy)
    select distinct o, 'sale', trial_doc('sales', rec, app_id), true from sales where org_id = o
  on conflict do nothing;
  insert into trial_docs(org_id, k, doc, legacy)
    select distinct o, 'buy', trial_doc('stock', rec, app_id), true from stock where org_id = o
  on conflict do nothing;
  insert into trial_docs(org_id, k, doc, legacy)
    select distinct o, trial_k('vouchers', rec), trial_doc('vouchers', rec, app_id), true from vouchers where org_id = o
  on conflict do nothing;
end $$;

-- ---------- المشغّل ----------
create or replace function trial_guard() returns trigger
language plpgsql security definer set search_path = public as $$
declare kk text; dc text; od text; c int; tn text := tg_table_name;
begin
  if not trial_on(new.org_id) then return new; end if;
  kk := trial_k(tn, new.rec);
  dc := trial_doc(tn, new.rec, new.app_id);
  -- تثبيت رقم مؤقت (fix_temp_nos ← apply_temp_no): نفس المستند برقمه النهائي — ينتقل تسجيله ولا يُحسب مرة ثانية.
  -- يُقبل فقط إذا كان التغيير هو نفسه المحفوظ في temp_nos (المؤقت ← النهائي)، فلا يفيد ضبط tj.fixno لأي تغيير آخر.
  if tg_op = 'UPDATE' and current_setting('tj.fixno', true) = '1' and kk in ('sale', 'buy') and trial_k(tn, old.rec) = kk then
    od := trial_doc(tn, old.rec, old.app_id);
    if od is distinct from dc and exists (select 1 from temp_nos m where m.org_id = new.org_id
         and m.k = case kk when 'sale' then 'i' else 'p' end
         and m.tmp = trial_no(case kk when 'sale' then old.rec ->> 'inv' else old.rec ->> 'pi' end)
         and m.val = trial_no(case kk when 'sale' then new.rec ->> 'inv' else new.rec ->> 'pi' end)) then
      if exists (select 1 from trial_docs where org_id = new.org_id and trial_docs.k = kk and doc = od) then
        insert into trial_docs(org_id, k, doc, legacy, at, by_user)
          select org_id, trial_docs.k, dc, legacy, at, by_user from trial_docs
           where org_id = new.org_id and trial_docs.k = kk and doc = od
        on conflict do nothing;
      end if;
      return new;
    end if;
  end if;
  if kk is null or new.x then return new; end if;                         -- لا يُحسب، أو ملغى (لا يُنشئ مستنداً)
  if tn = 'vouchers' and trial_vlinked(new.org_id, new.rec) then return new; end if;   -- جزء من فاتورة
  -- عدّاد المنشأة لهذا النوع مقفل حتى نهاية المعاملة: طلبان متزامنان لا يتجاوزان الحد ولا يحسبان نفس المستند مرتين
  if not exists (select 1 from trial_cnt where org_id = new.org_id and trial_cnt.k = kk) then
    insert into trial_cnt(org_id, k, n) values (new.org_id, kk, 0) on conflict do nothing;
  end if;
  select n into c from trial_cnt where org_id = new.org_id and trial_cnt.k = kk for update;
  if exists (select 1 from trial_docs where org_id = new.org_id and trial_docs.k = kk and doc = dc) then
    return new;                                                          -- بند آخر في نفس المستند، أو إعادة إرسال، أو تعديل
  end if;
  if c >= trial_limit() then
    raise exception '%', case kk
      when 'sale' then 'انتهت فواتير البيع المجانية في التجربة (' || trial_limit() || '). اشترك للمتابعة — بياناتك محفوظة ويمكنك العرض والتعديل والتصدير'
      when 'buy'  then 'انتهت فواتير المشتريات المجانية في التجربة (' || trial_limit() || '). اشترك للمتابعة — بياناتك محفوظة ويمكنك العرض والتعديل والتصدير'
      when 'vq'   then 'انتهت سندات القبض المجانية في التجربة (' || trial_limit() || '). اشترك للمتابعة — بياناتك محفوظة ويمكنك العرض والتعديل والتصدير'
      else             'انتهت سندات الصرف المجانية في التجربة (' || trial_limit() || '). اشترك للمتابعة — بياناتك محفوظة ويمكنك العرض والتعديل والتصدير'
    end using errcode = 'TJTRL', hint = 'TJTRIAL:' || kk;
  end if;
  insert into trial_docs(org_id, k, doc, by_user) values (new.org_id, kk, dc, auth.uid());
  update trial_cnt set n = n + 1 where org_id = new.org_id and trial_cnt.k = kk;
  return new;
end $$;

do $$
declare t text;
begin
  foreach t in array array['sales', 'stock', 'vouchers'] loop
    execute format('drop trigger if exists b_trial on %I', t);
    execute format('create trigger b_trial before insert or update on %I for each row execute function trial_guard()', t);
  end loop;
end $$;

-- المنشأة الجديدة تبدأ في وضع التجربة (الموجودة قبل التحديث بلا صف = بلا حد)
create or replace function trial_new_org() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  insert into org_trial(org_id, "on", by_user) values (new.id, true, auth.uid()) on conflict (org_id) do nothing;
  return new;
end $$;
drop trigger if exists z_trial on orgs;
create trigger z_trial after insert on orgs for each row execute function trial_new_org();

-- اشتراك مدفوع (إنشاء بكود مدفوع، تجديد بكود، «دائم» من اللوحة) يلغي وضع التجربة. «تمديد/حتى تاريخ» من اللوحة (custom) لا يلغيه.
create or replace function trial_paid() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  if new.kind in ('m3', 'm6', 'y1', 'lifetime') then
    update org_trial set "on" = false, by_user = auth.uid(), updated_at = now() where org_id = new.org_id and "on";
  end if;
  return new;
end $$;
drop trigger if exists z_trial on org_subs;
create trigger z_trial after insert or update on org_subs for each row execute function trial_paid();

-- ---------- دوال التطبيق ----------
-- أي عضو: حالة التجربة والعدّادات (on = محدودة الآن)
create or replace function my_trial(o uuid) returns jsonb
language plpgsql stable security definer set search_path = public as $$
begin
  if my_role(o) is null then raise exception 'غير مسموح' using errcode = '42501'; end if;
  return jsonb_build_object('on', trial_on(o), 'lim', trial_limit(),
    'sale', coalesce((select n from trial_cnt where org_id = o and k = 'sale'), 0),
    'buy',  coalesce((select n from trial_cnt where org_id = o and k = 'buy'), 0),
    'vq',   coalesce((select n from trial_cnt where org_id = o and k = 'vq'), 0),
    'vs',   coalesce((select n from trial_cnt where org_id = o and k = 'vs'), 0));
end $$;

-- مدير المنصة: كل المنشآت مع وضع التجربة وعدّاداتها
create or replace function plt_trial_list() returns table(org_id uuid, trial boolean, sale int, buy int, vq int, vs int)
language plpgsql stable security definer set search_path = public as $$
begin
  if not is_platform_admin() then raise exception 'لمدير المنصة فقط' using errcode = '42501'; end if;
  return query select o.id, coalesce(t."on", false),
    coalesce((select n from trial_cnt c where c.org_id = o.id and c.k = 'sale'), 0),
    coalesce((select n from trial_cnt c where c.org_id = o.id and c.k = 'buy'), 0),
    coalesce((select n from trial_cnt c where c.org_id = o.id and c.k = 'vq'), 0),
    coalesce((select n from trial_cnt c where c.org_id = o.id and c.k = 'vs'), 0)
    from orgs o left join org_trial t on t.org_id = o.id order by o.created_at desc;
end $$;

-- مدير المنصة: تفعيل وضع التجربة لمنشأة أو إلغاؤه (العدّادات تبقى كما هي — تراكمية)
create or replace function plt_trial_set(o uuid, enable boolean) returns void
language plpgsql security definer set search_path = public as $$
declare v boolean := enable;
begin
  if not is_platform_admin() then raise exception 'لمدير المنصة فقط' using errcode = '42501'; end if;
  if v is null then raise exception 'قيمة غير صالحة'; end if;
  if not exists (select 1 from orgs where id = o) then raise exception 'منشأة غير موجودة'; end if;
  perform 1 from orgs where id = o for update;
  if v then perform trial_snapshot(o); end if;
  insert into org_trial(org_id, "on", by_user, updated_at) values (o, v, auth.uid(), now())
  on conflict (org_id) do update set "on" = excluded."on", by_user = excluded.by_user, updated_at = now();
  insert into sub_log(org_id, by_user, action, note) values (o, auth.uid(), case when v then 'trial_on' else 'trial_off' end, null);
end $$;

-- ---------- الصلاحيات ----------
revoke execute on function trial_limit(), trial_no(text), trial_k(text, jsonb), trial_vlinked(uuid, jsonb), trial_doc(text, jsonb, text), trial_on(uuid),
  trial_snapshot(uuid), trial_guard(), trial_new_org(), trial_paid(), my_trial(uuid), plt_trial_list(), plt_trial_set(uuid, boolean)
  from public, anon, authenticated;
grant execute on function my_trial(uuid), plt_trial_list(), plt_trial_set(uuid, boolean) to authenticated;
