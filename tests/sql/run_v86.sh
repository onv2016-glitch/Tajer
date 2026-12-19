#!/usr/bin/env bash
# يجهّز قاعدة اختبار v86 ويشغّل tests_v86.sql. الاستعمال: bash tests/sql/run_v86.sh <db>
# نفس سلسلة v84 (v78 ببيانات قائمة + v84) ثم v86 مرتين، ثم v84 (ملف أقدم) ثم v86 مرة ثالثة.
cd "$(dirname "$0")/../.." || exit 1
DB=${1:-tj18}; PS="psql -h ${PGHOST:-/tmp/pg} -p ${PGPORT:-54329} -U ${PGUSER:-postgres} -X -q -v ON_ERROR_STOP=1"
$PS -d template1 -c "drop database if exists $DB" -c "create database $DB" >/dev/null 2>&1 || exit 1
for f in tests/sql/prelude.sql db/supabase_schema.sql db/supabase_patch_v67.sql db/supabase_patch_v68.sql db/supabase_patch_v69.sql tests/sql/tests_v70_pre.sql db/supabase_patch_v70.sql db/supabase_patch_v71.sql db/supabase_patch_v74.sql db/supabase_patch_v78.sql tests/sql/tests_v84_pre.sql db/supabase_patch_v84.sql db/supabase_patch_v86.sql db/supabase_patch_v86.sql db/supabase_patch_v84.sql db/supabase_patch_v86.sql; do
  $PS -d $DB -f $f >/dev/null 2>&1 || { echo "تعذر تطبيق $f"; $PS -d $DB -f $f 2>&1 | grep -m3 ERROR; exit 1; }
done
$PS -d $DB -At -f tests/sql/tests_v86.sql >/dev/null 2>&1 || { echo "تعذر تشغيل tests_v86.sql"; $PS -d $DB -At -f tests/sql/tests_v86.sql 2>&1 | grep -m3 ERROR; exit 1; }
