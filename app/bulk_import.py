# -*- coding: utf-8 -*-
"""استيراد روابط بالجملة من Excel/CSV/TXT + بحث يوتيوب بأسماء الشيوخ."""
from __future__ import annotations

import csv
import io
import os
import re
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus

import yt_dlp

from app.audio_fetch import clean_youtube_url, extract_youtube_id

YOUTUBE_COOKIES_FILE = os.getenv("YOUTUBE_COOKIES_FILE", "").strip()
URL_RE = re.compile(
    r"https?://(?:www\.)?(?:youtube\.com|youtu\.be)/[^\s\"'<>]+",
    re.I,
)
MAX_BULK = int(os.getenv("NOORSCRIBE_MAX_BULK", "1000"))


def _dedupe_videos(videos: list[dict[str, Any]], limit: int) -> list[dict[str, Any]]:
    seen: set[str] = set()
    out: list[dict[str, Any]] = []
    for v in videos:
        vid = str(v.get("id") or "")
        if not vid or vid in seen:
            continue
        seen.add(vid)
        out.append(v)
        if len(out) >= limit:
            break
    return out


def video_from_url(url: str, title: str = "", sheikh: str = "") -> dict[str, Any] | None:
    vid = extract_youtube_id(url)
    if not vid:
        return None
    clean = clean_youtube_url(url)
    return {
        "id": vid,
        "title": title.strip() or f"youtube_{vid}",
        "url": clean,
        "sheikh": sheikh.strip(),
        "duration": None,
    }


def parse_urls_from_text(text: str, limit: int = MAX_BULK, sheikh: str = "") -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    for m in URL_RE.finditer(text or ""):
        v = video_from_url(m.group(0), sheikh=sheikh)
        if v:
            found.append(v)
    # سطور فيها ID فقط
    for line in (text or "").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if extract_youtube_id(line):
            v = video_from_url(line, sheikh=sheikh)
            if v:
                found.append(v)
        elif re.fullmatch(r"[A-Za-z0-9_-]{11}", line):
            v = video_from_url(f"https://www.youtube.com/watch?v={line}", sheikh=sheikh)
            if v:
                found.append(v)
    return _dedupe_videos(found, limit)


def parse_spreadsheet_bytes(data: bytes, filename: str = "", limit: int = MAX_BULK, sheikh: str = "") -> list[dict[str, Any]]:
    name = (filename or "").lower()
    if name.endswith(".csv") or name.endswith(".txt"):
        text = data.decode("utf-8-sig", errors="replace")
        # CSV قد يحتوي عمود url
        try:
            reader = csv.DictReader(io.StringIO(text))
            fieldnames = [f.lower().strip() for f in (reader.fieldnames or [])]
            url_keys = [k for k in (reader.fieldnames or []) if k and k.lower().strip() in {
                "url", "link", "youtube", "video", "رابط", "يوتيوب"
            }]
            title_keys = [k for k in (reader.fieldnames or []) if k and k.lower().strip() in {
                "title", "name", "عنوان", "اسم"
            }]
            sheikh_keys = [k for k in (reader.fieldnames or []) if k and k.lower().strip() in {
                "sheikh", "speaker", "شيخ", "محاضر"
            }]
            if url_keys or ("url" in fieldnames):
                videos: list[dict[str, Any]] = []
                for row in reader:
                    raw = ""
                    for k in url_keys or [reader.fieldnames[0]]:
                        raw = (row.get(k) or "").strip()
                        if raw:
                            break
                    title = ""
                    for k in title_keys:
                        title = (row.get(k) or "").strip()
                        if title:
                            break
                    sh = sheikh
                    for k in sheikh_keys:
                        if (row.get(k) or "").strip():
                            sh = row[k].strip()
                            break
                    v = video_from_url(raw, title=title, sheikh=sh)
                    if v:
                        videos.append(v)
                if videos:
                    return _dedupe_videos(videos, limit)
        except Exception:
            pass
        return parse_urls_from_text(text, limit=limit, sheikh=sheikh)

    # Excel
    from openpyxl import load_workbook

    wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return []

    header = [str(c).strip().lower() if c is not None else "" for c in rows[0]]
    url_idx = None
    title_idx = None
    sheikh_idx = None
    for i, h in enumerate(header):
        if h in {"url", "link", "youtube", "video", "رابط", "يوتيوب"}:
            url_idx = i
        elif h in {"title", "name", "عنوان", "اسم"}:
            title_idx = i
        elif h in {"sheikh", "speaker", "شيخ", "محاضر"}:
            sheikh_idx = i
    start = 1
    if url_idx is None:
        # اعتبر العمود الأول روابط
        url_idx = 0
        start = 0
        # إذا الصف الأول ليس رابطاً تجاهله لاحقاً

    videos: list[dict[str, Any]] = []
    for row in rows[start:]:
        if not row:
            continue
        raw = row[url_idx] if url_idx < len(row) else None
        if raw is None:
            continue
        raw_s = str(raw).strip()
        title = ""
        if title_idx is not None and title_idx < len(row) and row[title_idx] is not None:
            title = str(row[title_idx]).strip()
        sh = sheikh
        if sheikh_idx is not None and sheikh_idx < len(row) and row[sheikh_idx] is not None:
            sh = str(row[sheikh_idx]).strip() or sh
        v = video_from_url(raw_s, title=title, sheikh=sh)
        if v:
            videos.append(v)
        else:
            # قد يكون النص فيه رابط
            videos.extend(parse_urls_from_text(raw_s, limit=limit, sheikh=sh))
    return _dedupe_videos(videos, limit)


def search_sheikh_videos(
    sheikh_name: str,
    max_videos: int = 50,
    extra_query: str = "",
    sheikh_id: str = "",
    deep: bool = True,
    per_query: int = 25,
) -> list[dict[str, Any]]:
    """بحث يوتيوب عميق: محاضرات + مناظرات + كل الأسماء البديلة."""
    from app.sheikhs_catalog import build_search_queries, get_sheikh

    name = (sheikh_name or "").strip()
    catalog = get_sheikh(sheikh_id=sheikh_id or None, name=name or None)
    if catalog:
        display = f"{catalog['ar']} / {catalog['en']}"
        text_queries = build_search_queries(catalog, extra_query=extra_query, deep=deep)
    else:
        if not name:
            raise ValueError("اسم الشيخ فارغ")
        display = name
        text_queries = [
            f"{name} {extra_query}".strip(),
            f"{name} lecture",
            f"{name} lectures",
            f"{name} debate",
            f"{name} debates",
            f"{name} محاضرة",
            f"{name} محاضرات",
            f"{name} مناظرة",
            f"{name} مناظرات",
            f"{name} Q&A",
        ]
        if extra_query:
            text_queries.append(f"{name} {extra_query}")

    max_videos = max(1, min(int(max_videos or 50), MAX_BULK))
    per_query = max(5, min(int(per_query or 25), 50))
    # حدّ معقول لعدد الاستعلامات حتى لا يطول البحث جداً
    if deep:
        text_queries = text_queries[:28]
    else:
        text_queries = text_queries[:6]

    opts: dict[str, Any] = {
        "quiet": True,
        "skip_download": True,
        "extract_flat": "in_playlist",
        "noplaylist": False,
        "ignoreerrors": True,
    }
    if YOUTUBE_COOKIES_FILE and Path(YOUTUBE_COOKIES_FILE).exists():
        opts["cookiefile"] = YOUTUBE_COOKIES_FILE

    collected: list[dict[str, Any]] = []
    errors: list[str] = []
    for tq in text_queries:
        ytdlp_q = f"ytsearch{per_query}:{tq}"
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(ytdlp_q, download=False)
            entries = (info or {}).get("entries") or []
            for entry in entries:
                if not entry:
                    continue
                vid = entry.get("id") or extract_youtube_id(
                    str(entry.get("url") or entry.get("webpage_url") or "")
                )
                if not vid:
                    continue
                title = entry.get("title") or f"youtube_{vid}"
                url = entry.get("webpage_url") or entry.get("url") or f"https://www.youtube.com/watch?v={vid}"
                if not str(url).startswith("http"):
                    url = f"https://www.youtube.com/watch?v={vid}"
                collected.append(
                    {
                        "id": str(vid),
                        "title": title,
                        "url": clean_youtube_url(str(url)),
                        "sheikh": display,
                        "duration": entry.get("duration"),
                        "found_via": tq,
                    }
                )
            if len(_dedupe_videos(collected, max_videos)) >= max_videos:
                break
        except Exception as e:
            errors.append(f"{tq}: {e}")
            continue

    videos = _dedupe_videos(collected, max_videos)
    if not videos:
        hint = f"https://www.youtube.com/results?search_query={quote_plus(text_queries[0] if text_queries else name)}"
        raise RuntimeError(
            "تعذر البحث على يوتيوب (حظر/شبكة). "
            f"ابحث يدوياً وصدّر الروابط لـ Excel. رابط البحث: {hint}"
            + (f" | {errors[0]}" if errors else "")
        )
    return videos
