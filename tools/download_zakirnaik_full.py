# -*- coding: utf-8 -*-
"""
سحب شامل لمحتوى zakirnaik.com — محاضرات، مناظرات، أسئلة، كتب، دورات…
المخرجات: transcripts_download/ذاكر_نايك/zakirnaik_com_full/
"""
from __future__ import annotations

import csv
import json
import re
import time
import urllib.error
import urllib.request
from html import unescape
from pathlib import Path
from urllib.parse import urljoin, urlparse, unquote

ROOT = Path(r"C:\Users\Administrator\Desktop\islam\transcripts_download\ذاكر_نايك\zakirnaik_com_full")
LOG = ROOT / "_download_log.txt"
MANIFEST = ROOT / "_manifest.json"
INDEX_CSV = ROOT / "_index.csv"
UA = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
}
MIN_CHARS = 600  # تجاهل الصفحات شبه الفارغة


def log(msg: str) -> None:
    line = f"{time.strftime('%H:%M:%S')} {msg}"
    print(line, flush=True)
    ROOT.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def safe_name(s: str, max_len: int = 100) -> str:
    s = unescape(s)
    s = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", s)
    s = re.sub(r"\s+", " ", s).strip(" ._")
    return (s or "untitled")[:max_len]


def get_bytes(url: str, retries: int = 3) -> bytes:
    last = None
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.read()
        except Exception as e:
            last = e
            time.sleep(1.2 * (i + 1))
    raise last  # type: ignore


def get_text(url: str) -> str:
    return get_bytes(url).decode("utf-8", "replace")


def classify(url: str) -> str | None:
    """Return folder name or None to skip."""
    path = urlparse(url).path.strip("/").lower()
    if not path:
        return None
    slug = path.split("/")[-1]
    if any(
        k in slug
        for k in (
            "pinterest",
            "photos-",
            "socialmedia",
            "sample-page",
            "latest-update",
        )
    ):
        return None
    if slug.startswith("qa-") or slug.startswith("qa_"):
        return "01_QA_sessions"
    if "debate" in slug:
        return "02_debates"
    if "ramdhaan" in slug or "ramadan" in slug:
        return "03_ramadan_lectures"
    if "public-lectures-" in slug:
        return "05_lecture_indexes_by_region"
    if "videos-lecture" in slug or slug.startswith("videos-"):
        return "06_video_pages"
    if "book" in slug:
        return "07_books_notes"
    if "commonquestion" in slug or "mcq" in slug:
        return "08_common_questions_mcq"
    if "introduction" in slug:
        return "09_introductions"
    if any(
        k in slug
        for k in (
            "idtp",
            "iis-",
            "luminaries",
            "momentous",
            "major-signs",
            "mojorsins",
            "violations",
            "heads-of-state",
            "interaction",
        )
    ):
        return "10_courses_topics_milestones"
    if "-lecture" in slug or slug.endswith("lecture"):
        return "04_public_lectures"
    # keep remaining content pages
    if slug in {"introductions", "idtp"}:
        return "10_courses_topics_milestones"
    return "12_other_site_pages"


def extract_title(html: str) -> str:
    m = re.search(r"<title>([^<]+)</title>", html, re.I)
    if not m:
        return "untitled"
    t = unescape(m.group(1)).strip()
    t = re.sub(r"\s*[|\-–]\s*DR ZAKIR NAIK.*$", "", t, flags=re.I)
    t = re.sub(r"\s*–\s*PEACE TV.*$", "", t, flags=re.I)
    return t.strip() or "untitled"


def extract_main_text(html: str) -> str:
    # drop scripts/styles/nav noise
    html = re.sub(r"(?is)<script[^>]*>.*?</script>", " ", html)
    html = re.sub(r"(?is)<style[^>]*>.*?</style>", " ", html)
    html = re.sub(r"(?is)<noscript[^>]*>.*?</noscript>", " ", html)

    candidates = []
    patterns = [
        r'(?is)<(?:article|div)[^>]*(?:entry-content|post-content|elementor-widget-theme-post-content|elementor-widget-text-editor)[^>]*>([\s\S]*?)</(?:article|div)>',
        r'(?is)<div[^>]*class="[^"]*elementor-widget-container[^"]*"[^>]*>([\s\S]*?)</div>',
        r"(?is)<main[^>]*>([\s\S]*?)</main>",
    ]
    for pat in patterns:
        for m in re.finditer(pat, html):
            candidates.append(m.group(1))

    body = max(candidates, key=len) if candidates else html

    body = re.sub(r"(?is)<br\s*/?>", "\n", body)
    body = re.sub(r"(?is)</p>", "\n\n", body)
    body = re.sub(r"(?is)</h[1-6]>", "\n\n", body)
    body = re.sub(r"(?is)</li>", "\n", body)
    body = re.sub(r"(?is)<[^>]+>", " ", body)
    body = unescape(body)
    body = re.sub(r"[ \t]+\n", "\n", body)
    body = re.sub(r"\n{3,}", "\n\n", body)
    body = re.sub(r"[ \t]{2,}", " ", body)
    return body.strip()


def find_file_links(html: str, page_url: str) -> list[str]:
    links = set()
    for m in re.finditer(r'(?:href|src)="([^"]+)"', html, re.I):
        href = unescape(m.group(1)).strip()
        if not href or href.startswith("#"):
            continue
        full = urljoin(page_url, href)
        low = full.lower()
        if any(low.split("?")[0].endswith(ext) for ext in (".pdf", ".doc", ".docx", ".txt", ".epub", ".zip")):
            links.add(full.split("#")[0])
    return sorted(links)


def download_asset(url: str, dest_dir: Path) -> Path | None:
    name = safe_name(unquote(urlparse(url).path.split("/")[-1]) or "file")
    dest = dest_dir / name
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    try:
        data = get_bytes(url)
        if len(data) < 100:
            return None
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        return dest
    except Exception as e:
        log(f"  asset FAIL {url}: {e}")
        return None


def main() -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    assets_dir = ROOT / "_assets_pdfs_docs"
    LOG.write_text("", encoding="utf-8")
    log("=== START full zakirnaik.com scrape ===")

    sitemap = get_text("https://zakirnaik.com/page-sitemap.xml")
    locs = sorted(set(re.findall(r"<loc>([^<]+)</loc>", sitemap)))
    log(f"sitemap pages: {len(locs)}")

    rows = []
    counts: dict[str, int] = {}
    assets_saved = 0
    skipped = 0

    for i, url in enumerate(locs, 1):
        folder = classify(url)
        if folder is None:
            skipped += 1
            continue
        slug = urlparse(url).path.strip("/").split("/")[-1] or "home"
        out_dir = ROOT / folder
        dest = out_dir / f"{safe_name(slug)}.txt"

        # استئناف: تخطّي المحفوظ مسبقاً
        if dest.exists() and dest.stat().st_size > MIN_CHARS:
            counts[folder] = counts.get(folder, 0) + 1
            # أعد بناء صف الفهرس من الملف إن أمكن
            try:
                head = dest.read_text(encoding="utf-8", errors="replace")[:800]
                title_m = re.search(r"^TITLE:\s*(.+)$", head, re.M)
                title = title_m.group(1).strip() if title_m else slug
                chars = max(0, dest.stat().st_size - 200)
            except Exception:
                title, chars = slug, dest.stat().st_size
            rows.append(
                {
                    "category": folder,
                    "title": title,
                    "slug": slug,
                    "url": url,
                    "chars": chars,
                    "file": str(dest.relative_to(ROOT)),
                    "assets": 0,
                }
            )
            continue

        try:
            html = get_text(url if url.endswith("/") else url + "/")
        except urllib.error.HTTPError as e:
            # try without trailing slash
            try:
                html = get_text(url.rstrip("/"))
            except Exception as e2:
                log(f"FAIL {url}: {e} / {e2}")
                continue
        except Exception as e:
            log(f"FAIL {url}: {e}")
            continue

        title = extract_title(html)
        text = extract_main_text(html)
        file_links = find_file_links(html, url)

        for fl in file_links:
            p = download_asset(fl, assets_dir)
            if p:
                assets_saved += 1

        if len(text) < MIN_CHARS and not file_links:
            skipped += 1
            if i % 50 == 0:
                log(f"progress {i}/{len(locs)} (short skip)")
            time.sleep(0.15)
            continue

        out_dir.mkdir(parents=True, exist_ok=True)
        header = (
            f"SOURCE: {url}\n"
            f"TITLE: {title}\n"
            f"CATEGORY: {folder}\n"
            f"ASSETS: {', '.join(file_links) if file_links else '-'}\n"
            f"{'=' * 60}\n\n"
        )
        dest.write_text(header + text + "\n", encoding="utf-8")
        counts[folder] = counts.get(folder, 0) + 1
        rows.append(
            {
                "category": folder,
                "title": title,
                "slug": slug,
                "url": url,
                "chars": len(text),
                "file": str(dest.relative_to(ROOT)),
                "assets": len(file_links),
            }
        )
        if i % 20 == 0 or counts[folder] <= 2:
            log(f"[{i}/{len(locs)}] {folder}: {slug} ({len(text)} chars)")
        time.sleep(0.18)

    # index CSV
    with INDEX_CSV.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(
            f,
            fieldnames=["category", "title", "slug", "url", "chars", "file", "assets"],
        )
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: (r["category"], r["title"])))

    # README
    lines = [
        "أرشيف شامل من موقع zakirnaik.com",
        "================================",
        "",
        f"تاريخ السحب: {time.strftime('%Y-%m-%d %H:%M')}",
        f"صفحات محفوظة: {len(rows)}",
        f"ملفات PDF/DOC مرفقة: {assets_saved}",
        f"متجاهل (سوشيال/صور/قصير): {skipped}",
        "",
        "التصنيفات:",
    ]
    for k in sorted(counts):
        lines.append(f"  - {k}: {counts[k]}")
    lines += [
        "",
        "الملفات:",
        "  _index.csv     → فهرس كل الصفحات",
        "  _manifest.json → إحصاءات",
        "  _assets_pdfs_docs/ → مرفقات إن وُجدت",
        "",
        "المصدر: https://zakirnaik.com/",
        "ملاحظة: هذا أرشيف للنصوص الظاهرة على الموقع (تفريغات/نصوص محاضرات/كتب).",
        "مقاطع الفيديو نفسها تبقى على يوتيوب/المنصة الرسمية.",
        "",
    ]
    (ROOT / "README.txt").write_text("\n".join(lines), encoding="utf-8")

    manifest = {
        "source": "https://zakirnaik.com/",
        "saved_pages": len(rows),
        "assets": assets_saved,
        "skipped": skipped,
        "by_category": counts,
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    log("=== DONE ===")
    log(json.dumps(manifest, ensure_ascii=False))


if __name__ == "__main__":
    main()
