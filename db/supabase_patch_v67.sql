-- =====================================================================
-- التاجر الحر — تحديث قاعدة البيانات للنسخة 67
-- طريقة التشغيل: Supabase → SQL Editor → New query → الصق الملف كاملاً → Run
-- آمن لإعادة التشغيل (يمكن تشغيله أكثر من مرة).
-- =====================================================================

-- 1) الرصيد الافتتاحي: المالك فقط يضيف ويعدّل (كان مسموحاً للدلال)
drop policy if exists opening_bals_ins on opening_bals;
drop policy if exists opening_bals_upd on opening_bals;
create policy opening_bals_ins on opening_bals for insert to authenticated
  with check (my_role(org_id) = 'owner');
create policy opening_bals_upd on opening_bals for update to authenticated
  using (my_role(org_id) = 'owner') with check (my_role(org_id) = 'owner');

-- 2) قائمة المستخدمين مع إيميلاتهم (للمالك فقط)
create or replace function list_members(o uuid)
returns table(user_id uuid, email text, role app_role, display_name text)
language plpgsql stable security definer set search_path = public as $$
begin
  if my_role(o) is distinct from 'owner' then raise exception 'للمالك فقط'; end if;
  return query
    select m.user_id, u.email::text, m.role, m.display_name
    from members m join auth.users u on u.id = m.user_id
    where m.org_id = o order by m.created_at;
end $$;
revoke execute on function list_members(uuid) from public, anon;
grant execute on function list_members(uuid) to authenticated;

-- 3) التاريخ الفارغ في سجل لا يرفض العملية
create or replace function row_prep() returns trigger language plpgsql as $$
begin
  if tg_op = 'INSERT' then
    new.created_by := auth.uid(); new.created_at := now();
    new.updated_by := null;       new.updated_at := null;
  else
    new.org_id := old.org_id; new.app_id := old.app_id;
    new.created_by := old.created_by; new.created_at := old.created_at;
    new.updated_by := auth.uid(); new.updated_at := now();
  end if;
  if nullif(new.rec ->> 'd', '') is not null and new.rec ->> 'd' !~ '^\d{4}-\d{2}-\d{2}$' then
    raise exception 'صيغة التاريخ غير صحيحة: %', new.rec ->> 'd';
  end if;
  new.d := nullif(new.rec ->> 'd', '')::date;
  new.x := coalesce(new.rec ->> 'x', '0') in ('1', 'true');
  return new;
end $$;
