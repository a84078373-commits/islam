# -*- coding: utf-8 -*-
"""جلب ملف صوت من يوتيوب بطرق تناسب السيرفرات السحابية."""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

import httpx
import yt_dlp

YOUTUBE_COOKIES_FILE = os.getenv("YOUTUBE_COOKIES_FILE", "").strip()
COBALT_API_URL = os.getenv("COBALT_API_URL", "").strip().rstrip("/")
COBALT_API_KEY = os.getenv("COBALT_API_KEY", "").strip()

# يمكن تخصيصها من Render Environment
PIPED_API_BASES = [
    x.strip()
    for x in os.getenv(
        "PIPED_API_BASES",
        "https://pipedapi.kavin.rocks,"
        "https://pipedapi.adminforge.de,"
        "https://pipedapi.reallyaweso.me,"
        "https://api.piped.private.coffee,"
        "https://pipedapi.ducks.party",
    ).split(",")
    if x.strip()
]


class AudioFetchError(Exception):
    pass


def extract_youtube_id(url: str) -> str | None:
    url = (url or "").strip()
    parsed = urlparse(url)
    host = (parsed.netloc or "").lower().replace("www.", "")
    path = parsed.path or ""
    if host == "youtu.be":
        return path.strip("/").split("/")[0] or None
    if "youtube.com" in host or "youtube-nocookie.com" in host:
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


def sanitize(name: str) -> str:
    name = re.sub(r'[<>:"/\\|?*\n\r\t]+', "_", (name or "").strip())
    name = re.sub(r"\s+", " ", name).strip()
    return name[:100] or "audio"


def _download_url_to_file(file_url: str, dest: Path, timeout: float = 180.0) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    headers = {"User-Agent": "Mozilla/5.0 (compatible; IslamDawahBot/1.0)"}
    with httpx.stream("GET", file_url, headers=headers, follow_redirects=True, timeout=timeout) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            for chunk in r.iter_bytes():
                f.write(chunk)
    if not dest.exists() or dest.stat().st_size < 1000:
        raise AudioFetchError("تم التنزيل لكن الملف فارغ/صغير جداً.")
    return dest


def fetch_via_piped(video_id: str, dest: Path) -> tuple[Path, str]:
    errors: list[str] = []
    for base in PIPED_API_BASES:
        api = f"{base.rstrip('/')}/streams/{video_id}"
        try:
            with httpx.Client(timeout=25.0, follow_redirects=True) as client:
                res = client.get(api, headers={"User-Agent": "Mozilla/5.0"})
                if res.status_code >= 400:
                    errors.append(f"{base}: HTTP {res.status_code}")
                    continue
                data = res.json()
            title = data.get("title") or f"youtube_{video_id}"
            streams = data.get("audioStreams") or []
            if not streams:
                errors.append(f"{base}: لا توجد audioStreams")
                continue
            # أعلىbitrate أولاً
            streams = sorted(streams, key=lambda s: int(s.get("bitrate") or 0), reverse=True)
            url = streams[0].get("url")
            if not url:
                errors.append(f"{base}: رابط صوت فارغ")
                continue
            ext = "webm"
            mime = str(streams[0].get("mimeType") or "")
            if "mp4" in mime or "m4a" in mime:
                ext = "m4a"
            elif "mp3" in mime:
                ext = "mp3"
            out = dest.with_suffix(f".{ext}")
            _download_url_to_file(url, out)
            return out, title
        except Exception as e:
            errors.append(f"{base}: {e}")
            continue
    raise AudioFetchError("Piped فشل: " + " | ".join(errors[:4]))


def fetch_via_cobalt(youtube_url: str, dest: Path) -> tuple[Path, str]:
    if not COBALT_API_URL:
        raise AudioFetchError("COBALT_API_URL غير مضبوط")
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
    }
    if COBALT_API_KEY:
        headers["Authorization"] = f"Api-Key {COBALT_API_KEY}"
    payload = {
        "url": clean_youtube_url(youtube_url),
        "downloadMode": "audio",
        "audioFormat": "mp3",
        "audioBitrate": "128",
    }
    with httpx.Client(timeout=60.0, follow_redirects=True) as client:
        res = client.post(f"{COBALT_API_URL}/", json=payload, headers=headers)
        data = res.json()
    status = data.get("status")
    if status in {"error", "rate-limit"} or data.get("error"):
        raise AudioFetchError(f"Cobalt: {data}")
    file_url = data.get("url") or data.get("tunnel")
    if not file_url and isinstance(data.get("result"), dict):
        file_url = data["result"].get("url")
    if not file_url:
        raise AudioFetchError(f"Cobalt لم يُرجع رابط تنزيل: {str(data)[:240]}")
    out = dest.with_suffix(".mp3")
    _download_url_to_file(file_url, out)
    title = data.get("filename") or dest.stem
    return out, str(title)


def fetch_via_ytdlp(youtube_url: str, dest_dir: Path, title_hint: str) -> tuple[Path, str]:
    dest_dir.mkdir(parents=True, exist_ok=True)
    outtmpl = str(dest_dir / f"{sanitize(title_hint)}.%(ext)s")
    opts: dict[str, Any] = {
        "format": "bestaudio/best",
        "outtmpl": outtmpl,
        "quiet": True,
        "noplaylist": True,
        "extractor_args": {"youtube": {"player_client": ["android", "ios", "tv", "web"]}},
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "128",
            }
        ],
    }
    if YOUTUBE_COOKIES_FILE and Path(YOUTUBE_COOKIES_FILE).exists():
        opts["cookiefile"] = YOUTUBE_COOKIES_FILE
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(clean_youtube_url(youtube_url), download=True)
        title = (info or {}).get("title") or title_hint
    matches = list(dest_dir.glob("*.mp3")) + list(dest_dir.glob("*.m4a")) + list(dest_dir.glob("*.webm"))
    if not matches:
        raise AudioFetchError("yt-dlp لم يُنتج ملف صوت")
    return matches[0], str(title)


def fetch_youtube_audio(youtube_url: str, work_dir: Path) -> tuple[Path, str, str]:
    """
    يرجع: (مسار الملف, العنوان, الطريقة المستخدمة)
    الترتيب: Cobalt (إن ضُبط) → Piped → yt-dlp (+cookies إن وجدت)
    """
    work_dir.mkdir(parents=True, exist_ok=True)
    vid = extract_youtube_id(youtube_url)
    if not vid:
        raise AudioFetchError("رابط يوتيوب غير مفهوم")
    clean = clean_youtube_url(youtube_url)
    dest = work_dir / f"{vid}"
    errors: list[str] = []

    if COBALT_API_URL:
        try:
            path, title = fetch_via_cobalt(clean, dest)
            return path, title, "cobalt"
        except Exception as e:
            errors.append(f"cobalt: {e}")

    try:
        path, title = fetch_via_piped(vid, dest)
        return path, title, "piped"
    except Exception as e:
        errors.append(f"piped: {e}")

    try:
        path, title = fetch_via_ytdlp(clean, work_dir, f"youtube_{vid}")
        return path, title, "yt-dlp"
    except Exception as e:
        errors.append(f"yt-dlp: {e}")

    tip = (
        "تعذر استخراج الصوت على السيرفر. "
        "على Render أضف Secret File للكوكيز (YOUTUBE_COOKIES_FILE)، "
        "أو اضبط COBALT_API_URL لنسخة Cobalt خاصة بك، "
        "أو استخدم تبويب رفع ملف."
    )
    raise AudioFetchError(tip + " | " + " || ".join(errors)[:500])
