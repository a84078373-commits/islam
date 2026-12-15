# -*- coding: utf-8 -*-
import json
import re
import ssl
import urllib.request
import urllib.parse

UA = {"User-Agent": "Mozilla/5.0"}
SSL = ssl.create_default_context()


def get(url, headers=None):
    req = urllib.request.Request(url, headers=headers or UA)
    return urllib.request.urlopen(req, timeout=60, context=SSL).read().decode("utf-8", "replace")


# Muslim Central API
for url in [
    "https://data.muslimcentral.com/",
    "https://data.muslimcentral.com/speakers/yusuf-estes",
    "https://data.muslimcentral.com/api/speakers/yusuf-estes",
    "https://muslimcentral.com/sitemap.xml",
    "https://podcasts.muslimcentral.com/",
]:
    try:
        h = get(url)
        print("OK", url, len(h), h[:200].replace("\n", " "))
    except Exception as e:
        print("FAIL", url, e)

# faqieh speaker page - look for files / json
h = get("https://faqieh.com/ar/speakers/112")
print("\nFAQIEH files links", re.findall(r'https://files\.faqieh\.com/[^"\']+', h)[:10])
print("data-attrs", re.findall(r'data-[a-z-]+="[^"]{0,80}"', h)[:20])
# search for media ids in scripts
for m in re.findall(r"media[^\"]{0,40}\d{4,}", h)[:20]:
    print("mediaish", m)
# try speaker API
for url in [
    "https://faqieh.com/api/speakers/112",
    "https://faqieh.com/ar/speakers/112.json",
    "https://faqieh.com/api/v1/speakers/112/media",
]:
    try:
        print("API", url, get(url)[:300])
    except Exception as e:
        print("API FAIL", url, e)

# baheth redirect follow
class SmartRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        print("redir", code, newurl)
        return urllib.request.HTTPRedirectHandler.redirect_request(self, req, fp, code, msg, headers, newurl)

opener = urllib.request.build_opener(SmartRedirect)
try:
    r = opener.open(
        urllib.request.Request(
            "https://baheth.ieasybooks.com/ar/speakers/%D9%87%D9%8A%D8%AB%D9%85-%D8%B7%D9%84%D8%B9%D8%AA",
            headers=UA,
        ),
        timeout=60,
    )
    print("baheth final", r.geturl(), len(r.read()))
except Exception as e:
    print("baheth", e)

# zmislamic sultan
try:
    h = get("https://www.zmislamic.com/ar/category/courses/%d8%aa%d9%81%d8%b1%d9%8a%d8%ba-%d8%a7%d9%84%d9%85%d8%ad%d8%a7%d8%b6%d8%b1%d8%a7%d8%aa")
    links = re.findall(r'href="(https://www.zmislamic.com/ar/[^"]+)"', h)
    print("zm", len(links), [l for l in links if "عميري" in l or "سلطان" in urllib.parse.unquote(l)][:10])
    all_art = [l for l in links if "/ar/" in l]
    print("sample", all_art[:10])
except Exception as e:
    print("zm FAIL", e)

# Adnan on sapience - search page text
h = get("https://islamicrevival.github.io/sapience/")
for name in ["Adnan", "Rashid", "Deedat", "Philips", "Estes", "Brown", "Shabir", "Green", "Mansur", "Hashim"]:
    print(name, h.lower().count(name.lower()))
