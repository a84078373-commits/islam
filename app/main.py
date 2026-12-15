# -*- coding: utf-8 -*-
"""NoorScribe — واجهة بنمط TurboScribe: يوتيوب/ملف → Whisper → تفريغ + ملخص + تصدير."""
from __future__ import annotations

import io
import time
import zipfile
import threading
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, StreamingResponse

from app.bulk_import import MAX_BULK, parse_spreadsheet_bytes, search_sheikh_videos
from app.sheikhs_catalog import list_sheikhs, sheikh_count
from app.pipeline import (
    AUDIO_DIR,
    RESULTS_DIR,
    MODES,
    PipelineError,
    list_videos,
    new_job_id,
    process_one,
    process_uploaded_file,
    sanitize,
    save_result_files,
)

app = FastAPI(title="NoorScribe", version="1.0.0")

JOBS: dict[str, dict[str, Any]] = {}
JOBS_LOCK = threading.Lock()


PAGE = r"""
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>NoorScribe — Transcribe Audio & Video to Text</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=DM+Sans:ital,opsz,wght@0,9..40,400;0,9..40,500;0,9..40,600;0,9..40,700;1,9..40,400&family=IBM+Plex+Sans+Arabic:wght@400;500;600;700&display=swap" rel="stylesheet" />
  <style>
    :root {
      --bg: #f4f7fb;
      --surface: #ffffff;
      --ink: #0f172a;
      --muted: #64748b;
      --line: #e2e8f0;
      --blue: #2563eb;
      --blue-dark: #1d4ed8;
      --blue-soft: #eff6ff;
      --green: #059669;
      --danger: #dc2626;
      --shadow: 0 18px 50px rgba(15, 23, 42, .08);
      --radius: 16px;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100vh;
      font-family: "DM Sans", "IBM Plex Sans Arabic", system-ui, sans-serif;
      color: var(--ink);
      background:
        radial-gradient(ellipse 80% 50% at 50% -10%, #dbeafe 0%, transparent 55%),
        linear-gradient(180deg, #eef4ff 0%, var(--bg) 40%, #f8fafc 100%);
    }
    .top {
      max-width: 1080px;
      margin: 0 auto;
      padding: 22px 20px 0;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }
    .brand {
      display: flex;
      align-items: center;
      gap: 10px;
      font-weight: 700;
      font-size: 1.15rem;
      letter-spacing: -.02em;
    }
    .logo {
      width: 34px; height: 34px; border-radius: 10px;
      background: linear-gradient(135deg, #3b82f6, #1d4ed8);
      display: grid; place-items: center; color: #fff; font-size: .95rem;
      box-shadow: 0 8px 20px rgba(37,99,235,.35);
    }
    .hero {
      max-width: 920px;
      margin: 0 auto;
      padding: 48px 20px 28px;
      text-align: center;
    }
    .hero h1 {
      margin: 0 0 12px;
      font-size: clamp(2rem, 5vw, 3.1rem);
      line-height: 1.12;
      letter-spacing: -.035em;
    }
    .hero p {
      margin: 0 auto 28px;
      max-width: 560px;
      color: var(--muted);
      font-size: 1.08rem;
      line-height: 1.55;
    }
    .panel {
      max-width: 720px;
      margin: 0 auto 40px;
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: 22px;
      box-shadow: var(--shadow);
      padding: 22px;
    }
    .tabs {
      display: flex;
      gap: 8px;
      margin-bottom: 16px;
      background: #f1f5f9;
      padding: 5px;
      border-radius: 12px;
    }
    .tab {
      flex: 1;
      border: 0;
      background: transparent;
      padding: 10px 12px;
      border-radius: 9px;
      font-weight: 600;
      color: var(--muted);
      cursor: pointer;
      font-family: inherit;
    }
    .tab.active { background: #fff; color: var(--ink); box-shadow: 0 1px 3px rgba(0,0,0,.08); }
    .sheikh-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
      gap: 8px;
      max-height: 320px;
      overflow: auto;
      padding: 4px;
      margin-top: 8px;
      border: 1px solid var(--line);
      border-radius: 12px;
      background: #f8fafc;
    }
    .sheikh-chip {
      text-align: right;
      border: 1px solid var(--line);
      background: #fff;
      border-radius: 10px;
      padding: 10px 12px;
      cursor: pointer;
      font: inherit;
      color: var(--ink);
      transition: border-color .15s, box-shadow .15s, background .15s;
    }
    .sheikh-chip:hover { border-color: #93c5fd; background: var(--blue-soft); }
    .sheikh-chip.active {
      border-color: var(--blue);
      background: var(--blue-soft);
      box-shadow: 0 0 0 2px rgba(37,99,235,.15);
    }
    .sheikh-chip b { display: block; font-size: .92rem; }
    .sheikh-chip small { display: block; color: var(--muted); margin-top: 2px; font-size: .75rem; }
    label.field {
      display: block;
      font-size: .82rem;
      font-weight: 600;
      color: var(--muted);
      margin: 0 0 6px;
      text-transform: uppercase;
      letter-spacing: .04em;
    }
    input[type=url], input[type=text], select {
      width: 100%;
      border: 1px solid var(--line);
      border-radius: 12px;
      padding: 13px 14px;
      font-size: 1rem;
      font-family: inherit;
      background: #fff;
      color: var(--ink);
      outline: none;
    }
    input:focus, select:focus { border-color: #93c5fd; box-shadow: 0 0 0 4px rgba(37,99,235,.12); }
    .drop {
      border: 2px dashed #cbd5e1;
      border-radius: 16px;
      padding: 28px 16px;
      text-align: center;
      background: #f8fafc;
      color: var(--muted);
      cursor: pointer;
      transition: .15s ease;
    }
    .drop:hover, .drop.drag { border-color: var(--blue); background: var(--blue-soft); color: var(--blue); }
    .drop strong { display: block; color: var(--ink); margin-bottom: 4px; }
    .modes {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 8px;
      margin-top: 6px;
    }
    .mode {
      border: 1px solid var(--line);
      border-radius: 12px;
      padding: 12px 10px;
      text-align: center;
      cursor: pointer;
      background: #fff;
      user-select: none;
    }
    .mode b { display: block; font-size: .95rem; }
    .mode span { font-size: .75rem; color: var(--muted); }
    .mode.active {
      border-color: var(--blue);
      background: var(--blue-soft);
      box-shadow: inset 0 0 0 1px var(--blue);
    }
    .settings {
      margin-top: 14px;
      border: 1px solid var(--line);
      border-radius: 12px;
      overflow: hidden;
    }
    .settings summary {
      list-style: none;
      cursor: pointer;
      padding: 12px 14px;
      font-weight: 600;
      color: var(--ink);
      background: #f8fafc;
    }
    .settings summary::-webkit-details-marker { display: none; }
    .settings-body { padding: 12px 14px 16px; display: grid; gap: 12px; }
    .check {
      display: flex; align-items: flex-start; gap: 10px;
      font-size: .95rem; color: var(--ink);
    }
    .check input { margin-top: 3px; }
    .check small { display: block; color: var(--muted); margin-top: 2px; }
    .btn {
      width: 100%;
      margin-top: 16px;
      border: 0;
      border-radius: 12px;
      padding: 14px 18px;
      font-size: 1.02rem;
      font-weight: 700;
      font-family: inherit;
      color: #fff;
      background: linear-gradient(180deg, #3b82f6, var(--blue));
      box-shadow: 0 10px 24px rgba(37,99,235,.28);
      cursor: pointer;
    }
    .btn:hover { background: linear-gradient(180deg, #2563eb, var(--blue-dark)); }
    .btn:disabled { opacity: .55; cursor: wait; }
    .features {
      max-width: 980px;
      margin: 10px auto 60px;
      padding: 0 20px;
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
      gap: 14px;
    }
    .feat {
      background: rgba(255,255,255,.72);
      border: 1px solid var(--line);
      border-radius: 14px;
      padding: 16px;
    }
    .feat h3 { margin: 0 0 6px; font-size: .98rem; }
    .feat p { margin: 0; color: var(--muted); font-size: .9rem; line-height: 1.45; }
    .result {
      max-width: 920px;
      margin: 0 auto 50px;
      padding: 0 20px;
      display: none;
    }
    .result.show { display: block; }
    .status-card, .out-card {
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: 18px;
      box-shadow: var(--shadow);
      padding: 18px 20px;
      margin-bottom: 14px;
    }
    .pill {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 4px 10px;
      border-radius: 999px;
      font-size: .8rem;
      font-weight: 600;
      background: var(--blue-soft);
      color: var(--blue);
    }
    .pill.ok { background: #ecfdf5; color: var(--green); }
    .pill.err { background: #fef2f2; color: var(--danger); }
    .meta { color: var(--muted); font-size: .9rem; margin-top: 8px; }
    .summary {
      background: #f8fafc;
      border: 1px solid var(--line);
      border-radius: 12px;
      padding: 14px;
      line-height: 1.65;
      white-space: pre-wrap;
    }
    .transcript {
      max-height: 420px;
      overflow: auto;
      line-height: 1.7;
      white-space: pre-wrap;
      font-size: .98rem;
      border: 1px solid var(--line);
      border-radius: 12px;
      padding: 14px;
      background: #fff;
    }
    .seg { padding: 6px 0; border-bottom: 1px solid #f1f5f9; }
    .seg time { color: var(--blue); font-size: .8rem; font-weight: 600; margin-inline-end: 8px; }
    .exports { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
    .exports a, .exports button {
      border: 1px solid var(--line);
      background: #fff;
      border-radius: 10px;
      padding: 8px 12px;
      font-weight: 600;
      font-size: .88rem;
      color: var(--ink);
      text-decoration: none;
      cursor: pointer;
      font-family: inherit;
    }
    .exports a:hover, .exports button:hover { border-color: #93c5fd; background: var(--blue-soft); }
    .hidden { display: none !important; }
    .ar { font-family: "IBM Plex Sans Arabic", "DM Sans", sans-serif; }
    footer {
      text-align: center;
      color: var(--muted);
      font-size: .85rem;
      padding: 20px;
      border-top: 1px solid var(--line);
      background: rgba(255,255,255,.5);
    }
    @media (max-width: 640px) {
      .modes { grid-template-columns: 1fr; }
      .hero { padding-top: 28px; }
    }
  </style>
</head>
<body>
  <div class="top">
    <div class="brand"><div class="logo">N</div> NoorScribe</div>
    <div class="pill">Powered by Whisper</div>
  </div>

  <section class="hero">
    <h1>Unlimited audio &amp; video transcription</h1>
    <p class="ar">رابط واحد، ملف Excel بألف رابط، أو اسم شيخ — تفريغ منسّق كمحاضرة مع Word وملخص.</p>
  </section>

  <section class="panel" id="panel">
    <div class="tabs">
      <button class="tab active" type="button" data-tab="youtube">YouTube</button>
      <button class="tab" type="button" data-tab="file">Upload File</button>
      <button class="tab" type="button" data-tab="excel">Excel / Bulk</button>
      <button class="tab" type="button" data-tab="sheikh">Sheikh Search</button>
    </div>

    <form id="form">
      <div id="youtubeBox">
        <label class="field">YouTube URL</label>
        <input type="url" id="url" name="url" placeholder="https://www.youtube.com/watch?v=..." />
      </div>

      <div id="fileBox" class="hidden">
        <label class="field">Audio / Video File</label>
        <div class="drop" id="drop">
          <strong>Drag &amp; Drop MP3, MP4, M4A, WAV…</strong>
          or click to browse
          <input type="file" id="audio" accept="audio/*,video/*" class="hidden" />
        </div>
        <div class="meta" id="fileName"></div>
      </div>

      <div id="excelBox" class="hidden">
        <label class="field">Excel / CSV فيه روابط يوتيوب (حتى 1000)</label>
        <div class="drop" id="excelDrop">
          <strong>Drag &amp; Drop .xlsx / .csv</strong>
          أعمدة مقترحة: url | title | sheikh
          <input type="file" id="excel" accept=".xlsx,.xls,.csv,.txt" class="hidden" />
        </div>
        <div class="meta" id="excelName"></div>
        <label class="check" style="margin-top:10px">
          <input type="checkbox" id="captionsOnly" checked />
          <span><b>Captions-first (موصى به للكمية)</b><small>أسرع وأقل حظراً من يوتيوب — يسحب الكابشنز ثم ينسّقها كمحاضرة.</small></span>
        </label>
      </div>

      <div id="sheikhBox" class="hidden">
        <label class="field">اختر من قائمة الـ <span id="sheikhCount">33</span> داعية</label>
        <div class="meta" style="margin-bottom:6px">اضغط الشيخ → يبحث محاضرات + مناظرات + كل الأسماء البديلة</div>
        <div class="sheikh-grid" id="sheikhGrid"></div>
        <input type="hidden" id="sheikhId" value="" />
        <div style="margin-top:12px">
          <label class="field">أو اكتب اسماً يدوياً</label>
          <input type="text" id="sheikhName" placeholder="مثال: ذاكر نايك / Zakir Naik" />
        </div>
        <div style="margin-top:12px">
          <label class="field">كلمات بحث إضافية (اختياري)</label>
          <input type="text" id="sheikhExtra" placeholder="Q&A | Christianity | إلحاد" />
        </div>
        <div style="margin-top:12px">
          <label class="field">أقصى عدد فيديوهات (بعد إزالة التكرار)</label>
          <input type="number" id="sheikhMax" min="1" max="1000" value="150" />
        </div>
        <label class="check" style="margin-top:10px">
          <input type="checkbox" id="sheikhDeep" checked />
          <span><b>بحث عميق</b><small>محاضرات + مناظرات + كل الأسماء الإنجليزية/العربية البديلة.</small></span>
        </label>
        <label class="check" style="margin-top:10px">
          <input type="checkbox" id="sheikhCaptionsOnly" checked />
          <span><b>Captions-first</b><small>استخراج من كابشنز يوتيوب ثم تنسيق محاضرة.</small></span>
        </label>
      </div>

      <div style="margin-top:14px">
        <label class="field">Title / Label (optional)</label>
        <input type="text" id="title" name="title" placeholder="Lecture name / اسم المحاضرة" />
      </div>

      <div style="margin-top:14px">
        <label class="field">Transcription Mode</label>
        <div class="modes" id="modes">
          <div class="mode" data-mode="cheetah"><b>Cheetah</b><span>Fastest</span></div>
          <div class="mode" data-mode="dolphin"><b>Dolphin</b><span>Balanced</span></div>
          <div class="mode active" data-mode="whale"><b>Whale</b><span>Most Accurate</span></div>
        </div>
        <input type="hidden" id="mode" value="whale" />
      </div>

      <details class="settings">
        <summary>Speaker Recognition &amp; More Settings</summary>
        <div class="settings-body">
          <div>
            <label class="field">Audio Language</label>
            <select id="language">
              <option value="auto">Auto detect</option>
              <option value="ar">Arabic</option>
              <option value="en">English</option>
              <option value="ur">Urdu</option>
              <option value="hi">Hindi</option>
              <option value="fr">French</option>
              <option value="tr">Turkish</option>
              <option value="id">Indonesian</option>
              <option value="ms">Malay</option>
            </select>
          </div>
          <label class="check">
            <input type="checkbox" id="speakers" />
            <span><b>Recognize Speakers</b><small>Labels sections by speaker (gap-based heuristic).</small></span>
          </label>
          <label class="check">
            <input type="checkbox" id="toEnglish" />
            <span><b>Transcribe to English</b><small>Translate speech directly to English (Whisper translate).</small></span>
          </label>
        </div>
      </details>

      <button class="btn" id="go" type="submit">Transcribe</button>
    </form>
  </section>

  <section class="result" id="result">
    <div class="status-card">
      <span class="pill" id="statusPill">Queued</span>
      <div class="meta" id="statusMsg">Waiting…</div>
    </div>
    <div class="out-card hidden" id="outCard">
      <h2 id="outTitle" style="margin:0 0 8px;font-size:1.2rem"></h2>
      <div class="meta" id="outMeta"></div>
      <h3 style="margin:16px 0 8px;font-size:.95rem">Summary</h3>
      <div class="summary ar" id="summary"></div>
      <h3 style="margin:16px 0 8px;font-size:.95rem">Transcript</h3>
      <div class="transcript ar" id="transcript"></div>
      <div class="exports" id="exports"></div>
    </div>
  </section>

  <section class="features">
    <div class="feat"><h3>Powered by Whisper</h3><p>Same engine family as TurboScribe: Cheetah / Dolphin / Whale modes.</p></div>
    <div class="feat"><h3>Excel Bulk</h3><p>ارفع جدول بروابط يوتيوب (حتى 1000) واستخرجها دفعة واحدة.</p></div>
    <div class="feat"><h3>Sheikh Search</h3><p>اكتب اسم الشيخ — يبحث يوتيوب ويفرّغ المحاضرات.</p></div>
    <div class="feat"><h3>Lecture Export</h3><p>Word و TXT منسّقان كمحاضرة فقرات + ملخص + SRT/VTT.</p></div>
  </section>

  <footer>NoorScribe · local TurboScribe-style stack · Whisper via faster-whisper</footer>

  <script>
    const $ = (id) => document.getElementById(id);
    let activeTab = 'youtube';
    let pollTimer = null;
    function escapeHtml(s) {
      return String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    }

    document.querySelectorAll('.tab').forEach(btn => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('.tab').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        activeTab = btn.dataset.tab;
        $('youtubeBox').classList.toggle('hidden', activeTab !== 'youtube');
        $('fileBox').classList.toggle('hidden', activeTab !== 'file');
        $('excelBox').classList.toggle('hidden', activeTab !== 'excel');
        $('sheikhBox').classList.toggle('hidden', activeTab !== 'sheikh');
      });
    });

    document.querySelectorAll('.mode').forEach(el => {
      el.addEventListener('click', () => {
        document.querySelectorAll('.mode').forEach(m => m.classList.remove('active'));
        el.classList.add('active');
        $('mode').value = el.dataset.mode;
      });
    });

    const drop = $('drop');
    const fileInput = $('audio');
    drop.addEventListener('click', () => fileInput.click());
    drop.addEventListener('dragover', e => { e.preventDefault(); drop.classList.add('drag'); });
    drop.addEventListener('dragleave', () => drop.classList.remove('drag'));
    drop.addEventListener('drop', e => {
      e.preventDefault();
      drop.classList.remove('drag');
      if (e.dataTransfer.files?.[0]) {
        fileInput.files = e.dataTransfer.files;
        $('fileName').textContent = e.dataTransfer.files[0].name;
      }
    });
    fileInput.addEventListener('change', () => {
      $('fileName').textContent = fileInput.files?.[0]?.name || '';
    });

    async function loadSheikhs() {
      try {
        const res = await fetch('/api/sheikhs');
        const data = await res.json();
        const list = data.sheikhs || [];
        $('sheikhCount').textContent = data.count || list.length;
        $('sheikhGrid').innerHTML = list.map(s => `
          <button type="button" class="sheikh-chip" data-id="${escapeHtml(s.id)}" data-ar="${escapeHtml(s.ar)}" data-en="${escapeHtml(s.en)}">
            <b>${escapeHtml(s.ar)}</b>
            <small>${escapeHtml(s.en)}</small>
            <small>${escapeHtml(s.focus || '')}</small>
          </button>
        `).join('');
        document.querySelectorAll('.sheikh-chip').forEach(btn => {
          btn.addEventListener('click', () => {
            document.querySelectorAll('.sheikh-chip').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            $('sheikhId').value = btn.dataset.id || '';
            $('sheikhName').value = `${btn.dataset.ar} / ${btn.dataset.en}`;
            $('title').value = btn.dataset.ar || '';
          });
        });
      } catch (e) {
        $('sheikhGrid').innerHTML = '<div class="meta">تعذر تحميل قائمة الشيوخ</div>';
      }
    }
    loadSheikhs();

    const excelDrop = $('excelDrop');
    const excelInput = $('excel');
    excelDrop.addEventListener('click', () => excelInput.click());
    excelDrop.addEventListener('dragover', e => { e.preventDefault(); excelDrop.classList.add('drag'); });
    excelDrop.addEventListener('dragleave', () => excelDrop.classList.remove('drag'));
    excelDrop.addEventListener('drop', e => {
      e.preventDefault();
      excelDrop.classList.remove('drag');
      if (e.dataTransfer.files?.[0]) {
        excelInput.files = e.dataTransfer.files;
        $('excelName').textContent = e.dataTransfer.files[0].name;
      }
    });
    excelInput.addEventListener('change', () => {
      $('excelName').textContent = excelInput.files?.[0]?.name || '';
    });

    function fmtTime(sec) {
      const s = Math.max(0, Number(sec) || 0);
      const m = Math.floor(s / 60);
      const r = Math.floor(s % 60);
      return `${String(m).padStart(2,'0')}:${String(r).padStart(2,'0')}`;
    }

    function renderJob(job) {
      $('result').classList.add('show');
      const pill = $('statusPill');
      const msg = $('statusMsg');
      pill.textContent = job.status;
      pill.className = 'pill' + (job.status === 'done' ? ' ok' : job.status === 'failed' ? ' err' : '');
      msg.textContent = job.message || '';

      const item = (job.items || []).find(x => x.status === 'done') || (job.items || [])[0];
      if (!item) {
        $('outCard').classList.add('hidden');
        return;
      }
      // مهمة فشلت أو العنصر فشل: أظهر السبب بوضوح
      if (item.status !== 'done') {
        $('outCard').classList.remove('hidden');
        $('outTitle').textContent = item.title || 'Transcription failed';
        $('outMeta').textContent = '';
        $('summary').textContent = item.error || job.message || 'Failed to get audio/transcript from YouTube.';
        $('transcript').textContent =
          'لا يوجد نص للتحميل لأن التفريغ لم يكتمل.\n\n' +
          'السبب الشائع: يوتيوب يطلب تسجيل دخول (bot check).\n' +
          'الحلول:\n' +
          '1) استخدم تبويب Upload File وارفع الصوت/الفيديو مباشرة.\n' +
          '2) أغلق Chrome بالكامل ثم أعد Transcribe (كوكيز المتصفح).\n' +
          '3) صدّر cookies.txt من المتصفح وضبط YOUTUBE_COOKIES_FILE.\n\n' +
          (item.error || '');
        $('exports').innerHTML = '';
        pill.textContent = 'failed';
        pill.className = 'pill err';
        msg.textContent = item.error || job.message || 'Failed';
        return;
      }
      $('outCard').classList.remove('hidden');
      const doneCount = (job.items || []).filter(x => x.status === 'done').length;
      const totalCount = (job.items || []).length;
      $('outTitle').textContent = item.title || 'Transcript';
      const note = item.note ? ` · ${item.note}` : '';
      const bulkMeta = totalCount > 1 ? ` · Batch ${doneCount}/${totalCount}` : '';
      $('outMeta').textContent = `Language: ${item.language || '—'} · Mode: ${item.mode || '—'} · Method: ${item.method || 'upload'}${note}${bulkMeta}`;
      $('summary').textContent = item.summary || '';
      const paras = item.paragraphs || [];
      if (paras.length) {
        $('transcript').innerHTML = paras.map(p =>
          `<p style="margin:0 0 14px;line-height:1.75">${escapeHtml(p)}</p>`
        ).join('');
      } else {
        const segs = item.segments || [];
        if (segs.length) {
          $('transcript').innerHTML = segs.map(s => {
            const sp = s.speaker ? `<b>${s.speaker}</b> ` : '';
            return `<div class="seg"><time>${fmtTime(s.start)}</time>${sp}${escapeHtml(s.text)}</div>`;
          }).join('');
        } else {
          $('transcript').textContent = item.full_text || '';
        }
      }
      const ex = item.exports || {};
      const jobId = job.job_id;
      const itemId = encodeURIComponent(item.id || '');
      const links = ['txt','docx','srt','vtt'].filter(k => ex[k]).map(k =>
        `<a href="/api/download/${jobId}/${k}?item_id=${itemId}" download>Download ${k.toUpperCase()}</a>`
      );
      if (totalCount > 1 && doneCount > 0) {
        links.unshift(`<a href="/api/jobs/${jobId}/zip" download>Download ZIP (all)</a>`);
        const list = (job.items || []).filter(x => x.status === 'done').slice(0, 40).map((x, i) =>
          `<button type="button" class="pickItem" data-id="${escapeHtml(x.id)}" style="margin:2px">${i+1}. ${escapeHtml((x.title||x.id||'').slice(0,42))}</button>`
        ).join(' ');
        links.push(`<div style="flex-basis:100%;margin-top:8px" class="meta">اختر محاضرة: ${list}</div>`);
      }
      if (!links.length && item.full_text) {
        links.push(`<button type="button" id="dlTxtBtn">Download TXT</button>`);
      }
      links.push(`<button type="button" id="copyBtn">Copy transcript</button>`);
      $('exports').innerHTML = links.join('');
      document.querySelectorAll('.pickItem').forEach(btn => {
        btn.onclick = () => {
          const found = (job.items || []).find(x => x.id === btn.dataset.id);
          if (found) {
            const fake = Object.assign({}, job, { items: [found, ...(job.items||[])] });
            // أظهر العنصر المختار أولاً
            const ordered = [found].concat((job.items || []).filter(x => x.id !== found.id));
            renderJob(Object.assign({}, job, { items: ordered }));
          }
        };
      });
      const copyBtn = $('copyBtn');
      if (copyBtn) copyBtn.onclick = async () => {
        await navigator.clipboard.writeText(item.full_text || '');
        copyBtn.textContent = 'Copied';
      };
      const dlTxtBtn = $('dlTxtBtn');
      if (dlTxtBtn) dlTxtBtn.onclick = () => {
        const blob = new Blob([item.full_text || ''], { type: 'text/plain;charset=utf-8' });
        const a = document.createElement('a');
        a.href = URL.createObjectURL(blob);
        a.download = (item.title || 'transcript') + '.txt';
        a.click();
        URL.revokeObjectURL(a.href);
      };
    }

    async function poll(jobId) {
      const res = await fetch(`/api/jobs/${jobId}`);
      const job = await res.json();
      renderJob(job);
      if (job.status === 'done' || job.status === 'failed') {
        $('go').disabled = false;
        clearInterval(pollTimer);
        pollTimer = null;
      }
    }

    $('form').addEventListener('submit', async (e) => {
      e.preventDefault();
      $('go').disabled = true;
      if (pollTimer) clearInterval(pollTimer);

      const fd = new FormData();
      fd.append('title', $('title').value || 'Untitled');
      fd.append('mode', $('mode').value);
      fd.append('language', $('language').value);
      fd.append('speakers', $('speakers').checked ? '1' : '0');
      fd.append('task', $('toEnglish').checked ? 'translate' : 'transcribe');

      let endpoint = '/api/transcribe';
      if (activeTab === 'youtube') {
        const url = $('url').value.trim();
        if (!url) { alert('Please paste a YouTube URL'); $('go').disabled = false; return; }
        fd.append('url', url);
        fd.append('max_videos', '1');
        fd.append('captions_only', '1');
      } else if (activeTab === 'excel') {
        if (!excelInput.files?.[0]) { alert('ارفع ملف Excel/CSV'); $('go').disabled = false; return; }
        fd.append('sheet', excelInput.files[0]);
        fd.append('captions_only', $('captionsOnly').checked ? '1' : '0');
        endpoint = '/api/transcribe-bulk';
      } else if (activeTab === 'sheikh') {
        const name = $('sheikhName').value.trim();
        const sid = $('sheikhId').value.trim();
        if (!name && !sid) { alert('اختر شيخاً من القائمة أو اكتب الاسم'); $('go').disabled = false; return; }
        fd.append('sheikh', name || sid);
        fd.append('sheikh_id', sid);
        fd.append('extra_query', $('sheikhExtra').value || '');
        fd.append('max_videos', $('sheikhMax').value || '150');
        fd.append('deep', $('sheikhDeep').checked ? '1' : '0');
        fd.append('captions_only', $('sheikhCaptionsOnly').checked ? '1' : '0');
        endpoint = '/api/transcribe-sheikh';
      } else {
        if (!fileInput.files?.[0]) { alert('Please choose a file'); $('go').disabled = false; return; }
        fd.append('audio', fileInput.files[0]);
        endpoint = '/api/transcribe-file';
      }

      try {
        const res = await fetch(endpoint, { method: 'POST', body: fd });
        const job = await res.json();
        if (!res.ok) throw new Error(job.error || 'Failed');
        renderJob(job);
        pollTimer = setInterval(() => poll(job.job_id), 1500);
      } catch (err) {
        alert(err.message || String(err));
        $('go').disabled = false;
      }
    });
  </script>
</body>
</html>
"""


def _run_video_batch(
    job_id: str,
    videos: list[dict[str, Any]],
    label: str,
    mode: str,
    language: str | None,
    task: str,
    speakers: bool,
    captions_only: bool = True,
    pause_s: float = 1.2,
) -> None:
    with JOBS_LOCK:
        JOBS[job_id]["status"] = "running"
        JOBS[job_id]["items"] = [
            {
                "id": v["id"],
                "title": v.get("title") or v["id"],
                "url": v.get("url") or "",
                "sheikh": v.get("sheikh") or label,
                "status": "queued",
                "summary": "",
                "full_text": "",
                "segments": [],
                "paragraphs": [],
                "error": "",
            }
            for v in videos
        ]
        JOBS[job_id]["message"] = f"Queued {len(videos)} lecture(s)"

    results: list[dict[str, Any]] = []
    for i, video in enumerate(videos):
        with JOBS_LOCK:
            JOBS[job_id]["message"] = f"[{i+1}/{len(videos)}] {str(video.get('title') or video['id'])[:70]}"
            JOBS[job_id]["items"][i]["status"] = "processing"
        item = process_one(
            video,
            sheikh=str(video.get("sheikh") or label or ""),
            mode=mode,
            language=language,
            task=task,
            speakers=speakers,
            captions_only=captions_only,
        )
        if item.get("status") == "done":
            item["exports"] = save_result_files(job_id, item)
        results.append(item)
        with JOBS_LOCK:
            JOBS[job_id]["items"][i] = item
            done_n = sum(1 for r in results if r.get("status") == "done")
            fail_n = sum(1 for r in results if r.get("status") == "failed")
            JOBS[job_id]["message"] = f"Progress {i+1}/{len(videos)} · ok={done_n} · fail={fail_n}"
        if i + 1 < len(videos) and pause_s > 0:
            time.sleep(pause_s)

    ok = any(r.get("status") == "done" for r in results)
    with JOBS_LOCK:
        JOBS[job_id]["items"] = results
        if ok:
            JOBS[job_id]["status"] = "done"
            done_n = sum(1 for r in results if r.get("status") == "done")
            fail_n = sum(1 for r in results if r.get("status") == "failed")
            JOBS[job_id]["message"] = f"Done · {done_n} ok · {fail_n} failed · lecture-formatted"
        else:
            err = next((r.get("error") for r in results if r.get("error")), "Transcription failed")
            JOBS[job_id]["status"] = "failed"
            JOBS[job_id]["message"] = err


def _run_youtube_job(
    job_id: str,
    title: str,
    url: str,
    max_videos: int,
    mode: str,
    language: str | None,
    task: str,
    speakers: bool,
    captions_only: bool = True,
) -> None:
    with JOBS_LOCK:
        JOBS[job_id]["status"] = "running"
        JOBS[job_id]["message"] = "Reading YouTube link…"
    try:
        videos = list_videos(url, max_videos=max_videos)
        for v in videos:
            v["sheikh"] = title
        _run_video_batch(
            job_id,
            videos,
            title,
            mode,
            language,
            task,
            speakers,
            captions_only=captions_only,
            pause_s=0.5,
        )
    except PipelineError as e:
        with JOBS_LOCK:
            JOBS[job_id]["status"] = "failed"
            JOBS[job_id]["message"] = str(e)
    except Exception as e:
        with JOBS_LOCK:
            JOBS[job_id]["status"] = "failed"
            JOBS[job_id]["message"] = str(e)


def _run_file_job(
    job_id: str,
    title: str,
    path: Path,
    filename: str,
    mode: str,
    language: str | None,
    task: str,
    speakers: bool,
) -> None:
    with JOBS_LOCK:
        JOBS[job_id]["status"] = "running"
        JOBS[job_id]["message"] = f"Transcribing file · mode={mode}"
        JOBS[job_id]["items"] = [
            {
                "id": path.stem,
                "title": title or filename,
                "url": "",
                "status": "processing",
                "summary": "",
                "full_text": "",
                "segments": [],
                "error": "",
            }
        ]
    item = process_uploaded_file(
        path,
        title or filename,
        sheikh=title,
        mode=mode,
        language=language,
        task=task,
        speakers=speakers,
    )
    if item.get("status") == "done":
        item["exports"] = save_result_files(job_id, item)
    with JOBS_LOCK:
        JOBS[job_id]["items"] = [item]
        JOBS[job_id]["status"] = "done" if item["status"] == "done" else "failed"
        JOBS[job_id]["message"] = "Done" if item["status"] == "done" else (item.get("error") or "Failed")


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return PAGE


@app.get("/health")
def health() -> JSONResponse:
    return JSONResponse(
        {
            "status": "ok",
            "service": "noorscribe",
            "version": "1.0.0",
            "modes": {k: v["model"] for k, v in MODES.items()},
        }
    )


def _parse_flags(
    mode: str,
    language: str,
    speakers: str,
    task: str,
) -> tuple[str, str | None, bool, str]:
    mode = (mode or "whale").lower()
    if mode not in MODES:
        mode = "whale"
    lang = None if not language or language == "auto" else language
    sp = speakers in ("1", "true", "on", "yes")
    task = task if task in ("transcribe", "translate") else "transcribe"
    return mode, lang, sp, task


@app.post("/api/transcribe")
def start_transcribe(
    url: str = Form(...),
    title: str = Form("Untitled"),
    max_videos: int = Form(1),
    mode: str = Form("whale"),
    language: str = Form("auto"),
    speakers: str = Form("0"),
    task: str = Form("transcribe"),
    captions_only: str = Form("1"),
) -> JSONResponse:
    url = url.strip()
    title = (title or "Untitled").strip()
    if not url:
        return JSONResponse({"error": "YouTube URL required"}, status_code=400)
    if "youtu" not in url.lower():
        return JSONResponse({"error": "Please enter a YouTube URL"}, status_code=400)

    mode, lang, sp, task_v = _parse_flags(mode, language, speakers, task)
    max_videos = max(1, min(int(max_videos or 1), 50))
    caps = captions_only in ("1", "true", "on", "yes")
    job_id = new_job_id()
    job = {
        "job_id": job_id,
        "status": "queued",
        "message": "Queued",
        "title": title,
        "url": url,
        "mode": mode,
        "items": [],
    }
    with JOBS_LOCK:
        JOBS[job_id] = job
    threading.Thread(
        target=_run_youtube_job,
        args=(job_id, title, url, max_videos, mode, lang, task_v, sp, caps),
        daemon=True,
    ).start()
    return JSONResponse(job)


@app.post("/api/transcribe-bulk")
async def start_transcribe_bulk(
    sheet: UploadFile = File(...),
    title: str = Form("Bulk"),
    mode: str = Form("whale"),
    language: str = Form("auto"),
    speakers: str = Form("0"),
    task: str = Form("transcribe"),
    captions_only: str = Form("1"),
) -> JSONResponse:
    if not sheet.filename:
        return JSONResponse({"error": "No spreadsheet uploaded"}, status_code=400)
    mode, lang, sp, task_v = _parse_flags(mode, language, speakers, task)
    caps = captions_only in ("1", "true", "on", "yes")
    data = await sheet.read()
    try:
        videos = parse_spreadsheet_bytes(data, filename=sheet.filename or "", limit=MAX_BULK, sheikh=title)
    except Exception as e:
        return JSONResponse({"error": f"تعذر قراءة الملف: {e}"}, status_code=400)
    if not videos:
        return JSONResponse({"error": "لم يُعثر على روابط يوتيوب في الملف"}, status_code=400)

    job_id = new_job_id()
    job = {
        "job_id": job_id,
        "status": "queued",
        "message": f"Bulk {len(videos)} URLs",
        "title": title,
        "mode": mode,
        "items": [],
        "kind": "bulk",
    }
    with JOBS_LOCK:
        JOBS[job_id] = job
    threading.Thread(
        target=_run_video_batch,
        args=(job_id, videos, title, mode, lang, task_v, sp, caps, 1.2),
        daemon=True,
    ).start()
    return JSONResponse(job)


@app.get("/api/sheikhs")
def api_sheikhs() -> JSONResponse:
    return JSONResponse({"count": sheikh_count(), "sheikhs": list_sheikhs()})


@app.post("/api/transcribe-sheikh")
def start_transcribe_sheikh(
    sheikh: str = Form(...),
    sheikh_id: str = Form(""),
    extra_query: str = Form(""),
    max_videos: int = Form(150),
    deep: str = Form("1"),
    title: str = Form(""),
    mode: str = Form("whale"),
    language: str = Form("auto"),
    speakers: str = Form("0"),
    task: str = Form("transcribe"),
    captions_only: str = Form("1"),
) -> JSONResponse:
    sheikh = (sheikh or "").strip()
    sheikh_id = (sheikh_id or "").strip()
    if not sheikh and not sheikh_id:
        return JSONResponse({"error": "اسم الشيخ مطلوب"}, status_code=400)
    mode, lang, sp, task_v = _parse_flags(mode, language, speakers, task)
    caps = captions_only in ("1", "true", "on", "yes")
    deep_v = deep in ("1", "true", "on", "yes")
    max_videos = max(1, min(int(max_videos or 150), MAX_BULK))
    label = (title or sheikh or sheikh_id).strip()
    job_id = new_job_id()
    job = {
        "job_id": job_id,
        "status": "queued",
        "message": f"Deep search for {label}…" if deep_v else f"Searching {label}…",
        "title": label,
        "mode": mode,
        "items": [],
        "kind": "sheikh",
        "sheikh_id": sheikh_id,
    }
    with JOBS_LOCK:
        JOBS[job_id] = job

    def _work() -> None:
        try:
            with JOBS_LOCK:
                JOBS[job_id]["status"] = "running"
                JOBS[job_id]["message"] = (
                    f"بحث عميق: محاضرات + مناظرات + أسماء بديلة — {label}"
                    if deep_v
                    else f"Searching: {label}"
                )
            videos = search_sheikh_videos(
                sheikh or label,
                max_videos=max_videos,
                extra_query=extra_query or "",
                sheikh_id=sheikh_id,
                deep=deep_v,
                per_query=25,
            )
            with JOBS_LOCK:
                JOBS[job_id]["message"] = f"وُجد {len(videos)} فيديو — بدء التفريغ…"
            _run_video_batch(
                job_id,
                videos,
                label,
                mode,
                lang,
                task_v,
                sp,
                captions_only=caps,
                pause_s=1.2,
            )
        except Exception as e:
            with JOBS_LOCK:
                JOBS[job_id]["status"] = "failed"
                JOBS[job_id]["message"] = str(e)

    threading.Thread(target=_work, daemon=True).start()
    return JSONResponse(job)


@app.post("/api/transcribe-file")
async def start_transcribe_file(
    audio: UploadFile = File(...),
    title: str = Form("Untitled"),
    mode: str = Form("whale"),
    language: str = Form("auto"),
    speakers: str = Form("0"),
    task: str = Form("transcribe"),
) -> JSONResponse:
    if not audio.filename:
        return JSONResponse({"error": "No file selected"}, status_code=400)

    mode, lang, sp, task_v = _parse_flags(mode, language, speakers, task)
    job_id = new_job_id()
    dest_dir = AUDIO_DIR / "uploads" / job_id
    dest_dir.mkdir(parents=True, exist_ok=True)
    safe_name = sanitize(audio.filename)
    dest = dest_dir / safe_name
    dest.write_bytes(await audio.read())

    job = {
        "job_id": job_id,
        "status": "queued",
        "message": "File uploaded",
        "title": title,
        "mode": mode,
        "items": [],
    }
    with JOBS_LOCK:
        JOBS[job_id] = job
    threading.Thread(
        target=_run_file_job,
        args=(job_id, title, dest, safe_name, mode, lang, task_v, sp),
        daemon=True,
    ).start()
    return JSONResponse(job)


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str) -> JSONResponse:
    with JOBS_LOCK:
        job = JOBS.get(job_id)
    if not job:
        return JSONResponse({"error": "Job not found"}, status_code=404)
    return JSONResponse(job)


@app.get("/api/download/{job_id}/{fmt}")
def download_export(job_id: str, fmt: str, item_id: str = "") -> FileResponse:
    with JOBS_LOCK:
        job = JOBS.get(job_id)
    if not job:
        return JSONResponse({"error": "Job not found"}, status_code=404)  # type: ignore
    items = [x for x in (job.get("items") or []) if x.get("status") == "done"]
    if not items:
        return JSONResponse({"error": "No completed transcript"}, status_code=404)  # type: ignore
    item = next((x for x in items if item_id and x.get("id") == item_id), None) or items[0]
    exports = item.get("exports") or {}
    path = exports.get(fmt)
    if not path or not Path(path).exists():
        exports = save_result_files(job_id, item)
        with JOBS_LOCK:
            item["exports"] = exports
        path = exports.get(fmt)
    if not path or not Path(path).exists():
        return JSONResponse({"error": "Export not available"}, status_code=404)  # type: ignore
    media = {
        "txt": "text/plain; charset=utf-8",
        "srt": "application/x-subrip; charset=utf-8",
        "vtt": "text/vtt; charset=utf-8",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    }
    return FileResponse(path, media_type=media.get(fmt, "application/octet-stream"), filename=Path(path).name)


@app.get("/api/jobs/{job_id}/zip")
def download_job_zip(job_id: str) -> StreamingResponse:
    with JOBS_LOCK:
        job = JOBS.get(job_id)
    if not job:
        return JSONResponse({"error": "Job not found"}, status_code=404)  # type: ignore
    items = [x for x in (job.get("items") or []) if x.get("status") == "done"]
    if not items:
        return JSONResponse({"error": "No completed transcripts"}, status_code=404)  # type: ignore

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for item in items:
            exports = item.get("exports") or {}
            if not exports:
                exports = save_result_files(job_id, item)
                item["exports"] = exports
            for path in exports.values():
                p = Path(path)
                if p.exists():
                    folder = sanitize(item.get("title") or item.get("id") or "item")[:80]
                    zf.write(p, arcname=f"{folder}/{p.name}")
    buf.seek(0)
    filename = f"noorscribe_{job_id}.zip"
    return StreamingResponse(
        buf,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
