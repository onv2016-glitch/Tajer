#!/usr/bin/env bash
# يتأكد أن ملفات المستودع مطابقة للنسخة المسلَّمة (قبل أي تعديل): bash tests/verify_live.sh
cd "$(dirname "$0")/.." && sha256sum -c docs/SHA256SUMS-live.txt
