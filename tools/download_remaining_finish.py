# -*- coding: utf-8 -*-
"""إكمال تنزيل الباقي مع تحقق اسم المتحدث وتحديد سقف الصفحات."""
from __future__ import annotations

import concurrent.futures
import json
import re
import ssl
import time
import urllib.request
from html import unescape
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Desktop\islam\transcripts_download")
LOG = ROOT / "_download_remaining_log.txt"
UA = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
}
SSL_CTX = ssl.create_default_context()

# name tokens that must appear on speaker media listing page title/header
TODO = [
    ("سامي_عامري", "112", ["عامري"], 50),
    ("عبدالله_العجيري", "52", ["عجيري"], 30),
    ("هيثم_طلعت", "113", ["طلعت"], 50),
    ("منقذ_السقار", "11", ["سقار", "منقذ"], 40),
    ("إياد_القنيبي", "2", ["قنيبي"], 40),
]


def log(msg: str) -> None:
    line = f"{time.strftime('%H:%M:%S')} {msg}"
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def safe_name(s: str, max_len: int = 120) -> str:
    s = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", s)
    s = re.sub(r"\s+", " ", s).strip(" ._")
    return (s or "untitled")[:max_len]


def get_text(url: str, retries: int = 3) -> str:
    last = None
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=90, context=SSL_CTX) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            last = e
            time.sleep(1.2 * (i + 1))
    raise last  # type: ignore


def save_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def list_media(speaker_id: str, tokens: list[str], max_pages: int) -> list[tuple[str, str]]:
    items = []
    seen = set()
    for page in range(1, max_pages + 1):
        html = get_text(f"https://faqieh.com/ar/speakers/{speaker_id}?tab=media&page={page}")
        # ensure page is for this speaker
        head = html[:8000]
        if not any(t in head for t in tokens):
            log(f"  stop page={page}: speaker tokens missing")
            break
        found = re.findall(
            r'data-media-transition-link="(\d+)"[^>]*>\s*([\s\S]*?)\s*</a>',
            html,
        )
        new = 0
        for mid, title_html in found:
            if mid in seen:
                continue
            seen.add(mid)
            title = unescape(re.sub(r"<[^>]+>", "", title_html)).strip()
            title = re.sub(r"\s+", " ", title)
            items.append((mid, title or mid))
            new += 1
        log(f"  list speaker={speaker_id} page={page}: +{new} total={len(items)}")
        if new == 0:
            break
        time.sleep(0.1)
    return items


def transcript(media_id: str) -> tuple[str, str]:
    html = get_text(f"https://faqieh.com/ar/media/{media_id}/transcript_segments")
    title_m = re.search(r"<title[^>]*>([^<]+)</title>", html)
    title = unescape(title_m.group(1)).split("|")[0].strip() if title_m else media_id
    segs = re.findall(r"data-transcript-segment-content>\s*([\s\S]*?)\s*</p>", html)
    texts = [unescape(re.sub(r"<[^>]+>", "", s)).strip() for s in segs]
    texts = [t for t in texts if t]
    return title, "\n\n".join(texts)


def download_speaker(folder: str, sid: str, tokens: list[str], max_pages: int, workers: int = 8) -> int:
    out = ROOT / folder / "faqieh"
    items = list_media(sid, tokens, max_pages)
    log(f"Download {folder}: {len(items)} items")

    def one(item):
        mid, title = item
        dest = out / f"{safe_name(mid + '_' + title)}.txt"
        if dest.exists() and dest.stat().st_size > 200:
            return 1
        try:
            t, text = transcript(mid)
            if len(text) < 80:
                return 0
            # soft check: title page should mention speaker token somehow OR keep anyway
            save_text(
                dest,
                f"SOURCE: https://faqieh.com/ar/media/{mid}\nSPEAKER: {folder}\nTITLE: {t}\n\n{text}\n",
            )
            return 1
        except Exception as e:
            log(f"  FAIL {mid}: {e}")
            return 0

    done = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(one, it) for it in items]
        for i, fut in enumerate(concurrent.futures.as_completed(futs), 1):
            done += fut.result()
            if i % 25 == 0 or i == len(futs):
                log(f"  {folder}: {i}/{len(futs)} saved~{done}")
    return done


def finish_sapience_adnan_fahad() -> None:
    # pages that mention Adnan Rashid / Fahad more carefully from index
    index = get_text("https://islamicrevival.github.io/sapience/")
    links = sorted(set(re.findall(r'href="(/sapience/[^"#]+)"', index)))
    mapping = {
        "عدنان_رشيد": ["Adnan_Rashid", "Adnan Rashid"],
        "فهد_تسليم": ["Fahad_Tasleem", "Fahad Tasleem"],
        "صبور_أحمد": ["Subboor"],
    }
    for folder, keys in mapping.items():
        out = ROOT / folder / "sapience"
        n = 0
        for link in links:
            slug = link.split("/sapience/")[-1]
            if not any(k.lower().replace(" ", "_") in slug.lower() or k.lower() in unescape(slug).lower() for k in keys):
                continue
            dest = out / f"{safe_name(slug)}.txt"
            if dest.exists() and dest.stat().st_size > 500:
                n += 1
                continue
            url = "https://islamicrevival.github.io" + unescape(link).replace("&amp;", "&")
            try:
                text = get_text(url)
                # strip roughly
                text2 = re.sub(r"(?is)<script[^>]*>.*?</script>", " ", text)
                text2 = re.sub(r"(?is)<[^>]+>", " ", text2)
                text2 = unescape(text2)
                if len(text2) < 800:
                    continue
                save_text(dest, f"SOURCE: {url}\n\n{text2}\n")
                n += 1
            except Exception as e:
                log(f"sapience FAIL {slug}: {e}")
        log(f"sapience {folder}: {n}")


def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    log("=== FINISH remaining ===")
    finish_sapience_adnan_fahad()
    for folder, sid, tokens, max_pages in TODO:
        try:
            download_speaker(folder, sid, tokens, max_pages)
        except Exception as e:
            log(f"{folder} FAIL: {e}")

    people = [t[0] for t in TODO] + [
        "محمد_حجاب",
        "حمزة_تزورتزس",
        "صبور_أحمد",
        "فهد_تسليم",
        "عثمان_لطيف",
        "عدنان_رشيد",
        "سلطان_العميري",
        "أحمد_ديدات",
    ]
    counts = {}
    for p in people:
        d = ROOT / p
        counts[p] = sum(1 for x in d.rglob("*") if x.is_file()) if d.exists() else 0
    save_text(ROOT / "_manifest_remaining.json", json.dumps({"file_counts": counts}, ensure_ascii=False, indent=2))
    log("=== DONE FINISH ===")
    log(json.dumps(counts, ensure_ascii=False))


if __name__ == "__main__":
    main()
