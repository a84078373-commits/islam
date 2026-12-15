# -*- coding: utf-8 -*-
import json
import re
import urllib.request
from urllib.parse import unquote

UA = {"User-Agent": "Mozilla/5.0"}


def get(url):
    req = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")


# IlmPro speakers
html = get("https://www.ilmpro.com/transcripts/speakers/")
links = sorted(set(re.findall(r'href="(/transcripts/speaker/([^"]+)/)"', html)))
print("ILMPRO", len(links))
keys = ["هيثم", "عامري", "عجيري", "عميري", "دمشق", "شهري", "منقذ", "بلال", "حجاب", "مكي", "زواد"]
for path, slug in links:
    n = unquote(slug)
    if any(k in n for k in keys):
        print(" ", n, path)

# islamicrevival index
for url in [
    "https://islamicrevival.github.io/sapience/",
    "https://islamicrevival.github.io/",
]:
    try:
        h = get(url)
        print("OK", url, len(h))
        hrefs = re.findall(r'href="([^"]+)"', h)
        print(" hrefs", len(hrefs), hrefs[:15])
    except Exception as e:
        print("FAIL", url, e)

# baheth haitham
try:
    h = get("https://baheth.ieasybooks.com/ar/speakers/%D9%87%D9%8A%D8%AB%D9%85-%D8%B7%D9%84%D8%B9%D8%AA")
    print("BAHETH", len(h))
    media = sorted(set(re.findall(r'href="([^"]*media[^"]*)"', h)))
    print(" media", len(media), media[:10])
    # next data?
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>([\s\S]*?)</script>', h)
    if m:
        data = json.loads(m.group(1))
        print(" next keys", list(data.keys())[:10])
        print(json.dumps(data, ensure_ascii=False)[:1500])
except Exception as e:
    print("BAHETH FAIL", e)

# faqieh speakers
for url in [
    "https://faqieh.com/ar/speakers/112",  # Sami
    "https://faqieh.com/ar/channels/70",  # Ujayri
]:
    try:
        h = get(url)
        print("FAQIEH", url, len(h))
        media = sorted(set(re.findall(r'href="(/ar/media/\d+)"', h)))
        print(" media", len(media), media[:8])
    except Exception as e:
        print("FAQIEH FAIL", url, e)

# muslimcentral speaker pages
for slug in ["yusuf-estes", "bilal-philips", "abdur-raheem-green", "yusha-evans", "mohammed-hijab", "hamza-tzortzis"]:
    url = f"https://muslimcentral.com/audio/{slug}/"
    try:
        h = get(url)
        eps = sorted(set(re.findall(r'href="(https://muslimcentral.com/[^"]+/)"', h)))
        print("MC", slug, "links", len(eps))
    except Exception as e:
        print("MC FAIL", slug, e)
