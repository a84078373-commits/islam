# -*- coding: utf-8 -*-
import re
import urllib.request
import ssl
from html import unescape

UA = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "text/html,application/xhtml+xml",
}
SSL = ssl.create_default_context()


def get(url, extra=None):
    h = dict(UA)
    if extra:
        h.update(extra)
    req = urllib.request.Request(url, headers=h)
    return urllib.request.urlopen(req, timeout=60, context=SSL).read().decode("utf-8", "replace")


# faqieh search
for url in [
    "https://faqieh.com/ar/speakers/112?page=1",
    "https://faqieh.com/ar/search?q=%D8%B3%D8%A7%D9%85%D9%8A+%D8%B9%D8%A7%D9%85%D8%B1%D9%8A",
    "https://faqieh.com/ar/speakers/112/media",
    "https://faqieh.com/ar?speaker=112",
]:
    try:
        h = get(url)
        ids = sorted(set(re.findall(r"/ar/media/(\d+)", h)))
        print(url.split("faqieh.com")[-1][:50], "len", len(h), "media ids", len(ids), ids[:10])
    except Exception as e:
        print("FAIL", url, e)

# known media page extract transcript download
h = get("https://faqieh.com/ar/media/288921")
print("media page", len(h))
print("download links", re.findall(r'href="([^"]*(?:transcript|تفريغ|download|txt|pdf)[^"]*)"', h, re.I)[:20])
print("buttonish", re.findall(r"تحميل التفريغ|transcript|download", h, re.I)[:10])
# cue texts?
cues = re.findall(r"<p[^>]*>\s*([\u0600-\u06FF][^<]{40,})", h)
print("arabic p", len(cues), cues[0][:120] if cues else None)
# timed segments
segs = re.findall(r"(\d+:\d+)\s*</[^>]+>\s*([\u0600-\u06FF][^<]{20,200})", h)
print("segs", len(segs))
# look for turbo frame with transcript
frames = re.findall(r'turbo-frame[^>]+id="([^"]+)"', h)
print("frames", frames[:20])
idx = h.find("تحميل التفريغ")
print("chunk", h[idx : idx + 1500] if idx >= 0 else "no")

# muslimcentral sitemap urls
h = get("https://muslimcentral.com/sitemap.xml")
locs = re.findall(r"<loc>([^<]+)</loc>", h)
print("\nMC sitemap", len(locs))
for l in locs:
    print(" ", l)
    if "sitemap" in l and l.endswith(".xml"):
        try:
            sub = get(l)
            sl = re.findall(r"<loc>([^<]+)</loc>", sub)
            print("  sub", len(sl), sl[:5])
            for key in ["yusuf-estes", "bilal", "green", "yusha", "hijab", "tzortzis", "adnan"]:
                hits = [x for x in sl if key in x.lower()]
                print("   ", key, len(hits))
        except Exception as e:
            print("  subfail", e)

# zmislamic articles with عميري
h = get(
    "https://www.zmislamic.com/ar/category/courses/%d8%aa%d9%81%d8%b1%d9%8a%d8%ba-%d8%a7%d9%84%d9%85%d8%ad%d8%a7%d8%b6%d8%b1%d8%a7%d8%aa"
)
arts = re.findall(r'href="(https://www\.zmislamic\.com/ar/\d{4}/\d{2}/\d{2}/[^"]+/)"', h)
print("\nzm arts", len(arts))
for a in arts:
    print(" ", a)
