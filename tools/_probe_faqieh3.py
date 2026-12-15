# -*- coding: utf-8 -*-
import re
import urllib.request
import ssl
from html import unescape

UA = {"User-Agent": "Mozilla/5.0"}
SSL = ssl.create_default_context()


def get(url):
    req = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(req, timeout=90, context=SSL).read().decode("utf-8", "replace")


# extract transcript from segments page
h = get("https://faqieh.com/ar/media/288921/transcript_segments")
# timed arabic blocks
blocks = re.findall(
    r'(\d+:\d+(?::\d+)?)\s*</[^>]+>\s*<[^>]+>\s*([\u0600-\u06FF][^<]{15,})',
    h,
)
print("blocks A", len(blocks))
if not blocks:
    # alternative structure
    texts = re.findall(r'class="[^"]*segment[^"]*"[^>]*>([\s\S]*?)</div>', h)
    print("segment divs", len(texts))
    # any substantial arabic paragraphs
    paras = re.findall(r">([\u0600-\u06FF][^<]{30,})<", h)
    print("paras", len(paras))
    if paras:
        print(paras[0][:150])
        print("---")
        print(paras[5][:150] if len(paras) > 5 else "")
# dump around first arabic content
idx = h.find("ان الحمد لله")
print("idx", idx)
if idx > 0:
    print(h[idx - 200 : idx + 300])

# tab=media for speaker
for url in [
    "https://faqieh.com/ar/speakers/112?tab=media",
    "https://faqieh.com/ar/speakers/112?tab=playlists",
    "https://faqieh.com/ar/playlists/19825",
    "https://faqieh.com/ar/channels/70?tab=media",
    "https://faqieh.com/ar/speakers/52",
]:
    hh = get(url)
    media = sorted(set(re.findall(r"/ar/media/(\d+)", hh)))
    playlists = sorted(set(re.findall(r"/ar/playlists/(\d+)", hh)))
    title = re.search(r"<title[^>]*>([^<]+)</title>", hh)
    print(url.split(".com")[-1][:50], "media", len(media), "playlists", len(playlists), title.group(1)[:40] if title else "")
    print("  media sample", media[:8])

# search speakers directory
h = get("https://faqieh.com/ar/speakers")
# too big? 
print("speakers page", len(h))
# find names
for name in ["عامري", "عجيري", "عميري", "طلعت", "دمشق", "شهري", "سقار", "قنيبي", "مكي", "زواد"]:
    print(name, h.count(name))
