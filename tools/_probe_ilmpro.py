# -*- coding: utf-8 -*-
import re
import urllib.request

UA = {"User-Agent": "Mozilla/5.0"}


def get(url: str) -> str:
    req = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")


html = get("https://www.ilmpro.com/transcripts/series/43/")
links = sorted(set(re.findall(r'href="(/[^"]+)"', html)))
print("TRANSCRIPT LINKS:")
for l in links:
    if "transcript" in l or "lesson" in l or "series" in l:
        print(l)

print("\nHX:")
for m in re.findall(r'hx-[a-z]+="([^"]+)"', html)[:40]:
    print(m)

print("\nSCRIPT SRC / API hints:")
for m in re.findall(r'["\'](/[^"\']*(?:api|transcript|lesson)[^"\']*)["\']', html)[:50]:
    print(m)

# try common lesson URL patterns
for candidate in [
    "https://www.ilmpro.com/transcripts/lesson/1/",
    "https://www.ilmpro.com/transcripts/1/",
    "https://www.ilmpro.com/api/transcripts/",
]:
    try:
        req = urllib.request.Request(candidate, headers=UA)
        r = urllib.request.urlopen(req, timeout=20)
        print("OK", candidate, r.status, r.geturl()[:120])
    except Exception as e:
        print("FAIL", candidate, type(e).__name__, e)

# extract lesson anchors near titles
for m in re.finditer(r'<a[^>]+href="([^"]+)"[^>]*>[\s\S]{0,80}?لمعة', html):
    print("ANCHOR", m.group(1))

# dump a chunk around first lesson list
idx = html.find("لمعة الأعتقاد ح1")
print("\nCHUNK around first lesson:", idx)
if idx > 0:
    print(html[idx - 400 : idx + 400])
