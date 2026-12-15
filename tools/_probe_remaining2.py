# -*- coding: utf-8 -*-
import json
import re
import urllib.request
from urllib.parse import unquote

UA = {"User-Agent": "Mozilla/5.0"}


def get(url, follow=True):
    req = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")


# sapience index markdown js / sitemap
for url in [
    "https://islamicrevival.github.io/assets/sapience_index.md.bba07208.lean.js",
    "https://islamicrevival.github.io/sapience.html",
    "https://raw.githubusercontent.com/islamicrevival/islamicrevival.github.io/main/sapience/index.md",
]:
    try:
        h = get(url)
        print("OK", url[:80], len(h))
        # extract page slugs mentioning speakers
        slugs = re.findall(r"/sapience/([A-Za-z0-9_&\-]+)", h)
        print(" slugs sample", len(set(slugs)), list(sorted(set(slugs)))[:20])
        for key in ["Hijab", "Tzortzis", "Subboor", "Adnan", "Fahad", "Usman", "Sapient"]:
            hits = [s for s in set(slugs) if key.lower() in s.lower()]
            print(" ", key, len(hits))
    except Exception as e:
        print("FAIL", url, e)

# from main sapience page extract internal links
h = get("https://islamicrevival.github.io/sapience/")
links = sorted(set(re.findall(r'href="(/sapience/[^"#]+)"', h)))
print("\nSAPIENCE links", len(links))
for key in ["Hijab", "Tzortzis", "Subboor", "Ahmad", "Adnan", "Rashid", "Fahad", "Usman", "Latif", "Green"]:
    hits = [l for l in links if key.lower() in l.lower()]
    print(key, len(hits), hits[:3])

# faqieh - look for media paths differently
h = get("https://faqieh.com/ar/speakers/112")
for pat in [r"/ar/media/\d+", r"media/\d+", r'href="([^"]+)"']:
    ms = re.findall(pat, h)
    print("faqieh pat", pat[:20], len(ms), ms[:5] if ms and isinstance(ms[0], str) else ms[:5])
# next data
m = re.search(r"__NEXT_DATA__[^>]*>([\s\S]*?)</script>", h)
print("next", bool(m))
if m:
    data = json.loads(m.group(1))
    print(json.dumps(data, ensure_ascii=False)[:2000])

# baheth with slash / www
for url in [
    "https://baheth.ieasybooks.com/ar/speakers/%D9%87%D9%8A%D8%AB%D9%85-%D8%B7%D9%84%D8%B9%D8%AA/",
    "https://www.baheth.ieasybooks.com/ar/speakers/%D9%87%D9%8A%D8%AB%D9%85-%D8%B7%D9%84%D8%B9%D8%AA",
]:
    try:
        h = get(url)
        print("BAHETH OK", url[-40:], len(h))
        print(" media", re.findall(r"/media/\d+", h)[:10])
    except Exception as e:
        print("BAHETH", e)

# muslimcentral episode list structure
h = get("https://muslimcentral.com/audio/yusuf-estes/")
print("MC sample chunk")
idx = h.lower().find("episode")
print(h[idx : idx + 800] if idx >= 0 else h[:800])
print("a href sample", re.findall(r'href="([^"]+)"', h)[:30])

# IlmPro عبدالرحمن الشهري count
from urllib.parse import quote

slug = quote("عبدالرحمن-الشهري")
# already have path
html = get("https://www.ilmpro.com/transcripts/speaker/%D8%B9%D8%A8%D8%AF%D8%A7%D9%84%D8%B1%D8%AD%D9%85%D9%86-%D8%A7%D9%84%D8%B4%D9%87%D8%B1%D9%8A/")
series = re.findall(r'href="(/transcripts/series/\d+/)"', html)
print("شهري series", len(set(series)))
print(re.search(r"<h1[^>]*>([\s\S]*?)</h1>", html).group(1) if re.search(r"<h1", html) else "")
# search all ilmpro for remaining arabic names
html = get("https://www.ilmpro.com/transcripts/speakers/")
alln = [unquote(s) for _, s in set(re.findall(r'href="(/transcripts/speaker/([^"]+)/)"', html))]
for n in sorted(alln):
    if any(k in n for k in ["دمشق", "عميري", "عجيري", "عامري", "طلعت", "منقذ", "مكي", "زواد", "شهري", "بلال", "جرين", "استس"]):
        print("ILM", n)
