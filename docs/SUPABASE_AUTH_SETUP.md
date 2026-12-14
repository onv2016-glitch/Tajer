# إعداد Supabase Auth لاستعادة كلمة المرور (v78)

> هذه إعدادات تضبطها أنت (المالك) من لوحة Supabase، مشروع `tajer-hur`. التطبيق لا يغيّر أي إعداد أمان، ولا يحتاج أي مفتاح سري: يستعمل الرابط والمفتاح العام فقط.

## 1) روابط العودة المسموحة
اللوحة: **Authentication → URL Configuration**

- **Site URL:** رابط التطبيق الحي، مثل `https://onv2016-glitch.github.io/Tajer/`.
- **Redirect URLs** (أضف كل سطر):
  - `https://onv2016-glitch.github.io/Tajer/`
  - `https://onv2016-glitch.github.io/Tajer/index.html`
  - إن كان عندك نطاق خاص أو رابط تجريبي فأضفه أيضاً بنفس الشكل.

التطبيق يرسل رابط العودة = رابط الصفحة المفتوحة نفسها (بدون `#` و`?`). لتثبيته على رابط محدد، عدّل سطراً واحداً في `index.html`:

```js
const AU_BACK='';   // مثال: 'https://onv2016-glitch.github.io/Tajer/'
```

أي رابط غير موجود في «Redirect URLs» يرجعه Supabase إلى «Site URL».

## 2) البريد (SMTP خاص) — مُوصى به
اللوحة: **Project Settings → Authentication → SMTP Settings** (أو **Authentication → Emails → SMTP**)

بريد Supabase الافتراضي للتجربة فقط، وعدد رسائله محدود جداً في الساعة. فعّل **Enable Custom SMTP** واملأ:

| الحقل | القيمة |
|---|---|
| Sender email | بريد الإرسال، مثل `no-reply@نطاقك` |
| Sender name | `التاجر الحر` |
| Host / Port | من مزوّد البريد (مثل Zoho أو Google Workspace أو Brevo أو Resend)، والمنفذ عادة 465 أو 587 |
| Username / Password | من مزوّد البريد |

كلمة مرور SMTP تُكتب في لوحة Supabase فقط، لا في التطبيق ولا في المستودع ولا في أي رسالة.

بعد التفعيل، اضبط في **Authentication → Rate Limits** الحد **Rate limit for sending emails** حسب حاجتك (مثلاً 30 في الساعة).

## 3) قالب رسالة الاسترداد بالعربي
اللوحة: **Authentication → Emails → Templates → Reset Password** (أو **Email Templates → Reset Password**)

**الموضوع (Subject):**
```
استعادة كلمة المرور — التاجر الحر
```

**النص (Message body — HTML):**
```html
<div dir="rtl" style="font-family:Tahoma,Arial,sans-serif;font-size:16px;line-height:1.8;color:#13203a;text-align:right">
  <h2 style="margin:0 0 12px;color:#1e3a6e">التاجر الحر</h2>
  <p>مرحباً،</p>
  <p>وصلنا طلب لتعيين كلمة مرور جديدة لحسابك (<b dir="ltr">{{ .Email }}</b>).</p>
  <p style="margin:22px 0">
    <a href="{{ .ConfirmationURL }}" style="background:#1e3a6e;color:#fff;padding:12px 22px;border-radius:10px;text-decoration:none;font-weight:bold">تعيين كلمة مرور جديدة</a>
  </p>
  <p>افتح الرابط على الجهاز الذي تستخدم فيه البرنامج. الرابط يعمل مرة واحدة ولمدة محدودة.</p>
  <p>إذا لم تطلب ذلك فتجاهل هذه الرسالة، وكلمة مرورك الحالية تبقى كما هي.</p>
  <p style="color:#64748b;font-size:13px;margin-top:24px">عين للبرمجيات</p>
</div>
```

لا تغيّر `{{ .ConfirmationURL }}`: هذا هو رابط الاستعادة الذي يرجع للتطبيق.

## 4) ما لا تغيّره
- **Confirm email** يبقى مطفأ كما هو (التطبيق مبني على ذلك).
- لا تحتاج أي مفتاح `service_role` أو `sb_secret_…` لهذه الميزة.
- مدة صلاحية الرابط الافتراضية (ساعة) مناسبة: **Authentication → Providers → Email → Email OTP Expiration**.

## 5) التجربة بعد الضبط
1. افتح التطبيق، ثم «نسيت كلمة المرور؟»، واكتب إيميلك.
2. افتح الرسالة على نفس الجهاز، واضغط «تعيين كلمة مرور جديدة». يفتح التطبيق على شاشة «كلمة مرور جديدة».
3. احفظ الكلمة، ثم ادخل بها.
4. افتح الرابط نفسه مرة ثانية: يجب أن تظهر «رابط الاستعادة منتهٍ أو غير صالح» مع زر «طلب رابط جديد».
