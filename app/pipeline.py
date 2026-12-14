# -*- coding: utf-8 -*-
"""تنزيل صوت يوتيوب + تفريغ Whisper + ملخص أولي."""
from __future__ import annotations

import os
import re
import uuid
from pathlib import Path
from typing import Any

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

_model: WhisperModel | None = None


def sanitize(name: str) -> str:
    name = re.sub(r'[<>:"/\\|?*\n\r\t]+', "_", name.strip())
    name = re.sub(r"\s+", " ", name).strip()
    return (name[:100] or "item")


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
    opts = {
        "quiet": True,
        "ignoreerrors": True,
        "extract_flat": "in_playlist",
        "skip_download": True,
    }
    videos: list[dict[str, Any]] = []
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)
        if not info:
            return []
        entries = info.get("entries")
        if entries is None:
            entries = [info]
        for idx, entry in enumerate(entries, start=1):
            if not entry:
                continue
            vid = entry.get("id") or entry.get("url")
            title = entry.get("title") or f"video_{idx}"
            webpage = entry.get("webpage_url") or entry.get("url")
            if vid and not str(webpage).startswith("http"):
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
    return videos


def download_audio(video_url: str, video_id: str, title: str) -> Path | None:
    folder = AUDIO_DIR / sanitize(video_id)
    folder.mkdir(parents=True, exist_ok=True)
    outtmpl = str(folder / f"{sanitize(title)}.%(ext)s")
    opts = {
        "format": "bestaudio/best",
        "outtmpl": outtmpl,
        "quiet": True,
        "noplaylist": True,
        "ignoreerrors": True,
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "128",
            }
        ],
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        ydl.download([video_url])
    matches = list(folder.glob("*.mp3")) + list(folder.glob("*.m4a")) + list(folder.glob("*.webm"))
    return matches[0] if matches else None


def make_summary(full_text: str, max_chars: int = 700) -> str:
    text = re.sub(r"\s+", " ", (full_text or "").strip())
    if not text:
        return "لا يوجد نص للتفريغ."
    if len(text) <= max_chars:
        return text
    cut = text[:max_chars]
    # اقطع عند أقرب نقطة إن وجدت
    for sep in (". ", "。", "؟", "?!", "!", "؟ "):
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
        if not audio:
            item["status"] = "failed"
            item["error"] = "فشل تنزيل الصوت"
            return item
        result = transcribe(audio)
        item["status"] = "done"
        item["summary"] = result["summary"]
        item["full_text"] = result["full_text"]
        item["language"] = result.get("language")
        try:
            audio.unlink(missing_ok=True)
        except OSError:
            pass
    except Exception as e:
        item["status"] = "failed"
        item["error"] = str(e)
    return item


def new_job_id() -> str:
    return uuid.uuid4().hex[:12]
