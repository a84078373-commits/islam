# islam — منصة التعريف بالإسلام بالذكاء الاصطناعي

مستودع مشروع **شات دعوي** يستهدف غير المسلمين: تعريف، إقناع، أساسيات واضحة، ثم تحويل للدعاة عبر تذاكر — دون الدخول في الخلافات المذهبية العميقة.

## محتويات المستودع

| المجلد / الملف | الوصف |
|---|---|
| `sheikh_transcriber/` | أداة: رابط قناة يوتيوب → استخراج صوت → تفريغ Whisper → Word مفهرس |
| `*.docx` / `*.pdf` | وثائق الخطط وميثاق المنتج ودليل جمع البيانات |
| `generate_*.py` | سكربتات توليد وثائق Word |

## أداة التفريغ السريع

```bat
cd sheikh_transcriber
run.bat
```

أو:

```bat
cd sheikh_transcriber
python -m pip install -r requirements.txt
python main.py
```

أدخل اسم الشيخ ثم رابط القناة/القائمة. المخرجات تُحفظ محلياً تحت `sheikh_transcriber/output/` (غير مرفوعة لـ Git).

## دستور المنتج (مختصر)

1. الشات للتعريف والأساسيات والشبهات العامة  
2. خارج النطاق → توجيه مهذب + تذكرة لداعية  
3. تمكين شبكة الدعاة، لا استبدال العلماء المحليين  

## نشر Render (Web Service)

في شاشة New Web Service استخدم:

| الحقل | القيمة |
|---|---|
| Language | Python 3 |
| Branch | `main` |
| Root Directory | *(اتركه فارغ)* |
| **Build Command** | `pip install -r requirements.txt` |
| **Start Command** | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Plan | Free أو Starter |

بعد النشر افتح الرابط ثم جرّب `/health`.

> أداة Whisper للتفريغ **ليست** للتشغيل على Render المجاني — شغّلوها محلياً من `sheikh_transcriber/`.

## ملاحظة قانونية

استخدموا فقط المحتوى الذي لديكم حق تفريغه وأرشفته وفق عقود/تراخيص المشروع.
