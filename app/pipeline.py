# -*- coding: utf-8 -*-
"""تنزيل صوت يوتيوب + تفريغ Whisper + ملخص أولي."""
from __future__ import annotations

import os
import re
import uuid
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

import yt_dlp
from faster_whisper import WhisperModel

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.getenv("DATA_DIR", str(BASE_DIR / "web_data")))
AUDIO_DIR = DATA_DIR / "audio"
RESULTS_DIR = DATA_DIR / "results"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

WHISPER_MODEL = os.getenv("WHISPER_MODEL", "tiny")
WHISPER_DEVICE = os.getenv("WHISPER_DEVICE", "cpu")
WHISPER_COMPUTE_TYPE = os.getenv("WHISPER_COMPUTE_TYPE", "int8")
YOUTUBE_COOKIES_FILE = os.getenv("YOUTUBE_COOKIES_FILE", "").strip()
ON_RENDER = bool(os.getenv("RENDER") or os.getenv("RENDER_SERVICE_ID"))

_model: WhisperModel | None = None


class PipelineError(Exception):
    """خطأ مفهوم للمستخدم."""


def sanitize(name: str) -> str:
    name = re.sub(r'[<>:"/\\|?*\n\r\t]+', "_", name.strip())
    name = re.sub(r"\s+", " ", name).strip()
    return name[:100] or "item"


def get_model() -> WhisperModel:
    global _model
    if _model is None:
        _model = WhisperModel(
            WHISPER_MODEL,
            device=WHISPER_DEVICE,
            compute_type=WHISPER_COMPUTE_TYPE,
        )
    return _model


def extract_youtube_id(url: str) -> str | None:
    """يستخرج معرّف الفيديو من روابط youtube / youtu.be."""
    url = (url or "").strip()
    if not url:
        return None
    parsed = urlparse(url)
    host = (parsed.netloc or "").lower().replace("www.", "")
    path = parsed.path or ""

    if host == "youtu.be":
        vid = path.strip("/").split("/")[0]
        return vid or None

    if "youtube.com" in host or "youtube-nocookie.com" in host:
        qs = parse_qs(parsed.query)
        if "v" in qs and qs["v"]:
            return qs["v"][0]
        # /shorts/ID or /embed/ID or /live/ID
        m = re.search(r"/(?:shorts|embed|live)/([A-Za-z0-9_-]{6,})", path)
        if m:
            return m.group(1)
    m = re.search(r"(?:v=|youtu\.be/)([A-Za-z0-9_-]{6,})", url)
    return m.group(1) if m else None


def clean_youtube_url(url: str) -> str:
    vid = extract_youtube_id(url)
    if vid:
        return f"https://www.youtube.com/watch?v={vid}"
    return url.strip()


def _ydl_base_opts() -> dict[str, Any]:
    opts: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "extractor_args": {
            "youtube": {
                "player_client": ["android", "ios", "tv", "web"],
            }
        },
    }
    if YOUTUBE_COOKIES_FILE and Path(YOUTUBE_COOKIES_FILE).exists():
        opts["cookiefile"] = YOUTUBE_COOKIES_FILE
    return opts


def _friendly_yt_error(exc: Exception) -> str:
    msg = str(exc)
    low = msg.lower()
    if "sign in to confirm" in low or "not a bot" in low:
        return (
            "يوتيوب حجب الطلب (تحقق أنك لست بوت). "
            "السيرفرات السحابية مثل Render غالباً محجوبة. "
            "الحل: 1) استخدم رفع ملف صوت من جهازك هنا، أو "
            "2) شغّل التفريغ محلياً عبر sheikh_transcriber، أو "
            "3) أضف ملف cookies عبر متغير YOUTUBE_COOKIES_FILE."
        )
    if "private video" in low:
        return "الفيديو خاص ولا يمكن الوصول إليه."
    if "video unavailable" in low:
        return "الفيديو غير متاح."
    return f"فشل يوتيوب: {msg[:300]}"


def list_videos(url: str, max_videos: int = 3) -> list[dict[str, Any]]:
    """
    يرجع قائمة فيديوهات.
    لرابط فيديو واحد: يعتمد على ID مباشرة حتى لو فشل جلب العنوان.
    """
    if ON_RENDER and not YOUTUBE_COOKIES_FILE:
        raise PipelineError(
            "يوتيوب لا يعمل على Render حالياً (حظر bot / فشل player response). "
            "الحل السريع: افتح تبويب «رفع ملف» وارفع mp3/mp4 من جهازك، "
            "أو فرّغ محلياً بهذا الأمر داخل مجلد sheikh_transcriber:\n"
            "python transcribe_one.py \"ذاكر نايك\" \"رابط_اليوتيوب\""
        )

    url = url.strip()
    single_id = extract_youtube_id(url)
    clean = clean_youtube_url(url)

    # فيديو واحد: حضّر عنصراً فوراً ثم حاول جلب العنوان
    if single_id and ("list=" not in url or "/playlist" not in url.lower()):
        # لو الرابط فيديو واحد (حتى لو فيه ?si=) لا تعاملّه كقائمة
        if "list=" not in urlparse(url).query and "/playlist" not in url.lower() and "/channel" not in url.lower() and "/@" not in url:
            title = f"youtube_{single_id}"
            try:
                opts = _ydl_base_opts()
                opts["skip_download"] = True
                with yt_dlp.YoutubeDL(opts) as ydl:
                    info = ydl.extract_info(clean, download=False)
                    if info and info.get("title"):
                        title = info["title"]
            except Exception as e:
                # نكمل بالعنوان المؤقت؛ الفشل الحقيقي يظهر عند التنزيل
                err = _friendly_yt_error(e)
                # إذا كان حظر بوت واضح، نرميه الآن حتى لا يضيع المستخدم
                if "حجب الطلب" in err:
                    raise PipelineError(err) from e
            return [
                {
                    "index": 1,
                    "id": single_id,
                    "title": title,
                    "duration": None,
                    "url": clean,
                }
            ]

    # قناة / قائمة تشغيل
    opts = _ydl_base_opts()
    opts.update(
        {
            "skip_download": True,
            "extract_flat": "in_playlist",
            "noplaylist": False,
            "ignoreerrors": False,
        }
    )
    videos: list[dict[str, Any]] = []
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(clean, download=False)
    except Exception as e:
        raise PipelineError(_friendly_yt_error(e)) from e

    if not info:
        raise PipelineError("لم يتم قراءة الرابط. تأكد أنه رابط يوتيوب صحيح.")

    entries = info.get("entries")
    if entries is None:
        entries = [info]

    for idx, entry in enumerate(entries, start=1):
        if not entry:
            continue
        vid = entry.get("id") or extract_youtube_id(str(entry.get("url") or ""))
        if not vid:
            continue
        title = entry.get("title") or f"video_{idx}"
        webpage = entry.get("webpage_url") or entry.get("url")
        if not str(webpage).startswith("http"):
            webpage = f"https://www.youtube.com/watch?v={vid}"
        videos.append(
            {
                "index": idx,
                "id": str(vid),
                "title": title,
                "duration": entry.get("duration"),
                "url": webpage,
            }
        )
        if len(videos) >= max_videos:
            break

    if not videos:
        raise PipelineError(
            "لم يتم العثور على فيديوهات. إن كان الرابط صحيحاً فغالباً يوتيوب يحجب السيرفر السحابي."
        )
    return videos


def download_audio(video_url: str, video_id: str, title: str) -> Path:
    folder = AUDIO_DIR / sanitize(video_id)
    folder.mkdir(parents=True, exist_ok=True)
    outtmpl = str(folder / f"{sanitize(title)}.%(ext)s")
    opts = _ydl_base_opts()
    opts.update(
        {
            "format": "bestaudio/best",
            "outtmpl": outtmpl,
            "ignoreerrors": False,
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "128",
                }
            ],
        }
    )
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.download([clean_youtube_url(video_url)])
    except Exception as e:
        raise PipelineError(_friendly_yt_error(e)) from e

    matches = (
        list(folder.glob("*.mp3"))
        + list(folder.glob("*.m4a"))
        + list(folder.glob("*.webm"))
        + list(folder.glob("*.wav"))
    )
    if not matches:
        raise PipelineError("تم الاتصال لكن لم يُحفظ ملف صوت. تحقق من ffmpeg على السيرفر.")
    return matches[0]


def make_summary(full_text: str, max_chars: int = 700) -> str:
    text = re.sub(r"\s+", " ", (full_text or "").strip())
    if not text:
        return "لا يوجد نص للتفريغ."
    if len(text) <= max_chars:
        return text
    cut = text[:max_chars]
    for sep in (". ", "。", "؟", "?", "!", "؟ "):
        pos = cut.rfind(sep)
        if pos > 200:
            return cut[: pos + 1].strip() + " …"
    return cut.strip() + " …"


def transcribe(audio_path: Path) -> dict[str, Any]:
    model = get_model()
    segments_iter, info = model.transcribe(
        str(audio_path),
        beam_size=3,
        vad_filter=True,
    )
    parts: list[str] = []
    segments: list[dict[str, Any]] = []
    for seg in segments_iter:
        t = (seg.text or "").strip()
        if not t:
            continue
        parts.append(t)
        segments.append(
            {
                "start": round(float(seg.start), 2),
                "end": round(float(seg.end), 2),
                "text": t,
            }
        )
    full = "\n".join(parts).strip()
    return {
        "language": getattr(info, "language", None),
        "full_text": full,
        "summary": make_summary(full),
        "segments": segments,
    }


def process_one(video: dict[str, Any], sheikh: str) -> dict[str, Any]:
    item = {
        "id": video["id"],
        "title": video["title"],
        "url": video["url"],
        "sheikh": sheikh,
        "status": "processing",
        "summary": "",
        "full_text": "",
        "error": "",
    }
    try:
        audio = download_audio(video["url"], video["id"], video["title"])
        result = transcribe(audio)
        item["status"] = "done"
        item["summary"] = result["summary"]
        item["full_text"] = result["full_text"]
        item["language"] = result.get("language")
        try:
            audio.unlink(missing_ok=True)
        except OSError:
            pass
    except PipelineError as e:
        item["status"] = "failed"
        item["error"] = str(e)
    except Exception as e:
        item["status"] = "failed"
        item["error"] = str(e)
    return item


def process_uploaded_file(path: Path, title: str, sheikh: str) -> dict[str, Any]:
    item = {
        "id": path.stem,
        "title": title or path.name,
        "url": "",
        "sheikh": sheikh,
        "status": "processing",
        "summary": "",
        "full_text": "",
        "error": "",
    }
    try:
        result = transcribe(path)
        item["status"] = "done"
        item["summary"] = result["summary"]
        item["full_text"] = result["full_text"]
        item["language"] = result.get("language")
    except Exception as e:
        item["status"] = "failed"
        item["error"] = str(e)
    return item


def new_job_id() -> str:
    return uuid.uuid4().hex[:12]
