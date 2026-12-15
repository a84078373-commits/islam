# -*- coding: utf-8 -*-
import re
import urllib.request
from collections import Counter
from html import unescape
from urllib.parse import urljoin

UA = {"User-Agent": "Mozilla/5.0"}


def get(url):
    req = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")


html = get("https://zakirnaik.com/page-sitemap.xml")
locs = re.findall(r"<loc>([^<]+)</loc>", html)
print("pages", len(locs))

# classify
def cat(u):
    p = u.rstrip("/").split("/")[-1].lower()
    if p in ("", "zakirnaik.com") or u.rstrip("/") == "https://zakirnaik.com":
        return "home"
    if "pinterest" in p or "photos-" in p or "socialmedia" in p:
        return "skip_media_social"
    if "sample-page" in p or "latest-update" in p:
        return "skip_misc"
    if p.startswith("qa-") or "-qa-" in p or p.startswith("qa_"):
        return "01_QA_sessions"
    if "debate" in p:
        return "02_debates"
    if "ramdhaan" in p or "ramadan" in p:
        return "03_ramadan_lectures"
    if p.endswith("-lecture") or "-lecture" in p or p.endswith("lecture"):
        return "04_public_lectures"
    if "public-lectures-" in p:
        return "05_lecture_indexes_by_region"
    if "videos-lecture" in p or p.startswith("videos-"):
        return "06_video_pages"
    if "book" in p:
        return "07_books_notes"
    if "commonquestion" in p or "mcq" in p:
        return "08_common_questions_mcq"
    if "introduction" in p or "introductions" in p:
        return "09_introductions"
    if any(k in p for k in ("idtp", "iis-", "luminaries", "momentous", "major-signs", "mojorsins", "violations")):
        return "10_courses_topics"
    if "heads" in p or "king" in p or "anwar" in p or "erdog" in p or "mahathir" in p:
        return "11_heads_of_state"
    return "12_other_content"


c = Counter(cat(u) for u in locs)
for k, n in sorted(c.items()):
    print(f"{k}: {n}")

# probe one lecture for PDF/media links
sample = "https://zakirnaik.com/RMNS-lecture/"
h = get(sample)
files = re.findall(r'href="([^"]+\.(?:pdf|doc|docx|txt|zip|mp3|mp4)[^"]*)"', h, re.I)
print("\nsample files", files[:20])
wp = re.findall(r'href="(https://zakirnaik.com/wp-content/uploads/[^"]+)"', h)
print("wp uploads", len(wp), wp[:10])

# books page
for u in locs:
    if "Book" in u or "book" in u.lower():
        if "pinterest" in u.lower():
            continue
        try:
            hh = get(u)
            fs = re.findall(r'href="([^"]+\.(?:pdf|doc|docx)[^"]*)"', hh, re.I)
            print("BOOK", u.split("/")[-2] if u.endswith("/") else u.split("/")[-1], "pdfs", fs[:5], "chars", len(hh))
        except Exception as e:
            print("BOOK FAIL", u, e)
