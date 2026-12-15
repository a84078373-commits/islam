# -*- coding: utf-8 -*-
"""تنسيق تفريغ المحاضرة كنص مقروء (فقرات) + Word/TXT مرتّب."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any


_AR_RE = re.compile(r"[\u0600-\u06FF]")
_LATIN_RE = re.compile(r"[A-Za-z]")


def is_mostly_arabic(text: str) -> bool:
    ar = len(_AR_RE.findall(text or ""))
    la = len(_LATIN_RE.findall(text or ""))
    return ar > la and ar >= 8


def clean_caption_line(text: str) -> str:
    t = (text or "").replace("\u200f", "").replace("\u200e", "")
    t = t.replace("\n", " ").strip()
    t = re.sub(r"\s+", " ", t)
    # إزالة تكرار كلمة متتالية شائع في ASR
    t = re.sub(r"\b(.{2,40}?)\s+\1\b", r"\1", t, flags=re.IGNORECASE)
    return t.strip(" -–—\t")


def _ends_sentence(text: str) -> bool:
    return bool(re.search(r"[.!?؟。…]$", text.strip()))


def segments_to_paragraphs(
    segments: list[dict[str, Any]],
    *,
    gap_break: float = 2.0,
    max_chars: int = 520,
) -> list[str]:
    """يدمج مقاطع الكابشنز/الويسبير إلى فقرات محاضرة مقروءة."""
    if not segments:
        return []

    paras: list[str] = []
    buf: list[str] = []
    buf_len = 0
    last_end: float | None = None
    last_speaker: str | None = None

    def flush() -> None:
        nonlocal buf, buf_len
        if not buf:
            return
        joined = " ".join(buf).strip()
        joined = re.sub(r"\s+([,.;:!?؟])", r"\1", joined)
        joined = re.sub(r"\s+", " ", joined).strip()
        if joined:
            paras.append(joined)
        buf = []
        buf_len = 0

    for seg in segments:
        raw = clean_caption_line(str(seg.get("text") or ""))
        if not raw:
            continue
        start = float(seg.get("start") or 0)
        end = float(seg.get("end") or start)
        speaker = seg.get("speaker")

        gap = (start - last_end) if last_end is not None else 0.0
        speaker_change = bool(speaker and last_speaker and speaker != last_speaker)

        if buf and (gap >= gap_break or speaker_change or buf_len >= max_chars):
            flush()

        piece = raw
        if speaker and (not buf or speaker_change):
            piece = f"【{speaker}】 {raw}" if is_mostly_arabic(raw) else f"[{speaker}] {raw}"

        if buf:
            prev = buf[-1]
            # لا تكرر مسافة إن بدأت المقطع بعلامة ترقيم
            if re.match(r"^[,.;:!?؟]", piece):
                buf[-1] = prev + piece
                buf_len += len(piece)
            else:
                # ربط عربي بدون مسافة زائدة أحياناً — نُبقي مسافة دائماً للأمان
                buf.append(piece)
                buf_len += len(piece) + 1
        else:
            buf.append(piece)
            buf_len = len(piece)

        if _ends_sentence(raw) and buf_len >= 180:
            flush()

        last_end = end
        if speaker:
            last_speaker = str(speaker)

    flush()
    return paras


def build_lecture(item: dict[str, Any]) -> dict[str, Any]:
    segs = item.get("segments") or []
    paragraphs = segments_to_paragraphs(segs)
    if not paragraphs:
        raw = (item.get("full_text") or "").strip()
        if raw:
            # قسّم أسطر الكابشنز القديمة إلى فقرات
            lines = [clean_caption_line(x) for x in raw.splitlines()]
            lines = [x for x in lines if x]
            fake = [{"start": i * 2.0, "end": i * 2.0 + 1.5, "text": t} for i, t in enumerate(lines)]
            paragraphs = segments_to_paragraphs(fake) or lines

    body = "\n\n".join(paragraphs).strip()
    arabic = is_mostly_arabic(body or item.get("summary") or item.get("title") or "")
    return {
        "title": (item.get("title") or "محاضرة").strip(),
        "sheikh": (item.get("sheikh") or "").strip(),
        "url": (item.get("url") or "").strip(),
        "language": item.get("language") or "",
        "method": item.get("method") or "",
        "mode": item.get("mode") or "",
        "summary": (item.get("summary") or "").strip(),
        "paragraphs": paragraphs,
        "body": body,
        "arabic": arabic,
        "note": (item.get("note") or "").strip(),
    }


def render_lecture_txt(lecture: dict[str, Any]) -> str:
    lines: list[str] = []
    title = lecture.get("title") or "محاضرة"
    lines.append("═" * 72)
    lines.append(title)
    lines.append("═" * 72)
    meta_bits = []
    if lecture.get("sheikh"):
        meta_bits.append(f"الشيخ / المحاضر: {lecture['sheikh']}")
    if lecture.get("language"):
        meta_bits.append(f"اللغة: {lecture['language']}")
    if lecture.get("method"):
        meta_bits.append(f"المصدر: {lecture['method']}")
    if lecture.get("url"):
        meta_bits.append(f"الرابط: {lecture['url']}")
    if meta_bits:
        lines.append("")
        lines.extend(meta_bits)
    if lecture.get("note"):
        lines.append(f"ملاحظة: {lecture['note']}")
    lines.append("")
    lines.append("─" * 72)
    lines.append("الملخص")
    lines.append("─" * 72)
    lines.append(lecture.get("summary") or "—")
    lines.append("")
    lines.append("─" * 72)
    lines.append("نص المحاضرة")
    lines.append("─" * 72)
    lines.append("")
    body = lecture.get("body") or ""
    if body:
        lines.append(body)
    else:
        lines.append("(لا يوجد نص)")
    lines.append("")
    lines.append("─" * 72)
    lines.append("نهاية التفريغ — NoorScribe")
    lines.append("─" * 72)
    text = "\n".join(lines)
    if lecture.get("arabic"):
        # علامة RTL للعرض في المفكرة
        text = "\ufeff\u202b" + text + "\u202c"
    return text


def export_lecture_docx(lecture: dict[str, Any], dest: Path) -> Path:
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Pt, RGBColor

    def set_rtl_paragraph(p, rtl: bool) -> None:
        pPr = p._p.get_or_add_pPr()
        if rtl:
            bidi = OxmlElement("w:bidi")
            bidi.set(qn("w:val"), "1")
            pPr.append(bidi)
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        else:
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT

    def add_styled_para(doc, text: str, *, bold: bool = False, size: int = 12, rtl: bool = False, space_after: int = 10):
        p = doc.add_paragraph()
        run = p.add_run(text)
        run.bold = bold
        run.font.size = Pt(size)
        run.font.name = "Arial"
        run._element.rPr.rFonts.set(qn("w:ascii"), "Arial")
        run._element.rPr.rFonts.set(qn("w:hAnsi"), "Arial")
        run._element.rPr.rFonts.set(qn("w:cs"), "Arial")
        p.paragraph_format.space_after = Pt(space_after)
        p.paragraph_format.line_spacing = 1.35
        set_rtl_paragraph(p, rtl)
        return p

    rtl = bool(lecture.get("arabic"))
    doc = Document()

    # عنوان
    h = doc.add_heading(lecture.get("title") or "محاضرة", level=0)
    for run in h.runs:
        run.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)
    set_rtl_paragraph(h, rtl)

    meta_lines = []
    if lecture.get("sheikh"):
        meta_lines.append(f"الشيخ / المحاضر: {lecture['sheikh']}")
    if lecture.get("language"):
        meta_lines.append(f"اللغة: {lecture['language']}")
    if lecture.get("method"):
        meta_lines.append(f"المصدر: {lecture['method']}")
    if lecture.get("url"):
        meta_lines.append(f"الرابط: {lecture['url']}")
    for line in meta_lines:
        add_styled_para(doc, line, size=10, rtl=rtl, space_after=4)

    if lecture.get("note"):
        add_styled_para(doc, f"ملاحظة: {lecture['note']}", size=10, rtl=rtl, space_after=8)

    sh = doc.add_heading("الملخص" if rtl else "Summary", level=1)
    set_rtl_paragraph(sh, rtl)
    add_styled_para(doc, lecture.get("summary") or "—", size=12, rtl=rtl, space_after=14)

    bh = doc.add_heading("نص المحاضرة" if rtl else "Lecture Transcript", level=1)
    set_rtl_paragraph(bh, rtl)

    paras = lecture.get("paragraphs") or []
    if not paras and lecture.get("body"):
        paras = [lecture["body"]]
    for para in paras:
        add_styled_para(doc, para, size=12, rtl=rtl, space_after=12)

    dest.parent.mkdir(parents=True, exist_ok=True)
    doc.save(dest)
    return dest
