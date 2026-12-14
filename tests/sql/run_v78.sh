#!/usr/bin/env bash
# يجهّز قاعدتي اختبار v78 ويشغّل الاختبارات. الاستعمال: bash tests/sql/run_v78.sh <db_upgrade> <db_fresh>
# (1) ترقية من v74 ببيانات قائمة (tests_v70_pre + tests_v78_pre) ثم v78 مرتين ثم tests_v78.sql
# (2) تثبيت من الصفر: schema → v67 … v74 → v78 ثم tests_v78_fresh.sql
cd "$(dirname "$0")/../.." || exit 1
DB=${1:-tj14}; DF=${2:-tj15}; PS="psql -h ${PGHOST:-/tmp/pg} -p ${PGPORT:-54329} -U ${PGUSER:-postgres} -X -q -v ON_ERROR_STOP=1"
for d in $DB $DF; do $PS -d template1 -c "drop database if exists $d" -c "create database $d" >/dev/null 2>&1 || exit 1; done
for f in tests/sql/prelude.sql db/supabase_schema.sql db/supabase_patch_v67.sql db/supabase_patch_v68.sql db/supabase_patch_v69.sql tests/sql/tests_v70_pre.sql db/supabase_patch_v70.sql db/supabase_patch_v71.sql db/supabase_patch_v74.sql tests/sql/tests_v78_pre.sql db/supabase_patch_v78.sql db/supabase_patch_v78.sql; do
  $PS -d $DB -f $f >/dev/null 2>&1 || { echo "تعذر تطبيق $f"; exit 1; }
done
$PS -d $DB -At -f tests/sql/tests_v78.sql >/dev/null 2>&1 || { echo "تعذر تشغيل tests_v78.sql"; $PS -d $DB -At -f tests/sql/tests_v78.sql 2>&1 | grep -m3 ERROR; exit 1; }
for f in tests/sql/prelude.sql db/supabase_schema.sql db/supabase_patch_v67.sql db/supabase_patch_v68.sql db/supabase_patch_v69.sql db/supabase_patch_v70.sql db/supabase_patch_v71.sql db/supabase_patch_v74.sql db/supabase_patch_v78.sql; do
  $PS -d $DF -f $f >/dev/null 2>&1 || { echo "تعذر تطبيق $f (من الصفر)"; exit 1; }
done
$PS -d $DF -At -f tests/sql/tests_v78_fresh.sql >/dev/null 2>&1 || { echo "تعذر تشغيل tests_v78_fresh.sql"; exit 1; }
