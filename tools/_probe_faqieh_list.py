# -*- coding: utf-8 -*-
import re
import urllib.request
import ssl

UA = {"User-Agent": "Mozilla/5.0"}
SSL = ssl.create_default_context()


def get(url):
    req = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(req, timeout=60, context=SSL).read().decode("utf-8", "replace")


h1 = get("https://faqieh.com/ar/speakers/112?tab=media&page=1")
h2 = get("https://faqieh.com/ar/speakers/112?tab=media&page=2")

# find media card pattern
for label, h in [("p1", h1), ("p2", h2)]:
    # links with /ar/media/ inside main list
    cards = re.findall(r'href="(/ar/media/\d+)"[^>]*>\s*<[^>]+>[\s\S]{0,120}?<', h)
    print(label, "simple hrefs", len(re.findall(r'href="/ar/media/\d+"', h)))
    # look for data-media-id
    print(" data-media", re.findall(r'data-media-id="(\d+)"', h)[:15])
    print(" media-card", len(re.findall(r"media-card|MediaCard|media_item", h)))

# compare unique
m1 = set(re.findall(r"/ar/media/(\d+)", h1))
m2 = set(re.findall(r"/ar/media/(\d+)", h2))
print("intersect", len(m1 & m2), "only1", len(m1 - m2), "only2", len(m2 - m1))
print("only1", sorted(m1 - m2)[:20])
print("only2", sorted(m2 - m1)[:20])

# find container
idx = h1.find("tab=media")
print("snippet around first exclusive?")
# print structure near media links that differ
for mid in sorted(m1 - m2)[:3]:
    i = h1.find(f"/ar/media/{mid}")
    print("---", mid)
    print(h1[max(0, i - 150) : i + 200])
