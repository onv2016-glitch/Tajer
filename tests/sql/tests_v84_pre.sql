-- تجهيز اختبارات v84: يُشغَّل على قاعدة v78 (prelude + schema + v67 … v74 + tests_v70_pre + v78) **قبل** تطبيق patch v84
-- منشأة «أ»: المالك المؤسس O + مالك ثانٍ O2 + موظفان D و D2 + محاسبان C و C2. منشأة «ب»: B. وبيانات موجودة قبل التحديث.
insert into auth.users(id, email, encrypted_password) values
 ('d0000000-0000-0000-0000-000000000008', 'dallal2@x.com', 'h-d2'),
 ('c0000000-0000-0000-0000-000000000009', 'acc2@x.com', 'h-c2');
select id as oa from orgs where name = 'أ' \gset
insert into members(org_id, user_id, role, display_name) values
 (:'oa', 'd0000000-0000-0000-0000-000000000008', 'dallal', 'ماجد'),
 (:'oa', 'c0000000-0000-0000-0000-000000000009', 'accountant', 'نايف');
-- عمليات قبل التحديث (بأسماء أصحابها، بصلاحيات v78)
select t.run('قبل v84: دفعة مخزون للمالك', 'a0000000-0000-0000-0000-000000000001',
  format($q$insert into stock(org_id, app_id, rec) values (%L, 'b1', '{"id":"b1","no":50,"pi":40,"d":"2026-12-01","item":"طماطم","off":"مكتب","q":100,"b":5,"x":0}')$q$, :'oa'));
select t.run('قبل v84: بيع للمالك', 'a0000000-0000-0000-0000-000000000001',
  format($q$insert into sales(org_id, app_id, rec) values (%L, 'o1', '{"id":"o1","inv":90,"d":"2026-12-01","shop":"محل","item":"طماطم","q":3,"b":5,"s":7,"src":"stock","bid":"b1","x":0}')$q$, :'oa'));
select t.run('قبل v84: بيع للموظف D', 'd0000000-0000-0000-0000-000000000003',
  format($q$insert into sales(org_id, app_id, rec) values (%L, 'd1', '{"id":"d1","inv":100,"d":"2026-12-01","shop":"محل","item":"طماطم","q":2,"b":5,"s":7,"src":"stock","bid":"b1","x":0}')$q$, :'oa'));
select t.run('قبل v84: بيع للموظف D2', 'd0000000-0000-0000-0000-000000000008',
  format($q$insert into sales(org_id, app_id, rec) values (%L, 'e1', '{"id":"e1","inv":200,"d":"2026-12-01","shop":"بقالة","item":"طماطم","q":4,"b":5,"s":7,"src":"stock","bid":"b1","x":0}')$q$, :'oa'));
select t.run('قبل v84: سند صرف للمالك', 'a0000000-0000-0000-0000-000000000001',
  format($q$insert into vouchers(org_id, app_id, rec) values (%L, 'v1', '{"id":"v1","k":"s","no":5,"d":"2026-12-01","w":"مكتب","a":100,"m":"cash","x":0}')$q$, :'oa'));
select t.run('قبل v84: مصروف للمالك', 'a0000000-0000-0000-0000-000000000001',
  format($q$insert into expenses(org_id, app_id, rec) values (%L, 'x1', '{"id":"x1","d":"2026-12-01","t":"كهرباء","a":50,"x":0}')$q$, :'oa'));
select t.run('قبل v84: طلب للمالك', 'a0000000-0000-0000-0000-000000000001',
  format($q$insert into orders(org_id, app_id, rec) values (%L, 'r1', '{"id":"r1","d":"2026-12-01","shop":"محل","L":[{"item":"طماطم","q":5}],"x":0}')$q$, :'oa'));
