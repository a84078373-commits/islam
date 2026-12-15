# -*- coding: utf-8 -*-
import re
import urllib.request
import ssl
from html import unescape

UA = {"User-Agent": "Mozilla/5.0"}
SSL = ssl.create_default_context()


def get(url, headers=None):
    h = dict(UA)
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h)
    return urllib.request.urlopen(req, timeout=90, context=SSL).read().decode("utf-8", "replace")


h = get("https://faqieh.com/ar/media/288921")
# transcript frame content
for pat in [
    r'id="transcript-segments"[\s\S]{0,200}',
    r'data-transcript[^\s>]+',
    r'/ar/media/288921/transcript',
    r'segments\.json',
    r'transcript_segments',
]:
    print(pat, bool(re.search(pat, h)))

# try turbo stream / frame endpoints
for url in [
    "https://faqieh.com/ar/media/288921/transcript",
    "https://faqieh.com/ar/media/288921?panel=transcript",
    "https://faqieh.com/ar/media/288921/transcript_segments",
    "https://faqieh.com/ar/media/288921/segments",
]:
    try:
        hh = get(url, {"Accept": "text/vnd.turbo-stream.html, text/html"})
        print("OK", url.split(".com")[-1], len(hh), hh[:150].replace("\n", " "))
        arabic = re.findall(r"[\u0600-\u06FF]{10,}", hh)
        print("  arabic chunks", len(arabic), arabic[0][:80] if arabic else None)
    except Exception as e:
        print("FAIL", url, e)

# speaker page - extract playlist/channel links
h = get("https://faqieh.com/ar/speakers/112")
print("\nspeaker titles")
for m in re.findall(r"<h[123][^>]*>([\s\S]*?)</h[123]>", h)[:20]:
    t = unescape(re.sub(r"<[^>]+>", "", m)).strip()
    if t:
        print(" ", t[:100])
hrefs = sorted(set(re.findall(r'href="(/ar/[^"]+)"', h)))
for x in hrefs:
    if any(k in x for k in ("playlist", "channel", "media", "series")):
        print("href", x)

# channels page for ujayri
h = get("https://faqieh.com/ar/channels/70")
hrefs = sorted(set(re.findall(r'href="(/ar/[^"]+)"', h)))
print("\nchannel70 hrefs", [x for x in hrefs if "media" in x or "playlist" in x][:30])
print("all interesting", [x for x in hrefs if x.count("/") <= 4][:40])
