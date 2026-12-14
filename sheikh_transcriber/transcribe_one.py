# -*- coding: utf-8 -*-
"""
تفريغ فيديو يوتيوب واحد بسرعة:
  python transcribe_one.py "ذاكر نايك" "https://youtu.be/b-myaOM51JY"

يستخدم كوكيز Chrome تلقائياً إن وُجدت (من config.py).
"""
from __future__ import annotations

import sys
import traceback

from config import DELETE_AUDIO_AFTER_TRANSCRIBE, OUTPUT_DIR
from transcribe import transcribe_audio
from word_export import save_lecture_docx, update_index_docx
from youtube_collector import download_audio, list_videos, sheikh_audio_dir


def main() -> int:
    if len(sys.argv) < 3:
        print('الاستخدام: python transcribe_one.py "اسم الشيخ" "رابط_يوتيوب"')
        print('مثال: python transcribe_one.py "ذاكر نايك" "https://youtu.be/b-myaOM51JY"')
        return 1

    sheikh = sys.argv[1].strip()
    url = sys.argv[2].strip()
    print(f"الشيخ: {sheikh}")
    print(f"الرابط: {url}")

    try:
        videos = list_videos(url)
    except Exception as e:
        print("فشل قراءة الرابط:", e)
        traceback.print_exc()
        return 1

    if not videos:
        print("لم يتم العثور على فيديو. جرّب تحديث yt-dlp أو غيّر COOKIES_FROM_BROWSER في config.py")
        return 1

    v = videos[0]
    print(f"العنوان: {v['title']}")
    audio_dir = sheikh_audio_dir(sheikh)

    try:
        print("→ تنزيل الصوت...")
        audio_path = download_audio(v["url"], audio_dir, v["id"], v["title"])
        if not audio_path:
            print("فشل تنزيل الصوت.")
            return 1
        print("→ تفريغ Whisper...")
        transcript = transcribe_audio(audio_path)
        docx_path = save_lecture_docx(
            sheikh_name=sheikh,
            lecture_index=1,
            title=v["title"],
            video_url=v["url"],
            video_id=v["id"],
            transcript=transcript,
            output_dir=OUTPUT_DIR,
        )
        update_index_docx(
            sheikh,
            url,
            [
                {
                    "index": 1,
                    "id": v["id"],
                    "title": v["title"],
                    "status": "تم",
                    "docx": docx_path.name,
                }
            ],
            OUTPUT_DIR,
        )
        if DELETE_AUDIO_AFTER_TRANSCRIBE:
            try:
                audio_path.unlink(missing_ok=True)
            except OSError:
                pass
        print("✓ تم الحفظ:", docx_path)
        print("الملخص الأولي:")
        print((transcript.get("full_text") or "")[:500])
        return 0
    except Exception as e:
        print("خطأ:", e)
        traceback.print_exc()
        print("\nحلول سريعة:")
        print("1) أغلق Google Chrome بالكامل (من Task Manager أيضاً) ثم أعد الأمر.")
        print("2) أو ضع في config.py: COOKIES_FROM_BROWSER = \"\" ثم أعد المحاولة.")
        print("3) أو صدّر cookies.txt من متصفحك وضع مساره في COOKIES_FILE.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
