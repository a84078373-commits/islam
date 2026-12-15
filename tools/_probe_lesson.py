# -*- coding: utf-8 -*-
import re
import urllib.request

UA = {"User-Agent": "Mozilla/5.0"}
url = "https://www.ilmpro.com/transcripts/lesson/1470/"
req = urllib.request.Request(url, headers=UA)
html = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
print("len", len(html))
# find transcript containers
for pat in [
    r'class="[^"]*transcript[^"]*"',
    r'class="[^"]*tr-[^"]*"',
    r'id="[^"]*transcript[^"]*"',
]:
    print(pat, re.findall(pat, html)[:10])

# look for paragraphs with Arabic
paras = re.findall(r"<p[^>]*>([\s\S]*?)</p>", html)
print("p count", len(paras))
textish = []
for p in paras:
    t = re.sub(r"<[^>]+>", "", p)
    t = re.sub(r"\s+", " ", t).strip()
    if len(t) > 80:
        textish.append(t)
print("long p", len(textish))
if textish:
    print("SAMPLE:", textish[0][:500])

# save snippet of main content
idx = html.find("tr-body")
if idx < 0:
    idx = html.find("tr-content")
if idx < 0:
    idx = html.find("transcript")
print("idx", idx)
if idx > 0:
    print(html[idx : idx + 1500])

# download/export buttons
for m in re.findall(r'href="([^"]+\.(?:txt|pdf|docx|md|json)[^"]*)"', html, re.I):
    print("FILE", m)
for m in re.findall(r'(download|export|نسخ|تحميل)[^<]{0,80}', html, re.I):
    print("BTN", m)
