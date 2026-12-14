# -*- coding: utf-8 -*-
"""جلب قائمة فيديوهات القناة/القائمة وتنزيل الصوت فقط."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

import yt_dlp

from config import (
    AUDIO_FORMAT,
    COOKIES_FILE,
    COOKIES_FROM_BROWSER,
    MAX_DURATION_SEC,
    MAX_VIDEOS,
    TEMP_AUDIO_DIR,
)


def sanitize_name(name: str) -> str:
    name = name.strip()
    name = re.sub(r'[<>:"/\\|?*\n\r\t]+', "_", name)
    name = re.sub(r"\s+", " ", name).strip()
    return name[:120] if name else "untitled"


def extract_youtube_id(url: str) -> str | None:
    url = (url or "").strip()
    parsed = urlparse(url)
    host = (parsed.netloc or "").lower().replace("www.", "")
    path = parsed.path or ""
    if host == "youtu.be":
        return path.strip("/").split("/")[0] or None
    if "youtube.com" in host:
        qs = parse_qs(parsed.query)
        if qs.get("v"):
            return qs["v"][0]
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


def _cookie_opts() -> dict[str, Any]:
    opts: dict[str, Any] = {}
    if COOKIES_FILE:
        opts["cookiefile"] = COOKIES_FILE
    elif COOKIES_FROM_BROWSER:
        opts["cookiesfrombrowser"] = (COOKIES_FROM_BROWSER,)
    opts["extractor_args"] = {
        "youtube": {"player_client": ["android", "ios", "tv", "web"]}
    }
    return opts


def list_videos(url: str) -> list[dict[str, Any]]:
    """يستخرج بيانات الفيديوهات من رابط قناة أو قائمة تشغيل أو فيديو واحد."""
    clean = clean_youtube_url(url)
    single_id = extract_youtube_id(url)
    parsed_q = urlparse(url).query

    # فيديو واحد مباشر
    if single_id and "list=" not in parsed_q and "/playlist" not in url and "/@" not in url and "/channel" not in url:
        title = f"youtube_{single_id}"
        try:
            opts = {
                "quiet": True,
                "skip_download": True,
                "noplaylist": True,
                **_cookie_opts(),
            }
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(clean, download=False)
                if info and info.get("title"):
                    title = info["title"]
        except Exception as e:
            print(f"[تحذير] تعذر جلب العنوان ({e}). سنكمل بالمعرّف.")
        return [
            {
                "index": 1,
                "id": single_id,
                "title": title,
                "duration": None,
                "url": clean,
            }
        ]

    ydl_opts = {
        "quiet": True,
        "ignoreerrors": True,
        "extract_flat": "in_playlist",
        "skip_download": True,
        "noplaylist": False,
        **_cookie_opts(),
    }
    videos: list[dict[str, Any]] = []
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(clean, download=False)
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
        "ignoreerrors": False,
        **_cookie_opts(),
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": AUDIO_FORMAT,
                "preferredquality": "192",
            }
        ],
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([clean_youtube_url(video_url)])

    matches = list(sheikh_folder.glob(f"{video_id}_*.{AUDIO_FORMAT}"))
    if matches:
        return matches[0]
    for ext in (AUDIO_FORMAT, "m4a", "webm", "wav", "opus"):
        matches = list(sheikh_folder.glob(f"{video_id}_*.{ext}"))
        if matches:
            return matches[0]
    return None


def sheikh_audio_dir(sheikh_name: str) -> Path:
    return TEMP_AUDIO_DIR / sanitize_name(sheikh_name)
