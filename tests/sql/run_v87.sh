#!/usr/bin/env bash
# يجهّز قاعدة اختبار v87 ويشغّل tests_v87.sql ثم اختبار التزامن بجلستين. الاستعمال: bash tests/sql/run_v87.sh <db>
# السلسلة: v78 ببيانات قائمة + v84 + v86 + v87 مرتين، ثم v84 و v86 (ملفات أقدم) ثم v87 مرة ثالثة.
cd "$(dirname "$0")/../.." || exit 1
DB=${1:-tj20}; PSB="psql -h ${PGHOST:-/tmp/pg} -p ${PGPORT:-54329} -U ${PGUSER:-postgres} -X -q"; PS="$PSB -v ON_ERROR_STOP=1"
$PS -d template1 -c "drop database if exists $DB" -c "create database $DB" >/dev/null 2>&1 || exit 1
for f in tests/sql/prelude.sql db/supabase_schema.sql db/supabase_patch_v67.sql db/supabase_patch_v68.sql db/supabase_patch_v69.sql tests/sql/tests_v70_pre.sql db/supabase_patch_v70.sql db/supabase_patch_v71.sql db/supabase_patch_v74.sql db/supabase_patch_v78.sql tests/sql/tests_v84_pre.sql db/supabase_patch_v84.sql db/supabase_patch_v86.sql db/supabase_patch_v87.sql db/supabase_patch_v87.sql db/supabase_patch_v84.sql db/supabase_patch_v86.sql db/supabase_patch_v87.sql; do
  $PS -d $DB -f $f >/dev/null 2>&1 || { echo "تعذر تطبيق $f"; $PS -d $DB -f $f 2>&1 | grep -m3 ERROR; exit 1; }
done
$PS -d $DB -At -f tests/sql/tests_v87.sql >/dev/null 2>&1 || { echo "تعذر تشغيل tests_v87.sql"; $PS -d $DB -At -f tests/sql/tests_v87.sql 2>&1 | grep -m3 ERROR; exit 1; }
# ---- التزامن: جلستان حقيقيتان ----
OT3=$($PS -d $DB -Atc "select v from t.ids where k='ot3'"); OT4=$($PS -d $DB -Atc "select id from orgs where name='ت4'")
T3=70000000-0000-0000-0000-000000000006; T4=70000000-0000-0000-0000-000000000007
TMP=$(mktemp -d)
sess(){ # $1=user $2=org $3=inv $4=app_id $5=sleep-after-insert
  $PSB -d $DB -v VERBOSITY=verbose <<SQL 2>&1
\set VERBOSITY verbose
begin;
select set_config('request.jwt.claim.sub', '$1', true);
set local role authenticated;
insert into sales(org_id, app_id, rec) values ('$2', '$4', '{"id":"$4","inv":$3,"d":"2026-12-19","shop":"محل","item":"طماطم","q":1,"b":5,"s":7,"src":"direct","x":0}');
select pg_sleep($5);
commit;
SQL
}
chk(){ $PS -d $DB -Atc "select t.chk(\$n\$$1\$n\$, $2, \$i\$$3\$i\$)" >/dev/null; }
# (أ) عند 29: فاتورتان مختلفتان في نفس اللحظة ⇒ واحدة فقط تُقبل
sess $T3 $OT3 30 cc30 2 > $TMP/a1 & sleep 0.5
sess $T3 $OT3 31 cc31 0 > $TMP/a2; wait
N=$($PS -d $DB -Atc "select n from trial_cnt where org_id='$OT3' and k='sale'"); E1=$(grep -c TJTRL $TMP/a1); E2=$(grep -c TJTRL $TMP/a2)
chk 'التزامن عند 29: الأولى تُقبل والثانية (المتزامنة) تنتظر القفل ثم تُرفض TJTRL، والعدّاد 30 لا 31' "$( [ "$N" = 30 ] && [ "$E1" = 0 ] && [ "$E2" -ge 1 ] && echo true || echo false )" "n=$N e1=$E1 e2=$E2"
chk 'التزامن: لا سطر للفاتورة المرفوضة' "$( [ "$($PS -d $DB -Atc "select count(*) from sales where org_id='$OT3' and app_id='cc31'")" = 0 ] && echo true || echo false)" ''
# (ب) سطران لنفس الفاتورة الجديدة في نفس اللحظة ⇒ تُحسب مرة
sess $T4 $OT4 2 q2a 2 > $TMP/b1 & sleep 0.5
sess $T4 $OT4 2 q2b 0 > $TMP/b2; wait
N=$($PS -d $DB -Atc "select n from trial_cnt where org_id='$OT4' and k='sale'"); L=$($PS -d $DB -Atc "select count(*) from sales where org_id='$OT4' and app_id in ('q2a','q2b')")
chk 'التزامن: سطران متزامنان لنفس الفاتورة الجديدة يُقبلان ويُحسبان مرة واحدة' "$( [ "$N" = 2 ] && [ "$L" = 2 ] && echo true || echo false )" "n=$N lines=$L"
rm -rf "$TMP"
