#!/usr/bin/env bash
# يجهّز قاعدة اختبار v70 ويشغّل tests_v70.sql. الاستعمال: bash tests/sql/run_v70.sh <db>
cd "$(dirname "$0")/../.." || exit 1
DB=${1:-tj7}; PS="psql -h ${PGHOST:-/tmp/pg} -p ${PGPORT:-54329} -U ${PGUSER:-postgres} -X -q -v ON_ERROR_STOP=1"
$PS -d template1 -c "drop database if exists $DB" -c "create database $DB" >/dev/null 2>&1 || exit 1
for f in tests/sql/prelude.sql db/supabase_schema.sql db/supabase_patch_v67.sql db/supabase_patch_v68.sql db/supabase_patch_v69.sql tests/sql/tests_v70_pre.sql db/supabase_patch_v70.sql db/supabase_patch_v70.sql; do
  $PS -d $DB -f $f >/dev/null 2>&1 || { echo "تعذر تطبيق $f"; exit 1; }
done
$PS -d $DB -At -f tests/sql/tests_v70.sql >/dev/null 2>&1 || { echo "تعذر تشغيل tests_v70.sql"; exit 1; }
