# -*- coding: utf-8 -*-
"""Minimal web service for Render deploy (landing + health)."""
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse

app = FastAPI(
    title="Islam Dawah Platform",
    description="تعريف بالإسلام لغير المسلمين — نواة ويب للنشر على Render",
    version="0.1.0",
)

PAGE = """
<!doctype html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>منصة التعريف بالإسلام</title>
  <style>
    :root {
      --bg: #0b3d2e;
      --card: #0f4a38;
      --text: #f3f7f5;
      --muted: #c5ddd3;
      --accent: #d4af37;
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
      display: grid;
      place-items: center;
      padding: 2rem;
    }
    main {
      width: min(720px, 100%);
      background: color-mix(in srgb, var(--card) 88%, black);
      border: 1px solid #2f6b54;
      border-radius: 18px;
      padding: 2rem;
      box-shadow: 0 20px 50px rgba(0,0,0,.35);
    }
    h1 { margin: 0 0 .5rem; font-size: clamp(1.6rem, 3vw, 2.1rem); }
    p { color: var(--muted); line-height: 1.7; }
    .badge {
      display: inline-block;
      background: rgba(212,175,55,.15);
      color: var(--accent);
      border: 1px solid rgba(212,175,55,.35);
      padding: .25rem .7rem;
      border-radius: 999px;
      font-size: .85rem;
      margin-bottom: 1rem;
    }
    ul { color: var(--muted); line-height: 1.9; }
    code {
      background: #083526;
      padding: .15rem .4rem;
      border-radius: 6px;
      color: #b7f0d5;
    }
  </style>
</head>
<body>
  <main>
    <div class="badge">Render · Python · FastAPI</div>
    <h1>منصة التعريف بالإسلام</h1>
    <p>
      نواة ويب جاهزة للنشر. الهدف: شات يعرّف غير المسلمين بالإسلام وأساسياته،
      ثم يحوّل التفاصيل للدعاة عبر تذاكر — دون الدخول في الخلافات المذهبية.
    </p>
    <ul>
      <li>تفريغ المحاضرات يعمل حالياً محلياً عبر <code>sheikh_transcriber</code></li>
      <li>هذه الخدمة للتحقق من النشر والصحة <code>/health</code></li>
      <li>الشات الكامل يُبنى في المراحل التالية</li>
    </ul>
  </main>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return PAGE


@app.get("/health")
def health() -> JSONResponse:
    return JSONResponse({"status": "ok", "service": "islam", "version": "0.1.0"})
