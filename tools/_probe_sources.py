# -*- coding: utf-8 -*-
import re
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}


def get(url):
    req = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")


# Zakir lecture scripts index
for url in [
    "https://zakirnaik.com/lecture-scripts/",
    "https://zakirnaik.com/category/lecture-scripts/",
    "https://zakirnaik.com/video-transcripts/",
    "https://zakirnaik.com/sitemap.xml",
]:
    try:
        html = get(url)
        print("OK", url, len(html))
        links = re.findall(r'href="(https?://zakirnaik.com/[^"]+-lecture/?)"', html)
        links2 = re.findall(r'href="(https?://zakirnaik.com/[^"]+/)"', html)
        print("  lecture links", len(set(links)), "sample", list(set(links))[:5])
        if "sitemap" in url:
            locs = re.findall(r"<loc>([^<]+)</loc>", html)
            lecture = [x for x in locs if "lecture" in x.lower()]
            print("  sitemap lecture", len(lecture), lecture[:8])
    except Exception as e:
        print("FAIL", url, e)

# Deedat videos listing
for url in [
    "https://ahmed-deedat.com/en/videos",
    "https://ahmed-deedat.com/en/api/videos",
    "https://ahmed-deedat.com/sitemap.xml",
]:
    try:
        html = get(url)
        print("OK", url, len(html))
        vids = re.findall(r'href="(/en/videos/[^"]+)"', html)
        print("  vids", len(set(vids)), list(set(vids))[:5])
        if "sitemap" in url:
            locs = re.findall(r"<loc>([^<]+)</loc>", html)
            v = [x for x in locs if "/videos/" in x]
            print("  sitemap videos", len(v))
    except Exception as e:
        print("FAIL", url, e)

# IlmPro speakers pages
for slug in [
    "%D8%B9%D8%AB%D9%85%D8%A7%D9%86-%D8%A7%D9%84%D8%AE%D9%85%D9%8A%D8%B3",
    "%D9%85%D8%AD%D9%85%D8%AF-%D8%B4%D8%A7%D9%87%D9%8A%D9%86-%D8%A7%D9%84%D8%AA%D8%A7%D8%B9%D8%A8",
    "%D8%A3%D8%AD%D9%85%D8%AF-%D8%A7%D9%84%D8%B3%D9%8A%D8%AF",
]:
    url = f"https://www.ilmpro.com/transcripts/speaker/{slug}/"
    html = get(url)
    series = re.findall(r'href="(/transcripts/series/\d+/)"', html)
    print("speaker", slug[:20], "series", len(set(series)))
