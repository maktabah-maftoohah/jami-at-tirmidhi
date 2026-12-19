#!/usr/bin/env python3
"""
scripts/extract_tirmidhi_all.py
ETL pipeline for Jami' at-Tirmidhi (جامع الترمذي):
1. Downloads and archives authentic primary editions into data/editions/.
2. Harmonizes canonical books and hadiths into data/hadiths/{book_id:02d}.json.
3. Implements multi-numbering support with Muhammad Fu'ad 'Abd al-Baqi as DEFAULT.
4. Generates data/numbering_index.json, data/books.json, data/chapters/{book_id:02d}.json,
   data/collection.json, and data/search-index.json.
"""

import json
import re
import time
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
EDITIONS_DIR = DATA_DIR / "editions"
HADITHS_DIR = DATA_DIR / "hadiths"
CHAPTERS_DIR = DATA_DIR / "chapters"

BASE_URL = "https://cdn.jsdelivr.net/gh/fawazahmed0/hadith-api@1/editions"
UTHUMANY_URL = "https://uthumany.github.io/all-hadith-books/api/tirmidhi.json"

EDITIONS = {
    "ara-tirmidhi": {
        "url": f"{BASE_URL}/ara-tirmidhi.min.json",
        "lang": "ar",
        "format": "min",
    },
    "ara-tirmidhi1": {
        "url": f"{BASE_URL}/ara-tirmidhi1.min.json",
        "lang": "ar",
        "format": "min1",
    },
    "eng-tirmidhi": {
        "url": f"{BASE_URL}/eng-tirmidhi.min.json",
        "lang": "en",
        "format": "min",
    },
    "ind-tirmidhi": {
        "url": f"{BASE_URL}/ind-tirmidhi.min.json",
        "lang": "ms",
        "format": "min",
    },
}

BOOK_TITLES_MS = {
    0: "Pendahuluan",
    1: "Kitab Bersuci (Taharah)",
    2: "Kitab Solat",
    3: "Kitab Witir",
    4: "Kitab Hari Jumaat",
    5: "Kitab Dua Solat",
    6: "Kitab Jenazah",
    7: "Kitab Zakat",
    8: "Kitab Puasa",
    9: "Kitab Haji",
    10: "Kitab Jual Beli",
    11: "Kitab Hukum-Hakaman",
    12: "Kitab Ganti Rugi (Diyat)",
    13: "Kitab Hudud",
    14: "Kitab Perburuan & Sembelihan",
    15: "Kitab Korban",
    16: "Kitab Nazar & Sumpah",
    17: "Kitab Peperangan (Siyar)",
    18: "Kitab Kelebihan Jihad",
    19: "Kitab pakaian",
    20: "Kitab Makanan",
    21: "Kitab Minuman",
    22: "Kitab Kebaikan & Silaturahim",
    23: "Kitab Perubatan",
    24: "Kitab Pakaian & Perhiasan",
    25: "Kitab Adab",
    26: "Kitab Zikir & Doa",
    27: "Kitab Fadhilat al-Quran",
    28: "Kitab Manasik Tambahan",
    29: "Kitab Qadar",
    30: "Kitab Fitnah",
    31: "Kitab Mimpi",
    32: "Kitab Kesaksian",
    33: "Kitab Zuhud",
    34: "Kitab Hari Kiamat & Sifat Syurga",
    35: "Kitab Sifat Neraka",
    36: "Kitab Iman",
    37: "Kitab Ilmu",
    38: "Kitab Minta Izin",
    39: "Kitab Akhlak",
    40: "Kitab Sifat Qiamat",
    41: "Kitab Syamail Muhammadiyyah",
    42: "Kitab Pujian & Doa",
    43: "Kitab Kelebihan Sahabat",
    44: "Kitab Kelebihan Ahli Bait",
    45: "Kitab Biografi",
    46: "Kitab Tafsir al-Quran",
    47: "Kitab Al-Ilal (Catatan Hadis)",
}


def fetch_json(url: str, retries: int = 3):
    last_err = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Maktabah-Maftoohah-ETL/1.0"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw)
        except Exception as err:
            last_err = err
            time.sleep(attempt * 1.5)
    raise RuntimeError(f"Failed to fetch {url}: {last_err}")


def write_utf8(path: Path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")


def normalize_text(val) -> str:
    if not val:
        return ""
    if isinstance(val, list):
        val = " ".join(str(x) for x in val if x)
    return re.sub(r"\s+", " ", str(val)).strip()


def extract_hadith_map(payload) -> tuple[dict, dict]:
    if isinstance(payload, dict):
        metadata = payload.get("metadata", {}) or {}
        hadiths = payload.get("hadiths", []) or []
    elif isinstance(payload, list):
        metadata = {}
        hadiths = payload
    else:
        metadata, hadiths = {}, []

    by_num = {}
    for item in hadiths:
        if not isinstance(item, dict):
            continue
        num = item.get("hadithnumber")
        if num is None:
            num = item.get("number") or item.get("id")
        if num is not None:
            by_num[str(num)] = item
    return metadata, by_num


def extract_grades(item: dict) -> str:
    grades = item.get("grades", [])
    if isinstance(grades, list) and grades:
        parts = []
        for g in grades:
            if isinstance(g, dict):
                name = normalize_text(g.get("name", ""))
                grade = normalize_text(g.get("grade", ""))
                if name and grade:
                    parts.append(f"{name}: {grade}")
                elif grade:
                    parts.append(grade)
            elif g:
                parts.append(normalize_text(g))
        return " | ".join(p for p in parts if p)
    if isinstance(grades, str):
        return normalize_text(grades)
    return ""


def main():
    EDITIONS_DIR.mkdir(parents=True, exist_ok=True)
    HADITHS_DIR.mkdir(parents=True, exist_ok=True)
    CHAPTERS_DIR.mkdir(parents=True, exist_ok=True)

    raw_editions = {}
    manifest_editions = {}

    for name, cfg in EDITIONS.items():
        print(f"Fetching {name} from {cfg['url']}...")
        data = fetch_json(cfg["url"])
        raw_editions[name] = data
        out_file = EDITIONS_DIR / f"{name}.json"
        write_utf8(out_file, data)
        meta, h_map = extract_hadith_map(data)
        manifest_editions[name] = {
            "url": cfg["url"],
            "lang": cfg["lang"],
            "hadith_count": len(h_map),
            "section_count": len((meta.get("sections") or {})),
        }

    uthumany_data = None
    uthumany_by_num = {}
    try:
        print(f"Fetching supplementary metadata from {UTHUMANY_URL}...")
        uthumany_data = fetch_json(UTHUMANY_URL)
        write_utf8(EDITIONS_DIR / "uthumany-tirmidhi.json", uthumany_data)
        if isinstance(uthumany_data, list):
            for row in uthumany_data:
                if isinstance(row, dict):
                    num = row.get("id") or row.get("hadithnumber") or row.get("number")
                    if num is not None:
                        uthumany_by_num[str(num)] = row
        manifest_editions["uthumany-tirmidhi"] = {
            "url": UTHUMANY_URL,
            "lang": "multi",
            "hadith_count": len(uthumany_by_num),
        }
    except Exception as err:
        print(f"Warning: supplementary uthumany fetch skipped: {err}")

    ara_meta, ara_by_num = extract_hadith_map(raw_editions["ara-tirmidhi"])
    _, ara1_by_num = extract_hadith_map(raw_editions["ara-tirmidhi1"])
    _, eng_by_num = extract_hadith_map(raw_editions["eng-tirmidhi"])
    _, ind_by_num = extract_hadith_map(raw_editions["ind-tirmidhi"])

    sections = ara_meta.get("sections") or {}
    book_ids = set()
    for k in sections.keys():
        try:
            book_ids.add(int(float(k)))
        except Exception:
            pass

    all_nums = set(ara_by_num.keys()) | set(ara1_by_num.keys()) | set(eng_by_num.keys())
    for h_num in all_nums:
        ref = (ara_by_num.get(h_num) or ara1_by_num.get(h_num) or eng_by_num.get(h_num) or {}).get("reference", {})
        b = ref.get("book")
        if b is not None:
            try:
                book_ids.add(int(float(b)))
            except Exception:
                pass

    if not book_ids:
        book_ids = set(range(0, 48))
    max_book = max(book_ids)
    all_book_ids = sorted(set(range(0, max_book + 1)) | book_ids)

    def sort_key(val):
        try:
            return (0, float(val), str(val))
        except Exception:
            return (1, 0.0, str(val))

    sorted_nums = sorted(all_nums, key=sort_key)

    book_hadiths = {b: [] for b in all_book_ids}
    numbering_index = {
        "collection_id": "jami-at-tirmidhi",
        "default_numbering": "abdul_baqi",
        "abdul_baqi_to_universal": {},
        "universal_to_abdul_baqi": {},
    }
    search_index = []

    total_hadiths = 0
    for idx, h_num in enumerate(sorted_nums, start=1):
        ara_item = ara_by_num.get(h_num, {})
        ara1_item = ara1_by_num.get(h_num, {})
        eng_item = eng_by_num.get(h_num, {})
        ind_item = ind_by_num.get(h_num, {})
        uth_item = uthumany_by_num.get(h_num, {})

        ref = ara_item.get("reference") or ara1_item.get("reference") or eng_item.get("reference") or {}
        book_num = ref.get("book", 0)
        try:
            book_num = int(float(book_num))
        except Exception:
            book_num = 0
        if book_num not in book_hadiths:
            book_num = 0

        in_book_num = ref.get("hadith", h_num)
        arabic_text = normalize_text(ara_item.get("text", "")) or normalize_text(ara1_item.get("text", ""))
        english_text = normalize_text(eng_item.get("text", ""))
        malay_text = normalize_text(ind_item.get("text", ""))

        grade_text = extract_grades(eng_item) or extract_grades(ara_item) or extract_grades(ara1_item)
        uth_grade = normalize_text(uth_item.get("grade", "") or uth_item.get("grading", ""))
        grade_summary = grade_text or uth_grade

        try:
            h_num_typed = int(h_num) if str(h_num).isdigit() else h_num
        except Exception:
            h_num_typed = h_num

        record = {
            "collection_id": "jami-at-tirmidhi",
            "hadith_number": h_num_typed,
            "book_number": book_num,
            "in_book_number": in_book_num,
            "arabic": arabic_text,
            "translation": {
                "en": english_text,
                "ms": malay_text,
            },
            "grade_summary": grade_summary,
            "numbering": {
                "abdul_baqi": h_num_typed,
                "universal": idx,
                "in_book": in_book_num,
                "alamiyah": h_num_typed,
                "darussalam": h_num_typed,
            },
        }

        book_hadiths[book_num].append(record)
        numbering_index["abdul_baqi_to_universal"][str(h_num)] = idx
        numbering_index["universal_to_abdul_baqi"][str(idx)] = h_num_typed
        total_hadiths += 1

        search_index.append({
            "hadith_number": h_num_typed,
            "book_number": book_num,
            "in_book_number": in_book_num,
            "ar": arabic_text,
            "en": english_text,
            "ms": malay_text,
            "grade": grade_summary,
        })

    books_meta = []
    for book_num in all_book_ids:
        items = book_hadiths[book_num]
        sec_en = normalize_text(sections.get(str(book_num), ""))
        default_en = f"Book {book_num}"
        title_en = sec_en or BOOK_TITLES_MS.get(book_num, default_en)
        title_ms = BOOK_TITLES_MS.get(book_num, title_en)
        title_ar = f"كتاب {book_num}"

        book_entry = {
            "book_number": book_num,
            "title": {
                "ar": title_ar,
                "ms": title_ms,
                "en": title_en,
            },
            "hadith_count": len(items),
        }
        books_meta.append(book_entry)

        write_utf8(HADITHS_DIR / f"{book_num:02d}.json", items)
        write_utf8(CHAPTERS_DIR / f"{book_num:02d}.json", {
            "book_number": book_num,
            "title": book_entry["title"],
            "hadith_count": len(items),
            "hadiths": [h["hadith_number"] for h in items],
        })

    write_utf8(DATA_DIR / "books.json", books_meta)
    write_utf8(DATA_DIR / "search-index.json", search_index)
    write_utf8(DATA_DIR / "numbering_index.json", numbering_index)
    write_utf8(EDITIONS_DIR / "manifest.json", {
        "collection_id": "jami-at-tirmidhi",
        "default_numbering": "abdul_baqi",
        "editions": manifest_editions,
    })

    collection_payload = {
        "collection_id": "jami-at-tirmidhi",
        "title": {
            "ar": "جامع الترمذي",
            "ms": "Jami' at-Tirmidhi",
            "en": "Jami' at-Tirmidhi",
        },
        "author": {
            "ar": "الإمام أبو عيسى محمد بن عيسى الترمذي",
            "ms": "Imam at-Tirmidhi",
            "en": "Imam at-Tirmidhi",
        },
        "total_books": len(books_meta),
        "total_hadiths": total_hadiths,
        "default_numbering": "abdul_baqi",
        "languages": ["ar", "ms", "en"],
        "items": books_meta,
        "provenance": [
            f"{BASE_URL}/ara-tirmidhi.min.json",
            f"{BASE_URL}/ara-tirmidhi1.min.json",
            f"{BASE_URL}/eng-tirmidhi.min.json",
            f"{BASE_URL}/ind-tirmidhi.min.json",
            UTHUMANY_URL,
        ],
    }
    write_utf8(DATA_DIR / "collection.json", collection_payload)
    print(f"Extracted {total_hadiths} hadiths across {len(books_meta)} books for jami-at-tirmidhi.")


if __name__ == "__main__":
    main()
