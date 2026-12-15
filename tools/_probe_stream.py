# -*- coding: utf-8 -*-
import re
import ssl
import urllib.request

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE
url = "https://207.241.224.2/stream/DrZakirNaikLectureTranscripts/CommonQuestionsOfANonMuslim_djvu.txt"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Host": "archive.org"})
html = urllib.request.urlopen(req, timeout=60, context=ctx).read().decode("utf-8", "replace")
print("len", len(html))
for pat in ["pre class", 'id="main"', "ocrtext", "FULL TEXT", "djvu.txt", "bookreader", "<pre"]:
    print(pat, html.find(pat))
pres = re.findall(r"<pre[^>]*>([\s\S]*?)</pre>", html)
print("pres", len(pres), [len(p) for p in pres[:5]])
if pres:
    print(pres[0][:400])
m = re.search(r"https://[^\"']+CommonQuestions[^\"']+", html)
print("embed", m.group(0) if m else None)
# look for ia800 paths
for m in re.findall(r"https?://ia\d+\.us\.archive\.org[^\"'\s]+", html)[:10]:
    print("ia", m)
# try format=txt or view=theater
for suffix in ["?ui=embed", "?wrapper=false", "#mode/1up"]:
    pass

# try download via archive.org proxy services that resolve
# e.g. https://www.archive.org/download/...
# Or use the details API file download through /serve/
for path in [
    "/serve/DrZakirNaikLectureTranscripts/CommonQuestionsOfANonMuslim_djvu.txt",
    "/download/DrZakirNaikLectureTranscripts/CommonQuestionsOfANonMuslim_djvu.txt?ignore=1",
    "/0/items/DrZakirNaikLectureTranscripts/CommonQuestionsOfANonMuslim_djvu.txt",
]:
    try:
        class NR(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *a, **k):
                print("redir", a[5] if len(a) > 5 else a)
                return None

        opener = urllib.request.build_opener(NR, urllib.request.HTTPSHandler(context=ctx))
        r = opener.open(
            urllib.request.Request(
                f"https://207.241.224.2{path}",
                headers={"User-Agent": "Mozilla/5.0", "Host": "archive.org"},
            ),
            timeout=30,
        )
        data = r.read(30)
        print("OK", path, r.status, r.headers.get("Content-Type"), data)
    except Exception as e:
        hdr = getattr(e, "headers", None)
        loc = hdr.get("Location") if hdr else None
        print("ERR", path, e, "loc", loc)
