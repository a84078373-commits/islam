# استخراج صوت يوتيوب على Render

يوتيوب يحجب السيرفرات السحابية غالباً. لرفع نجاح الاستخراج على Render:

## الطريقة الموصى بها: ملف Cookies

1. أغلق Chrome بالكامل.
2. صدّر كوكيز يوتيوب إلى ملف `cookies.txt`
   (إضافة متصفح مثل **Get cookies.txt LOCALLY**).
3. في Render → خدمتك → **Environment** → **Secret Files**:
   - Filename: `cookies.txt`
   - Contents: الصق محتوى الملف
4. أضف Environment Variable:
   - Key: `YOUTUBE_COOKIES_FILE`
   - Value: `/etc/secrets/cookies.txt`
5. Manual Deploy ثم جرّب رابط فيديو واحد.

## طريقة اختيارية: Cobalt خاص

إن عندك سيرفر Cobalt:

- `COBALT_API_URL=https://your-cobalt-api.example`
- `COBALT_API_KEY=...` إن لزم

## ملاحظة

- ابدأ برابط **فيديو واحد** (`youtu.be/...`) وليس قناة كاملة.
- القنوات تحتاج cookies أقوى وقد تفشل.
- بديل مضمون دائماً: تبويب **رفع ملف**.
