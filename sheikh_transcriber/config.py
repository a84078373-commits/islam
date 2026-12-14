# -*- coding: utf-8 -*-
"""إعدادات أداة تفريغ محاضرات الدعاة من يوتيوب."""
from pathlib import Path

# جذر المشروع
BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output"
TEMP_AUDIO_DIR = BASE_DIR / "temp_audio"

# نموذج Whisper عبر faster-whisper
# خيارات شائعة: tiny, base, small, medium, large-v3
# للبداية على CPU: small | إن عندك GPU قوي: large-v3
WHISPER_MODEL = "small"

# device: cuda إن توفر كرت شاشة NVIDIA، وإلا cpu
WHISPER_DEVICE = "cpu"

# compute_type: على CPU استخدم int8 | على GPU غالباً float16
WHISPER_COMPUTE_TYPE = "int8"

# لغة التفريغ: None = اكتشاف تلقائي | أو "ar" | "en"
WHISPER_LANGUAGE = None

# حد أقصى لعدد الفيديوهات في التشغيل الواحد (None = الكل)
MAX_VIDEOS = None

# تخطي فيديو أطول من كذا ثانية (None = بدون حد) مثال: 4 ساعات = 14400
MAX_DURATION_SEC = None

# حذف ملف الصوت بعد التفريغ لتوفير المساحة
DELETE_AUDIO_AFTER_TRANSCRIBE = True

# صيغة الصوت المستخرج
AUDIO_FORMAT = "mp3"

# كوكيز يوتيوب لتجاوز حظر البوت (موصى به على ويندوز)
# أمثلة: "chrome" أو "edge" أو "firefox" أو اتركه فارغاً
COOKIES_FROM_BROWSER = "chrome"

# أو مسار ملف cookies.txt إن وجد
COOKIES_FILE = ""

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
TEMP_AUDIO_DIR.mkdir(parents=True, exist_ok=True)
