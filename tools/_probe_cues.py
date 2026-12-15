# -*- coding: utf-8 -*-
import re
import urllib.request

UA = {"User-Agent": "Mozilla/5.0"}
url = "https://www.ilmpro.com/transcripts/lesson/1470/"
html = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read().decode(
    "utf-8", "replace"
)

# find ls-trans section
m = re.search(r'class="ls-trans"[^>]*>([\s\S]*?)</div>\s*<div class="ls-book"', html)
if not m:
    m = re.search(r'class="ls-trans"[^>]*>([\s\S]{0,50000})', html)
print("ls-trans found", bool(m))
if m:
    block = m.group(1) if m.lastindex else m.group(0)
    print("block len", len(block))
    print(block[:2000])

cues = re.findall(r'class="tr-cue"[^>]*>([\s\S]*?)</(?:div|p|span)>', html)
print("cue count", len(cues))
if cues:
    t0 = re.sub(r"<[^>]+>", "", cues[0])
    print("cue0", t0[:300])

# maybe JSON embedded
for pat in [r"window\.__[A-Z_]+__\s*=\s*(\{[\s\S]*?\});", r"cues\s*[:=]\s*(\[[\s\S]*?\])", r"segments"]:
    hits = re.findall(pat, html)
    print("pat", pat[:30], "hits", len(hits))

# find any script with Arabic transcript chunks
scripts = re.findall(r"<script[^>]*>([\s\S]*?)</script>", html)
print("scripts", len(scripts))
for i, s in enumerate(scripts):
    if "tr-cue" in s or "text" in s and "start" in s and len(s) > 500:
        print("script", i, "len", len(s), s[:400])

# dump all tr-cue texts
texts = []
for block in re.finditer(r'<div class="tr-cue"[^>]*>([\s\S]*?)</div>', html):
    t = re.sub(r"<[^>]+>", " ", block.group(1))
    t = re.sub(r"\s+", " ", t).strip()
    if t:
        texts.append(t)
print("texts", len(texts))
if texts:
    print("\n".join(texts[:5]))
    print("...")
    print("chars", sum(len(t) for t in texts))
