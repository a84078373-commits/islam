# أداة تفريغ محاضرات الدعاة (YouTube → Whisper → Word)

## ماذا تفعل؟
1. تدخل **اسم الشيخ**
2. تلصق **رابط قناة يوتيوب** أو **قائمة تشغيل** أو فيديو واحد
3. الأداة تلقائياً:
   - تمر على كل فيديو
   - تستخرج الصوت
   - تفرّغه بـ **Whisper** (`faster-whisper`)
   - تحفظ **Word مرتب** + ملف نصي
   - تحدّث **فهرس** بكل المحاضرات

## التشغيل السريع (ويندوز)
1. تأكد أن `ffmpeg` موجود (عندك موجود مسبقاً)
2. انقر نقراً مزدوجاً على `run.bat`  
   أو من الطرفية:

```bat
cd C:\Users\Administrator\Desktop\islam\sheikh_transcriber
python -m pip install -r requirements.txt
python main.py
```

## أين الملفات؟
```
sheikh_transcriber/
  output/
    اسم_الشيخ/
      00_فهرس_اسم_الشيخ.docx
      progress.json
      lectures/
        0001_عنوان.docx
        0001_عنوان.txt
        ...
  temp_audio/          ← أصوات مؤقتة
  config.py            ← إعدادات Whisper
```

## ضبط جودة Whisper
عدّل `config.py`:
- `WHISPER_MODEL = "small"` → للبداية
- إن عندك GPU: `"medium"` أو `"large-v3"` و `WHISPER_DEVICE = "cuda"` و `WHISPER_COMPUTE_TYPE = "float16"`
- `MAX_VIDEOS = 5` للتجربة على أول 5 فقط
- `WHISPER_LANGUAGE = "ar"` أو `"en"` إن تريد تثبيت اللغة

## مهم قانونياً
استخدم فقط القنوات/المحتوى الذي لديكم **حق التفريغ والأرشفة** حسب سياسة المشروع.

## متابعة بعد التوقف
التقدم يُحفظ في `progress.json`. لو أوقفت البرنامج، شغّله بنفس الاسم والرابط وسيتخطى ما اكتمل.
