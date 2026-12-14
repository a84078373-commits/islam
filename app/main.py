# -*- coding: utf-8 -*-
"""واجهة ويب: إدخال رابط يوتيوب → تفريغ Whisper → عرض الملخصات."""
from __future__ import annotations

import threading
from typing import Any

from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse, JSONResponse

from app.pipeline import list_videos, new_job_id, process_one

app = FastAPI(title="Islam Dawah Platform", version="0.2.0")

# تخزين مهام بسيط في الذاكرة (كافٍ للتجربة على Render)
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
      --bg: #0b3d2e;
      --card: #0f4a38;
      --text: #f3f7f5;
      --muted: #c5ddd3;
      --accent: #d4af37;
      --danger: #ff8e8e;
      --ok: #7dffb2;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100vh;
      font-family: "Segoe UI", Tahoma, sans-serif;
      color: var(--text);
      background:
        radial-gradient(ellipse at top, #146348 0%, transparent 55%),
        linear-gradient(160deg, #071f18, var(--bg) 45%, #06261c);
      padding: 1.5rem;
    }
    .wrap { width: min(920px, 100%); margin: 0 auto; }
    .card {
      background: color-mix(in srgb, var(--card) 88%, black);
      border: 1px solid #2f6b54;
      border-radius: 18px;
      padding: 1.4rem 1.6rem;
      box-shadow: 0 20px 50px rgba(0,0,0,.35);
      margin-bottom: 1rem;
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
    h1 { margin: 0 0 .4rem; font-size: clamp(1.5rem, 3vw, 2rem); }
    p, label { color: var(--muted); line-height: 1.7; }
    .row { display: grid; gap: .8rem; margin-top: 1rem; }
    @media (min-width: 720px) {
      .row.two { grid-template-columns: 1fr 140px; align-items: end; }
    }
    input, button, select {
      width: 100%;
      border-radius: 12px;
      border: 1px solid #2f6b54;
      background: #083526;
      color: var(--text);
      padding: .85rem 1rem;
      font-size: 1rem;
    }
    button {
      background: linear-gradient(135deg, #1b7a55, #0f5a40);
      border-color: #3f8f6d;
      cursor: pointer;
      font-weight: 700;
    }
    button:disabled { opacity: .55; cursor: wait; }
    .hint { font-size: .9rem; margin-top: .6rem; }
    .status { margin-top: 1rem; padding: .8rem 1rem; border-radius: 12px; background: #083526; }
    .item {
      border: 1px solid #2f6b54;
      border-radius: 14px;
      padding: 1rem;
      margin-top: .8rem;
      background: rgba(0,0,0,.18);
    }
    .item h3 { margin: 0 0 .4rem; font-size: 1.05rem; }
    .meta { color: var(--muted); font-size: .88rem; margin-bottom: .5rem; }
    .ok { color: var(--ok); }
    .fail { color: var(--danger); }
    .summary { line-height: 1.75; white-space: pre-wrap; }
    details { margin-top: .6rem; }
    summary { cursor: pointer; color: var(--accent); }
    a { color: #9be7c4; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="card">
      <div class="badge">YouTube → Whisper → ملخص</div>
      <h1>تفريغ محاضرات الدعاة</h1>
      <p>أدخل اسم الشيخ ورابط القناة أو قائمة التشغيل أو فيديو واحد. سيبدأ التفريغ وتظهر الملخصات هنا.</p>

      <form id="form" class="row">
        <div>
          <label for="sheikh">اسم الشيخ / الداعية</label>
          <input id="sheikh" name="sheikh" required placeholder="مثال: ذاكر نايك" />
        </div>
        <div>
          <label for="url">رابط يوتيوب (قناة / قائمة / فيديو)</label>
          <input id="url" name="url" required placeholder="https://www.youtube.com/..." />
        </div>
        <div class="row two">
          <div>
            <label for="max_videos">كم فيديو نعالج الآن؟ (موصى به على السيرفر: 1–3)</label>
            <select id="max_videos" name="max_videos">
              <option value="1">1</option>
              <option value="2">2</option>
              <option value="3" selected>3</option>
              <option value="5">5</option>
            </select>
          </div>
          <button id="btn" type="submit">ابدأ التفريغ</button>
        </div>
      </form>
      <p class="hint">ملاحظة: على Render المجاني المعالجة بطيئة وقد تفشل بعض روابط يوتيوب. للكميات الكبيرة استخدم الأداة المحلية <code>sheikh_transcriber</code>.</p>
      <div id="status" class="status" style="display:none;"></div>
    </div>

    <div class="card">
      <h2 style="margin:0 0 .4rem;">الملخصات والنتائج</h2>
      <div id="results"><p class="hint">لا نتائج بعد. ابدأ بتفريغ رابط.</p></div>
    </div>
  </div>

  <script>
    const form = document.getElementById('form');
    const btn = document.getElementById('btn');
    const statusEl = document.getElementById('status');
    const resultsEl = document.getElementById('results');
    let timer = null;

    function escapeHtml(s) {
      return (s || '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    }

    function renderJob(job) {
      statusEl.style.display = 'block';
      statusEl.innerHTML = `حالة المهمة: <b>${escapeHtml(job.status)}</b> — ${escapeHtml(job.message || '')}`;

      if (!job.items || !job.items.length) {
        resultsEl.innerHTML = '<p class="hint">جاري التحضير...</p>';
        return;
      }

      resultsEl.innerHTML = job.items.map(item => {
        const st = item.status === 'done' ? '<span class="ok">تم</span>'
                  : item.status === 'failed' ? `<span class="fail">فشل: ${escapeHtml(item.error || '')}</span>`
                  : '<span>جاري المعالجة...</span>';
        const summary = item.summary ? `<div class="summary">${escapeHtml(item.summary)}</div>` : '';
        const full = item.full_text ? `<details><summary>عرض التفريغ الكامل</summary><div class="summary">${escapeHtml(item.full_text)}</div></details>` : '';
        return `
          <div class="item">
            <h3>${escapeHtml(item.title || '')}</h3>
            <div class="meta">${st} · <a href="${escapeHtml(item.url || '#')}" target="_blank" rel="noopener">رابط الفيديو</a></div>
            ${summary}
            ${full}
          </div>`;
      }).join('');
    }

    async function poll(jobId) {
      const res = await fetch('/api/jobs/' + jobId);
      const job = await res.json();
      renderJob(job);
      if (job.status === 'done' || job.status === 'failed') {
        clearInterval(timer);
        timer = null;
        btn.disabled = false;
      }
    }

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      btn.disabled = true;
      statusEl.style.display = 'block';
      statusEl.textContent = 'جاري إنشاء المهمة...';
      resultsEl.innerHTML = '<p class="hint">انتظر قليلاً...</p>';

      const body = new FormData(form);
      try {
        const res = await fetch('/api/transcribe', { method: 'POST', body });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || data.error || 'فشل البدء');
        renderJob(data);
        if (timer) clearInterval(timer);
        timer = setInterval(() => poll(data.job_id), 2500);
      } catch (err) {
        statusEl.innerHTML = '<span class="fail">' + escapeHtml(err.message) + '</span>';
        btn.disabled = false;
      }
    });
  </script>
</body>
</html>
"""


def _run_job(job_id: str, sheikh: str, url: str, max_videos: int) -> None:
    with JOBS_LOCK:
        JOBS[job_id]["status"] = "running"
        JOBS[job_id]["message"] = "جاري قراءة قائمة الفيديوهات..."

    try:
        videos = list_videos(url, max_videos=max_videos)
        if not videos:
            with JOBS_LOCK:
                JOBS[job_id]["status"] = "failed"
                JOBS[job_id]["message"] = "لم يتم العثور على فيديوهات في الرابط"
            return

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
    except Exception as e:
        with JOBS_LOCK:
            JOBS[job_id]["status"] = "failed"
            JOBS[job_id]["message"] = str(e)


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return PAGE


@app.get("/health")
def health() -> JSONResponse:
    return JSONResponse({"status": "ok", "service": "islam", "version": "0.2.0"})


@app.post("/api/transcribe")
def start_transcribe(
    sheikh: str = Form(...),
    url: str = Form(...),
    max_videos: int = Form(3),
) -> JSONResponse:
    sheikh = sheikh.strip()
    url = url.strip()
    if not sheikh or not url:
        return JSONResponse({"error": "الاسم والرابط مطلوبان"}, status_code=400)
    if not url.startswith("http"):
        return JSONResponse({"error": "رابط غير صالح"}, status_code=400)

    max_videos = max(1, min(int(max_videos or 3), 5))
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

    t = threading.Thread(target=_run_job, args=(job_id, sheikh, url, max_videos), daemon=True)
    t.start()
    return JSONResponse(job)


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str) -> JSONResponse:
    with JOBS_LOCK:
        job = JOBS.get(job_id)
    if not job:
        return JSONResponse({"error": "المهمة غير موجودة"}, status_code=404)
    return JSONResponse(job)
