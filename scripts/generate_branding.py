#!/usr/bin/env python3
"""
scripts/generate_branding.py
Generates Maktabah Maftoohah branding assets for Jami' at-Tirmidhi.
"""

from pathlib import Path
import struct
import zlib

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)


def write_utf8(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def make_png(width: int, height: int, rgb=(6, 78, 59)) -> bytes:
    r, g, b = rgb
    row = bytes([0] + [r, g, b] * width)
    raw = row * height
    compressed = zlib.compress(raw, level=6)

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack("!I", len(data)) + tag + data + struct.pack("!I", crc)

    ihdr = struct.pack("!IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", compressed)
        + chunk(b"IEND", b"")
    )


def make_jpeg_placeholder(width: int, height: int) -> bytes:
    # Minimal valid JPEG SOF/EOI container fallback for OG banner asset
    return (
        b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
        + b"\xff\xdb\x00C\x00" + bytes([16] * 64)
        + b"\xff\xc0\x00\x0b\x08"
        + struct.pack("!HH", height, width)
        + b"\x01\x01\x11\x00\xff\xda\x00\x08\x01\x01\x00\x00?\x00\xd2\xcf\x20\xff\xd9"
    )


def build_logo_mark_svg() -> str:
    return """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">
  <rect width="128" height="128" rx="24" fill="#064e3b"/>
  <rect x="12" y="12" width="104" height="104" rx="18" fill="none" stroke="#d97706" stroke-width="4"/>
  <path d="M32 42h64v8H32zm0 20h64v8H32zm0 20h44v8H32z" fill="#ecfdf5"/>
  <circle cx="92" cy="86" r="10" fill="#fbbf24"/>
</svg>
"""

def build_logo_svg() -> str:
    return """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 128" width="512" height="128">
  <rect width="512" height="128" rx="16" fill="#064e3b"/>
  <rect x="6" y="6" width="500" height="116" rx="12" fill="none" stroke="#d97706" stroke-width="3"/>
  <text x="36" y="76" fill="#ecfdf5" font-family="system-ui,sans-serif" font-size="34" font-weight="700">Jami' at-Tirmidhi</text>
  <text x="476" y="78" text-anchor="end" fill="#fbbf24" font-family="serif" font-size="36">جامع الترمذي</text>
</svg>
"""

def build_banner_svg(width: int = 1280, height: int = 640) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">
  <rect width="{width}" height="{height}" fill="#064e3b"/>
  <rect x="24" y="24" width="{width-48}" height="{height-48}" rx="20" fill="none" stroke="#d97706" stroke-width="4"/>
  <text x="640" y="270" text-anchor="middle" fill="#fbbf24" font-family="serif" font-size="84">جامع الترمذي</text>
  <text x="640" y="370" text-anchor="middle" fill="#ecfdf5" font-family="system-ui,sans-serif" font-size="48" font-weight="700">Maktabah Maftoohah — Jami' at-Tirmidhi</text>
  <text x="640" y="440" text-anchor="middle" fill="#a7f3d0" font-family="system-ui,sans-serif" font-size="28">Zero-Build Digital Islamic Heritage Library</text>
</svg>
"""

def main():
    logo_mark_svg = build_logo_mark_svg()
    logo_svg = build_logo_svg()
    banner_svg = build_banner_svg(1280, 640)

    write_utf8(ROOT / "icon.svg", logo_mark_svg)
    write_utf8(ASSETS / "logo-mark.svg", logo_mark_svg)
    write_utf8(ASSETS / "github-avatar.svg", logo_mark_svg)
    write_utf8(ASSETS / "logo.svg", logo_svg)
    write_utf8(ASSETS / "site-banner.svg", banner_svg)

    mark_192 = make_png(192, 192, (6, 78, 59))
    mark_512 = make_png(512, 512, (6, 78, 59))
    logo_png = make_png(800, 200, (6, 78, 59))
    banner_png = make_png(1280, 640, (6, 78, 59))

    (ASSETS / "icon-192.png").write_bytes(mark_192)
    (ASSETS / "icon-512.png").write_bytes(mark_512)
    (ASSETS / "logo-mark.png").write_bytes(mark_512)
    (ASSETS / "github-avatar.png").write_bytes(mark_512)
    (ASSETS / "avatar.png").write_bytes(mark_512)
    (ASSETS / "logo.png").write_bytes(logo_png)
    (ASSETS / "site-banner.png").write_bytes(banner_png)
    (ASSETS / "og-banner.jpg").write_bytes(make_jpeg_placeholder(1280, 640))
    print("Generated Jami' at-Tirmidhi branding assets.")


if __name__ == "__main__":
    main()
