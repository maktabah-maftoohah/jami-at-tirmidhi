#!/usr/bin/env python3
import json
from pathlib import Path


def test_data_integrity():
    root = Path(__file__).resolve().parent.parent
    hadiths_dir = root / "data" / "hadiths"
    assert hadiths_dir.exists(), "data/hadiths/ directory missing"

    book_files = sorted(hadiths_dir.glob("*.json"))
    assert len(book_files) > 0, "No book JSON files found in data/hadiths/"

    total_hadiths = 0
    ar_count = 0
    en_count = 0
    ms_count = 0

    for bf in book_files:
        raw = bf.read_bytes()
        assert not raw.startswith(b"\xef\xbb\xbf"), f"UTF-8 BOM detected in {bf.name}"
        hadiths = json.loads(raw.decode("utf-8"))
        for h in hadiths:
            total_hadiths += 1
            assert h.get("collection_id") == "jami-at-tirmidhi", f"Invalid collection_id in {h}"
            assert "hadith_number" in h, f"Missing hadith_number in {h}"
            assert "book_number" in h, f"Missing book_number in {h}"
            num_obj = h.get("numbering", {})
            assert "abdul_baqi" in num_obj, f"Missing abdul_baqi numbering in {h}"
            assert "universal" in num_obj, f"Missing universal numbering in {h}"
            if (h.get("arabic") or "").strip():
                ar_count += 1
            trans = h.get("translation", {})
            if (trans.get("en") or "").strip():
                en_count += 1
            if (trans.get("ms") or "").strip():
                ms_count += 1

    assert total_hadiths > 0, "Expected non-empty total hadiths"
    assert ar_count > 0, "Expected non-empty Arabic hadiths"
    assert en_count > 0, "Expected non-empty English hadiths"

    books = json.loads((root / "data" / "books.json").read_text(encoding="utf-8"))
    assert len(books) == len(book_files), "books.json count mismatch"
    assert sum(b["hadith_count"] for b in books) == total_hadiths, "Total book hadith_count sum mismatch"

    search_idx = json.loads((root / "data" / "search-index.json").read_text(encoding="utf-8"))
    assert len(search_idx) == total_hadiths, "search-index.json count mismatch"

    num_data = json.loads((root / "data" / "numbering_index.json").read_text(encoding="utf-8"))
    assert num_data.get("default_numbering") == "abdul_baqi", "Default numbering must be abdul_baqi"
    assert len(num_data.get("abdul_baqi_to_universal", {})) == total_hadiths, "abdul_baqi_to_universal mismatch"

    print(
        f"Data integrity verification PASSED for jami-at-tirmidhi! "
        f"{total_hadiths} hadiths across {len(books)} books (ar={ar_count}, en={en_count}, ms={ms_count})."
    )


if __name__ == "__main__":
    test_data_integrity()
