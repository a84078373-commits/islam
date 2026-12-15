# -*- coding: utf-8 -*-
import re
import urllib.request
import ssl
from urllib.parse import quote

UA = {"User-Agent": "Mozilla/5.0"}
SSL = ssl.create_default_context()


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=90, context=SSL) as r:
        return r.read(), r.headers, r.geturl()


# try transcript download formats
for fmt in ["txt", "text", "pdf", "docx", "srt", "vtt", "json"]:
    url = f"https://faqieh.com/ar/media/288921/transcript_download?language=ar&format={fmt}"
    try:
        data, headers, final = get(url)
        ct = headers.get("Content-Type")
        cd = headers.get("Content-Disposition")
        print(fmt, "len", len(data), "ct", ct, "cd", cd, "final", final[:80], "head", data[:60])
    except Exception as e:
        print(fmt, "FAIL", e)

# find speaker IDs via search pages
queries = {
    "سامي_عامري": "سامي عامري",
    "عبدالله_العجيري": "عبدالله العجيري",
    "سلطان_العميري": "سلطان العميري",
    "هيثم_طلعت": "هيثم طلعت",
    "عبدالرحمن_دمشقية": "عبدالرحمن دمشقية",
    "عبدالله_الشهري": "عبدالله الشهري",
    "منقذ_السقار": "منقذ السقار",
    "إياد_القنيبي": "إياد القنيبي",
}
for folder, q in queries.items():
    url = f"https://faqieh.com/ar?q={quote(q)}"
    try:
        data, _, _ = get(url)
        h = data.decode("utf-8", "replace")
        speakers = sorted(set(re.findall(r"/ar/speakers/(\d+)", h)))
        media = sorted(set(re.findall(r"/ar/media/(\d+)", h)))
        print(folder, "speakers", speakers[:5], "media", len(media))
    except Exception as e:
        print(folder, e)

# speaker=ID listing with pagination
for sid in ["112", "70"]:
    for page in [1, 2, 3]:
        url = f"https://faqieh.com/ar?speaker={sid}&page={page}"
        try:
            data, _, _ = get(url)
            h = data.decode("utf-8", "replace")
            media = sorted(set(re.findall(r"/ar/media/(\d+)", h)))
            print(f"speaker={sid} page={page}", len(media), media[:5])
        except Exception as e:
            print("pagefail", sid, page, e)
