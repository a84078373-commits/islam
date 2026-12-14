# -*- coding: utf-8 -*-
"""واجهة ويب: يوتيوب أو رفع ملف → تفريغ Whisper → ملخصات."""
from __future__ import annotations

import threading
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse

from app.pipeline import (
    AUDIO_DIR,
    PipelineError,
    list_videos,
    new_job_id,
    process_one,
    process_uploaded_file,
    sanitize,
)

app = FastAPI(title="Islam Dawah Platform", version="0.3.0")

JOBS: dict[str, dict[str, Any]] = {}
JOBS_LOCK = threading.Lock()


PAGE = r"""
<!doctype html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>تفريغ محاضرات الدعاة</title>
  <style>
    :root {
      --bg: #0b3d2e; --card: #0f4a38; --text: #f3f7f5; --muted: #c5ddd3;
      --accent: #d4af37; --danger: #ff8e8e; --ok: #7dffb2;
    }
    * { box-sizing: border-box; }
    html {
      direction: rtl;
      text-align: right;
    }
    body {
      margin: 0;
      min-height: 100vh;
      direction: rtl;
      text-align: right;
      unicode-bidi: embed;
      font-family: "Traditional Arabic", "Segoe UI", Tahoma, Arial, sans-serif;
      color: var(--text);
      background:
        radial-gradient(ellipse at top, #146348 0%, transparent 55%),
        linear-gradient(160deg, #071f18, var(--bg) 45%, #06261c);
      padding: 1.5rem;
    }
    .wrap {
      width: min(920px, 100%);
      margin: 0 auto;
      direction: rtl;
      text-align: right;
    }
    .card {
      background: color-mix(in srgb, var(--card) 88%, black);
      border: 1px solid #2f6b54;
      border-radius: 18px;
      padding: 1.4rem 1.6rem;
      box-shadow: 0 20px 50px rgba(0,0,0,.35);
      margin-bottom: 1rem;
      direction: rtl;
      text-align: right;
    }
    .badge {
      display: inline-block;
      background: rgba(212,175,55,.15);
      color: var(--accent);
      border: 1px solid rgba(212,175,55,.35);
      padding: .25rem .7rem;
      border-radius: 999px;
      font-size: .85rem;
      margin-bottom: .8rem;
    }
    h1, h2, h3, p, label, .hint, .warn, .status, .meta, .summary, .item {
      direction: rtl;
      text-align: right;
    }
    h1 { margin: 0 0 .4rem; font-size: clamp(1.5rem, 3vw, 2rem); color: var(--text); }
    h2 { margin: 0 0 .6rem; font-size: 1.15rem; color: var(--text); }
    p, label { color: var(--muted); line-height: 1.8; }
    label {
      display: block;
      margin-bottom: .35rem;
      font-weight: 600;
    }
    .row {
      display: grid;
      gap: .8rem;
      margin-top: 1rem;
      direction: rtl;
    }
    @media (min-width: 720px) {
      .row.two {
        /* في RTL: العمود الأول يظهر يمين */
        grid-template-columns: 1fr 170px;
        align-items: end;
      }
      .row.two button {
        width: 170px;
      }
    }
    input, button, select, textarea {
      width: 100%;
      border-radius: 12px;
      border: 1px solid #2f6b54;
      background: #083526;
      color: var(--text);
      padding: .85rem 1rem;
      font-size: 1rem;
      direction: rtl;
      text-align: right;
      font-family: inherit;
    }
    /* روابط يوتيوب تبقى أوضح باتجاه LTR داخل حقل RTL */
    input[type="url"],
    input#url {
      direction: ltr;
      text-align: left;
      unicode-bidi: plaintext;
    }
    input[type="file"] {
      direction: rtl;
      text-align: right;
      padding: .7rem;
    }
    button {
      background: linear-gradient(135deg, #1b7a55, #0f5a40);
      border-color: #3f8f6d;
      cursor: pointer;
      font-weight: 700;
      text-align: center;
    }
    button:disabled { opacity: .55; cursor: wait; }
    .hint { font-size: .9rem; margin-top: .6rem; }
    .warn {
      margin-top: .8rem;
      padding: .8rem 1rem;
      border-radius: 12px;
      background: rgba(212,175,55,.08);
      border: 1px solid rgba(212,175,55,.25);
      color: var(--muted);
      line-height: 1.8;
    }
    .warn code, code {
      direction: ltr;
      unicode-bidi: isolate;
      display: inline-block;
      background: #06281d;
      padding: .1rem .35rem;
      border-radius: 6px;
      color: #b7f0d5;
    }
    .status {
      margin-top: 1rem;
      padding: .8rem 1rem;
      border-radius: 12px;
      background: #083526;
      line-height: 1.8;
    }
    .item {
      border: 1px solid #2f6b54;
      border-radius: 14px;
      padding: 1rem;
      margin-top: .8rem;
      background: rgba(0,0,0,.18);
    }
    .item h3 { margin: 0 0 .4rem; font-size: 1.05rem; color: var(--text); }
    .meta { color: var(--muted); font-size: .88rem; margin-bottom: .5rem; }
    .ok { color: var(--ok); }
    .fail { color: var(--danger); }
    .summary {
      line-height: 1.85;
      white-space: pre-wrap;
      word-break: break-word;
    }
    details { margin-top: .6rem; }
    summary {
      cursor: pointer;
      color: var(--accent);
      text-align: right;
    }
    a { color: #9be7c4; }
    .tabs {
      display: flex;
      flex-direction: row;
      gap: .5rem;
      margin-top: 1rem;
      direction: rtl;
    }
    .tab {
      flex: 1;
      text-align: center;
      padding: .7rem;
      border-radius: 10px;
      border: 1px solid #2f6b54;
      background: #083526;
      cursor: pointer;
      color: var(--muted);
    }
    .tab.active {
      color: var(--text);
      border-color: var(--accent);
      background: rgba(212,175,55,.12);
    }
    .panel { display: none; direction: rtl; text-align: right; }
    .panel.active { display: block; }
    #results { direction: rtl; text-align: right; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="card">
      <div class="badge">Whisper → ملخص</div>
      <h1>تفريغ محاضرات الدعاة</h1>
      <p>أدخل رابط يوتيوب أو ارفع ملف صوت/فيديو من جهازك، ثم تظهر الملخصات هنا.</p>

      <div class="tabs">
        <div class="tab active" data-tab="yt">رابط يوتيوب</div>
        <div class="tab" data-tab="file">رفع ملف (موصى به على Render)</div>
      </div>

      <div id="panel-yt" class="panel active">
        <form id="form-yt" class="row">
          <div>
            <label for="sheikh">اسم الشيخ / الداعية</label>
            <input id="sheikh" name="sheikh" required placeholder="مثال: ذاكر نايك" />
          </div>
          <div>
            <label for="url">رابط يوتيوب (فيديو / قائمة / قناة)</label>
            <input id="url" name="url" required placeholder="https://youtu.be/.... أو https://www.youtube.com/watch?v=..." />
          </div>
          <div class="row two">
            <div>
              <label for="max_videos">كم فيديو؟</label>
              <select id="max_videos" name="max_videos">
                <option value="1" selected>1</option>
                <option value="2">2</option>
                <option value="3">3</option>
              </select>
            </div>
            <button id="btn-yt" type="submit">ابدأ من يوتيوب</button>
          </div>
        </form>
        <div class="warn">
          <b>استخراج الصوت على Render:</b> النظام يحاول Piped ثم yt-dlp.
          لرفع نسبة النجاح أضف في Render:
          Secret File باسم <code>cookies.txt</code> ومتغير
          <code>YOUTUBE_COOKIES_FILE=/etc/secrets/cookies.txt</code>
          (أو اضبط <code>COBALT_API_URL</code> لنسخة Cobalt خاصة).
          للفيديو الواحد الصق رابط <code>youtu.be</code> مباشرة.
        </div>
      </div>

      <div id="panel-file" class="panel">
        <form id="form-file" class="row">
          <div>
            <label for="sheikh2">اسم الشيخ / الداعية</label>
            <input id="sheikh2" name="sheikh" required placeholder="مثال: ذاكر نايك" />
          </div>
          <div>
            <label for="audio">ملف صوت أو فيديو (mp3 / m4a / wav / mp4 ...)</label>
            <input id="audio" name="audio" type="file" accept="audio/*,video/*" required />
          </div>
          <button id="btn-file" type="submit">ابدأ تفريغ الملف</button>
        </form>
      </div>

      <div id="status" class="status" style="display:none;"></div>
    </div>

    <div class="card">
      <h2>الملخصات والنتائج</h2>
      <div id="results"><p class="hint">لا نتائج بعد.</p></div>
    </div>
  </div>

  <script>
    const statusEl = document.getElementById('status');
    const resultsEl = document.getElementById('results');
    let timer = null;

    document.querySelectorAll('.tab').forEach(tab => {
      tab.addEventListener('click', () => {
        document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
        document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
        tab.classList.add('active');
        document.getElementById('panel-' + tab.dataset.tab).classList.add('active');
      });
    });

    function escapeHtml(s) {
      return (s || '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    }

    function renderJob(job) {
      statusEl.style.display = 'block';
      const fail = job.status === 'failed';
      statusEl.innerHTML = `حالة المهمة: <b class="${fail ? 'fail' : ''}">${escapeHtml(job.status)}</b> — ${escapeHtml(job.message || '')}`;

      if (!job.items || !job.items.length) {
        resultsEl.innerHTML = '<p class="hint">جاري التحضير...</p>';
        return;
      }
      resultsEl.innerHTML = job.items.map(item => {
        const st = item.status === 'done' ? '<span class="ok">تم</span>'
                  : item.status === 'failed' ? `<span class="fail">فشل: ${escapeHtml(item.error || '')}</span>`
                  : '<span>جاري المعالجة...</span>';
        const link = item.url ? ` · <a href="${escapeHtml(item.url)}" target="_blank" rel="noopener">رابط</a>` : '';
        const method = item.method ? ` · طريقة الاستخراج: ${escapeHtml(item.method)}` : '';
        const summary = item.summary ? `<div class="summary"><b>الملخص:</b><br>${escapeHtml(item.summary)}</div>` : '';
        const full = item.full_text ? `<details><summary>عرض التفريغ الكامل</summary><div class="summary">${escapeHtml(item.full_text)}</div></details>` : '';
        return `<div class="item"><h3>${escapeHtml(item.title || '')}</h3><div class="meta">${st}${link}${method}</div>${summary}${full}</div>`;
      }).join('');
    }

    async function poll(jobId) {
      const res = await fetch('/api/jobs/' + jobId);
      const job = await res.json();
      renderJob(job);
      if (job.status === 'done' || job.status === 'failed') {
        clearInterval(timer); timer = null;
        document.getElementById('btn-yt').disabled = false;
        document.getElementById('btn-file').disabled = false;
      }
    }

    function startPolling(job) {
      renderJob(job);
      if (timer) clearInterval(timer);
      timer = setInterval(() => poll(job.job_id), 2000);
    }

    document.getElementById('form-yt').addEventListener('submit', async (e) => {
      e.preventDefault();
      document.getElementById('btn-yt').disabled = true;
      statusEl.style.display = 'block';
      statusEl.textContent = 'جاري إنشاء المهمة...';
      try {
        const res = await fetch('/api/transcribe', { method: 'POST', body: new FormData(e.target) });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || data.error || 'فشل البدء');
        startPolling(data);
      } catch (err) {
        statusEl.innerHTML = '<span class="fail">' + escapeHtml(err.message) + '</span>';
        document.getElementById('btn-yt').disabled = false;
      }
    });

    document.getElementById('form-file').addEventListener('submit', async (e) => {
      e.preventDefault();
      document.getElementById('btn-file').disabled = true;
      statusEl.style.display = 'block';
      statusEl.textContent = 'جاري رفع الملف وبدء التفريغ...';
      try {
        const res = await fetch('/api/transcribe-file', { method: 'POST', body: new FormData(e.target) });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || data.error || 'فشل الرفع');
        startPolling(data);
      } catch (err) {
        statusEl.innerHTML = '<span class="fail">' + escapeHtml(err.message) + '</span>';
        document.getElementById('btn-file').disabled = false;
      }
    });
  </script>
</body>
</html>
"""


def _run_youtube_job(job_id: str, sheikh: str, url: str, max_videos: int) -> None:
    with JOBS_LOCK:
        JOBS[job_id]["status"] = "running"
        JOBS[job_id]["message"] = "جاري قراءة الرابط..."

    try:
        videos = list_videos(url, max_videos=max_videos)
        with JOBS_LOCK:
            JOBS[job_id]["items"] = [
                {
                    "id": v["id"],
                    "title": v["title"],
                    "url": v["url"],
                    "status": "queued",
                    "summary": "",
                    "full_text": "",
                    "error": "",
                }
                for v in videos
            ]
            JOBS[job_id]["message"] = f"سيتم معالجة {len(videos)} فيديو"

        results = []
        for i, video in enumerate(videos):
            with JOBS_LOCK:
                JOBS[job_id]["message"] = f"معالجة ({i+1}/{len(videos)}): {video['title'][:60]}"
                JOBS[job_id]["items"][i]["status"] = "processing"
            item = process_one(video, sheikh)
            results.append(item)
            with JOBS_LOCK:
                JOBS[job_id]["items"][i] = item

        with JOBS_LOCK:
            JOBS[job_id]["status"] = "done"
            JOBS[job_id]["message"] = "اكتملت المعالجة"
            JOBS[job_id]["items"] = results
    except PipelineError as e:
        with JOBS_LOCK:
            JOBS[job_id]["status"] = "failed"
            JOBS[job_id]["message"] = str(e)
    except Exception as e:
        with JOBS_LOCK:
            JOBS[job_id]["status"] = "failed"
            JOBS[job_id]["message"] = str(e)


def _run_file_job(job_id: str, sheikh: str, path: Path, title: str) -> None:
    with JOBS_LOCK:
        JOBS[job_id]["status"] = "running"
        JOBS[job_id]["message"] = "جاري تفريغ الملف..."
        JOBS[job_id]["items"] = [
            {
                "id": path.stem,
                "title": title,
                "url": "",
                "status": "processing",
                "summary": "",
                "full_text": "",
                "error": "",
            }
        ]
    item = process_uploaded_file(path, title, sheikh)
    with JOBS_LOCK:
        JOBS[job_id]["items"] = [item]
        JOBS[job_id]["status"] = "done" if item["status"] == "done" else "failed"
        JOBS[job_id]["message"] = "اكتمل" if item["status"] == "done" else item.get("error") or "فشل"


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return PAGE


@app.get("/health")
def health() -> JSONResponse:
    return JSONResponse({"status": "ok", "service": "islam", "version": "0.3.0"})


@app.post("/api/transcribe")
def start_transcribe(
    sheikh: str = Form(...),
    url: str = Form(...),
    max_videos: int = Form(1),
) -> JSONResponse:
    sheikh = sheikh.strip()
    url = url.strip()
    if not sheikh or not url:
        return JSONResponse({"error": "الاسم والرابط مطلوبان"}, status_code=400)
    if "youtu" not in url.lower():
        return JSONResponse({"error": "الرجاء إدخال رابط يوتيوب"}, status_code=400)

    max_videos = max(1, min(int(max_videos or 1), 3))
    job_id = new_job_id()
    job = {
        "job_id": job_id,
        "status": "queued",
        "message": "في الانتظار",
        "sheikh": sheikh,
        "url": url,
        "items": [],
    }
    with JOBS_LOCK:
        JOBS[job_id] = job
    threading.Thread(
        target=_run_youtube_job, args=(job_id, sheikh, url, max_videos), daemon=True
    ).start()
    return JSONResponse(job)


@app.post("/api/transcribe-file")
async def start_transcribe_file(
    sheikh: str = Form(...),
    audio: UploadFile = File(...),
) -> JSONResponse:
    sheikh = sheikh.strip()
    if not sheikh:
        return JSONResponse({"error": "اسم الشيخ مطلوب"}, status_code=400)
    if not audio.filename:
        return JSONResponse({"error": "لم يتم اختيار ملف"}, status_code=400)

    job_id = new_job_id()
    dest_dir = AUDIO_DIR / "uploads" / job_id
    dest_dir.mkdir(parents=True, exist_ok=True)
    safe_name = sanitize(audio.filename)
    dest = dest_dir / safe_name
    content = await audio.read()
    dest.write_bytes(content)

    job = {
        "job_id": job_id,
        "status": "queued",
        "message": "تم رفع الملف",
        "sheikh": sheikh,
        "items": [],
    }
    with JOBS_LOCK:
        JOBS[job_id] = job
    threading.Thread(
        target=_run_file_job, args=(job_id, sheikh, dest, safe_name), daemon=True
    ).start()
    return JSONResponse(job)


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str) -> JSONResponse:
    with JOBS_LOCK:
        job = JOBS.get(job_id)
    if not job:
        return JSONResponse({"error": "المهمة غير موجودة"}, status_code=404)
    return JSONResponse(job)
