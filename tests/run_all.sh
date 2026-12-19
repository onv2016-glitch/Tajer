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
# 1د) اختبارات v70 (المستخدمون والدعوات وكلمة المرور المؤقتة والمؤسس): منشأة قبل التحديث + التحديث مرتين + الاختبارات
bash tests/sql/run_v70.sh tj7 || FAIL=1
SQLR=$($PS -d tj7 -At -c "select count(*) filter (where ok), count(*) from t.res" 2>&1)
say "[SQL/v70] ناجح|الكل = $SQLR"; case "$SQLR" in *"|"*) a=${SQLR%%|*}; b=${SQLR##*|}; [ "$a" = "$b" ] && [ "$b" -gt 0 ] || FAIL=1;; *) FAIL=1;; esac
# 1هـ) اختبارات v71 (الطلبات وحد الإضافات اليومي وorg_settings): قاعدة v70 بأعضاء + v71 مرتين + الاختبارات
bash tests/sql/run_v71.sh tj8 || FAIL=1
SQLR=$($PS -d tj8 -At -c "select count(*) filter (where ok), count(*) from t.res" 2>&1)
say "[SQL/v71] ناجح|الكل = $SQLR"; case "$SQLR" in *"|"*) a=${SQLR%%|*}; b=${SQLR##*|}; [ "$a" = "$b" ] && [ "$b" -gt 0 ] || FAIL=1;; *) FAIL=1;; esac
# 1و) اختبارات v74 (حد 50 عضواً TJCAP، منع إلغاء دفعة عليها مبيعات TJSLD): v71 ثم v74 ثم v71 (ملف أقدم) ثم v74 + الاختبارات
bash tests/sql/run_v74.sh tj10 || FAIL=1
SQLR=$($PS -d tj10 -At -c "select count(*) filter (where ok), count(*) from t.res" 2>&1)
say "[SQL/v74] ناجح|الكل = $SQLR"; case "$SQLR" in *"|"*) a=${SQLR%%|*}; b=${SQLR##*|}; [ "$a" = "$b" ] && [ "$b" -gt 0 ] || FAIL=1;; *) FAIL=1;; esac
# 1ز) اختبارات v78 (اشتراك 6 شهور m6): ترقية من v74 ببيانات قائمة + v78 مرتين، وتثبيت من الصفر
bash tests/sql/run_v78.sh tj14 tj15 || FAIL=1
SQLR=$($PS -d tj14 -At -c "select count(*) filter (where ok), count(*) from t.res" 2>&1)
SQLF=$($PS -d tj15 -At -c "select count(*) filter (where ok), count(*) from t.res" 2>&1)
say "[SQL/v78] ناجح|الكل = $SQLR · من الصفر $SQLF"; for X in "$SQLR" "$SQLF"; do case "$X" in *"|"*) a=${X%%|*}; b=${X##*|}; [ "$a" = "$b" ] && [ "$b" -gt 0 ] || FAIL=1;; *) FAIL=1;; esac; done
# 1ح) اختبارات v84 (صلاحيات لكل مستخدم، القفل، السبب، المسميات، إخفاء إيميل المالك): v78 بأعضاء وسجلات + v84 مرتين + ملفات أقدم بعده + v84
bash tests/sql/run_v84.sh tj16 || FAIL=1
SQLR=$($PS -d tj16 -At -c "select count(*) filter (where ok), count(*) from t.res" 2>&1)
say "[SQL/v84] ناجح|الكل = $SQLR"; case "$SQLR" in *"|"*) a=${SQLR%%|*}; b=${SQLR##*|}; [ "$a" = "$b" ] && [ "$b" -gt 0 ] || FAIL=1;; *) FAIL=1;; esac
# 1ط) اختبارات v86 (تغيير الإيميل: plt_org_owners و staff_email_check/done لمدير المنصة فقط، الحد بالساعة، سجل مقنّع): سلسلة v84 + v86 مرتين + v84 + v86
bash tests/sql/run_v86.sh tj18 || FAIL=1
SQLR=$($PS -d tj18 -At -c "select count(*) filter (where ok), count(*) from t.res" 2>&1)
say "[SQL/v86] ناجح|الكل = $SQLR"; case "$SQLR" in *"|"*) a=${SQLR%%|*}; b=${SQLR##*|}; [ "$a" = "$b" ] && [ "$b" -gt 0 ] || FAIL=1;; *) FAIL=1;; esac
# 1ي) اختبارات v87 (حدود وضع التجربة: 30 من كل نوع، بلا عدّ مزدوج، تراكمي، مشترك، القديمة والمدفوعة بلا حد، مفتاح مدير المنصة، الأرقام المؤقتة، التزامن بجلستين)
bash tests/sql/run_v87.sh tj20 || FAIL=1
SQLR=$($PS -d tj20 -At -c "select count(*) filter (where ok), count(*) from t.res" 2>&1)
say "[SQL/v87] ناجح|الكل = $SQLR"; case "$SQLR" in *"|"*) a=${SQLR%%|*}; b=${SQLR##*|}; [ "$a" = "$b" ] && [ "$b" -gt 0 ] || FAIL=1;; *) FAIL=1;; esac
# 2) بيئة الاختبار الكاملة (قاعدة + محاكي Supabase + خادم صفحات)
$PS -d template1 -c 'drop database if exists tj2' -c 'create database tj2' >/dev/null
for f in tests/sql/prelude.sql db/supabase_schema.sql db/supabase_patch_v67.sql db/supabase_patch_v68.sql; do $PS -d tj2 -f $f >/dev/null 2>&1; done
# قاعدة ثانية فيها تحديث v69 (الاشتراكات) لاختبار t69 على محاكي ثانٍ؛ القديمة tj2 تبقى v68 (اختبار التوافق)
$PS -d template1 -c 'drop database if exists tj5' -c 'create database tj5' >/dev/null 2>&1
for f in tests/sql/prelude.sql db/supabase_schema.sql db/supabase_patch_v67.sql db/supabase_patch_v68.sql db/supabase_patch_v69.sql; do $PS -d tj5 -f $f >/dev/null 2>&1 || { say "تعذر تطبيق $f على tj5"; FAIL=1; }; done
# قاعدة ثالثة فيها v70 (tj6) لاختبار t70 على محاكي 54403 متصل بدالة الخادم tj-admin تعمل بـ Deno على 54402
$PS -d template1 -c 'drop database if exists tj6' -c 'create database tj6' >/dev/null 2>&1
for f in tests/sql/prelude.sql db/supabase_schema.sql db/supabase_patch_v67.sql db/supabase_patch_v68.sql db/supabase_patch_v69.sql db/supabase_patch_v70.sql; do $PS -d tj6 -f $f >/dev/null 2>&1 || { say "تعذر تطبيق $f على tj6"; FAIL=1; }; done
# قاعدة رابعة فيها v71 (tj9) لاختبار t71 على محاكي 54405 متصل بنسخة ثانية من دالة الخادم على 54404؛ tj6 تبقى v70 (اختبار التوافق)
$PS -d template1 -c 'drop database if exists tj9' -c 'create database tj9' >/dev/null 2>&1
for f in tests/sql/prelude.sql db/supabase_schema.sql db/supabase_patch_v67.sql db/supabase_patch_v68.sql db/supabase_patch_v69.sql db/supabase_patch_v70.sql db/supabase_patch_v71.sql; do $PS -d tj9 -f $f >/dev/null 2>&1 || { say "تعذر تطبيق $f على tj9"; FAIL=1; }; done
# قاعدة خامسة فيها v74 (tj12) لاختبار t74 على محاكي 54407 متصل بنسخة ثالثة من دالة الخادم على 54406
$PS -d template1 -c 'drop database if exists tj12' -c 'create database tj12' >/dev/null 2>&1
for f in tests/sql/prelude.sql db/supabase_schema.sql db/supabase_patch_v67.sql db/supabase_patch_v68.sql db/supabase_patch_v69.sql db/supabase_patch_v70.sql db/supabase_patch_v71.sql db/supabase_patch_v74.sql; do $PS -d tj12 -f $f >/dev/null 2>&1 || { say "تعذر تطبيق $f على tj12"; FAIL=1; }; done
# قاعدة سادسة فيها v78 (tj13) لاختبار t78 (استعادة كلمة المرور و m6) على محاكي 54409
$PS -d template1 -c 'drop database if exists tj13' -c 'create database tj13' >/dev/null 2>&1
for f in tests/sql/prelude.sql db/supabase_schema.sql db/supabase_patch_v67.sql db/supabase_patch_v68.sql db/supabase_patch_v69.sql db/supabase_patch_v70.sql db/supabase_patch_v71.sql db/supabase_patch_v74.sql db/supabase_patch_v78.sql; do $PS -d tj13 -f $f >/dev/null 2>&1 || { say "تعذر تطبيق $f على tj13"; FAIL=1; }; done
# قاعدة سابعة فيها v84 (tj17) لاختبار t84 على محاكي 54411 متصل بنسخة رابعة من دالة الخادم على 54410
$PS -d template1 -c 'drop database if exists tj17' -c 'create database tj17' >/dev/null 2>&1
for f in tests/sql/prelude.sql db/supabase_schema.sql db/supabase_patch_v67.sql db/supabase_patch_v68.sql db/supabase_patch_v69.sql db/supabase_patch_v70.sql db/supabase_patch_v71.sql db/supabase_patch_v74.sql db/supabase_patch_v78.sql db/supabase_patch_v84.sql; do $PS -d tj17 -f $f >/dev/null 2>&1 || { say "تعذر تطبيق $f على tj17"; FAIL=1; }; done
# قاعدة ثامنة فيها v86 (tj19) لاختبار t86 على محاكي 54413 متصل بنسخة خامسة من دالة الخادم على 54412
$PS -d template1 -c 'drop database if exists tj19' -c 'create database tj19' >/dev/null 2>&1
for f in tests/sql/prelude.sql db/supabase_schema.sql db/supabase_patch_v67.sql db/supabase_patch_v68.sql db/supabase_patch_v69.sql db/supabase_patch_v70.sql db/supabase_patch_v71.sql db/supabase_patch_v74.sql db/supabase_patch_v78.sql db/supabase_patch_v84.sql db/supabase_patch_v86.sql; do $PS -d tj19 -f $f >/dev/null 2>&1 || { say "تعذر تطبيق $f على tj19"; FAIL=1; }; done
# قاعدة تاسعة فيها v87 (tj23) لاختبار t87 على محاكي 54415
$PS -d template1 -c 'drop database if exists tj23' -c 'create database tj23' >/dev/null 2>&1
for f in tests/sql/prelude.sql db/supabase_schema.sql db/supabase_patch_v67.sql db/supabase_patch_v68.sql db/supabase_patch_v69.sql db/supabase_patch_v70.sql db/supabase_patch_v71.sql db/supabase_patch_v74.sql db/supabase_patch_v78.sql db/supabase_patch_v84.sql db/supabase_patch_v86.sql db/supabase_patch_v87.sql; do $PS -d tj23 -f $f >/dev/null 2>&1 || { say "تعذر تطبيق $f على tj23"; FAIL=1; }; done
DENO=$(bash tests/setup_deno.sh) || { say "تعذر تجهيز Deno (لدالة الخادم)"; FAIL=1; }
# مفتاح خدمة وهمي للاختبار فقط (ليس مفتاح Supabase حقيقياً)
export MOCK_SERVICE_KEY=sb_mocksvc_test_only_not_a_secret
pkill -f "sbmock.py 5440" 2>/dev/null; pkill -f "sbmock.py 5441" 2>/dev/null; pkill -f "fn_serve.ts" 2>/dev/null; pkill -f "http.server 8099" 2>/dev/null; sleep 0.5
(cd tests/mock && nohup python3 sbmock.py 54400 tj2 >/tmp/sbmock.log 2>&1 &)
(cd tests/mock && nohup python3 sbmock.py 54401 tj5 >/tmp/sbmock9.log 2>&1 &)
(cd tests/mock && MOCK_FN_PORT=54402 nohup python3 sbmock.py 54403 tj6 >/tmp/sbmock10.log 2>&1 &)
[ -n "$DENO" ] && (FN_PORT=54402 SUPABASE_URL=http://127.0.0.1:54403 TJ_SERVICE_KEY=$MOCK_SERVICE_KEY DENO_NO_UPDATE_CHECK=1 nohup "$DENO" run --allow-net --allow-env tests/mock/fn_serve.ts >/tmp/fn.log 2>&1 &)
(cd tests/mock && MOCK_FN_PORT=54404 nohup python3 sbmock.py 54405 tj9 >/tmp/sbmock11.log 2>&1 &)
[ -n "$DENO" ] && (FN_PORT=54404 SUPABASE_URL=http://127.0.0.1:54405 TJ_SERVICE_KEY=$MOCK_SERVICE_KEY DENO_NO_UPDATE_CHECK=1 nohup "$DENO" run --allow-net --allow-env tests/mock/fn_serve.ts >/tmp/fn11.log 2>&1 &)
(cd tests/mock && MOCK_FN_PORT=54406 nohup python3 sbmock.py 54407 tj12 >/tmp/sbmock14.log 2>&1 &)
[ -n "$DENO" ] && (FN_PORT=54406 SUPABASE_URL=http://127.0.0.1:54407 TJ_SERVICE_KEY=$MOCK_SERVICE_KEY DENO_NO_UPDATE_CHECK=1 nohup "$DENO" run --allow-net --allow-env tests/mock/fn_serve.ts >/tmp/fn14.log 2>&1 &)
(cd tests/mock && nohup python3 sbmock.py 54409 tj13 >/tmp/sbmock15.log 2>&1 &)
(cd tests/mock && MOCK_FN_PORT=54410 nohup python3 sbmock.py 54411 tj17 >/tmp/sbmock17.log 2>&1 &)
[ -n "$DENO" ] && (FN_PORT=54410 SUPABASE_URL=http://127.0.0.1:54411 TJ_SERVICE_KEY=$MOCK_SERVICE_KEY DENO_NO_UPDATE_CHECK=1 nohup "$DENO" run --allow-net --allow-env tests/mock/fn_serve.ts >/tmp/fn17.log 2>&1 &)
(cd tests/mock && MOCK_FN_PORT=54412 nohup python3 sbmock.py 54413 tj19 >/tmp/sbmock19.log 2>&1 &)
[ -n "$DENO" ] && (FN_PORT=54412 SUPABASE_URL=http://127.0.0.1:54413 TJ_SERVICE_KEY=$MOCK_SERVICE_KEY DENO_NO_UPDATE_CHECK=1 nohup "$DENO" run --allow-net --allow-env tests/mock/fn_serve.ts >/tmp/fn19.log 2>&1 &)
(cd tests/mock && nohup python3 sbmock.py 54415 tj23 >/tmp/sbmock23.log 2>&1 &)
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
run t70 python3 t70.py;   grep -q "RESULT [0-9]* / [0-9]* \[\]" /tmp/test_t70.log || FAIL=1
run t71 python3 t71.py;   grep -q "RESULT [0-9]* / [0-9]* \[\]" /tmp/test_t71.log || FAIL=1
# v72: الواجهة (شاشات البطاقات، الطلبات، جداول الفواتير، الصلاحيات كما v71) — بلا خادم
run t72 python3 t72.py;   grep -q "RESULT [0-9]* / [0-9]* \[\]" /tmp/test_t72.log || FAIL=1
# v73: الطلبات (مطلوب/متوفر)، تاريخ البيع التلقائي، الصندوق المدمج، الكشف الجماعي، منع التحديد — بلا خادم
run t73 python3 t73.py;   grep -q "RESULT [0-9]* / [0-9]* \[\]" /tmp/test_t73.log || FAIL=1
# v74: فاتورة المخزون (السطر دفعة فوراً، الشارات، التعديل بعد البيع بسبب، الإنهاء)، الرئيسية = الكشوف، والمزامنة وحد 50 عضواً على خادم v74
run t74 python3 t74.py;   grep -q "RESULT [0-9]* / [0-9]* \[\]" /tmp/test_t74.log || FAIL=1
# v74-fix: نصوص تأكيد الحذف والإلغاء الموحّدة — بلا خادم
run t74b python3 t74b.py; grep -q "RESULT [0-9]* / [0-9]* \[\]" /tmp/test_t74b.log || FAIL=1
# v75: إجمالي السطر قابل للتعديل (شراء وبيع) والدقة في كل الحسابات والتقارير — بلا خادم
run t75 python3 t75.py; grep -q "RESULT [0-9]* / [0-9]* \[\]" /tmp/test_t75.log || FAIL=1
# v76: سرعة التسجيل (لمسات أقل، أزرار ≥48، منع التكرار، تراجع، عرض واضح للخارج) — بلا خادم
run t76 python3 t76.py; grep -q "RESULT [0-9]* / [0-9]* \[\]" /tmp/test_t76.log || FAIL=1
# v77: المتوفر الإجمالي للطلبات، الأرشفة و«طلباتك السابقة»، «باقي»، الإجمالي في الفاتورة المباشرة (+ مزامنة جهازين على محاكي v71)
run t77 python3 t77.py; grep -q "RESULT [0-9]* / [0-9]* \[\]" /tmp/test_t77.log || FAIL=1
# v78: استعادة كلمة المرور (ناجح/مستخدم/منتهٍ، محايد، مهلة، بيانات الجهاز، الموظف المؤقت) + اشتراك 6 شهور — محاكي v78 على 54409
run t78 python3 t78.py; grep -q "RESULT [0-9]* / [0-9]* \[\]" /tmp/test_t78.log || FAIL=1
# v79: بنود «إنشاء فاتورة بيع» (مخزون/سجل المخزون/مباشرة مع سجلها) + كلمة المرور الجديدة بحروف وأرقام إنجليزية — محاكيا v74 (54407) وv78 (54409)
run t79 python3 t79.py; grep -q "RESULT [0-9]* / [0-9]* \[\]" /tmp/test_t79.log || FAIL=1
# v80: نص الاشتراك، تحذير التوزيع الثابت، «تواصل معنا»، 6 أصناف + «كل الأصناف»، ترتيب الخانات، المورد المخفي، تذكير النسخة — بلا خادم
run t80 python3 t80.py; grep -q "RESULT [0-9]* / [0-9]* \[\]" /tmp/test_t80.log || FAIL=1
# v81: «إضافة فاتورة»، حذف «آخر سعر»، التاريخ بجانب العملاء، قوائم بدل التبويبات، المقياس الموحّد، مؤشرات الرئيسية، الحذف — بلا خادم؛ + tj-admin على محاكي v74 (54407/54406)
run t81 python3 t81.py; grep -q "RESULT [0-9]* / [0-9]* \[\]" /tmp/test_t81.log || FAIL=1
run t82 python3 t82.py; grep -q "RESULT [0-9]* / [0-9]* \[\]" /tmp/test_t82.log || FAIL=1
run t83 python3 t83.py; grep -q "RESULT [0-9]* / [0-9]* \[\]" /tmp/test_t83.log || FAIL=1
# v84: صلاحيات لكل مستخدم (بلا خادم + محاكي v84 على 54411 مع دالة الخادم 54410)
run t84 python3 t84.py; grep -q "RESULT [0-9]* / [0-9]* \[\]" /tmp/test_t84.log || FAIL=1
# v85: الطباعة وشكل المستندات (بلا خادم؛ مكتبتا PDF من npm عبر setup_pdflibs.sh بدل cdnjs، واللقطات في /tmp/tajer_shots85)
run t85 python3 t85.py; grep -q "RESULT [0-9]* / [0-9]* \[\]" /tmp/test_t85.log || FAIL=1
# v86: تغيير الإيميل (المالك برابطين، لوحة المنصة بدالة الخادم) — محاكي v86 على 54413 مع دالة الخادم 54412
run t86 python3 t86.py; grep -q "RESULT [0-9]* / [0-9]* \[\]" /tmp/test_t86.log || FAIL=1
# v87: حدود وضع التجربة (العدّاد، التنبيه، المنع، «يحتاج اشتراك»، الأدوار، لوحة المنصة، المدفوع، خادم v86) — محاكي v87 على 54415 + v86 على 54413
run t87 python3 t87.py; grep -q "RESULT [0-9]* / [0-9]* \[\]" /tmp/test_t87.log || FAIL=1
pkill -f "sbmock.py 5441";pkill -f "sbmock.py 5440"; pkill -f "fn_serve.ts"; pkill -f "http.server 8099"
[ $FAIL = 0 ] && say "✅ كل الاختبارات الأساسية نجحت" || say "❌ فيه اختبار فشل — راجع /tmp/test_*.log"
exit $FAIL
