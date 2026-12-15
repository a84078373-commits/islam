# -*- coding: utf-8 -*-
"""
تنزيل التفريغات المتاحة علناً لقائمة الدعاة إلى:
  transcripts_download/<اسم_الشخص>/
"""
from __future__ import annotations

import concurrent.futures
import http.client
import json
import re
import socket
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from html import unescape
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Desktop\islam\transcripts_download")
LOG = ROOT / "_download_log.txt"
MANIFEST = ROOT / "_manifest.json"
UA = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
}
ARCHIVE_IP = "207.241.224.2"
SSL_CTX = ssl.create_default_context()
SSL_CTX.check_hostname = False
SSL_CTX.verify_mode = ssl.CERT_NONE
DNS_CACHE: dict[str, str] = {"archive.org": ARCHIVE_IP, "www.archive.org": ARCHIVE_IP}

SPEAKERS_ILMPRO = [
    ("عثمان_الخميس", "%D8%B9%D8%AB%D9%85%D8%A7%D9%86-%D8%A7%D9%84%D8%AE%D9%85%D9%8A%D8%B3"),
    ("محمد_شاهين_التاعب", "%D9%85%D8%AD%D9%85%D8%AF-%D8%B4%D8%A7%D9%87%D9%8A%D9%86-%D8%A7%D9%84%D8%AA%D8%A7%D8%B9%D8%A8"),
    ("أحمد_السيد", "%D8%A3%D8%AD%D9%85%D8%AF-%D8%A7%D9%84%D8%B3%D9%8A%D8%AF"),
]


def log(msg: str) -> None:
    line = f"{time.strftime('%H:%M:%S')} {msg}"
    print(line, flush=True)
    ROOT.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def safe_name(s: str, max_len: int = 120) -> str:
    s = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", s)
    s = re.sub(r"\s+", " ", s).strip(" ._")
    return (s or "untitled")[:max_len]


def resolve_host(host: str) -> str:
    if host in DNS_CACHE:
        return DNS_CACHE[host]
    url = f"https://dns.google/resolve?name={urllib.parse.quote(host)}&type=A"
    data = json.loads(urllib.request.urlopen(url, timeout=30).read())
    answers = data.get("Answer") or []
    for a in answers:
        if a.get("type") == 1 and a.get("data"):
            DNS_CACHE[host] = a["data"]
            return a["data"]
    raise RuntimeError(f"No A record for {host}")


def get_bytes(url: str, headers: dict | None = None, retries: int = 3) -> bytes:
    hdrs = dict(UA)
    if headers:
        hdrs.update(headers)
    last = None
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers=hdrs)
            with urllib.request.urlopen(req, timeout=120, context=SSL_CTX) as r:
                return r.read()
        except Exception as e:
            last = e
            time.sleep(1.2 * (i + 1))
    raise last  # type: ignore


def get_text(url: str, headers: dict | None = None) -> str:
    return get_bytes(url, headers).decode("utf-8", "replace")


def archive_metadata(ident: str) -> dict:
    url = f"https://{ARCHIVE_IP}/metadata/{ident}"
    return json.loads(get_bytes(url, {"Host": "archive.org"}).decode("utf-8", "replace"))


class _CaptureRedirect(urllib.request.HTTPRedirectHandler):
    def __init__(self):
        self.location = None

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        self.location = newurl
        return None


def https_get_via_ip(ip: str, host: str, path: str, query: str = "") -> bytes:
    """TLS to CDN IP with correct SNI/Host (local DNS blocks *.archive.org)."""
    target = path + (f"?{query}" if query else "")

    class _Conn(http.client.HTTPSConnection):
        def connect(self) -> None:  # type: ignore[override]
            sock = socket.create_connection((ip, 443), self.timeout)
            self.sock = self._context.wrap_socket(sock, server_hostname=host)

    conn = _Conn(ip, timeout=180, context=SSL_CTX)
    try:
        conn.request("GET", target, headers={**UA, "Host": host, "Connection": "close"})
        resp = conn.getresponse()
        data = resp.read()
        if resp.status in (301, 302, 303, 307, 308):
            loc = resp.getheader("Location")
            if not loc:
                raise RuntimeError(f"Redirect without Location from {host}")
            parsed = urllib.parse.urlparse(urllib.parse.urljoin(f"https://{host}{target}", loc))
            new_host = parsed.hostname or host
            new_ip = resolve_host(new_host)
            return https_get_via_ip(new_ip, new_host, parsed.path or "/", parsed.query)
        if resp.status >= 400:
            raise RuntimeError(f"HTTP {resp.status} for https://{host}{target}")
        return data
    finally:
        conn.close()


def archive_download_file(ident: str, name: str) -> bytes:
    """Follow IA redirect to CDN, resolve CDN via Google DNS, download via IP+SNI."""
    path = f"/download/{ident}/{urllib.parse.quote(name)}"
    cap = _CaptureRedirect()
    opener = urllib.request.build_opener(cap, urllib.request.HTTPSHandler(context=SSL_CTX))
    req = urllib.request.Request(
        f"https://{ARCHIVE_IP}{path}",
        headers={**UA, "Host": "archive.org"},
    )
    loc = None
    try:
        with opener.open(req, timeout=60) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        loc = cap.location or (e.headers.get("Location") if e.headers else None)
        if not loc:
            raise
    except Exception:
        loc = cap.location
        if not loc:
            raise

    parsed = urllib.parse.urlparse(loc)
    host = parsed.hostname
    if not host:
        raise RuntimeError(f"Bad redirect: {loc}")
    ip = resolve_host(host)
    return https_get_via_ip(ip, host, parsed.path or "/", parsed.query)


def save_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def save_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def strip_html(html: str) -> str:
    html = re.sub(r"(?is)<script[^>]*>.*?</script>", " ", html)
    html = re.sub(r"(?is)<style[^>]*>.*?</style>", " ", html)
    html = re.sub(r"(?is)<br\s*/?>", "\n", html)
    html = re.sub(r"(?is)</p>", "\n\n", html)
    html = re.sub(r"(?is)</div>", "\n", html)
    html = re.sub(r"(?is)<[^>]+>", " ", html)
    html = unescape(html)
    html = re.sub(r"[ \t]+\n", "\n", html)
    html = re.sub(r"\n{3,}", "\n\n", html)
    html = re.sub(r"[ \t]{2,}", " ", html)
    return html.strip()


def download_archive_item(ident: str, out_dir: Path, exts: tuple[str, ...]) -> int:
    meta = archive_metadata(ident)
    files = meta.get("files") or []
    n = 0
    for f in files:
        name = f.get("name") or ""
        low = name.lower()
        if not any(low.endswith(e) for e in exts):
            continue
        if any(x in low for x in ("_jp2", "_hocr", "_djvu.xml", "scandata", "page_numbers", "_chocr")):
            continue
        dest = out_dir / safe_name(name)
        if dest.exists() and dest.stat().st_size > 0:
            n += 1
            continue
        log(f"  archive {ident}: {name}")
        try:
            data = archive_download_file(ident, name)
            save_bytes(dest, data)
            n += 1
            time.sleep(0.15)
        except Exception as e:
            log(f"  FAIL {name}: {e}")
    return n


def download_archive_sources() -> dict:
    counts = {}
    counts["ذاكر_نايك_archive"] = download_archive_item(
        "DrZakirNaikLectureTranscripts",
        ROOT / "ذاكر_نايك" / "archive_org",
        (".txt", ".doc", ".docx", ".pdf", ".epub"),
    )
    counts["ذاكر_نايك_debate"] = download_archive_item(
        "ravishankarzakirnaikdebatetranscriptcomplete_202003_113_A",
        ROOT / "ذاكر_نايك" / "archive_debate_ravi",
        (".txt", ".pdf"),
    )
    # consolidated + per-episode texts/pdfs
    counts["إياد_القنيبي_archive"] = download_archive_item(
        "omma2why_yqeen",
        ROOT / "إياد_القنيبي" / "رحلة_اليقين_archive",
        (".txt", ".pdf", ".docx"),
    )
    return counts


def download_zakir_site() -> int:
    out = ROOT / "ذاكر_نايك" / "zakirnaik_com"
    sitemap = get_text("https://zakirnaik.com/page-sitemap.xml")
    locs = re.findall(r"<loc>([^<]+)</loc>", sitemap)
    urls = []
    for u in locs:
        ul = u.lower()
        if any(k in ul for k in ("-lecture", "lecture-", "ramdhaan-lecture", "debate-", "-book", "book-")):
            if "videos-lecture" in ul or "public-lectures-" in ul or "socialmedia" in ul:
                continue
            urls.append(u.rstrip("/") + "/")
    urls = sorted(set(urls))
    log(f"zakir site pages: {len(urls)}")
    n = 0
    for url in urls:
        slug = safe_name(url.rstrip("/").split("/")[-1] or "page")
        dest = out / f"{slug}.txt"
        if dest.exists() and dest.stat().st_size > 500:
            n += 1
            continue
        try:
            html = get_text(url)
            m = re.search(
                r"(?is)<(?:article|div)[^>]*(?:entry-content|post-content|elementor-widget-theme-post-content)[^>]*>([\s\S]*?)</(?:article|div)>",
                html,
            )
            body = m.group(1) if m else html
            text = strip_html(body)
            if len(text) < 800:
                continue
            title_m = re.search(r"<title>([^<]+)</title>", html, re.I)
            title = unescape(title_m.group(1)).strip() if title_m else slug
            save_text(dest, f"SOURCE: {url}\nTITLE: {title}\n\n{text}\n")
            n += 1
            if n % 10 == 0:
                log(f"  zakir site saved {n}/{len(urls)}")
            time.sleep(0.2)
        except Exception as e:
            log(f"  FAIL zakir {url}: {e}")
    return n


def ilmpro_speaker_series(slug: str) -> list[str]:
    html = get_text(f"https://www.ilmpro.com/transcripts/speaker/{slug}/")
    return sorted(set(re.findall(r'href="(/transcripts/series/\d+/)"', html)))


def ilmpro_series_lessons(series_path: str) -> list[tuple[str, str, str]]:
    html = get_text(f"https://www.ilmpro.com{series_path}")
    title_m = re.search(r"<h1[^>]*>([\s\S]*?)</h1>", html)
    series_title = strip_html(title_m.group(1)) if title_m else series_path.strip("/").split("/")[-1]
    lessons = []
    for m in re.finditer(
        r'<div class="tr-lesson"><span class="n">\d+</span><a href="(/transcripts/lesson/\d+/)">([^<]+)</a>',
        html,
    ):
        lessons.append((m.group(1), unescape(m.group(2)).strip(), series_title))
    return lessons


def ilmpro_lesson_text(lesson_path: str) -> tuple[str, str]:
    html = get_text(f"https://www.ilmpro.com{lesson_path}")
    title_m = re.search(r"<h1[^>]*>([\s\S]*?)</h1>", html)
    title = strip_html(title_m.group(1)) if title_m else lesson_path
    cues = re.findall(
        r'<div class="tr-cue"[^>]*>\s*<span class="ts">([^<]*)</span>\s*<span class="tx">([\s\S]*?)</span>\s*</div>',
        html,
    )
    if not cues:
        txs = re.findall(r'<span class="tx">([\s\S]*?)</span>', html)
        text = "\n".join(unescape(re.sub(r"<[^>]+>", "", t)).strip() for t in txs if t.strip())
    else:
        lines = []
        for ts, tx in cues:
            tx = unescape(re.sub(r"<[^>]+>", "", tx)).strip()
            lines.append(f"[{ts}] {tx}")
        text = "\n".join(lines)
    return title, text


def download_ilmpro_speaker(name: str, slug: str, workers: int = 8) -> int:
    out = ROOT / name / "ilmpro"
    series_list = ilmpro_speaker_series(slug)
    log(f"IlmPro {name}: {len(series_list)} series")
    jobs: list[tuple[str, str, str]] = []
    for sp in series_list:
        try:
            jobs.extend(ilmpro_series_lessons(sp))
            time.sleep(0.1)
        except Exception as e:
            log(f"  series FAIL {sp}: {e}")
    log(f"IlmPro {name}: {len(jobs)} lessons queued")

    done = 0

    def one(job: tuple[str, str, str]) -> int:
        path, title, series_title = job
        folder = out / safe_name(series_title)
        lid = path.strip("/").split("/")[-1]
        dest = folder / f"{safe_name(lid + '_' + title)}.txt"
        if dest.exists() and dest.stat().st_size > 200:
            return 1
        try:
            t, text = ilmpro_lesson_text(path)
            if len(text) < 50:
                return 0
            save_text(
                dest,
                f"SOURCE: https://www.ilmpro.com{path}\nSPEAKER: {name}\nSERIES: {series_title}\nTITLE: {t}\n\n{text}\n",
            )
            return 1
        except Exception as e:
            log(f"  lesson FAIL {path}: {e}")
            return 0

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(one, j) for j in jobs]
        for i, fut in enumerate(concurrent.futures.as_completed(futs), 1):
            done += fut.result()
            if i % 25 == 0 or i == len(futs):
                log(f"  IlmPro {name}: {i}/{len(futs)} processed, saved~{done}")
    return done


def download_shabir_sample() -> int:
    out = ROOT / "شبير_علي"
    urls = [
        "https://www.reasonablefaith.org/media/debates/the-concept-of-god-in-islam-and-christianity",
    ]
    n = 0
    for url in urls:
        try:
            html = get_text(url)
            text = strip_html(html)
            if len(text) < 1000:
                continue
            dest = out / f"{safe_name(url.rstrip('/').split('/')[-1])}.txt"
            save_text(dest, f"SOURCE: {url}\n\n{text}\n")
            n += 1
        except Exception as e:
            log(f"shabir FAIL: {e}")
    return n


def count_files(person_dir: Path) -> int:
    if not person_dir.exists():
        return 0
    return sum(1 for p in person_dir.rglob("*") if p.is_file())


def write_readme(counts: dict) -> None:
    lines = [
        "جرد التفريغات المنزّلة",
        "========================",
        "",
        "المجلد: transcripts_download",
        "",
        "عدد الملفات لكل شخصية:",
    ]
    for k, v in counts.items():
        lines.append(f"- {k}: {v}")
    lines += [
        "",
        "ملاحظات:",
        "- IlmPro: تفريغات آلية غالباً (غير مراجعة بشرياً بالضرورة).",
        "- ذاكر نايك: ملفات أرشيف + صفحات نصوص من zakirnaik.com.",
        "- إياد القنيبي: سلسلة رحلة اليقين من Internet Archive.",
        "- أحمد ديدات: الموقع غير متاح حالياً (DEPLOYMENT_NOT_FOUND).",
        "- باقي القائمة (Speakers Corner وغيره): لا يوجد أرشيف تفريغ مجمّع قابل للتنزيل السهل.",
        "",
    ]
    save_text(ROOT / "README.txt", "\n".join(lines))


def main() -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    if LOG.exists():
        LOG.write_text("", encoding="utf-8")
    log("=== START transcript download ===")
    summary: dict = {}

    log("--- Archive.org ---")
    try:
        summary.update(download_archive_sources())
    except Exception as e:
        log(f"archive FAIL: {e}")

    log("--- Zakir naik.com ---")
    try:
        summary["ذاكر_نايك_site"] = download_zakir_site()
    except Exception as e:
        log(f"zakir site FAIL: {e}")

    log("--- Shabir Ali sample ---")
    summary["شبير_علي"] = download_shabir_sample()

    log("--- IlmPro speakers ---")
    for name, slug in SPEAKERS_ILMPRO:
        try:
            summary[f"{name}_ilmpro"] = download_ilmpro_speaker(name, slug)
        except Exception as e:
            log(f"IlmPro {name} FAIL: {e}")

    people = [
        "ذاكر_نايك",
        "إياد_القنيبي",
        "عثمان_الخميس",
        "محمد_شاهين_التاعب",
        "أحمد_السيد",
        "شبير_علي",
    ]
    counts = {p: count_files(ROOT / p) for p in people}
    summary["file_counts"] = counts
    summary["note"] = (
        "IlmPro غالباً آلي. ديدات غير متاح. الباقون يحتاجون تفريغاً ذاتياً."
    )
    save_text(MANIFEST, json.dumps(summary, ensure_ascii=False, indent=2))
    write_readme(counts)
    log("=== DONE ===")
    log(json.dumps(counts, ensure_ascii=False))


if __name__ == "__main__":
    main()
