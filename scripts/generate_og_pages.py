#!/usr/bin/env python3
"""
scripts/generate_og_pages.py
Generates static Open Graph preview and redirect stubs for all hadiths in Jami' at-Tirmidhi,
plus sitemap.xml and robots.txt.
"""

import html
import json
import shutil
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
HADITHS_DIR = ROOT_DIR / "data" / "hadiths"
BOOKS_FILE = ROOT_DIR / "data" / "books.json"


def clean_og_pages():
    cleaned = 0
    for entry in ROOT_DIR.iterdir():
        if entry.is_dir() and (entry.name.isdigit() or entry.name.replace(".", "", 1).isdigit()):
            shutil.rmtree(entry)
            cleaned += 1
    print(f"Cleaned {cleaned} generated hadith directory trees.")


def main():
    if "--clean" in sys.argv:
        clean_og_pages()
        return

    base_url = "https://maktabah-maftoohah.github.io/jami-at-tirmidhi"
    banner_url = f"{base_url}/assets/og-banner.jpg"

    total_hadiths = 0
    hadith_files = sorted(HADITHS_DIR.glob("*.json"))
    sitemap_entries = [
        f"  <url>\n    <loc>{base_url}/</loc>\n    <changefreq>weekly</changefreq>\n    <priority>1.0</priority>\n  </url>"
    ]

    if BOOKS_FILE.exists():
        books = json.loads(BOOKS_FILE.read_text(encoding="utf-8"))
        for b in books:
            bnum = b.get("book_number")
            if bnum is not None:
                sitemap_entries.append(
                    f"  <url>\n    <loc>{base_url}/?book={bnum}</loc>\n    <changefreq>monthly</changefreq>\n    <priority>0.8</priority>\n  </url>"
                )

    for hfile in hadith_files:
        hadiths = json.loads(hfile.read_text(encoding="utf-8"))
        for h in hadiths:
            hnum = str(h.get("hadith_number", "")).strip()
            if not hnum:
                continue
            total_hadiths += 1
            out_dir = ROOT_DIR / hnum
            out_dir.mkdir(parents=True, exist_ok=True)

            og_url = f"{base_url}/{hnum}/"
            redirect_target = f"{base_url}/?hadith={hnum}"
            ar_text = (h.get("arabic") or "").strip()
            en_text = (h.get("translation", {}).get("en") or "").strip()
            ms_text = (h.get("translation", {}).get("ms") or "").strip()
            desc_raw = en_text or ms_text or ar_text or f"Jami' at-Tirmidhi Hadith {hnum}"
            desc = html.escape(desc_raw[:200])
            page_title = f"Jami' at-Tirmidhi — Hadith #{hnum}"

            json_ld = json.dumps({
                "@context": "https://schema.org",
                "@type": "CreativeWork",
                "name": page_title,
                "inLanguage": ["ar", "ms", "en"],
                "url": og_url,
                "isPartOf": {
                    "@type": "Collection",
                    "name": "Jami' at-Tirmidhi",
                    "url": f"{base_url}/",
                },
            }, ensure_ascii=False)

            html_content = f"""<!DOCTYPE html>
<html lang="ms" dir="ltr">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(page_title)}</title>
  <meta name="description" content="{desc}">
  <link rel="canonical" href="{og_url}">
  <link rel="alternate" hreflang="ms" href="{base_url}/?lang=ms&hadith={hnum}">
  <link rel="alternate" hreflang="en" href="{base_url}/?lang=en&hadith={hnum}">
  <link rel="alternate" hreflang="ar" href="{base_url}/?lang=ar&hadith={hnum}">
  <link rel="alternate" hreflang="x-default" href="{og_url}">
  <meta property="og:type" content="article">
  <meta property="og:title" content="{html.escape(page_title)}">
  <meta property="og:description" content="{desc}">
  <meta property="og:url" content="{og_url}">
  <meta property="og:image" content="{banner_url}">
  <meta name="twitter:card" content="summary_large_image">
  <meta http-equiv="refresh" content="0; url={redirect_target}">
  <script type="application/ld+json">{json_ld}</script>
</head>
<body>
  <p>Redirecting to <a href="{redirect_target}">{html.escape(page_title)}</a>...</p>
  <script>window.location.replace({json.dumps(redirect_target)});</script>
</body>
</html>
"""
            (out_dir / "index.html").write_text(html_content, encoding="utf-8", newline="\n")
            sitemap_entries.append(
                f"  <url>\n    <loc>{og_url}</loc>\n    <changefreq>monthly</changefreq>\n    <priority>0.6</priority>\n  </url>"
            )

    sitemap_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(sitemap_entries)
        + "\n</urlset>\n"
    )
    (ROOT_DIR / "sitemap.xml").write_text(sitemap_xml, encoding="utf-8", newline="\n")

    robots_txt = f"User-agent: *\nAllow: /\nSitemap: {base_url}/sitemap.xml\n"
    (ROOT_DIR / "robots.txt").write_text(robots_txt, encoding="utf-8", newline="\n")
    print(f"Generated {total_hadiths} static OG pages and updated sitemap.xml/robots.txt.")


if __name__ == "__main__":
    main()
