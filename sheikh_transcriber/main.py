# -*- coding: utf-8 -*-
"""
أداة تفريغ محاضرات الدعاة من يوتيوب
=====================================
1) تدخل اسم الشيخ/الداعية
2) تلصق رابط قناة أو قائمة تشغيل أو فيديو
3) الأداة تمرّ على الفيديوهات آلياً:
   تنزيل الصوت → تفريغ Whisper → حفظ Word + نص + تحديث الفهرس

تحذير مهم: استخدم فقط المحتوى الذي لديكم حق تفريغه/أرشفته وفق سياسة المشروع.
"""
from __future__ import annotations

import json
import sys
import traceback
from pathlib import Path

from config import DELETE_AUDIO_AFTER_TRANSCRIBE, OUTPUT_DIR
from transcribe import transcribe_audio
from word_export import save_lecture_docx, update_index_docx
from youtube_collector import download_audio, list_videos, sanitize_name, sheikh_audio_dir


def load_progress(progress_path: Path) -> dict:
    if progress_path.exists():
        return json.loads(progress_path.read_text(encoding="utf-8"))
    return {"done_ids": [], "lectures": []}


def save_progress(progress_path: Path, data: dict) -> None:
    progress_path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def ask(prompt: str) -> str:
    try:
        return input(prompt).strip()
    except EOFError:
        return ""


def main() -> int:
    print("=" * 60)
    print(" أداة تفريغ محاضرات الدعاة (YouTube → Whisper → Word) ")
    print("=" * 60)
    print("استخدم المحتوى المرخّص فقط.")
    print()

    sheikh = ask("1) اسم الشيخ / الداعية: ")
    if not sheikh:
        print("يجب إدخال الاسم.")
        return 1

    url = ask("2) رابط القناة أو قائمة التشغيل أو الفيديو: ")
    if not url:
        print("يجب إدخال الرابط.")
        return 1

    confirm = ask("هل تملك حقاً مناسباً لتفريغ هذا المحتوى؟ (نعم/لا): ")
    if confirm not in {"نعم", "ن", "yes", "y", "Y"}:
        print("تم الإيقاف. راجع الحقوق أولاً.")
        return 1

    print("\n[1/4] جاري قراءة قائمة الفيديوهات من الرابط...")
    try:
        videos = list_videos(url)
    except Exception as e:
        print("فشل قراءة الرابط:", e)
        traceback.print_exc()
        return 1

    if not videos:
        print("لم يتم العثور على فيديوهات.")
        return 1

    print(f"تم العثور على {len(videos)} فيديو.")
    preview = ask("هل تريد عرض أول 10 عناوين؟ (نعم/لا) [نعم]: ") or "نعم"
    if preview in {"نعم", "ن", "yes", "y", "Y"}:
        for v in videos[:10]:
            dur = v.get("duration")
            dur_s = f"{int(dur)//60}د" if dur else "?"
            print(f"  - {v['index']:04d}. {v['title'][:80]} ({dur_s})")

    start = ask("ابدأ من رقم كم؟ [1]: ") or "1"
    try:
        start_idx = max(1, int(start))
    except ValueError:
        start_idx = 1

    sheikh_out = OUTPUT_DIR / sanitize_name(sheikh)
    sheikh_out.mkdir(parents=True, exist_ok=True)
    progress_path = sheikh_out / "progress.json"
    progress = load_progress(progress_path)
    done = set(progress.get("done_ids", []))
    lectures = progress.get("lectures", [])

    audio_dir = sheikh_audio_dir(sheikh)

    print("\n[2/4] بدء التنزيل والتفريغ الآلي...\n")
    for v in videos:
        if v["index"] < start_idx:
            continue
        if v["id"] in done:
            print(f"[تخطي] موجود مسبقاً: {v['title'][:70]}")
            continue

        print("-" * 50)
        print(f"[{v['index']}/{len(videos)}] {v['title']}")
        print(f"URL: {v['url']}")

        try:
            print("  → تنزيل الصوت...")
            audio_path = download_audio(v["url"], audio_dir, v["id"], v["title"])
            if not audio_path or not audio_path.exists():
                print("  × فشل تنزيل الصوت — سيتم التخطي")
                lectures.append(
                    {
                        "index": v["index"],
                        "id": v["id"],
                        "title": v["title"],
                        "url": v["url"],
                        "status": "فشل التنزيل",
                        "docx": "",
                    }
                )
                progress["lectures"] = lectures
                save_progress(progress_path, progress)
                update_index_docx(sheikh, url, lectures, OUTPUT_DIR)
                continue

            print("  → تفريغ Whisper...")
            transcript = transcribe_audio(audio_path)
            if not transcript.get("full_text"):
                print("  × التفريغ فارغ — تخطي")
                status = "تفريغ فارغ"
                docx_name = ""
            else:
                docx_path = save_lecture_docx(
                    sheikh_name=sheikh,
                    lecture_index=v["index"],
                    title=v["title"],
                    video_url=v["url"],
                    video_id=v["id"],
                    transcript=transcript,
                    output_dir=OUTPUT_DIR,
                )
                print(f"  ✓ حفظ: {docx_path.name}")
                status = "تم"
                docx_name = docx_path.name

            if DELETE_AUDIO_AFTER_TRANSCRIBE and audio_path.exists():
                try:
                    audio_path.unlink()
                except OSError:
                    pass

            done.add(v["id"])
            lectures = [x for x in lectures if x.get("id") != v["id"]]
            lectures.append(
                {
                    "index": v["index"],
                    "id": v["id"],
                    "title": v["title"],
                    "url": v["url"],
                    "status": status,
                    "docx": docx_name,
                }
            )
            lectures.sort(key=lambda x: x.get("index", 0))
            progress["done_ids"] = sorted(done)
            progress["lectures"] = lectures
            save_progress(progress_path, progress)
            update_index_docx(sheikh, url, lectures, OUTPUT_DIR)

        except KeyboardInterrupt:
            print("\nتم الإيقاف يدوياً. التقدم محفوظ ويمكنك المتابعة لاحقاً.")
            save_progress(progress_path, progress)
            update_index_docx(sheikh, url, lectures, OUTPUT_DIR)
            return 2
        except Exception as e:
            print("  × خطأ:", e)
            traceback.print_exc()
            lectures.append(
                {
                    "index": v["index"],
                    "id": v["id"],
                    "title": v["title"],
                    "url": v["url"],
                    "status": f"خطأ: {e}",
                    "docx": "",
                }
            )
            progress["lectures"] = lectures
            save_progress(progress_path, progress)
            continue

    print("\n[3/4] تحديث الفهرس النهائي...")
    index_path = update_index_docx(sheikh, url, lectures, OUTPUT_DIR)

    print("\n[4/4] انتهى.")
    print(f"مجلد الشيخ: {sheikh_out}")
    print(f"الفهرس: {index_path}")
    print(f"المحاضرات: {sheikh_out / 'lectures'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
