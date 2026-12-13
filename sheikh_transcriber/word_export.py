# -*- coding: utf-8 -*-
"""تصدير التفريغ إلى ملف Word مرتّب + فهرس الشيخ."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

from youtube_collector import sanitize_name


def _set_run_font(run, size=12, bold=False, color=None):
    run.font.name = "Traditional Arabic"
    run._element.rPr.rFonts.set(qn("w:ascii"), "Traditional Arabic")
    run._element.rPr.rFonts.set(qn("w:hAnsi"), "Traditional Arabic")
    run._element.rPr.rFonts.set(qn("w:cs"), "Traditional Arabic")
    run.font.size = Pt(size)
    run.bold = bold
    if color:
        run.font.color.rgb = color
    rtl = OxmlElement("w:rtl")
    rtl.set(qn("w:val"), "1")
    run._element.rPr.append(rtl)


def _rtl_paragraph(p, align="right"):
    pPr = p._p.get_or_add_pPr()
    bidi = OxmlElement("w:bidi")
    bidi.set(qn("w:val"), "1")
    pPr.append(bidi)
    jc = OxmlElement("w:jc")
    jc.set(qn("w:val"), align)
    for child in list(pPr):
        if child.tag == qn("w:jc"):
            pPr.remove(child)
    pPr.append(jc)


def save_lecture_docx(
    sheikh_name: str,
    lecture_index: int,
    title: str,
    video_url: str,
    video_id: str,
    transcript: dict[str, Any],
    output_dir: Path,
) -> Path:
    """يحفظ تفريغ محاضرة واحدة في Word مرتب."""
    sheikh_dir = output_dir / sanitize_name(sheikh_name) / "lectures"
    sheikh_dir.mkdir(parents=True, exist_ok=True)

    safe_title = sanitize_name(title)
    filename = f"{lecture_index:04d}_{safe_title}.docx"
    path = sheikh_dir / filename

    doc = Document()
    # عنوان
    p = doc.add_paragraph()
    _rtl_paragraph(p, "center")
    r = p.add_run(f"تفريغ محاضرة — {sheikh_name}")
    _set_run_font(r, 18, True, RGBColor(0x0B, 0x3D, 0x2E))

    meta = [
        f"رقم المحاضرة في الفهرس: {lecture_index}",
        f"العنوان: {title}",
        f"الرابط: {video_url}",
        f"معرّف الفيديو: {video_id}",
        f"لغة التفريغ المكتشفة: {transcript.get('language') or '—'}",
        f"تاريخ التفريغ: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
    ]
    for line in meta:
        p = doc.add_paragraph()
        _rtl_paragraph(p)
        r = p.add_run(line)
        _set_run_font(r, 12, False)

    p = doc.add_paragraph()
    _rtl_paragraph(p)
    r = p.add_run("النص الكامل")
    _set_run_font(r, 14, True, RGBColor(0x1A, 0x5C, 0x45))

    full = transcript.get("full_text") or ""
    for para in full.split("\n"):
        if not para.strip():
            continue
        p = doc.add_paragraph()
        _rtl_paragraph(p)
        r = p.add_run(para.strip())
        _set_run_font(r, 12)

    segments = transcript.get("segments") or []
    if segments:
        doc.add_page_break()
        p = doc.add_paragraph()
        _rtl_paragraph(p)
        r = p.add_run("المقاطع مع التوقيت")
        _set_run_font(r, 14, True, RGBColor(0x1A, 0x5C, 0x45))

        for seg in segments:
            p = doc.add_paragraph()
            _rtl_paragraph(p)
            stamp = f"[{seg['start_hms']} → {seg['end_hms']}] "
            r1 = p.add_run(stamp)
            _set_run_font(r1, 11, True, RGBColor(0x33, 0x33, 0x33))
            r2 = p.add_run(seg["text"])
            _set_run_font(r2, 12)

    doc.save(path)

    # نسخة نصية أيضاً للبحث السريع
    txt_path = sheikh_dir / f"{lecture_index:04d}_{safe_title}.txt"
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(f"الشيخ/الداعية: {sheikh_name}\n")
        f.write(f"العنوان: {title}\n")
        f.write(f"الرابط: {video_url}\n\n")
        f.write(full)
        f.write("\n\n--- المقاطع ---\n")
        for seg in segments:
            f.write(f"[{seg['start_hms']} → {seg['end_hms']}] {seg['text']}\n")

    return path


def update_index_docx(
    sheikh_name: str,
    channel_url: str,
    lectures: list[dict[str, Any]],
    output_dir: Path,
) -> Path:
    """ينشئ/يحدّث فهرس Word لكل محاضرات الشيخ."""
    sheikh_dir = output_dir / sanitize_name(sheikh_name)
    sheikh_dir.mkdir(parents=True, exist_ok=True)
    path = sheikh_dir / f"00_فهرس_{sanitize_name(sheikh_name)}.docx"

    doc = Document()
    p = doc.add_paragraph()
    _rtl_paragraph(p, "center")
    r = p.add_run(f"فهرس محاضرات — {sheikh_name}")
    _set_run_font(r, 20, True, RGBColor(0x0B, 0x3D, 0x2E))

    for line in [
        f"رابط المصدر (قناة/قائمة): {channel_url}",
        f"عدد المحاضرات المفرّغة: {len(lectures)}",
        f"آخر تحديث: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        "ملاحظة: للاستخدام المرخّص فقط وفق سياسة المشروع.",
    ]:
        p = doc.add_paragraph()
        _rtl_paragraph(p)
        r = p.add_run(line)
        _set_run_font(r, 12)

    p = doc.add_paragraph()
    _rtl_paragraph(p)
    r = p.add_run("قائمة المحاضرات")
    _set_run_font(r, 14, True, RGBColor(0x1A, 0x5C, 0x45))

    for item in lectures:
        status = item.get("status", "")
        line = (
            f"{item['index']:04d}. {item['title']} | "
            f"الحالة: {status} | الملف: {item.get('docx', '—')}"
        )
        p = doc.add_paragraph()
        _rtl_paragraph(p)
        r = p.add_run(line)
        _set_run_font(r, 11)

    doc.save(path)
    return path
