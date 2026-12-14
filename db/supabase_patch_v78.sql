-- ============================================================================
-- التاجر الحر — patch v78: نوع اشتراك جديد «6 شهور» (m6)
-- آمن لإعادة التشغيل. يُشغَّل بعد v74 (ولا يحتاج غيره). لا يغيّر أي صف موجود ولا أي صلاحية جداول.
-- التراجع (فقط إن لم يُستخدم m6 بعد — وإلا يفشل قيد الأنواع عن قصد ولا يضيع شيء):
--   alter table org_subs drop constraint if exists org_subs_kind_check; alter table org_subs add constraint org_subs_kind_check check (kind in ('lifetime','trial','m3','y1','custom'));
--   alter table sub_codes drop constraint if exists sub_codes_kind_check; alter table sub_codes add constraint sub_codes_kind_check check (kind in ('trial','m3','y1'));
--   ثم أعد تشغيل db/supabase_patch_v69.sql لإرجاع sub_iv و sub_note و plt_make_codes القديمة (ثم v70 و v71 و v74 بالترتيب).
-- ما يتغيّر:
--   1) قيدا الأنواع في org_subs و sub_codes يقبلان 'm6' (الصفوف الحالية كلها تحقق القيد الجديد).
--   2) sub_iv: m6 = 6 شهور. redeem_code و create_org يستعملان sub_iv فيمدّدان m6 من تاريخ الانتهاء كباقي الأنواع (بلا تعديل عليهما).
--   3) sub_note: التسمية «6 شهور» في سجل الاشتراكات وسجل التدقيق.
--   4) plt_make_codes: توليد أكواد m6 (لمدير المنصة فقط كما كان).
-- التعريفات أدناه كاملة وحالية (نفس v69 + m6). لا دالة جديدة، ولا execute جديد لأحد.
-- ============================================================================

-- ---------- 1) قيود الأنواع ----------
do $$
begin
  alter table org_subs drop constraint if exists org_subs_kind_check;
  alter table org_subs add constraint org_subs_kind_check check (kind in ('lifetime', 'trial', 'm3', 'm6', 'y1', 'custom'));
  alter table sub_codes drop constraint if exists sub_codes_kind_check;
  alter table sub_codes add constraint sub_codes_kind_check check (kind in ('trial', 'm3', 'm6', 'y1'));
end $$;

-- ---------- 2) المدة ----------
create or replace function sub_iv(k text) returns interval
language sql immutable as
$$ select case k when 'trial' then interval '7 days' when 'm3' then interval '3 months' when 'm6' then interval '6 months' when 'y1' then interval '1 year' end $$;

-- ---------- 3) التسمية في سجل الاشتراكات ----------
create or replace function sub_note(o uuid, act text, k text, oe timestamptz, ne timestamptz, cid bigint, nt text) returns void
language plpgsql security definer set search_path = public as $$
begin
  insert into sub_log(org_id, by_user, action, kind, old_ends, new_ends, code_id, note) values (o, auth.uid(), act, k, oe, ne, cid, nt);
  insert into audit_log(org_id, tbl, ref, action, note)
  values (o, 'subscription', k, 'sub',
          case act when 'create' then 'تفعيل اشتراك' when 'redeem' then 'تجديد بكود' else 'تعديل من إدارة المنصة' end
          || ' · ' || case k when 'trial' then 'تجريبي 7 أيام' when 'm3' then '3 شهور' when 'm6' then '6 شهور' when 'y1' then 'سنة' when 'lifetime' then 'دائم' else 'مخصص' end
          || case when ne is null then '' else ' · حتى ' || to_char(ne at time zone 'Asia/Riyadh', 'YYYY-MM-DD') end);
end $$;

-- ---------- 4) توليد الأكواد ----------
create or replace function plt_make_codes(kind text, n int default 1, note text default null) returns jsonb
language plpgsql security definer set search_path = public as $$
declare out jsonb := '[]'::jsonb; c text; i int := 0; tries int := 0;
begin
  if not is_platform_admin() then raise exception 'لمدير المنصة فقط' using errcode = '42501'; end if;
  if kind not in ('trial', 'm3', 'm6', 'y1') then raise exception 'نوع غير معروف'; end if;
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

-- ---------- الامتيازات (نفس نمط v69: نسحب من الجميع ثم نعطي ما يستدعيه التطبيق مباشرة فقط) ----------
revoke execute on function sub_iv(text), sub_note(uuid, text, text, timestamptz, timestamptz, bigint, text),
  plt_make_codes(text, int, text)
  from public, anon, authenticated;
grant execute on function plt_make_codes(text, int, text) to authenticated;
