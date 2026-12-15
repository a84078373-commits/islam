# -*- coding: utf-8 -*-
import re
import urllib.parse
import urllib.request
import ssl

UA = {"User-Agent": "Mozilla/5.0"}
SSL = ssl.create_default_context()


def get(url):
    req = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(req, timeout=60, context=SSL).read().decode("utf-8", "replace")


names = [
    "سامي عامري",
    "عبدالله العجيري",
    "سلطان العميري",
    "هيثم طلعت",
    "عبدالرحمن دمشقية",
    "عبدالله الشهري",
    "منقذ السقار",
    "بسام زوادي",
    "كمال المكي",
    "إياد قنيبي",
    "أحمد ديدات",
    "يوسف استس",
    "بلال فيلبس",
]
for q in names:
    h = get(f"https://faqieh.com/ar/speakers?q={urllib.parse.quote(q)}")
    ids = sorted(set(re.findall(r"/ar/speakers/(\d+)", h)))
    # extract name+id pairs
    pairs = re.findall(r'href="/ar/speakers/(\d+)"[^>]*>[\s\S]{0,200}?([\u0600-\u06FF][^<]{2,40})', h)
    print(q, "ids", ids, "pairs", pairs[:5])

# count media pages for known speakers
for sid, name in [("112", "عامري"), ("52", "عجيري"), ("113", "طلعت")]:
    allm = set()
    for page in range(1, 50):
        h = get(f"https://faqieh.com/ar/speakers/{sid}?tab=media&page={page}")
        ms = set(re.findall(r"/ar/media/(\d+)", h))
        if not ms or ms <= allm:
            # page1 always has some; break if no growth
            if page > 1 and not (ms - allm):
                break
        new = ms - allm
        allm |= ms
        if page == 1:
            continue
        if not new:
            break
    print(name, "media pages collected", len(allm))
