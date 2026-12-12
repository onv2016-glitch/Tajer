#!/usr/bin/env bash
# يجهّز قاعدة اختبار v69 ويشغّل tests_v69.sql. الاستعمال: bash tests/sql/run_v69.sh <db>
cd "$(dirname "$0")/../.." || exit 1
DB=${1:-tj4}; PS="psql -h ${PGHOST:-/tmp/pg} -p ${PGPORT:-54329} -U ${PGUSER:-postgres} -X -q -v ON_ERROR_STOP=1"
$PS -d template1 -c "drop database if exists $DB" -c "create database $DB" >/dev/null 2>&1 || exit 1
for f in tests/sql/prelude.sql db/supabase_schema.sql db/supabase_patch_v67.sql db/supabase_patch_v68.sql tests/sql/tests_v69_pre.sql db/supabase_patch_v69.sql db/supabase_patch_v69.sql; do
  $PS -d $DB -f $f >/dev/null 2>&1 || { echo "تعذر تطبيق $f"; exit 1; }
done
$PS -d $DB -At -f tests/sql/tests_v69.sql >/dev/null 2>&1 || { echo "تعذر تشغيل tests_v69.sql"; exit 1; }
