# -*- coding: utf-8 -*-
import re
import urllib.request

UA = {"User-Agent": "Mozilla/5.0"}


def get(url):
    req = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")


# zakir home + robots + wp sitemap
for url in [
    "https://zakirnaik.com/robots.txt",
    "https://zakirnaik.com/wp-sitemap.xml",
    "https://zakirnaik.com/wp-sitemap-posts-page-1.xml",
    "https://zakirnaik.com/wp-sitemap-posts-post-1.xml",
]:
    try:
        html = get(url)
        print("OK", url, len(html))
        print(html[:800])
        print("---")
    except Exception as e:
        print("FAIL", url, e)

# known lecture pages work
html = get("https://zakirnaik.com/")
links = sorted(set(re.findall(r'href="(https?://zakirnaik\.com/[^"#]+)"', html)))
print("home links", len(links))
for l in links:
    if "lect" in l.lower() or "trans" in l.lower() or "script" in l.lower() or "book" in l.lower():
        print(" ", l)

# deedat
for url in [
    "https://ahmed-deedat.com/",
    "https://ahmed-deedat.com/en",
    "https://ahmed-deedat.com/en/",
    "https://ahmed-deedat.com/robots.txt",
]:
    try:
        html = get(url)
        print("OK", url, len(html))
        vids = sorted(set(re.findall(r'href="([^"]*videos[^"]*)"', html)))
        print(" video-ish", vids[:15])
        print(html[:500])
    except Exception as e:
        print("FAIL", url, e)
