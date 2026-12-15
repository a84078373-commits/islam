# -*- coding: utf-8 -*-
"""تنزيل تفريغات باقي الشيوخ من المصادر المتاحة."""
from __future__ import annotations

import concurrent.futures
import json
import re
import ssl
import time
import urllib.parse
import urllib.request
from html import unescape
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Desktop\islam\transcripts_download")
LOG = ROOT / "_download_remaining_log.txt"
MANIFEST = ROOT / "_manifest_remaining.json"
UA = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
}
SSL_CTX = ssl.create_default_context()

# Faqieh speaker IDs verified via search
FAQIEH_SPEAKERS = [
    ("سامي_عامري", "112"),
    ("عبدالله_العجيري", "52"),
    ("هيثم_طلعت", "113"),
    ("منقذ_السقار", "11"),
    ("إياد_القنيبي", "2"),  # extras beyond archive
]

# Sapience name -> folder (match if keyword in page slug/title)
SAPIENCE_MAP = [
    ("محمد_حجاب", ["Hijab", "Mohammed_Hijab", "Mohammad_Hijab"]),
    ("حمزة_تزورتزس", ["Tzortzis", "Hamza_Andreas"]),
    ("صبور_أحمد", ["Subboor", "Subboor_Ahmad"]),
    ("فهد_تسليم", ["Fahad_Tasleem", "Fahad Tasleem"]),
    ("عثمان_لطيف", ["Osman_Latiff", "Latiff"]),
    ("عدنان_رشيد", ["Adnan_Rashid", "Adnan Rashid"]),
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


def get_bytes(url: str, retries: int = 3) -> bytes:
    last = None
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=120, context=SSL_CTX) as r:
                return r.read()
        except Exception as e:
            last = e
            time.sleep(1.2 * (i + 1))
    raise last  # type: ignore


def get_text(url: str) -> str:
    return get_bytes(url).decode("utf-8", "replace")


def save_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def strip_html(html: str) -> str:
    html = re.sub(r"(?is)<script[^>]*>.*?</script>", " ", html)
    html = re.sub(r"(?is)<style[^>]*>.*?</style>", " ", html)
    html = re.sub(r"(?is)<br\s*/?>", "\n", html)
    html = re.sub(r"(?is)</p>", "\n\n", html)
    html = re.sub(r"(?is)<[^>]+>", " ", html)
    html = unescape(html)
    html = re.sub(r"\n{3,}", "\n\n", html)
    html = re.sub(r"[ \t]{2,}", " ", html)
    return html.strip()


# ---------- Faqieh ----------
def faqieh_list_media(speaker_id: str, max_pages: int = 80) -> list[tuple[str, str]]:
    """Return list of (media_id, title)."""
    items: list[tuple[str, str]] = []
    seen = set()
    for page in range(1, max_pages + 1):
        url = f"https://faqieh.com/ar/speakers/{speaker_id}?tab=media&page={page}"
        html = get_text(url)
        # primary cards
        found = re.findall(
            r'data-media-transition-link="(\d+)"[^>]*>\s*([\s\S]*?)\s*</a>',
            html,
        )
        if not found:
            # fallback
            found2 = re.findall(r'data-media-transition-link="(\d+)"', html)
            found = [(m, m) for m in found2]
        new = 0
        for mid, title_html in found:
            if mid in seen:
                continue
            seen.add(mid)
            title = unescape(re.sub(r"<[^>]+>", "", title_html)).strip()
            title = re.sub(r"\s+", " ", title)
            items.append((mid, title or mid))
            new += 1
        log(f"  faqieh speaker={speaker_id} page={page}: +{new} (total {len(items)})")
        if new == 0:
            break
        time.sleep(0.15)
    return items


def faqieh_transcript(media_id: str) -> tuple[str, str]:
    url = f"https://faqieh.com/ar/media/{media_id}/transcript_segments"
    html = get_text(url)
    title_m = re.search(r"<title[^>]*>([^<]+)</title>", html)
    title = unescape(title_m.group(1)).split("|")[0].strip() if title_m else media_id
    segs = re.findall(r"data-transcript-segment-content>\s*([\s\S]*?)\s*</p>", html)
    texts = []
    for s in segs:
        t = unescape(re.sub(r"<[^>]+>", "", s)).strip()
        if t:
            texts.append(t)
    return title, "\n\n".join(texts)


def download_faqieh_speaker(folder: str, speaker_id: str, workers: int = 6) -> int:
    out = ROOT / folder / "faqieh"
    items = faqieh_list_media(speaker_id)
    log(f"Faqieh {folder}: {len(items)} media")

    def one(item: tuple[str, str]) -> int:
        mid, title = item
        dest = out / f"{safe_name(mid + '_' + title)}.txt"
        if dest.exists() and dest.stat().st_size > 200:
            return 1
        try:
            t, text = faqieh_transcript(mid)
            if len(text) < 80:
                return 0
            save_text(
                dest,
                f"SOURCE: https://faqieh.com/ar/media/{mid}\nSPEAKER: {folder}\nTITLE: {t}\n\n{text}\n",
            )
            return 1
        except Exception as e:
            log(f"  faqieh FAIL {mid}: {e}")
            return 0

    done = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(one, it) for it in items]
        for i, fut in enumerate(concurrent.futures.as_completed(futs), 1):
            done += fut.result()
            if i % 20 == 0 or i == len(futs):
                log(f"  Faqieh {folder}: {i}/{len(futs)} processed, saved~{done}")
    return done


# ---------- Sapience / Islamic Revival ----------
def download_sapience() -> dict[str, int]:
    index = get_text("https://islamicrevival.github.io/sapience/")
    links = sorted(set(re.findall(r'href="(/sapience/[^"#]+)"', index)))
    log(f"Sapience pages: {len(links)}")
    counts = {folder: 0 for folder, _ in SAPIENCE_MAP}
    # also catch pages mentioning multiple speakers -> save under each match once primary
    for link in links:
        slug = link.split("/sapience/")[-1]
        targets = []
        for folder, keys in SAPIENCE_MAP:
            if any(k.lower() in slug.lower() or k.lower().replace("_", " ") in slug.lower() for k in keys):
                targets.append(folder)
        if not targets:
            continue
        # primary = first match in map order
        folder = targets[0]
        dest = ROOT / folder / "sapience" / f"{safe_name(slug)}.txt"
        if dest.exists() and dest.stat().st_size > 500:
            counts[folder] += 1
            continue
        url = "https://islamicrevival.github.io" + unescape(link).replace("&amp;", "&")
        try:
            html = get_text(url)
            # prefer full transcript section if marked
            text = strip_html(html)
            if len(text) < 800:
                continue
            save_text(dest, f"SOURCE: {url}\nSPEAKERS: {', '.join(targets)}\n\n{text}\n")
            counts[folder] += 1
            if sum(counts.values()) % 10 == 0:
                log(f"  sapience saved so far {counts}")
            time.sleep(0.12)
        except Exception as e:
            log(f"  sapience FAIL {slug}: {e}")
    return counts


# ---------- ZM Islamic (سلطان العميري) ----------
def download_zm_umairi() -> int:
    out = ROOT / "سلطان_العميري" / "zmislamic"
    urls = [
        "https://www.zmislamic.com/ar/2024/04/28/%d8%aa%d9%81%d8%b1%d9%8a%d8%ba-%d9%85%d8%ad%d8%a7%d8%b6%d8%b1%d8%a9-%d9%85%d8%af%d8%ae%d9%84-%d8%a5%d9%84%d9%89-%d8%af%d8%b1%d8%a7%d8%b3%d8%a9-%d8%b9%d9%84%d9%85-%d8%a7%d9%84%d8%a3%d8%af%d9%8a%d8%a7/",
        "https://www.zmislamic.com/ar/2022/08/29/%d8%aa%d9%81%d8%b1%d9%8a%d8%ba-%d9%85%d8%ad%d8%a7%d8%b6%d8%b1%d8%a9-%d8%aa%d9%83%d9%88%d9%8a%d9%86-%d8%a7%d9%84%d8%b9%d9%82%d9%84%d9%8a%d8%a9-%d8%a7%d9%84%d9%86%d8%a7%d9%82%d8%af%d8%a9-%d9%84/",
    ]
    # also crawl category
    try:
        cat = get_text(
            "https://www.zmislamic.com/ar/category/courses/%d8%aa%d9%81%d8%b1%d9%8a%d8%ba-%d8%a7%d9%84%d9%85%d8%ad%d8%a7%d8%b6%d8%b1%d8%a7%d8%aa"
        )
        for u in re.findall(r'href="(https://www\.zmislamic\.com/ar/\d{4}/\d{2}/\d{2}/[^"]+)"', cat):
            if u not in urls:
                urls.append(u)
    except Exception as e:
        log(f"zm category FAIL: {e}")

    n = 0
    for url in urls:
        try:
            html = get_text(url)
            if "عميري" not in html and "العميري" not in html:
                # still keep if in known urls
                if "عميري" not in urllib.parse.unquote(url):
                    continue
            text = strip_html(html)
            if len(text) < 500:
                continue
            slug = safe_name(url.rstrip("/").split("/")[-1] or f"page_{n}")
            dest = out / f"{slug}.txt"
            save_text(dest, f"SOURCE: {url}\n\n{text}\n")
            n += 1
        except Exception as e:
            log(f"zm FAIL {url}: {e}")
    return n


# ---------- Muslim Central known episode pages (AI transcripts) ----------
def download_muslimcentral_samples() -> dict[str, int]:
    """MC is SPA-heavy; grab known working episode URLs with AI transcripts."""
    catalog = {
        "يوسف_إستس": [
            "https://muslimcentral.com/yusha-evans-interview-sheikh-yusuf-estes-and-mutahhir-sabree/",
        ],
        "يوشع_إيفانز": [
            "https://muslimcentral.com/the-deen-show-why-joshal-evans-chose-islam",
            "https://muslimcentral.com/yusha-evans-why-i-am-a-muslim",
            "https://muslimcentral.com/yusha-evans-interview-sheikh-yusuf-estes-and-mutahhir-sabree/",
        ],
        "بلال_فيلبس": [
            "https://muslimcentral.com/bilal-philips-tafseer-of-soorah-takaathur/",
        ],
        "عدنان_رشيد": [
            "https://muslimcentral.com/adnan-rashid-crusaders-in-london-with-hamza-tzortzis",
        ],
        "حمزة_تزورتزس": [
            "https://muslimcentral.com/hamza-tzortzis-debate-atheism-islam-rational",
            "https://muslimcentral.com/adnan-rashid-crusaders-in-london-with-hamza-tzortzis",
        ],
        "عبدالرحيم_غرين": [
            "https://muslimcentral.com/audio/abdur-raheem-green",
        ],
    }
    # try discover more via site search pages if any static
    counts = {k: 0 for k in catalog}
    for folder, urls in catalog.items():
        out = ROOT / folder / "muslimcentral"
        for url in urls:
            slug = safe_name(url.rstrip("/").split("/")[-1])
            dest = out / f"{slug}.txt"
            if dest.exists() and dest.stat().st_size > 500:
                counts[folder] += 1
                continue
            try:
                html = get_text(url)
                # extract AI transcript region if present
                m = re.search(
                    r"(?is)(?:AI Transcript|Transcript)([\s\S]{200,})",
                    html,
                )
                body = m.group(0) if m else html
                text = strip_html(body)
                if len(text) < 500:
                    continue
                save_text(dest, f"SOURCE: {url}\n\n{text}\n")
                counts[folder] += 1
            except Exception as e:
                log(f"MC FAIL {url}: {e}")
    return counts


# ---------- Archive Deedat search ----------
def download_deedat_archive() -> int:
    """Try Internet Archive search for Deedat transcripts via IP+DNS trick."""
    from download_transcripts import archive_metadata, archive_download_file, ARCHIVE_IP, resolve_host, https_get_via_ip

    out = ROOT / "أحمد_ديدات" / "archive_org"
    out.mkdir(parents=True, exist_ok=True)
    # known / search metadata
    candidates = [
        "AhmedDeedatDebateTranscripts",
        "ahmed-deedat-debates",
        "DeedatDebates",
    ]
    # search API
    try:
        q = urllib.parse.quote('أحمد ديدات تفريغ OR "Ahmed Deedat" transcript')
        url = f"https://{ARCHIVE_IP}/advancedsearch.php?q={q}&fl[]=identifier&fl[]=title&rows=30&page=1&output=json"
        # advancedsearch may need Host
        raw = get_bytes_host(url, "archive.org") if False else None
    except Exception:
        pass

    # Use Google DNS + CDN download for any found identifiers via search endpoint
    try:
        search_url = (
            f"https://{ARCHIVE_IP}/advancedsearch.php?"
            + urllib.parse.urlencode(
                {
                    "q": 'title:(Deedat transcript) OR title:(Ahmed Deedat debate transcript)',
                    "fl[]": "identifier",
                    "fl[]": "title",
                    "rows": "25",
                    "page": "1",
                    "output": "json",
                },
                doseq=True,
            )
        )
        # manual
        import http.client
        import socket

        class _Conn(http.client.HTTPSConnection):
            def connect(self):
                sock = socket.create_connection((ARCHIVE_IP, 443), self.timeout)
                self.sock = SSL_CTX.wrap_socket(sock, server_hostname="archive.org")

        conn = _Conn(ARCHIVE_IP, timeout=60, context=SSL_CTX)
        path = (
            "/advancedsearch.php?q="
            + urllib.parse.quote('creator:"Ahmed Deedat" AND (transcript OR text)')
            + "&fl[]=identifier&fl[]=title&rows=20&page=1&output=json"
        )
        conn.request("GET", path, headers={**UA, "Host": "archive.org"})
        resp = conn.getresponse()
        data = resp.read()
        conn.close()
        js = json.loads(data.decode("utf-8", "replace"))
        docs = (((js.get("response") or {}).get("docs")) or [])
        log(f"Deedat archive search hits: {len(docs)}")
        n = 0
        for doc in docs:
            ident = doc.get("identifier")
            if not ident:
                continue
            try:
                meta = archive_metadata(ident)
                files = meta.get("files") or []
                for f in files:
                    name = f.get("name") or ""
                    low = name.lower()
                    if not any(low.endswith(e) for e in (".txt", ".pdf", ".doc", ".docx")):
                        continue
                    if any(x in low for x in ("_jp2", "_hocr", "_djvu.xml", "scandata")):
                        continue
                    dest = out / safe_name(f"{ident}__{name}")
                    if dest.exists() and dest.stat().st_size > 0:
                        n += 1
                        continue
                    data = archive_download_file(ident, name)
                    dest.write_bytes(data)
                    n += 1
                    log(f"  deedat archive: {ident}/{name}")
            except Exception as e:
                log(f"  deedat item FAIL {ident}: {e}")
        return n
    except Exception as e:
        log(f"Deedat archive FAIL: {e}")
        return 0


def get_bytes_host(url: str, host: str) -> bytes:
    raise NotImplementedError


def count_files(person_dir: Path) -> int:
    if not person_dir.exists():
        return 0
    return sum(1 for p in person_dir.rglob("*") if p.is_file())


def main() -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    LOG.write_text("", encoding="utf-8")
    log("=== START remaining transcripts ===")
    summary: dict = {}

    # import archive helpers
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parent))

    log("--- Sapience ---")
    try:
        summary["sapience"] = download_sapience()
    except Exception as e:
        log(f"sapience FAIL: {e}")

    log("--- ZM Umairi ---")
    try:
        summary["سلطان_العميري"] = download_zm_umairi()
    except Exception as e:
        log(f"zm FAIL: {e}")

    log("--- Muslim Central samples ---")
    try:
        summary["muslimcentral"] = download_muslimcentral_samples()
    except Exception as e:
        log(f"MC FAIL: {e}")

    log("--- Deedat Archive search ---")
    try:
        summary["أحمد_ديدات"] = download_deedat_archive()
    except Exception as e:
        log(f"deedat FAIL: {e}")

    log("--- Faqieh speakers ---")
    for folder, sid in FAQIEH_SPEAKERS:
        try:
            summary[f"{folder}_faqieh"] = download_faqieh_speaker(folder, sid)
        except Exception as e:
            log(f"Faqieh {folder} FAIL: {e}")

    people = [
        "سامي_عامري",
        "عبدالله_العجيري",
        "هيثم_طلعت",
        "منقذ_السقار",
        "إياد_القنيبي",
        "محمد_حجاب",
        "حمزة_تزورتزس",
        "صبور_أحمد",
        "فهد_تسليم",
        "عثمان_لطيف",
        "عدنان_رشيد",
        "سلطان_العميري",
        "يوسف_إستس",
        "يوشع_إيفانز",
        "بلال_فيلبس",
        "أحمد_ديدات",
    ]
    counts = {p: count_files(ROOT / p) for p in people}
    summary["file_counts"] = counts
    save_text(MANIFEST, json.dumps(summary, ensure_ascii=False, indent=2))

    # update readme append
    lines = ["", "==== تحديث باقي الشيوخ ====", ""]
    for k, v in counts.items():
        lines.append(f"- {k}: {v}")
    with (ROOT / "README.txt").open("a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    log("=== DONE remaining ===")
    log(json.dumps(counts, ensure_ascii=False))


if __name__ == "__main__":
    main()
