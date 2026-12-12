"""Marquee photo picker for the Play Office homepage.

Run:   python tools/marquee-picker.py
Open:  http://127.0.0.1:8091

Shows every Play Office photo it can find (the Desktop PLAY OFFICE folder, the
Play Office Library in Pictures, and the external drive when it is plugged in),
lets you click photos in the order you want them, and on Apply writes them into the scrolling words in
index.html ("Is Play Office for you?"). It only listens on this computer.
"""
import hashlib
import struct
import io
import json
import os
import re
import sys
import tempfile
import threading
from collections import defaultdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from PIL import Image, ImageOps

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = os.path.expanduser("~")
# (label, folder). Missing folders, like the external drive when unplugged, are skipped.
# Earlier sources win when the same photo appears in more than one place.
SOURCES = [
    ("Desktop", os.path.join(HOME, "Desktop", "PLAY OFFICE", "Content")),
    ("Desktop", os.path.join(HOME, "Desktop", "PLAY OFFICE", "International")),
    ("Desktop", os.path.join(HOME, "Desktop", "PLAY OFFICE", "AAG")),
    ("Memory Library", os.path.join(HOME, "Downloads", "Memory_Library_Photos_2026", "_website_shortlist")),
    ("Memory Library", os.path.join(HOME, "Downloads", "Memory_Library_Photos_2026")),
    ("Library", os.path.join(HOME, "Pictures", "Play Office Library")),
    ("Drive", r"D:\PLAY OFFICE"),
    ("Drive", r"D:\2024\resonate-treadgolds"),
    ("Drive", r"D:\2025\vrpainting images"),
    ("Drive", r"D:\2026\Resonate ii"),
    ("Drive", r"D:\2026\Nazar"),
    ("Drive", r"D:\2026\Lebanon"),
    ("Desktop", os.path.join(HOME, "Desktop", "PLAY OFFICE", "Resonate")),
]
ROOTS = [os.path.abspath(r) for _, r in SOURCES]
KIT = os.path.join(SITE, "images", "photography", "kit")
MANIFEST = os.path.join(KIT, "sources.json")
INDEX = os.path.join(SITE, "index.html")
CACHE = os.path.join(tempfile.gettempdir(), "po-marquee-thumbs")
PORT = 8091
EXTS = (".jpg", ".jpeg", ".png", ".raf", ".cr2")
IMG_RE = re.compile(r'<img src="images/photography/kit/[^"]+" width="\d+" height="\d+"')

os.makedirs(CACHE, exist_ok=True)


def library_photos():
    out, seen = [], set()
    for label, root in SOURCES:
        if not os.path.isdir(root):
            continue
        for dp, dirs, files in os.walk(root):
            dirs[:] = sorted(d for d in dirs if not d.startswith(("_", ".")) and "AME" not in d and d != "Lower Resolution")
            for f in sorted(files):
                if not f.lower().endswith(EXTS) or f.lower().startswith("small"):
                    continue
                full = os.path.join(dp, f)
                key = photo_key(full)
                if key in seen:
                    continue
                seen.add(key)
                folder = os.path.relpath(dp, os.path.dirname(root))
                raw = f.lower().endswith((".raf", ".cr2"))
                out.append({"path": full, "folder": f"{label}: {folder}" + (" (raw, unedited)" if raw else ""), "name": f})
    return out


def _under(p, root):
    try:
        return os.path.commonpath([p, root]) == root
    except ValueError:  # different drives, e.g. C: and D:
        return False


def inside_library(p):
    p = os.path.abspath(p)
    return os.path.isfile(p) and any(_under(p, r) for r in ROOTS if os.path.isdir(r))


def photo_key(p):
    return (os.path.basename(p).lower(), os.path.getsize(p))


def raw_preview(p):
    """The full-size JPEG a Fuji RAF or Canon CR2 file carries inside it."""
    with open(p, "rb") as fh:
        head = fh.read(65536)
        if head[:8] == b"FUJIFILM":
            off, ln = struct.unpack(">II", head[84:92])
        else:
            e = "<" if head[:2] == b"II" else ">"
            ifd = struct.unpack(e + "I", head[4:8])[0]
            n = struct.unpack(e + "H", head[ifd:ifd + 2])[0]
            tags = {}
            for k in range(n):
                tag, _typ, _cnt, val = struct.unpack(e + "HHII", head[ifd + 2 + 12 * k:ifd + 14 + 12 * k])
                tags[tag] = val
            off, ln = tags[0x111], tags[0x117]
        fh.seek(off)
        return io.BytesIO(fh.read(ln))


def open_photo(p, size):
    im = Image.open(raw_preview(p) if p.lower().endswith((".raf", ".cr2")) else p)
    im.draft("RGB", (size, size))
    return ImageOps.exif_transpose(im).convert("RGB")


# one read at a time per drive: parallel reads of big files from a USB drive crawl
DRIVE_LOCKS = defaultdict(threading.Lock)
WARM = {"done": 0, "total": 0}


def thumb_path(p):
    return os.path.join(CACHE, hashlib.sha1((p + str(os.path.getmtime(p))).encode()).hexdigest() + ".jpg")


def thumb(p):
    cp = thumb_path(p)
    if not os.path.exists(cp):
        with DRIVE_LOCKS[os.path.splitdrive(p)[0].upper()]:
            if not os.path.exists(cp):
                im = open_photo(p, 600)
                im.thumbnail((360, 360))
                tmp = cp + ".tmp"
                im.save(tmp, "JPEG", quality=72)
                os.replace(tmp, cp)
    with open(cp, "rb") as fh:
        return fh.read()


def warm_cache():
    """Make every thumbnail in the background, edited photos before raw ones."""
    photos = sorted(library_photos(), key=lambda x: x["path"].lower().endswith((".raf", ".cr2")))
    WARM["total"] = len(photos)
    for x in photos:
        try:
            thumb(x["path"])
        except Exception:
            pass
        WARM["done"] += 1


def slot_count():
    html = open(INDEX, encoding="utf-8").read()
    return sum(len(IMG_RE.findall(line)) // 2 for line in html.splitlines() if "h-marquee-row" in line)


def apply(paths):
    if not paths:
        raise ValueError("Pick at least one photo.")
    for p in paths:
        if not inside_library(p):
            raise ValueError("Not a library photo: " + p)
    html = open(INDEX, encoding="utf-8").read()
    lines = html.split("\n")
    slots = slot_count()
    # write one web-sized file per slot, cycling through the picks if there are fewer than slots
    sizes = []
    for i in range(slots):
        im = open_photo(paths[i % len(paths)], 1600)
        im.thumbnail((720, 420), Image.LANCZOS)
        im.save(os.path.join(KIT, f"p{i + 1:02d}.jpg"), quality=78, optimize=True, progressive=True)
        sizes.append(im.size)
    # each marquee row holds two identical copies of its words; fill both copies the same way
    n = 0
    for li, line in enumerate(lines):
        if "h-marquee-row" not in line:
            continue
        found = IMG_RE.findall(line)
        half = len(found) // 2
        it = iter(range(len(found)))

        def sub(_m):
            k = next(it)
            idx = n + (k % half)
            w, h = sizes[idx]
            return f'<img src="images/photography/kit/p{idx + 1:02d}.jpg" width="{w}" height="{h}"'

        lines[li] = IMG_RE.sub(sub, line)
        n += half
    with open(INDEX, "w", encoding="utf-8", newline="") as fh:
        fh.write("\n".join(lines))
    with open(MANIFEST, "w", encoding="utf-8") as fh:
        json.dump(paths, fh, indent=1)
    return slots


PAGE = r"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Marquee photo picker</title>
<style>
:root{--navy:#15073d}
*{box-sizing:border-box}body{margin:0;font:15px/1.4 system-ui,sans-serif;background:#f7f7f7;color:var(--navy)}
header{position:sticky;top:0;z-index:5;background:var(--navy);color:#fff;padding:14px 20px 12px}
h1{margin:0 0 4px;font-size:18px}header p{margin:0;opacity:.8;font-size:13px}
.bar{display:flex;gap:10px;align-items:center;margin-top:10px;flex-wrap:wrap}
button{font:inherit;font-weight:700;border:0;border-radius:999px;padding:8px 16px;cursor:pointer}
.apply{background:#fff;color:var(--navy)}.clear{background:transparent;color:#fff;border:1px solid #fff8}
button:disabled{opacity:.4;cursor:default}
#count{font-weight:700}#msg{font-size:13px}
#sel{display:flex;gap:6px;overflow-x:auto;padding:10px 0 2px;min-height:86px}
.chip{position:relative;flex:0 0 auto;height:72px;cursor:grab}.chip img{height:72px;display:block}
.chip b{position:absolute;left:3px;top:3px;background:#fff;color:var(--navy);font-size:11px;padding:1px 5px}
.chip .x{position:absolute;right:2px;top:2px;background:#000a;color:#fff;border:0;border-radius:0;padding:0 6px;font-size:13px}
.chip.over{outline:3px solid #fff}
main{padding:10px 20px 60px}
details{border-top:1px solid #15073d33}summary{cursor:pointer;font-size:13px;font-weight:700;letter-spacing:.04em;padding:12px 0}
summary span{font-weight:400;opacity:.7}details .grid{padding-bottom:16px}
.tools{display:flex;gap:10px;align-items:center;padding:12px 0}.tools input{font:inherit;padding:6px 10px;border:1px solid #15073d55;min-width:260px}
.tools button{background:#15073d14;color:var(--navy)}
.grid{display:flex;flex-wrap:wrap;gap:6px}
.ph{position:relative;height:150px;cursor:pointer;background:#ddd}
.ph img{height:150px;min-width:100px;display:block;background:#e4e1ea}
.ph.on{outline:4px solid var(--navy);outline-offset:-4px}
.ph.on::after{content:attr(data-n);position:absolute;left:6px;top:6px;background:var(--navy);color:#fff;font-weight:800;padding:2px 8px}
.ph .zoom{position:absolute;right:4px;bottom:4px;background:#fffd;border:0;border-radius:0;padding:2px 7px;font-size:12px;display:none}
.ph:hover .zoom{display:block}
#big{position:fixed;inset:0;background:#000d;display:none;align-items:center;justify-content:center;z-index:9}
#big img{max-width:94vw;max-height:94vh}
</style></head><body>
<header>
 <h1>Marquee photo picker</h1>
 <p>Click photos in the order you want them in the scrolling words. Drag the picks above to reorder. <span id="slots"></span></p>
 <div id="sel"></div>
 <div class="bar"><button class="apply" id="apply" disabled>Apply to homepage</button><button class="clear" id="clear">Clear</button>
 <span id="count"></span><span id="msg"></span></div>
</header>
<main><div class="tools"><input id="q" placeholder="Filter folders, e.g. launch, beirut, resonate"><button id="openall">Open all shown</button><button id="closeall">Close all</button><span id="total"></span><span id="warm"></span></div><div id="main"></div></main>
<div id="big"></div>
<script>
let photos=[], sel=[], slots=15;
const $=s=>document.querySelector(s);
const t=p=>'/thumb?p='+encodeURIComponent(p);
async function load(){
  const r=await (await fetch('/api/state')).json();
  photos=r.photos; sel=r.current.filter(p=>photos.some(x=>x.path===p)); slots=r.slots;
  $('#slots').textContent='The homepage has '+slots+' photo slots; fewer picks repeat in order.';
  const groups={}; photos.forEach(p=>(groups[p.folder]=groups[p.folder]||[]).push(p));
  const main=$('#main');
  $('#total').textContent=photos.length+' photos in '+Object.keys(groups).length+' folders';
  Object.keys(groups).forEach(g=>{
    const det=document.createElement('details'); det.dataset.folder=g.toLowerCase();
    det.innerHTML='<summary></summary>'; det.querySelector('summary').innerHTML=g.replace(/&/g,'&amp;').replace(/</g,'&lt;')+' <span>'+groups[g].length+'</span>';
    const grid=document.createElement('div'); grid.className='grid';
    // load a folder's thumbnails only once it is opened
    det.addEventListener('toggle',()=>{ if(det.open) grid.querySelectorAll('img[data-src]').forEach(i=>{i.src=i.dataset.src; i.removeAttribute('data-src');}); });
    if(groups[g].some(p=>sel.includes(p.path))) det.open=true;
    groups[g].forEach(p=>{
      const d=document.createElement('div'); d.className='ph'; d.dataset.path=p.path; d.title=p.name;
      d.innerHTML='<img loading="lazy" alt="">'; d.querySelector('img').dataset.src=t(p.path);
      const z=document.createElement('button'); z.className='zoom'; z.textContent='View';
      z.onclick=e=>{e.stopPropagation(); const b=$('#big'); b.innerHTML='<img src="'+t(p.path)+'">'; b.style.display='flex';};
      d.appendChild(z);
      d.onclick=()=>{ const i=sel.indexOf(p.path); if(i>=0) sel.splice(i,1); else sel.push(p.path); render(); };
      grid.appendChild(d);
    });
    det.appendChild(grid); main.appendChild(det);
  });
  document.querySelectorAll('details[open]').forEach(d=>d.dispatchEvent(new Event('toggle')));
  render();
}
// retry thumbnails that failed (slow drive) a few times
document.addEventListener('error',e=>{const i=e.target; if(i.tagName!=='IMG'||!i.closest('.ph')) return;
  const n=+(i.dataset.tries||0); if(n<4){i.dataset.tries=n+1; setTimeout(()=>{i.src=i.src.split('&r=')[0]+'&r='+n;},1500*(n+1));}},true);
async function warm(){ try{const w=await (await fetch('/api/warm')).json();
  $('#warm').textContent=w.total&&w.done<w.total?' · preparing thumbnails '+w.done+' / '+w.total+' (folders open faster when done)':'';
  if(!w.total||w.done<w.total) setTimeout(warm,3000);}catch(e){} }
warm();
$('#q').oninput=()=>{const q=$('#q').value.toLowerCase().trim(); document.querySelectorAll('#main details').forEach(d=>{d.hidden=!!q && !d.dataset.folder.includes(q);});};
$('#openall').onclick=()=>document.querySelectorAll('#main details:not([hidden])').forEach(d=>d.open=true);
$('#closeall').onclick=()=>document.querySelectorAll('#main details').forEach(d=>d.open=false);
$('#big').onclick=()=>{$('#big').style.display='none'};
let drag=null;
function render(){
  document.querySelectorAll('.ph').forEach(d=>{const i=sel.indexOf(d.dataset.path); d.classList.toggle('on',i>=0); d.dataset.n=i+1;});
  const box=$('#sel'); box.innerHTML='';
  sel.forEach((p,i)=>{
    const c=document.createElement('div'); c.className='chip'; c.draggable=true;
    c.innerHTML='<img alt=""><b>'+(i+1)+'</b><button class="x" title="Remove">×</button>'; c.querySelector('img').src=t(p);
    c.querySelector('.x').onclick=()=>{sel.splice(i,1); render();};
    c.ondragstart=()=>{drag=i}; c.ondragover=e=>{e.preventDefault(); c.classList.add('over')}; c.ondragleave=()=>c.classList.remove('over');
    c.ondrop=e=>{e.preventDefault(); const [m]=sel.splice(drag,1); sel.splice(i,0,m); render();};
    box.appendChild(c);
  });
  $('#count').textContent=sel.length+' picked'+(sel.length>slots?' (only the first '+slots+' are used)':'');
  $('#apply').disabled=!sel.length;
}
$('#clear').onclick=()=>{sel=[]; render();};
$('#apply').onclick=async()=>{
  $('#msg').textContent='Applying…'; $('#apply').disabled=true;
  const r=await fetch('/api/apply',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({paths:sel.slice(0,slots)})});
  const j=await r.json(); $('#apply').disabled=false;
  $('#msg').textContent=j.ok?'Done: '+j.slots+' slots updated. Refresh the homepage to see it.':'Error: '+j.error;
};
load();
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store" if ctype.startswith(("text/html", "application/json")) else "max-age=3600")
        self.end_headers()
        self.wfile.write(body)

    def json(self, obj, code=200):
        self.send(code, json.dumps(obj).encode(), "application/json")

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/":
            return self.send(200, PAGE.encode(), "text/html; charset=utf-8")
        if u.path == "/api/state":
            photos = library_photos()
            saved = json.load(open(MANIFEST, encoding="utf-8")) if os.path.exists(MANIFEST) else []
            # a saved pick may be listed under another copy of the same photo
            by_key = {photo_key(x["path"]): x["path"] for x in photos}
            current = [by_key.get(photo_key(c), c) for c in saved if os.path.isfile(c)]
            return self.json({"photos": photos, "current": current, "slots": slot_count()})
        if u.path == "/api/warm":
            return self.json(WARM)
        if u.path == "/thumb":
            p = parse_qs(u.query).get("p", [""])[0]
            if not inside_library(p):
                return self.send(404, b"not found", "text/plain")
            try:
                return self.send(200, thumb(p), "image/jpeg")
            except Exception:
                return self.send(500, b"could not read image", "text/plain")
        self.send(404, b"not found", "text/plain")

    def do_POST(self):
        if urlparse(self.path).path != "/api/apply":
            return self.send(404, b"not found", "text/plain")
        # only accept requests from this page, not from other sites open in the browser
        if self.headers.get("Origin") not in (None, f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}"):
            return self.json({"ok": False, "error": "forbidden"}, 403)
        try:
            data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            slots = apply(list(data.get("paths", [])))
            self.json({"ok": True, "slots": slots})
        except Exception as e:
            self.json({"ok": False, "error": str(e)}, 400)


if __name__ == "__main__":
    print(f"Marquee picker: http://127.0.0.1:{PORT}  Ctrl+C to stop")
    for label, root in SOURCES:
        print(("  found  " if os.path.isdir(root) else "  missing ") + root)
    threading.Thread(target=warm_cache, daemon=True).start()
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
