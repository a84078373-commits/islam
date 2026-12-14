# -*- coding: utf-8 -*-
"""تنزيل صوت يوتيوب + تفريغ Whisper + ملخص أولي."""
from __future__ import annotations

import os
import re
import uuid
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import yt_dlp
from faster_whisper import WhisperModel

from app.audio_fetch import AudioFetchError, clean_youtube_url, extract_youtube_id, fetch_youtube_audio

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


def list_videos(url: str, max_videos: int = 3) -> list[dict[str, Any]]:
    """
    على السحابة: رابط فيديو واحد يُقبل مباشرة بدون yt-dlp.
    القنوات/القوائم تحتاج yt-dlp (+cookies غالباً).
    """
    url = url.strip()
    single_id = extract_youtube_id(url)
    clean = clean_youtube_url(url)
    parsed_q = urlparse(url).query

    if (
        single_id
        and "list=" not in parsed_q
        and "/playlist" not in url.lower()
        and "/channel" not in url.lower()
        and "/@" not in url
    ):
        return [
            {
                "index": 1,
                "id": single_id,
                "title": f"youtube_{single_id}",
                "duration": None,
                "url": clean,
            }
        ]

    # قائمة/قناة
    opts: dict[str, Any] = {
        "quiet": True,
        "skip_download": True,
        "extract_flat": "in_playlist",
        "noplaylist": False,
        "ignoreerrors": True,
        "extractor_args": {"youtube": {"player_client": ["android", "ios", "tv", "web"]}},
    }
    if YOUTUBE_COOKIES_FILE and Path(YOUTUBE_COOKIES_FILE).exists():
        opts["cookiefile"] = YOUTUBE_COOKIES_FILE
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(clean, download=False)
    except Exception as e:
        raise PipelineError(
            "تعذر قراءة القناة/القائمة على السيرفر. "
            "استخدم رابط فيديو واحد، أو ارفع cookies، أو استخدم التفريغ المحلي. "
            f"({e})"
        ) from e

    if not info:
        raise PipelineError("لم يتم قراءة الرابط.")

    entries = info.get("entries")
    if entries is None:
        entries = [info]

    videos: list[dict[str, Any]] = []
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
        raise PipelineError("لم يتم العثور على فيديوهات في الرابط.")
    return videos


def download_audio(video_url: str, video_id: str, title: str) -> Path:
    """يستخرج الصوت عبر Piped/Cobalt/yt-dlp حسب المتاح على السيرفر."""
    work = AUDIO_DIR / sanitize(video_id)
    try:
        path, real_title, method = fetch_youtube_audio(video_url, work)
        print(f"[audio] method={method} title={real_title}")
        return path
    except AudioFetchError as e:
        raise PipelineError(str(e)) from e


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
        "method": "",
    }
    try:
        work = AUDIO_DIR / sanitize(video["id"])
        audio, real_title, method = fetch_youtube_audio(video["url"], work)
        item["title"] = real_title or video["title"]
        item["method"] = method
        result = transcribe(audio)
        item["status"] = "done"
        item["summary"] = result["summary"]
        item["full_text"] = result["full_text"]
        item["language"] = result.get("language")
        try:
            audio.unlink(missing_ok=True)
        except OSError:
            pass
    except (PipelineError, AudioFetchError) as e:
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
