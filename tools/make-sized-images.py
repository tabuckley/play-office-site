"""Make smaller copies of the site's photos, so grids and cards load small files.

For every JPEG under images/ wider than a target width, writes
images/_sized/<width>/<same path under images/>, e.g.

    images/blog/resonate-i/03.jpg  ->  images/_sized/600/blog/resonate-i/03.jpg
                                       images/_sized/1100/blog/resonate-i/03.jpg

The copies live in their own folder so they never get picked up as extra
gallery photos. The build (build/lib/imagesize.py: add_srcset) then offers them
to the browser through srcset on every <img> that has a `sizes` attribute.

Run from the repo root after adding photos (needs Pillow):

    python tools/make-sized-images.py

Only missing or out-of-date copies are made; copies whose original has gone are removed.
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
IMAGES = ROOT / "images"
OUT = IMAGES / "_sized"
WIDTHS = (600, 1100)
SKIP = {"_sized", "og", "brand", "partners"}   # share cards, logos: never shown in a grid


def originals():
    for p in sorted(IMAGES.rglob("*")):
        if p.suffix.lower() not in (".jpg", ".jpeg") or not p.is_file():
            continue
        if p.relative_to(IMAGES).parts[0] in SKIP:
            continue
        yield p


def main() -> None:
    made = kept = 0
    wanted = set()
    for src in originals():
        rel = src.relative_to(IMAGES)
        with Image.open(src) as im:
            im = ImageOps.exif_transpose(im)
            for w in WIDTHS:
                if im.width < w * 1.15:      # not worth a copy barely smaller than the original
                    continue
                dest = OUT / str(w) / rel.with_suffix(".jpg")
                wanted.add(dest)
                if dest.exists() and dest.stat().st_mtime >= src.stat().st_mtime:
                    kept += 1
                    continue
                dest.parent.mkdir(parents=True, exist_ok=True)
                small = im.convert("RGB").resize((w, round(im.height * w / im.width)), Image.LANCZOS)
                small.save(dest, quality=80, optimize=True, progressive=True)
                made += 1
    removed = 0
    for old in OUT.rglob("*.jpg") if OUT.exists() else []:
        if old not in wanted:
            old.unlink()
            removed += 1
    print(f"made {made}, up to date {kept}, removed {removed}")


if __name__ == "__main__":
    sys.exit(main())
