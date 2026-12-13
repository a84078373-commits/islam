# -*- coding: utf-8 -*-
"""جلب قائمة فيديوهات القناة/القائمة وتنزيل الصوت فقط."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yt_dlp

from config import AUDIO_FORMAT, MAX_DURATION_SEC, MAX_VIDEOS, TEMP_AUDIO_DIR


def sanitize_name(name: str) -> str:
    name = name.strip()
    name = re.sub(r'[<>:"/\\|?*\n\r\t]+', "_", name)
    name = re.sub(r"\s+", " ", name).strip()
    return name[:120] if name else "untitled"


def list_videos(url: str) -> list[dict[str, Any]]:
    """يستخرج بيانات الفيديوهات من رابط قناة أو قائمة تشغيل أو فيديو واحد."""
    ydl_opts = {
        "quiet": True,
        "ignoreerrors": True,
        "extract_flat": "in_playlist",
        "skip_download": True,
    }
    videos: list[dict[str, Any]] = []
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)
        if not info:
            return []

        entries = info.get("entries")
        if entries is None:
            # رابط فيديو واحد
            entries = [info]

        for idx, entry in enumerate(entries, start=1):
            if not entry:
                continue
            vid = entry.get("id") or entry.get("url")
            title = entry.get("title") or f"video_{idx}"
            duration = entry.get("duration")
            webpage = entry.get("webpage_url") or entry.get("url")
            if vid and not str(webpage).startswith("http"):
                webpage = f"https://www.youtube.com/watch?v={vid}"
            if MAX_DURATION_SEC and duration and duration > MAX_DURATION_SEC:
                continue
            videos.append(
                {
                    "index": idx,
                    "id": str(vid),
                    "title": title,
                    "duration": duration,
                    "url": webpage,
                }
            )
            if MAX_VIDEOS and len(videos) >= MAX_VIDEOS:
                break
    return videos


def download_audio(video_url: str, sheikh_folder: Path, video_id: str, title: str) -> Path | None:
    """ينزّل الصوت فقط ويحفظه في مجلد الشيخ المؤقت."""
    sheikh_folder.mkdir(parents=True, exist_ok=True)
    safe_title = sanitize_name(title)
    outtmpl = str(sheikh_folder / f"{video_id}_{safe_title}.%(ext)s")

    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": outtmpl,
        "quiet": False,
        "noplaylist": True,
        "ignoreerrors": True,
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": AUDIO_FORMAT,
                "preferredquality": "192",
            }
        ],
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([video_url])

    # ابحث عن الملف الناتج
    matches = list(sheikh_folder.glob(f"{video_id}_*.{AUDIO_FORMAT}"))
    if matches:
        return matches[0]
    # احتياطي: أي امتداد شائع
    for ext in (AUDIO_FORMAT, "m4a", "webm", "wav", "opus"):
        matches = list(sheikh_folder.glob(f"{video_id}_*.{ext}"))
        if matches:
            return matches[0]
    return None


def sheikh_audio_dir(sheikh_name: str) -> Path:
    return TEMP_AUDIO_DIR / sanitize_name(sheikh_name)
