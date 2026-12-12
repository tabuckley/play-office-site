"""Read an image's pixel size from its file header, with no dependencies.

Used to write width/height onto <img> tags so the browser can reserve the
right space before each image loads (no layout jump: better Core Web Vitals).
Handles JPEG (honouring the EXIF orientation flag), PNG, GIF, WebP and SVG.
Returns None when the size can't be read.
"""
from __future__ import annotations

import re
import struct
from pathlib import Path


def _jpeg(data: bytes):
    i, size, orient = 2, None, 1
    while i + 9 < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            i += 2
            continue
        seg = struct.unpack(">H", data[i + 2:i + 4])[0]
        if marker == 0xE1 and data[i + 4:i + 10] == b"Exif\0\0":
            orient = _exif_orientation(data[i + 10:i + 2 + seg]) or 1
        if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
            h, w = struct.unpack(">HH", data[i + 5:i + 9])
            size = (w, h)
            break
        i += 2 + seg
    if size and orient in (5, 6, 7, 8):  # rotated 90 degrees: browsers swap the sides
        size = (size[1], size[0])
    return size


def _exif_orientation(tiff: bytes):
    if len(tiff) < 8:
        return None
    end = "<" if tiff[:2] == b"II" else ">"
    try:
        off = struct.unpack(end + "I", tiff[4:8])[0]
        n = struct.unpack(end + "H", tiff[off:off + 2])[0]
        for k in range(n):
            e = off + 2 + k * 12
            tag = struct.unpack(end + "H", tiff[e:e + 2])[0]
            if tag == 0x0112:
                return struct.unpack(end + "H", tiff[e + 8:e + 10])[0]
    except struct.error:
        return None
    return None


def _svg(data: bytes):
    head = data[:4000].decode("utf-8", "ignore")
    tag = re.search(r"<svg\b[^>]*>", head, re.S)
    if not tag:
        return None
    t = tag.group(0)
    w = re.search(r'\swidth="([\d.]+)(?:px)?"', t)
    h = re.search(r'\sheight="([\d.]+)(?:px)?"', t)
    if w and h:
        return round(float(w.group(1))), round(float(h.group(1)))
    vb = re.search(r'viewBox="\s*[-\d.]+[\s,]+[-\d.]+[\s,]+([\d.]+)[\s,]+([\d.]+)', t)
    if vb:
        return round(float(vb.group(1))), round(float(vb.group(2)))
    return None


def size_of(path: Path):
    try:
        data = path.read_bytes()
    except OSError:
        return None
    if data[:2] == b"\xff\xd8":
        return _jpeg(data)
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", data[16:24])
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return struct.unpack("<HH", data[6:10])
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        kind = data[12:16]
        if kind == b"VP8X":
            return (int.from_bytes(data[24:27], "little") + 1, int.from_bytes(data[27:30], "little") + 1)
        if kind == b"VP8 ":
            w, h = struct.unpack("<HH", data[26:30])
            return (w & 0x3FFF, h & 0x3FFF)
        if kind == b"VP8L":
            b = data[21:25]
            return (1 + (((b[1] & 0x3F) << 8) | b[0]), 1 + (((b[3] & 0xF) << 10) | (b[2] << 2) | ((b[1] & 0xC0) >> 6)))
        return None
    if path.suffix.lower() == ".svg":
        return _svg(data)
    return None


_IMG = re.compile(r"<img\b[^>]*>", re.S)


def add_dimensions(html: str, page_path: Path, site_root: Path) -> str:
    """Give every local <img> without a width and height its real pixel size.
    `page_path` is the HTML file, so relative src values resolve as a browser would."""
    base = page_path.parent

    def fix(m):
        tag = m.group(0)
        if re.search(r"\swidth=", tag) and re.search(r"\sheight=", tag):
            return tag
        src = re.search(r'\ssrc="([^"]+)"', tag)
        if not src or re.match(r"(?:[a-z]+:)?//|data:", src.group(1)):
            return tag
        rel = src.group(1).split("?")[0].split("#")[0]
        target = (site_root / rel.lstrip("/")) if rel.startswith("/") else (base / rel)
        dims = size_of(target.resolve())
        if not dims:
            return tag
        tag = re.sub(r'\s(?:width|height)="[^"]*"', "", tag)
        end = "/>" if tag.endswith("/>") else ">"
        return tag[: -len(end)].rstrip() + f' width="{dims[0]}" height="{dims[1]}"' + end

    return _IMG.sub(fix, html)


SIZED_WIDTHS = (600, 1100)   # keep in step with tools/make-sized-images.py


def add_srcset(html: str, page_path: Path, site_root: Path) -> str:
    """For each <img> that declares `sizes` but no srcset, offer the smaller copies
    made by tools/make-sized-images.py (images/_sized/<w>/...) plus the original,
    so the browser downloads the smallest file that still looks sharp.
    Opt-in by `sizes` because srcset changes an image's natural size: only images
    whose width the layout already fixes should carry it."""
    base = page_path.parent
    images_dir = (site_root / "images").resolve()

    def fix(m):
        tag = m.group(0)
        if not re.search(r"\ssizes=", tag) or re.search(r"\ssrcset=", tag):
            return tag
        src = re.search(r'\ssrc="([^"]+)"', tag)
        if not src or not re.search(r"\.jpe?g$", src.group(1), re.I):
            return tag
        orig = (base / src.group(1)).resolve()
        try:
            rel = orig.relative_to(images_dir)
        except ValueError:
            return tag
        dims = size_of(orig)
        if not dims:
            return tag
        prefix = src.group(1)[: len(src.group(1)) - len(rel.as_posix())]   # e.g. "../images/" -> "../images/"
        cands = []
        for w in SIZED_WIDTHS:
            copy = images_dir / "_sized" / str(w) / rel.with_suffix(".jpg")
            if copy.exists():   # (freshness is the tool's job: file dates don't survive a git checkout)
                cands.append(f"{prefix}_sized/{w}/{rel.with_suffix('.jpg').as_posix()} {w}w")
        if not cands:
            return tag
        cands.append(f"{src.group(1)} {dims[0]}w")
        end = "/>" if tag.endswith("/>") else ">"
        return tag[: -len(end)].rstrip() + f' srcset="{", ".join(cands)}"' + end

    return _IMG.sub(fix, html)
