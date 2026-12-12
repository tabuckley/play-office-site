"""Make the 1200x630 share cards (og:image) for every page and Journal post.

These are the pictures that appear when a Play Office link is shared on
WhatsApp, LinkedIn, Facebook, Slack, iMessage and so on.

Needs: the local server running (python -m http.server 8080 --bind 127.0.0.1),
Microsoft Edge, and Pillow. Run from the repo root:

    python tools/make-share-cards.py            # every card
    python tools/make-share-cards.py resonate-i # just the cards whose name contains this

Cards are written to images/og/<name>.jpg. The build (build/generate.py) uses a
post's card when it exists, and falls back to the post's cover photo when it doesn't,
so a new post still shares well before its card is made.
"""
from __future__ import annotations

import html
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "images" / "og"
SERVER = "http://127.0.0.1:8080"
EDGE = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]

# name: (kicker, title, photo)
PAGES = {
    "home": ("Portsmouth", "Free creative technology lab and art studio", "images/photography/hero-projection-1200.jpg"),
    "journal": ("Play Office", "Journal", "images/blog/touch-designer-projection-mapping/03.jpg"),
    "programme": ("Play Office", "Programme", "images/photography/impact/workshop-laptop.jpg"),
    "impact": ("Play Office", "Impact", "images/photography/impact/workshop-table.jpg"),
    "gallery": ("Play Office", "Gallery", "images/gallery/vr22_03-08.jpg"),
}

# posts whose cover photo doesn't make a good card: use another photo from the post
PHOTO_OVERRIDES = {
    "post-resonate-i": "images/blog/resonate-i/03.jpg",  # cover is a photo of a text panel
}

CARD = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
html,body{{margin:0}}
body{{width:1200px;height:630px;overflow:hidden;background:#15073d;color:#f7f7f7;
  font-family:'Helvetica Neue',Helvetica,Arial,sans-serif;display:grid;grid-template-columns:540px 660px}}
.l{{position:relative;padding:54px 50px 50px 56px;display:flex;flex-direction:column}}
.logo{{width:300px;height:auto;display:block}}
.t{{margin-top:auto}}
.k{{font-size:19px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;
  border-top:2px solid rgba(247,247,247,.4);padding-top:16px;margin-bottom:18px}}
h1{{margin:0;font-weight:900;text-transform:uppercase;line-height:1;letter-spacing:-.01em;font-size:{size}px}}
.r{{background:url('{photo}') center/cover no-repeat}}
.star{{position:absolute;right:-46px;top:40px;width:92px;height:92px;background:#f7f7f7;
  -webkit-mask:url('{root}/glyph-star.png') center/contain no-repeat}}
</style></head><body>
<div class="l"><img class="logo" src="{root}/images/brand/logo-animated.svg" alt=""><span class="star"></span>
<div class="t"><div class="k">{kicker}</div><h1 id="h">{title}</h1></div></div>
<div class="r"></div>
<script>
/* shrink the title until it fits the space under the logo */
var h=document.getElementById('h'),s={size};
while((h.scrollWidth>h.clientWidth+1||h.getBoundingClientRect().height>330)&&s>30){{s-=2;h.style.fontSize=s+'px';}}
</script></body></html>"""


def edge() -> str:
    for p in EDGE:
        if Path(p).exists():
            return p
    sys.exit("Microsoft Edge not found")


def posts():
    for f in sorted((ROOT / "post").glob("*.html")):
        s = f.read_text(encoding="utf-8")
        title = re.search(r"<h1>(.*?)</h1>", s, re.S).group(1).strip()
        date = re.search(r'<p class="post-date">(.*?)</p>', s).group(1).strip()
        img = re.search(r'class="post-gallery-grid">.*?<img src="\.\./([^"]+)"', s, re.S)
        yield f.stem, ("Journal \u00b7 " + date, html.unescape(title), img.group(1) if img else PAGES["home"][2])


def render(name: str, kicker: str, title: str, photo: str, tmp: Path) -> None:
    size = 76 if len(title) < 22 else 60 if len(title) < 46 else 50
    page = CARD.format(root=SERVER, photo=f"{SERVER}/{photo}", kicker=html.escape(kicker),
                       title=html.escape(title), size=size)
    src = ROOT / f"_card-{name}.html"
    src.write_text(page, encoding="utf-8")
    shot = tmp / f"{name}.png"
    try:
        subprocess.run([edge(), "--headless=new", "--hide-scrollbars", "--force-prefers-reduced-motion",
                        "--window-size=1200,630", "--virtual-time-budget=4000",
                        f"--screenshot={shot}", f"{SERVER}/_card-{name}.html"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90)
    finally:
        src.unlink(missing_ok=True)
    im = Image.open(shot).convert("RGB")
    if im.size != (1200, 630):
        im = im.crop((0, 0, 1200, 630))
    OUT.mkdir(parents=True, exist_ok=True)
    im.save(OUT / f"{name}.jpg", quality=86, optimize=True, progressive=True)
    print("card", name)


def main() -> None:
    only = sys.argv[1] if len(sys.argv) > 1 else ""
    cards = list(PAGES.items()) + [(f"post-{slug}", v) for slug, v in posts()]
    with tempfile.TemporaryDirectory() as t:
        for name, (kicker, title, photo) in cards:
            photo = PHOTO_OVERRIDES.get(name, photo)
            if only in name:
                render(name, kicker, title, photo, Path(t))


if __name__ == "__main__":
    main()
