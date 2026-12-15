# -*- coding: utf-8 -*-
"""محرك تفريغ بنمط TurboScribe: Whisper + أوضاع + يوتيوب + ملخص + تصدير."""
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
from app.lecture_format import build_lecture, export_lecture_docx, render_lecture_txt
from app.youtube_captions import fetch_youtube_captions

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.getenv("DATA_DIR", str(BASE_DIR / "web_data")))
AUDIO_DIR = DATA_DIR / "audio"
RESULTS_DIR = DATA_DIR / "results"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

WHISPER_DEVICE = os.getenv("WHISPER_DEVICE", "cpu")
WHISPER_COMPUTE_TYPE = os.getenv("WHISPER_COMPUTE_TYPE", "int8")
YOUTUBE_COOKIES_FILE = os.getenv("YOUTUBE_COOKIES_FILE", "").strip()

# مثل TurboScribe: Cheetah / Dolphin / Whale
# على CPU: whale = medium عملياً (large-v3 بطيء جداً بدون GPU)
MODES: dict[str, dict[str, str]] = {
    "cheetah": {
        "label": "Cheetah",
        "desc": "Fastest",
        "model": os.getenv("MODE_CHEETAH", "tiny"),
    },
    "dolphin": {
        "label": "Dolphin",
        "desc": "Balanced",
        "model": os.getenv("MODE_DOLPHIN", "small"),
    },
    "whale": {
        "label": "Whale",
        "desc": "Most Accurate",
        "model": os.getenv("MODE_WHALE", "medium"),
    },
}

_models: dict[str, WhisperModel] = {}


class PipelineError(Exception):
    """خطأ مفهوم للمستخدم."""


def sanitize(name: str) -> str:
    name = re.sub(r'[<>:"/\\|?*\n\r\t]+', "_", name.strip())
    name = re.sub(r"\s+", " ", name).strip()
    return name[:100] or "item"


def get_model(mode: str = "whale") -> WhisperModel:
    mode = (mode or "whale").lower()
    if mode not in MODES:
        mode = "whale"
    model_name = MODES[mode]["model"]
    if model_name not in _models:
        _models[model_name] = WhisperModel(
            model_name,
            device=WHISPER_DEVICE,
            compute_type=WHISPER_COMPUTE_TYPE,
        )
    return _models[model_name]


def list_videos(url: str, max_videos: int = 3) -> list[dict[str, Any]]:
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
            "تعذر قراءة القناة/القائمة. استخدم رابط فيديو واحد أو ارفع ملفاً. "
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


def make_summary(full_text: str, max_chars: int = 900) -> str:
    """ملخص استخراجي بسيط (بدون LLM خارجي)."""
    text = re.sub(r"\s+", " ", (full_text or "").strip())
    if not text:
        return "لا يوجد نص للتفريغ."
    # قسّم لجمل
    parts = re.split(r"(?<=[.!?؟。])\s+", text)
    parts = [p.strip() for p in parts if len(p.strip()) > 40]
    if not parts:
        return text[:max_chars] + (" …" if len(text) > max_chars else "")
    # خذ أول جمل + أطول الجمل الوسطى كمحتوى أساسي
    chosen: list[str] = []
    chosen.extend(parts[:2])
    mid = sorted(parts[2:], key=len, reverse=True)[:3]
    for s in mid:
        if s not in chosen:
            chosen.append(s)
    summary = " ".join(chosen)
    if len(summary) > max_chars:
        summary = summary[:max_chars].rsplit(" ", 1)[0] + " …"
    return summary


def _assign_speakers(segments: list[dict[str, Any]], enabled: bool) -> list[dict[str, Any]]:
    """فصل متحدثين تقريبي عبر فجوات الصمت (بدون pyannote)."""
    if not enabled or not segments:
        return segments
    speaker = 1
    last_end = float(segments[0]["start"])
    gap_threshold = 1.8
    for seg in segments:
        start = float(seg["start"])
        if start - last_end >= gap_threshold:
            speaker = 2 if speaker == 1 else 1
            # مع فجوة أطول جداً نفترض متحدثاً جديداً محتمل
            if start - last_end >= 6.0:
                speaker = min(speaker + 1, 4) if speaker < 4 else 1
        seg["speaker"] = f"Speaker {speaker}"
        last_end = float(seg["end"])
    return segments


def transcribe(
    audio_path: Path,
    mode: str = "whale",
    language: str | None = None,
    task: str = "transcribe",
    speakers: bool = False,
) -> dict[str, Any]:
    model = get_model(mode)
    lang = None if not language or language in ("auto", "") else language
    segments_iter, info = model.transcribe(
        str(audio_path),
        beam_size=5 if mode == "whale" else 3,
        vad_filter=True,
        language=lang,
        task=task if task in ("transcribe", "translate") else "transcribe",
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
    segments = _assign_speakers(segments, speakers)
    full_lines = []
    for seg in segments:
        if speakers and seg.get("speaker"):
            full_lines.append(f"[{seg['speaker']}] {seg['text']}")
        else:
            full_lines.append(seg["text"])
    full = "\n".join(full_lines).strip()
    return {
        "language": getattr(info, "language", None),
        "mode": mode,
        "model": MODES.get(mode, MODES["whale"])["model"],
        "full_text": full,
        "summary": make_summary(full),
        "segments": segments,
        "speakers": speakers,
    }


def segments_to_srt(segments: list[dict[str, Any]]) -> str:
    def fmt(t: float) -> str:
        h = int(t // 3600)
        m = int((t % 3600) // 60)
        s = int(t % 60)
        ms = int(round((t - int(t)) * 1000))
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

    lines = []
    for i, seg in enumerate(segments, 1):
        text = seg["text"]
        if seg.get("speaker"):
            text = f"{seg['speaker']}: {text}"
        lines.append(str(i))
        lines.append(f"{fmt(float(seg['start']))} --> {fmt(float(seg['end']))}")
        lines.append(text)
        lines.append("")
    return "\n".join(lines)


def segments_to_vtt(segments: list[dict[str, Any]]) -> str:
    def fmt(t: float) -> str:
        h = int(t // 3600)
        m = int((t % 3600) // 60)
        s = int(t % 60)
        ms = int(round((t - int(t)) * 1000))
        return f"{h:02d}:{m:02d}:{s:02d}.{ms:03d}"

    lines = ["WEBVTT", ""]
    for seg in segments:
        text = seg["text"]
        if seg.get("speaker"):
            text = f"{seg['speaker']}: {text}"
        lines.append(f"{fmt(float(seg['start']))} --> {fmt(float(seg['end']))}")
        lines.append(text)
        lines.append("")
    return "\n".join(lines)


def _apply_lecture_format(item: dict[str, Any]) -> dict[str, Any]:
    """يملأ full_text/paragraphs بنص محاضرة منسّق."""
    lecture = build_lecture(item)
    item["paragraphs"] = lecture["paragraphs"]
    item["lecture"] = {
        "arabic": lecture["arabic"],
        "paragraph_count": len(lecture["paragraphs"]),
    }
    if lecture["body"]:
        item["full_text"] = lecture["body"]
        # ملخص أفضل من الفقرات الأولى إن الملخص الحالي قصير جداً من كابشنز مكسّرة
        if not item.get("summary") or len(str(item.get("summary") or "")) < 80:
            item["summary"] = make_summary(lecture["body"])
    return item


def save_result_files(job_id: str, item: dict[str, Any]) -> dict[str, str]:
    """يحفظ TXT/SRT/VTT/DOCX بتنسيق محاضرة ويعيد المسارات."""
    item = _apply_lecture_format(item)
    lecture = build_lecture(item)
    folder = RESULTS_DIR / job_id
    folder.mkdir(parents=True, exist_ok=True)
    base = sanitize(item.get("title") or item.get("id") or "transcript")
    paths: dict[str, str] = {}

    txt = folder / f"{base}.txt"
    txt.write_text(render_lecture_txt(lecture), encoding="utf-8")
    paths["txt"] = str(txt)

    segs = item.get("segments") or []
    if segs:
        srt = folder / f"{base}.srt"
        srt.write_text(segments_to_srt(segs), encoding="utf-8")
        paths["srt"] = str(srt)
        vtt = folder / f"{base}.vtt"
        vtt.write_text(segments_to_vtt(segs), encoding="utf-8")
        paths["vtt"] = str(vtt)

    try:
        docx_path = folder / f"{base}.docx"
        export_lecture_docx(lecture, docx_path)
        paths["docx"] = str(docx_path)
    except Exception:
        pass

    return paths


def process_one(
    video: dict[str, Any],
    sheikh: str = "",
    mode: str = "whale",
    language: str | None = None,
    task: str = "transcribe",
    speakers: bool = False,
    captions_only: bool = False,
) -> dict[str, Any]:
    sheikh = sheikh or str(video.get("sheikh") or "")
    item: dict[str, Any] = {
        "id": video["id"],
        "title": video["title"],
        "url": video["url"],
        "sheikh": sheikh,
        "status": "processing",
        "summary": "",
        "full_text": "",
        "segments": [],
        "paragraphs": [],
        "error": "",
        "method": "",
        "mode": mode,
        "exports": {},
    }

    def _from_captions(audio_err: Exception | None = None) -> None:
        prefer = []
        if language and language not in ("auto", ""):
            prefer.append(language)
        prefer.extend(["ar", "en", "ur", "hi"])
        seen: set[str] = set()
        prefer_langs = []
        for x in prefer:
            if x not in seen:
                seen.add(x)
                prefer_langs.append(x)
        try:
            cap = fetch_youtube_captions(str(video["id"]), prefer_langs=prefer_langs)
        except Exception as cap_err:
            if audio_err:
                raise AudioFetchError(f"{audio_err} | captions: {cap_err}") from cap_err
            raise AudioFetchError(f"captions: {cap_err}") from cap_err
        segs = list(cap["segments"])
        if speakers:
            segs = _assign_speakers(segs, True)
        title = video.get("title") or ""
        if not title or str(title).startswith("youtube_"):
            title = cap.get("title") or title or f"youtube_{video['id']}"
        item["title"] = title
        item["method"] = cap.get("method") or "youtube-captions"
        item["status"] = "done"
        item["segments"] = segs
        item["language"] = cap.get("language") or language
        item["mode"] = mode
        item["note"] = (
            "تفريغ من كابشنز يوتيوب (وضع كابشنز فقط)"
            if captions_only
            else "تفريغ من كابشنز يوتيوب (تنزيل الصوت محظور حالياً)"
        )
        # نص خام أولاً ثم تنسيق محاضرة
        raw = "\n".join(s["text"] for s in segs)
        item["full_text"] = raw
        item["summary"] = make_summary(raw)
        _apply_lecture_format(item)

    try:
        if captions_only:
            _from_captions()
        else:
            work = AUDIO_DIR / sanitize(video["id"])
            try:
                audio, real_title, method = fetch_youtube_audio(video["url"], work)
                item["title"] = real_title or video["title"]
                item["method"] = method
                result = transcribe(audio, mode=mode, language=language, task=task, speakers=speakers)
                item["status"] = "done"
                item["summary"] = result["summary"]
                item["full_text"] = result["full_text"]
                item["segments"] = result["segments"]
                item["language"] = result.get("language")
                item["mode"] = result.get("mode")
                _apply_lecture_format(item)
                try:
                    audio.unlink(missing_ok=True)
                except OSError:
                    pass
            except AudioFetchError as audio_err:
                _from_captions(audio_err)
    except (PipelineError, AudioFetchError) as e:
        item["status"] = "failed"
        item["error"] = str(e)
    except Exception as e:
        item["status"] = "failed"
        item["error"] = str(e)
    return item


def process_uploaded_file(
    path: Path,
    title: str,
    sheikh: str = "",
    mode: str = "whale",
    language: str | None = None,
    task: str = "transcribe",
    speakers: bool = False,
) -> dict[str, Any]:
    item: dict[str, Any] = {
        "id": path.stem,
        "title": title or path.name,
        "url": "",
        "sheikh": sheikh,
        "status": "processing",
        "summary": "",
        "full_text": "",
        "segments": [],
        "error": "",
        "mode": mode,
        "exports": {},
    }
    try:
        result = transcribe(path, mode=mode, language=language, task=task, speakers=speakers)
        item["status"] = "done"
        item["summary"] = result["summary"]
        item["full_text"] = result["full_text"]
        item["segments"] = result["segments"]
        item["language"] = result.get("language")
        item["mode"] = result.get("mode")
        item["sheikh"] = sheikh
        _apply_lecture_format(item)
    except Exception as e:
        item["status"] = "failed"
        item["error"] = str(e)
    return item


def new_job_id() -> str:
    return uuid.uuid4().hex[:12]
