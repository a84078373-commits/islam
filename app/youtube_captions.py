# -*- coding: utf-8 -*-
"""Fallback: اسحب النص من كابشنز يوتيوب بدون تنزيل الصوت."""
from __future__ import annotations

import json
import os
import time
import urllib.request
from http.cookiejar import MozillaCookieJar
from pathlib import Path
from typing import Any

YOUTUBE_COOKIES_FILE = os.getenv("YOUTUBE_COOKIES_FILE", "").strip()


def _session_with_cookies():
    try:
        import requests
    except ImportError:
        return None
    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            )
        }
    )
    if YOUTUBE_COOKIES_FILE and Path(YOUTUBE_COOKIES_FILE).exists():
        try:
            jar = MozillaCookieJar(YOUTUBE_COOKIES_FILE)
            jar.load(ignore_discard=True, ignore_expires=True)
            session.cookies.update(jar)
        except Exception:
            pass
    return session


def _video_title(video_id: str) -> str:
    try:
        url = f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={video_id}&format=json"
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        with urllib.request.urlopen(req, timeout=8) as r:
            data = json.loads(r.read().decode("utf-8", "replace"))
        title = (data.get("title") or "").strip()
        if title:
            return title
    except Exception:
        pass
    return f"youtube_{video_id}"


def fetch_youtube_captions(video_id: str, prefer_langs: list[str] | None = None) -> dict[str, Any]:
    """
    يرجع: {title, language, segments, full_text, method}
    يعتمد youtube-transcript-api (يعمل حتى عند حظر تنزيل الصوت/SABR).
    """
    prefer_langs = [x for x in (prefer_langs or ["ar", "en", "en-US", "en-GB", "ur", "hi"]) if x]
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
    except ImportError as e:
        raise RuntimeError("ثبّت youtube-transcript-api") from e

    session = _session_with_cookies()
    api = YouTubeTranscriptApi(http_client=session) if session is not None else YouTubeTranscriptApi()
    transcript = None
    used_lang: str | None = None
    last_err: Exception | None = None

    for attempt in range(3):
        try:
            transcript = api.fetch(video_id, languages=prefer_langs)
            used_lang = getattr(transcript, "language_code", None) or prefer_langs[0]
            break
        except Exception as e:
            last_err = e
            try:
                listing = api.list(video_id)
                candidates = []
                for t in listing:
                    code = (getattr(t, "language_code", None) or "").lower()
                    try:
                        rank = next(i for i, p in enumerate(prefer_langs) if code.startswith(p.lower()))
                    except StopIteration:
                        rank = 50
                    auto = 1 if getattr(t, "is_generated", False) else 0
                    candidates.append((rank, auto, t))
                candidates.sort(key=lambda x: (x[0], x[1]))
                if not candidates:
                    raise RuntimeError("لا توجد كابشنز لهذا الفيديو") from e
                chosen = candidates[0][2]
                transcript = chosen.fetch()
                used_lang = getattr(chosen, "language_code", None)
                break
            except Exception as e2:
                last_err = e2
                if attempt < 2:
                    time.sleep(2.5 * (attempt + 1))
                    continue
                raise RuntimeError(f"تعذر جلب الكابشنز: {e2}") from e2

    if transcript is None:
        raise RuntimeError(f"تعذر جلب الكابشنز: {last_err}")

    segments: list[dict[str, Any]] = []
    for snip in transcript:
        text = (getattr(snip, "text", None) or "").strip()
        if not text:
            continue
        start = float(getattr(snip, "start", 0) or 0)
        dur = float(getattr(snip, "duration", 0) or 0)
        segments.append(
            {
                "start": round(start, 2),
                "end": round(start + max(dur, 0.01), 2),
                "text": text.replace("\n", " "),
            }
        )
    if not segments:
        raise RuntimeError("كابشنز فارغة")

    full = "\n".join(s["text"] for s in segments).strip()
    return {
        "title": _video_title(video_id),
        "language": used_lang,
        "segments": segments,
        "full_text": full,
        "method": "youtube-captions",
    }
