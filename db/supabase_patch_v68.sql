-- =====================================================================
-- التاجر الحر — تحديث قاعدة البيانات للنسخة 68 (ترقيم موحّد + سجل التدقيق)
-- المتطلب: تشغيل supabase_schema.sql ثم supabase_patch_v67.sql قبله.
-- طريقة التشغيل: Supabase → SQL Editor → New query → الصق الملف كاملاً → Run
-- آمن لإعادة التشغيل (يمكن تشغيله أكثر من مرة).
-- لا يغيّر أي رقم موجود في أي فاتورة أو سند أو قيد.
-- =====================================================================

-- 0) قراءة رقم من داخل السجل بأمان (يرجع null لو ليس رقماً صحيحاً موجباً)
create or replace function jn(t text) returns bigint
language sql immutable as
$$ select case when t ~ '^\d{1,15}$' then t::bigint end $$;

-- فهارس تجعل حساب «أكبر رقم موجود» سريعاً
create index if not exists sales_inv_no    on sales    (org_id, jn(rec ->> 'inv'));
create index if not exists stock_no_no     on stock    (org_id, jn(rec ->> 'no'));
create index if not exists stock_pi_no     on stock    (org_id, jn(rec ->> 'pi'));
create index if not exists vouchers_no_no  on vouchers (org_id, (rec ->> 'k'), jn(rec ->> 'no'));
create index if not exists journals_no_no  on journals (org_id, jn(rec ->> 'no'));
create index if not exists audit_log_org   on audit_log (org_id, id desc);

-- أكبر رقم مستخدم فعلاً في السجلات المرفوعة لنوع معيّن
--   i فاتورة بيع · q سند قبض · s سند صرف · j قيد · d دفعة مخزون · p فاتورة مشتريات
create or replace function max_used_no(o uuid, k text) returns bigint
language plpgsql stable security definer set search_path = public as $$
declare v bigint;
begin
  -- دالة داخلية (لا execute لأي مستخدم)، والفحص هنا طبقة حماية ثانية
  if coalesce(my_role(o)::text, '') not in ('owner', 'dallal') then raise exception 'غير مسموح' using errcode = '42501'; end if;
  if k = 'i' then select max(jn(rec ->> 'inv')) into v from sales where org_id = o;
  elsif k = 'd' then select max(jn(rec ->> 'no')) into v from stock where org_id = o;
  elsif k = 'p' then select max(jn(rec ->> 'pi')) into v from stock where org_id = o;
  elsif k in ('q', 's') then select max(jn(rec ->> 'no')) into v from vouchers where org_id = o and rec ->> 'k' = k;
  elsif k = 'j' then select max(jn(rec ->> 'no')) into v from journals where org_id = o;
  end if;
  return coalesce(v, 0);
end $$;

-- 1) حجز مجموعة أرقام متتالية لجهاز (يرجع آخر رقم في المجموعة؛ أولها = الناتج - n + 1)
--    العدّاد لا ينزل أبداً، ويبدأ دائماً بعد أكبر رقم موجود (في الخادم أو على الجهاز: fl)
create or replace function reserve_nos(o uuid, k text, n int default 10, fl bigint default 0) returns bigint
language plpgsql security definer set search_path = public as $$
declare cur bigint; base bigint; v bigint;
begin
  if coalesce(my_role(o)::text, '') not in ('owner', 'dallal') then raise exception 'غير مسموح' using errcode = '42501'; end if;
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

-- 2) تثبيت الأرقام المؤقتة (أُعطيت بدون اتصال) بأرقام نهائية
--    · نفس الرقم المؤقت يأخذ دائماً نفس الرقم النهائي (لو أُعيد الطلب لا يتكرر ولا يتغير)
--    · يعمل في أي يوم، ولأي سجل مرفوع يحمل الرقم المؤقت (بصلاحية النظام لا بصلاحية المستخدم)
--    · ويحدّث السجلات المرتبطة: سطور الفاتورة، السندات المرتبطة بها ونص ملاحظتها
create table if not exists temp_nos (
  org_id uuid not null references orgs(id) on delete cascade,
  k text not null,
  tmp bigint not null check (tmp < 0),
  val bigint not null,
  created_by uuid default auth.uid(),
  created_at timestamptz not null default now(),
  primary key (org_id, k, tmp)
);
alter table temp_nos enable row level security;
drop policy if exists temp_nos_sel on temp_nos;
create policy temp_nos_sel on temp_nos for select to authenticated using (my_role(org_id) is not null);
revoke all on temp_nos from anon, authenticated;
grant select on temp_nos to authenticated;

-- نص الرقم المؤقت كما يظهر في التطبيق (يجب أن يطابق tmpTxt في index.html)
create or replace function tmp_txt(t bigint) returns text
language sql immutable as
$$ select 'مؤقت ' || ((-t) % 100000)::text || ' – غير نهائي' $$;

-- الأشهر المقفلة: يُسمح فقط لتثبيت الرقم المؤقت (لا يغيّر أي مبلغ) بتجاوز القفل
create or replace function enforce_pin() returns trigger language plpgsql security definer set search_path = public as $$
declare r app_role := my_role(new.org_id);
begin
  if current_setting('tj.fixno', true) = '1' then return new; end if;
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

create or replace function apply_temp_no(o uuid, k text, t bigint, v bigint) returns void
language plpgsql security definer set search_path = public as $$
declare tt text := tmp_txt(t); vs text := v::text; ts text := t::text;
begin
  -- دالة داخلية تُستدعى فقط من fix_temp_nos (لا execute لأي مستخدم)، والفحص هنا طبقة حماية ثانية
  if coalesce(my_role(o)::text, '') not in ('owner', 'dallal') then raise exception 'غير مسموح' using errcode = '42501'; end if;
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

-- tmps: الأرقام المؤقتة بترتيب إنشائها. يرجع {"<المؤقت>": النهائي, ...}
create or replace function fix_temp_nos(o uuid, k text, tmps bigint[], fl bigint default 0) returns jsonb
language plpgsql security definer set search_path = public as $$
declare t bigint; v bigint; nw bigint[] := '{}'; res jsonb := '{}'::jsonb; last bigint; i int;
begin
  if coalesce(my_role(o)::text, '') not in ('owner', 'dallal') then raise exception 'غير مسموح' using errcode = '42501'; end if;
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

-- 3) سجل التدقيق: يقرؤه المالك والمحاسب فقط (كان يقرؤه كل الأعضاء)
drop policy if exists audit_sel on audit_log;
create policy audit_sel on audit_log for select to authenticated
  using (my_role(org_id) in ('owner', 'accountant'));

-- أسماء أعضاء المنشأة لعرض «من فعل ماذا» (للمالك والمحاسب، بدون الإيميلات)
create or replace function audit_people(o uuid)
returns table(user_id uuid, display_name text, role app_role)
language plpgsql stable security definer set search_path = public as $$
begin
  if coalesce(my_role(o)::text, '') not in ('owner', 'accountant') then raise exception 'غير مسموح' using errcode = '42501'; end if;
  return query select m.user_id, m.display_name, m.role from members m where m.org_id = o order by m.created_at;
end $$;

-- ---------- الامتيازات ----------
-- ملاحظة: Supabase يعطي anon و authenticated صلاحية execute تلقائياً على كل دالة جديدة في public،
-- لذلك نسحبها صراحة من الجميع ثم نعطي authenticated فقط ما يُستدعى مباشرة من التطبيق.
revoke execute on function jn(text), max_used_no(uuid, text), reserve_nos(uuid, text, int, bigint),
  tmp_txt(bigint), apply_temp_no(uuid, text, bigint, bigint), fix_temp_nos(uuid, text, bigint[], bigint),
  audit_people(uuid) from public, anon, authenticated;
-- دوال المشغّلات لا تحتاج execute لمن يكتب في الجدول (تُفحص عند إنشاء المشغّل فقط)
revoke execute on function row_prep(), enforce_pin(), audit_op(), audit_stamp(), keep_one_owner()
  from public, anon, authenticated;
-- ما يستدعيه التطبيق مباشرة (كلها تفحص الدور بنفسها)، و jn لأنها داخل فهارس جداول العمليات
grant execute on function reserve_nos(uuid, text, int, bigint), fix_temp_nos(uuid, text, bigint[], bigint),
  audit_people(uuid), jn(text) to authenticated;
