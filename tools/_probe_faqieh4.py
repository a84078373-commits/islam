# -*- coding: utf-8 -*-
import re
import ssl
import urllib.parse
import urllib.request
from html import unescape

UA = {"User-Agent": "Mozilla/5.0"}
SSL = ssl.create_default_context()


def get(url):
    req = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(req, timeout=90, context=SSL).read().decode("utf-8", "replace")


# pagination patterns
for url in [
    "https://faqieh.com/ar/speakers/112?tab=media&page=2",
    "https://faqieh.com/ar/speakers/112?tab=media&page=5",
    "https://faqieh.com/ar/channels/70?tab=media&page=2",
    "https://faqieh.com/ar/speakers/52?tab=playlists",
    "https://faqieh.com/ar/speakers/52?tab=media",
]:
    h = get(url)
    media = sorted(set(re.findall(r"/ar/media/(\d+)", h)))
    playlists = sorted(set(re.findall(r"/ar/playlists/(\d+)", h)))
    print(url.split("faqieh.com")[-1], "media", len(media), media[:5], "pl", playlists[:8])

# extract all playlists for sami and walk them
h = get("https://faqieh.com/ar/speakers/112?tab=playlists")
pls = sorted(set(re.findall(r"/ar/playlists/(\d+)", h)))
print("sami playlists", pls)
all_media = set()
for pid in pls:
    hh = get(f"https://faqieh.com/ar/playlists/{pid}")
    ms = set(re.findall(r"/ar/media/(\d+)", hh))
    # paginate playlist?
    for page in range(2, 20):
        hh2 = get(f"https://faqieh.com/ar/playlists/{pid}?page={page}")
        ms2 = set(re.findall(r"/ar/media/(\d+)", hh2))
        if not ms2 or ms2 <= ms:
            break
        ms |= ms2
    print(" playlist", pid, len(ms))
    all_media |= ms
print("sami total unique media via playlists", len(all_media))

# segment extract test
h = get("https://faqieh.com/ar/media/288921/transcript_segments")
segs = re.findall(
    r'data-transcript-segment-content>\s*([\s\S]*?)\s*</p>',
    h,
)
texts = [unescape(re.sub(r"<[^>]+>", "", s)).strip() for s in segs]
texts = [t for t in texts if t]
print("segments", len(texts), "chars", sum(len(t) for t in texts))
print(texts[0][:120])

# find speaker IDs by known URLs from search / sitemap-ish
# try speakers search turbo
for q, expect in [("سامي عامري", None), ("سلطان العميري", None), ("هيثم طلعت", None)]:
    url = f"https://faqieh.com/ar/speakers?q={urllib.parse.quote(q)}"
    try:
        h = get(url)
        ids = sorted(set(re.findall(r"/ar/speakers/(\d+)", h)))
        # names near
        print("search", q, "ids", ids[:15])
    except Exception as e:
        print("search fail", q, e)
