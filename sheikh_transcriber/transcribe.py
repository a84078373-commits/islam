# -*- coding: utf-8 -*-
"""تفريغ الصوت باستخدام faster-whisper (Whisper)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from faster_whisper import WhisperModel

from config import (
    WHISPER_COMPUTE_TYPE,
    WHISPER_DEVICE,
    WHISPER_LANGUAGE,
    WHISPER_MODEL,
)

_model: WhisperModel | None = None


def get_model() -> WhisperModel:
    global _model
    if _model is None:
        print(f"[Whisper] تحميل النموذج: {WHISPER_MODEL} على {WHISPER_DEVICE} ...")
        _model = WhisperModel(
            WHISPER_MODEL,
            device=WHISPER_DEVICE,
            compute_type=WHISPER_COMPUTE_TYPE,
        )
    return _model


def format_timestamp(seconds: float) -> str:
    seconds = max(0, int(seconds))
    h = seconds // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60
    if h:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


def transcribe_audio(audio_path: Path) -> dict[str, Any]:
    """يفرّغ ملف صوت ويرجع نصاً كاملاً + مقاطع مع أزمنة."""
    model = get_model()
    segments_iter, info = model.transcribe(
        str(audio_path),
        language=WHISPER_LANGUAGE,
        beam_size=5,
        vad_filter=True,
    )

    segments: list[dict[str, Any]] = []
    parts: list[str] = []
    for seg in segments_iter:
        text = (seg.text or "").strip()
        if not text:
            continue
        segments.append(
            {
                "start": seg.start,
                "end": seg.end,
                "start_hms": format_timestamp(seg.start),
                "end_hms": format_timestamp(seg.end),
                "text": text,
            }
        )
        parts.append(text)

    return {
        "language": getattr(info, "language", None),
        "duration": getattr(info, "duration", None),
        "full_text": "\n".join(parts).strip(),
        "segments": segments,
    }
