-- =====================================================================
-- التاجر الحر — تحديث قاعدة البيانات للنسخة 71 (الطلبات + حد يومي لإضافة المستخدمين)
-- المتطلب: supabase_schema.sql ← v67 ← v68 ← v69 ← v70 ثم هذا الملف.
-- طريقة التشغيل: Supabase → SQL Editor → New query → الصق الملف كاملاً → Run
-- آمن لإعادة التشغيل. (إذا أعدت تشغيل ملف v70 بعده، أعد تشغيل هذا الملف بعده أيضاً.)
--
-- ماذا يفعل:
--  · جدول orders (طلبات العملاء المسبقة): مرجع للتجهيز، ليس سجلاً محاسبياً.
--    - نفس شكل جداول العمليات: سجل لكل طلب {org_id, app_id, rec jsonb, d = تاريخ التسليم, x = محذوف}.
--    - القراءة: كل أعضاء المنشأة. الإضافة والتعديل والحذف (وسم x): المالك والموظف لأي طلب وفي أي يوم.
--      المحاسب لا يكتب. لا يوجد حذف فعلي (الحذف وسم x كبقية البيانات، فيبقى أثره في سجل التدقيق).
--    - مشغّلات: a0_sub (الاشتراك المنتهي = قراءة فقط) و a1_pw (الكلمة المؤقتة = لا كتابة)
--      و row_prep و audit_op (كل إضافة وتعديل وحذف في سجل التدقيق). لا يتأثر بالأشهر المثبّتة.
--  · حد يومي: 20 إضافة/دعوة مستخدم لكل منشأة في اليوم (بتوقيت الرياض)، يفرضه الخادم في
--    staff_add (دالة الخادم tj-admin) وفي invite_upsert (يشمل add_member القديمة) برمز TJLIM.
--  · لا يغيّر أي عملية أو رقم أو اشتراك أو عضو.
-- =====================================================================

-- ---------- 1) جدول الطلبات ----------
create table if not exists orders (
  id uuid primary key default gen_random_uuid(),
  org_id uuid not null references orgs(id) on delete cascade,
  app_id text not null,                       -- معرّف الطلب من التطبيق (يسمح بالإدخال دون إنترنت)
  rec jsonb not null,                         -- الطلب: {id,d,shop,st,L:[{item,q,u,p}],note,x}
  d date,                                     -- تاريخ التسليم (يُستخرج من rec.d)
  x boolean not null default false,           -- محذوف (يُستخرج من rec.x)
  created_by uuid not null default auth.uid() references auth.users(id),
  created_at timestamptz not null default now(),
  updated_by uuid, updated_at timestamptz,
  unique (org_id, app_id)
);
create index if not exists orders_org_d on orders (org_id, d);

-- حجم معقول للطلب الواحد (يمنع إغراق القاعدة بسجل ضخم)
do $$
begin
  if not exists (select 1 from pg_constraint where conname = 'orders_rec_ok') then
    alter table orders add constraint orders_rec_ok
      check (jsonb_typeof(rec) = 'object' and pg_column_size(rec) <= 65536);
  end if;
end $$;

alter table orders enable row level security;
drop policy if exists orders_sel on orders;
drop policy if exists orders_ins on orders;
drop policy if exists orders_upd on orders;
create policy orders_sel on orders for select to authenticated using (my_role(org_id) is not null);
create policy orders_ins on orders for insert to authenticated with check (my_role(org_id) in ('owner', 'dallal'));
-- الطلبات مرجع لا سجل محاسبي: المالك والموظف يعدّلان أي طلب في أي يوم (بلا قيد «نفس اليوم»)
create policy orders_upd on orders for update to authenticated
  using (my_role(org_id) in ('owner', 'dallal')) with check (my_role(org_id) in ('owner', 'dallal'));
-- لا سياسة حذف: الحذف بوسم x

revoke all on orders from public, anon, authenticated;
grant select, insert, update on orders to authenticated;

drop trigger if exists a0_sub on orders;
drop trigger if exists a1_pw on orders;
drop trigger if exists a_prep on orders;
drop trigger if exists z_audit on orders;
create trigger a0_sub before insert or update or delete on orders for each row execute function enforce_sub();
create trigger a1_pw  before insert or update or delete on orders for each row execute function enforce_pw();
create trigger a_prep before insert or update on orders for each row execute function row_prep();
create trigger z_audit after insert or update on orders for each row execute function audit_op();

-- التحديث الفوري (Realtime) إن كان مفعّلاً في المشروع
do $$
begin
  if exists (select 1 from pg_publication where pubname = 'supabase_realtime')
     and not exists (select 1 from pg_publication_tables where pubname = 'supabase_realtime' and schemaname = 'public' and tablename = 'orders') then
    alter publication supabase_realtime add table orders;
  end if;
end $$;

-- ---------- 2) حد يومي لإضافة المستخدمين (20 لكل منشأة في اليوم، بتوقيت الرياض) ----------
create index if not exists audit_log_inv_send on audit_log (org_id, at) where action = 'inv_send';

create or replace function staff_quota(o uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  perform pg_advisory_xact_lock(hashtext('tj_staff_quota:' || o::text));   -- طلبان متزامنان لا يتجاوزان الحد
  if (select count(*) from audit_log
       where org_id = o and action = 'inv_send'
         and at >= (date_trunc('day', now() at time zone 'Asia/Riyadh') at time zone 'Asia/Riyadh')) >= 20 then
    raise exception 'وصلت للحد اليومي: 20 إضافة أو دعوة مستخدم للمنشأة في اليوم. حاول غداً.' using errcode = 'TJLIM';
  end if;
end $$;

-- نفس دالة v70 + فحص الحد قبل أي دعوة
create or replace function invite_upsert(o uuid, u uuid, r app_role, who text) returns void
language plpgsql security definer set search_path = public as $$
declare e text;
begin
  perform staff_quota(o);
  update invites set role = r, display_name = nullif(btrim(coalesce(who, '')), ''), invited_by = auth.uid(), created_at = now()
   where org_id = o and user_id = u and status = 'pending';
  if not found then
    insert into invites(org_id, user_id, role, display_name, invited_by) values (o, u, r, nullif(btrim(coalesce(who, '')), ''), auth.uid());
  end if;
  select email into e from auth.users where id = u;
  insert into audit_log(org_id, tbl, ref, action, note)
  values (o, 'members', u::text, 'inv_send', coalesce(nullif(btrim(coalesce(who, '')), ''), '—') || ' · ' || coalesce(e, '') || ' · ' || rn_ar(r::text));
end $$;

-- نفس دالة v70 + فحص الحد قبل إنشاء الحساب أو الدعوة (حتى لا يُنشأ حساب ثم يُرفض)
create or replace function staff_add(caller uuid, o uuid, em text, r app_role, who text) returns text
language plpgsql security definer set search_path = public as $$
declare u uuid; e text := lower(btrim(coalesce(em, '')));
begin
  perform staff_as(caller);
  perform staff_owner(o);
  if e !~ '^[^@[:space:]]+@[^@[:space:]]+\.[^@[:space:]]+$' then raise exception 'الإيميل غير صحيح'; end if;
  if nullif(btrim(coalesce(who, '')), '') is null then raise exception 'اكتب الاسم'; end if;
  select id into u from auth.users where lower(email) = e;
  if u is not null and exists (select 1 from members where org_id = o and user_id = u) then return 'member'; end if;
  perform staff_quota(o);
  if u is null then return 'create'; end if;
  perform invite_upsert(o, u, r, who);
  return 'ok';
end $$;

-- ---------- 3) الامتيازات ----------
revoke execute on function staff_quota(uuid), invite_upsert(uuid, uuid, app_role, text),
  staff_add(uuid, uuid, text, app_role, text) from public, anon, authenticated;
grant execute on function staff_add(uuid, uuid, text, app_role, text) to service_role;
-- staff_quota داخلية: لا ينفّذها أحد مباشرة (ولا مفتاح الخدمة)
revoke execute on function staff_quota(uuid) from service_role;
