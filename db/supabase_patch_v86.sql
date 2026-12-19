-- =====================================================================
-- التاجر الحر — تحديث v86: تغيير إيميل مستخدم من مدير المنصة (المالك التقني)
-- يُشغَّل بعد v84 (ويحتاج v69 لـ platform_admins و sub_log، وv70 لـ staff_as). آمن لإعادة التشغيل.
--
-- 1) plt_org_owners(o)               ← التطبيق (لوحة المنصة): مالكو منشأة (المعرّف والإيميل والاسم والمؤسس) — لمدير المنصة فقط.
-- 2) staff_email_check(caller,u,em)  ← دالة الخادم tj-admin فقط (مفتاح الخدمة): كل الفحوص في قاعدة البيانات لا في الدالة.
--    ترجع {"s":"ok","old":"<الإيميل القديم مقنّعاً>"} أو {"s":"used"} (إيميل مستعمل لحساب آخر — الدالة تعطي الرد المحايد نفسه).
-- 3) staff_email_done(caller,u,old,em) ← دالة الخادم بعد التغيير في Supabase Auth: تتأكد أنه تغيّر فعلاً وتسجّله في sub_log.
--
-- لا يغيّر كلمة المرور ولا الأدوار ولا بيانات المنشأة: كل البيانات مربوطة بـ user_id، والإيميل يُقرأ حياً من auth.users
-- في كل الدوال (list_members, plt_orgs, audit_people …). لا جدول عندنا يخزّن نسخة من الإيميل
-- (عدا نصوص تاريخية في audit_log.note مثل «الاسم · الإيميل» عند الدعوة — سجل لا يُعدَّل، يبقى كما كُتب).
-- تغيير المالك لإيميله بنفسه لا يحتاج أي تغيير هنا: Supabase Auth (PUT /auth/v1/user مع «Secure email change»).
-- =====================================================================

-- قناع الإيميل للسجل: أول حرفين من الاسم + *** + @النطاق (لا يُحفظ الإيميل كاملاً في sub_log)
create or replace function email_mask(e text) returns text
language sql immutable set search_path = public as $$
  select case when e is null or position('@' in e) = 0 then '—'
              else left(split_part(e, '@', 1), 2) || '***@' || split_part(e, '@', 2) end
$$;

-- مالكو منشأة (للوحة المنصة: اختيار المالك الذي يُغيَّر إيميله)
create or replace function plt_org_owners(o uuid) returns table(user_id uuid, email text, display_name text, founder boolean)
language plpgsql stable security definer set search_path = public as $$
begin
  if not is_platform_admin() then raise exception 'لمدير المنصة فقط' using errcode = '42501'; end if;
  return query select m.user_id, u.email::text, m.display_name, coalesce(m.founder, false)
    from members m join auth.users u on u.id = m.user_id
   where m.org_id = o and m.role = 'owner' order by m.founder desc nulls last, m.created_at;
end $$;

-- الفحص قبل التغيير (للخادم فقط). الترتيب: هوية المتصل ← مدير منصة ← الحد ← الهدف ← الإيميل
create or replace function staff_email_check(caller uuid, u uuid, em text) returns jsonb
language plpgsql security definer set search_path = public as $$
declare cur text; e text := lower(btrim(coalesce(em, '')));
begin
  perform staff_as(caller);                                   -- يرفض أي جلسة مستخدم، ثم auth.uid() = المتصل
  if not is_platform_admin() then raise exception 'لمدير المنصة فقط' using errcode = '42501'; end if;
  if (select count(*) from sub_log where by_user = caller and action in ('set_email', 'set_email_x')
        and at > now() - interval '1 hour') >= 20 then
    raise exception 'تجاوزت الحد: 20 طلب تغيير إيميل في الساعة. حاول لاحقاً' using errcode = 'TJLIM';
  end if;
  select au.email into cur from auth.users au where au.id = u;
  if not found then raise exception 'مستخدم غير معروف' using errcode = '42501'; end if;
  if u <> caller and exists (select 1 from platform_admins where user_id = u) then
    raise exception 'لا يمكن تغيير إيميل مدير منصة آخر' using errcode = '42501';
  end if;
  if length(e) > 200 or e !~ '^[^@\s]+@[^@\s]+\.[^@\s]+$' then raise exception 'الإيميل غير صحيح' using errcode = '22023'; end if;
  if lower(coalesce(cur, '')) = e then raise exception 'هذا هو إيميله الحالي' using errcode = '22023'; end if;
  if exists (select 1 from auth.users where lower(email) = e and id <> u) then
    insert into sub_log(org_id, by_user, action, note) values (null, caller, 'set_email_x', 'u:' || left(u::text, 8) || ' · ' || email_mask(e));
    return jsonb_build_object('s', 'used');
  end if;
  return jsonb_build_object('s', 'ok', 'old', email_mask(cur));
end $$;

-- بعد التغيير في Supabase Auth: تأكيد أنه تغيّر فعلاً ثم السجل (مَن نفّذ، لمن، القديم والجديد مقنّعين)
create or replace function staff_email_done(caller uuid, u uuid, old text, em text) returns text
language plpgsql security definer set search_path = public as $$
declare e text := lower(btrim(coalesce(em, '')));
begin
  perform staff_as(caller);
  if not is_platform_admin() then raise exception 'لمدير المنصة فقط' using errcode = '42501'; end if;
  if not exists (select 1 from auth.users where id = u and lower(email) = e) then
    raise exception 'لم يتغيّر الإيميل' using errcode = '42501';
  end if;
  insert into sub_log(org_id, by_user, action, note)
  values (null, caller, 'set_email', 'u:' || left(u::text, 8) || ' · ' || left(coalesce(old, '—'), 120) || ' ← ' || email_mask(e));
  return 'ok';
end $$;

-- ---------- الامتيازات ----------
-- Supabase يعطي anon و authenticated صلاحية execute تلقائياً على كل دالة جديدة: نسحبها ثم نمنح المقصود فقط
revoke execute on function email_mask(text), plt_org_owners(uuid), staff_email_check(uuid, uuid, text),
  staff_email_done(uuid, uuid, text, text) from public, anon, authenticated;
revoke execute on function email_mask(text) from service_role;
-- التطبيق (لوحة المنصة) — تفحص is_platform_admin() بنفسها
grant execute on function plt_org_owners(uuid) to authenticated;
-- دالة الخادم tj-admin فقط (مفتاح الخدمة)
grant execute on function staff_email_check(uuid, uuid, text), staff_email_done(uuid, uuid, text, text) to service_role;
