#!/usr/bin/env python3
import json
from pathlib import Path


def test_project():
    root = Path(__file__).resolve().parent.parent

    required_files = [
        "index.html",
        "404.html",
        "AGENTS.md",
        ".nojekyll",
        "manifest.webmanifest",
        "sw.js",
        "icon.svg",
        "robots.txt",
        "sitemap.xml",
        "js/app.js",
        "css/main.css",
        "assets/og-banner.jpg",
        "assets/logo.svg",
        "assets/logo.png",
        "assets/logo-mark.svg",
        "assets/logo-mark.png",
        "assets/github-avatar.png",
        "assets/site-banner.png",
        "assets/icon-192.png",
        "assets/icon-512.png",
        "data/books.json",
        "data/collection.json",
        "data/search-index.json",
        "data/numbering_index.json",
        "data/editions/manifest.json",
    ]
    for rel in required_files:
        assert (root / rel).exists(), f"{rel} missing"

    assert (root / "1" / "index.html").exists(), "Hadith 1 OG page stub missing"

    with open(root / "data" / "books.json", "r", encoding="utf-8") as f:
        books = json.load(f)
        assert len(books) > 0, "Expected non-empty books.json"

    with open(root / "data" / "collection.json", "r", encoding="utf-8") as f:
        col = json.load(f)
        total = col.get("total_hadiths", 0)
        assert total > 0, f"Expected non-empty total_hadiths, found {total}"
        assert col.get("default_numbering") == "abdul_baqi", "default_numbering must be abdul_baqi"
        assert len(col.get("items", [])) == len(books), "collection.json items mismatch"

    for rel in ["index.html", "404.html", "sw.js", "js/app.js"]:
        content = (root / rel).read_text(encoding="utf-8")
        assert "github.com" not in content.lower(), f"Forbidden github.com reference in {rel}"

    print(f"Project structure & document verification PASSED for jami-at-tirmidhi ({total} hadiths).")


if __name__ == "__main__":
    test_project()
