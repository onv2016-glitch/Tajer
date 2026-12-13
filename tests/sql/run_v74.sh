#!/usr/bin/env bash
# يجهّز قاعدة اختبار v74 ويشغّل tests_v74.sql. الاستعمال: bash tests/sql/run_v74.sh <db>
# الترتيب يحاكي الخطأ المعروف: تشغيل ملف أقدم (v71) بعد v74 يرجع الدوال القديمة، ثم إعادة v74 تصلحها.
cd "$(dirname "$0")/../.." || exit 1
DB=${1:-tj10}; PS="psql -h ${PGHOST:-/tmp/pg} -p ${PGPORT:-54329} -U ${PGUSER:-postgres} -X -q -v ON_ERROR_STOP=1"
$PS -d template1 -c "drop database if exists $DB" -c "create database $DB" >/dev/null 2>&1 || exit 1
for f in tests/sql/prelude.sql db/supabase_schema.sql db/supabase_patch_v67.sql db/supabase_patch_v68.sql db/supabase_patch_v69.sql tests/sql/tests_v70_pre.sql db/supabase_patch_v70.sql db/supabase_patch_v71.sql db/supabase_patch_v74.sql db/supabase_patch_v71.sql db/supabase_patch_v74.sql; do
  $PS -d $DB -f $f >/dev/null 2>&1 || { echo "تعذر تطبيق $f"; exit 1; }
done
$PS -d $DB -At -f tests/sql/tests_v74.sql >/dev/null 2>&1 || { echo "تعذر تشغيل tests_v74.sql"; $PS -d $DB -At -f tests/sql/tests_v74.sql 2>&1 | grep -m3 ERROR; exit 1; }
