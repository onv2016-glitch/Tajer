-- =====================================================================
-- التاجر الحر — تحديث قاعدة البيانات للنسخة 74 (حد 50 عضواً للمنشأة + منع حذف دفعة عليها مبيعات)
-- المتطلب: supabase_schema.sql ← v67 ← v68 ← v69 ← v70 ← v71 ثم هذا الملف.
-- طريقة التشغيل: Supabase → SQL Editor → New query → الصق الملف كاملاً → Run
-- آمن لإعادة التشغيل.
-- تنبيه: هذا الملف يحتوي التعريف الكامل الحالي لـ invite_upsert و staff_add. إذا أعدت تشغيل ملف أقدم
-- (v70 أو v71) بعده، فسترجع نسخة الدالة القديمة بلا الحد — أعد تشغيل هذا الملف بعده دائماً.
--
-- ماذا يفعل:
--  1) حد الأعضاء: الأعضاء الفعليون + الدعوات المعلّقة ≤ org_member_cap() (= 50 الآن، ثابت واحد يُربط
--     لاحقاً بخطة الاشتراك). يُفرض في invite_upsert (فيشمل add_member القديمة و staff_created) وفي
--     staff_add (قبل إنشاء أي حساب) برمز TJCAP ورسالة عربية. الحد اليومي (20، TJLIM) كما هو.
--     إعادة دعوة شخص عنده دعوة معلّقة لا تُحسب مرتين، والعضو الموجود لا يُحسب (staff_add ترجع member).
--  2) مشغّل c_sold على stock: يرفض تحويل دفعة إلى ملغاة (x) إذا كان عليها بيع فعّال في sales، برمز TJSLD.
--     (التالف يمنعه التطبيق فقط: جدول damages يُرفع بعد stock، فلو فُحص هنا لرُفض إلغاء صحيح.)
--  · لا يغيّر أي عملية أو رقم أو اشتراك أو عضو موجود، ولا يمس الصلاحيات الأخرى.
-- =====================================================================

-- ---------- 1) حد الأعضاء ----------
create or replace function org_member_cap() returns int
language sql immutable as $$ select 50 $$;

-- داخلية: هل تتسع المنشأة لعضو/دعوة جديدة للمستخدم u؟ (u = null: حساب سيُنشأ الآن)
create or replace function member_cap_check(o uuid, u uuid) returns void
language plpgsql security definer set search_path = public as $$
declare n int;
begin
  perform pg_advisory_xact_lock(hashtext('tj_member_cap:' || o::text));   -- طلبان متزامنان لا يتجاوزان الحد
  if u is not null and (exists (select 1 from members where org_id = o and user_id = u)
                        or exists (select 1 from invites where org_id = o and user_id = u and status = 'pending')) then
    return;                                                                -- موجود أصلاً: لا يزيد العدد
  end if;
  select (select count(*) from members where org_id = o)
       + (select count(*) from invites i where i.org_id = o and i.status = 'pending'
            and not exists (select 1 from members m where m.org_id = o and m.user_id = i.user_id)) into n;
  if n >= org_member_cap() then
    raise exception 'وصلت للحد الأقصى: % مستخدماً للمنشأة (الأعضاء + الدعوات المعلّقة). احذف عضواً أو ألغِ دعوة معلّقة أولاً.', org_member_cap()
      using errcode = 'TJCAP';
  end if;
end $$;

-- نفس دالة v71 (الحد اليومي) + حد الأعضاء قبل أي دعوة جديدة
create or replace function invite_upsert(o uuid, u uuid, r app_role, who text) returns void
language plpgsql security definer set search_path = public as $$
declare e text;
begin
  perform staff_quota(o);
  perform member_cap_check(o, u);
  update invites set role = r, display_name = nullif(btrim(coalesce(who, '')), ''), invited_by = auth.uid(), created_at = now()
   where org_id = o and user_id = u and status = 'pending';
  if not found then
    insert into invites(org_id, user_id, role, display_name, invited_by) values (o, u, r, nullif(btrim(coalesce(who, '')), ''), auth.uid());
  end if;
  select email into e from auth.users where id = u;
  insert into audit_log(org_id, tbl, ref, action, note)
  values (o, 'members', u::text, 'inv_send', coalesce(nullif(btrim(coalesce(who, '')), ''), '—') || ' · ' || coalesce(e, '') || ' · ' || rn_ar(r::text));
end $$;

-- نفس دالة v71 + حد الأعضاء قبل إنشاء الحساب أو الدعوة (حتى لا يُنشأ حساب ثم يُرفض)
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
  perform member_cap_check(o, u);
  perform staff_quota(o);
  if u is null then return 'create'; end if;
  perform invite_upsert(o, u, r, who);
  return 'ok';
end $$;

-- ---------- 2) منع حذف (إلغاء) دفعة مخزون عليها مبيعات ----------
create index if not exists sales_bid on sales (org_id, (rec->>'bid')) where not x;

create or replace function stock_sold_guard() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  if new.x and not coalesce(old.x, false)
     and exists (select 1 from sales s where s.org_id = new.org_id and not s.x and s.rec->>'bid' = new.app_id) then
    raise exception 'لا يمكن حذف سطر عليه مبيعات. عدّل العدد أو ألغِ المبيعات أولاً' using errcode = 'TJSLD';
  end if;
  return new;
end $$;

drop trigger if exists c_sold on stock;
create trigger c_sold before update on stock for each row execute function stock_sold_guard();

-- ---------- 3) الامتيازات (Supabase يمنح anon و authenticated تلقائياً: نسحبها صراحةً) ----------
revoke execute on function org_member_cap(), member_cap_check(uuid, uuid), stock_sold_guard(),
  staff_quota(uuid), invite_upsert(uuid, uuid, app_role, text),
  staff_add(uuid, uuid, text, app_role, text) from public, anon, authenticated;
grant execute on function staff_add(uuid, uuid, text, app_role, text) to service_role;
-- الدوال الداخلية لا ينفّذها أحد مباشرة (ولا مفتاح الخدمة)
revoke execute on function org_member_cap(), member_cap_check(uuid, uuid), stock_sold_guard(), staff_quota(uuid),
  invite_upsert(uuid, uuid, app_role, text) from service_role;
