#!/usr/bin/env bash
# تشغيل كل الاختبارات: bash tests/run_all.sh   (من جذر المستودع)
cd "$(dirname "$0")/.." || exit 1
ROOT=$(pwd); export APP=${APP:-$ROOT/index.html}
export PGHOST=${PGHOST:-/tmp/pg} PGPORT=${PGPORT:-54329} PGUSER=${PGUSER:-postgres}
PS="psql -h $PGHOST -p $PGPORT -U $PGUSER -X -q -v ON_ERROR_STOP=1"
bash tests/setup_pg.sh >/dev/null 2>&1 || { echo "تعذر تشغيل Postgres"; bash tests/setup_pg.sh; exit 1; }
FAIL=0; say(){ printf '%s\n' "$*"; }
# 1) اختبارات قاعدة البيانات والصلاحيات (RLS) — المتوقع: كلها ناجحة
$PS -d template1 -c 'drop database if exists tj' -c 'create database tj' >/dev/null
$PS -d tj -f tests/sql/prelude.sql >/dev/null 2>&1; $PS -d tj -f db/supabase_schema.sql >/dev/null 2>&1
$PS -d tj -At -f tests/sql/tests.sql >/dev/null 2>&1
SQLR=$($PS -d tj -At -c "select count(*) filter (where ok), count(*) from t.res" 2>&1)
say "[SQL/RLS] ناجح|الكل = $SQLR"; case "$SQLR" in *"|"*) a=${SQLR%%|*}; b=${SQLR##*|}; [ "$a" = "$b" ] || FAIL=1;; *) FAIL=1;; esac
# 1ب) اختبارات تحديث v68 (الترقيم الموحّد وسجل التدقيق) على قاعدة فيها كل التحديثات
$PS -d template1 -c 'drop database if exists tj3' -c 'create database tj3' >/dev/null
for f in tests/sql/prelude.sql db/supabase_schema.sql db/supabase_patch_v67.sql db/supabase_patch_v68.sql db/supabase_patch_v68.sql; do $PS -d tj3 -f $f >/dev/null 2>&1 || { say "تعذر تطبيق $f"; FAIL=1; }; done
$PS -d tj3 -At -f tests/sql/tests_v68.sql >/dev/null 2>&1
SQLR=$($PS -d tj3 -At -c "select count(*) filter (where ok), count(*) from t.res" 2>&1)
say "[SQL/v68] ناجح|الكل = $SQLR"; case "$SQLR" in *"|"*) a=${SQLR%%|*}; b=${SQLR##*|}; [ "$a" = "$b" ] && [ "$b" -gt 0 ] || FAIL=1;; *) FAIL=1;; esac
# 1ج) اختبارات v69 (الاشتراكات بالأكواد): منشأة قديمة قبل التحديث + التحديث مرتين + الاختبارات
bash tests/sql/run_v69.sh tj4 || FAIL=1
SQLR=$($PS -d tj4 -At -c "select count(*) filter (where ok), count(*) from t.res" 2>&1)
say "[SQL/v69] ناجح|الكل = $SQLR"; case "$SQLR" in *"|"*) a=${SQLR%%|*}; b=${SQLR##*|}; [ "$a" = "$b" ] && [ "$b" -gt 0 ] || FAIL=1;; *) FAIL=1;; esac
# 2) بيئة الاختبار الكاملة (قاعدة + محاكي Supabase + خادم صفحات)
$PS -d template1 -c 'drop database if exists tj2' -c 'create database tj2' >/dev/null
for f in tests/sql/prelude.sql db/supabase_schema.sql db/supabase_patch_v67.sql db/supabase_patch_v68.sql; do $PS -d tj2 -f $f >/dev/null 2>&1; done
# قاعدة ثانية فيها تحديث v69 (الاشتراكات) لاختبار t69 على محاكي ثانٍ؛ القديمة tj2 تبقى v68 (اختبار التوافق)
$PS -d template1 -c 'drop database if exists tj5' -c 'create database tj5' >/dev/null 2>&1
for f in tests/sql/prelude.sql db/supabase_schema.sql db/supabase_patch_v67.sql db/supabase_patch_v68.sql db/supabase_patch_v69.sql; do $PS -d tj5 -f $f >/dev/null 2>&1 || { say "تعذر تطبيق $f على tj5"; FAIL=1; }; done
pkill -f "sbmock.py 54400" 2>/dev/null; pkill -f "sbmock.py 54401" 2>/dev/null; pkill -f "http.server 8099" 2>/dev/null; sleep 0.5
(cd tests/mock && nohup python3 sbmock.py 54400 tj2 >/tmp/sbmock.log 2>&1 &)
(cd tests/mock && nohup python3 sbmock.py 54401 tj5 >/tmp/sbmock9.log 2>&1 &)
(cd "$ROOT" && nohup python3 -m http.server 8099 >/tmp/http.log 2>&1 &); sleep 2
cd tests
run(){ n=$1; shift; out=$(timeout 600 "$@" 2>&1 | grep -v NOTICE | grep -v LOCATION); say "[$n] $(echo "$out" | tail -1 | cut -c1-200)"; echo "$out" > /tmp/test_$n.log; }
run xss python3 xss.py;   grep -q "HITS \[\]" /tmp/test_xss.log || FAIL=1
run fuzz python3 fuzz.py 150
run ov python3 ov.py;     run misc python3 misc.py;   run ctl python3 ctl.py
run t65 python3 t65.py;   run t66 python3 t66.py
for t in t67 t67b t67c; do run $t python3 $t.py; grep -q "FAILED: \[\]\|RESULT [0-9]* / [0-9]* \[\]" /tmp/test_$t.log || FAIL=1; done
run t67x python3 t67x.py
run t68 python3 t68.py;   grep -q "RESULT [0-9]* / [0-9]* \[\]" /tmp/test_t68.log || FAIL=1
run t69 python3 t69.py;   grep -q "RESULT [0-9]* / [0-9]* \[\]" /tmp/test_t69.log || FAIL=1
pkill -f "sbmock.py 54400"; pkill -f "sbmock.py 54401"; pkill -f "http.server 8099"
[ $FAIL = 0 ] && say "✅ كل الاختبارات الأساسية نجحت" || say "❌ فيه اختبار فشل — راجع /tmp/test_*.log"
exit $FAIL
