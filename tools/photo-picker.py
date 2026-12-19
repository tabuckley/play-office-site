"""Photo picker: choose which photos from a folder go on the website.

Run:   python tools/photo-picker.py "C:/Users/thoma/Downloads/Low Resolution" littlehampton
Open:  http://127.0.0.1:8092

Click a photo to pick it, click again to drop it. Press "View" (or the space bar
over a photo) to see it large. "Save picks" copies the picked photos into
images/photography/commissions/<name>/ and removes any it copied there earlier
that you have since dropped. Your picks are remembered in .picks-<name>.json in
the source folder (never in the site), so you can come back and change them. It only listens on this computer.
"""
import io
import json
import os
import shutil
import sys
import tempfile
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from PIL import Image, ImageOps

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/Downloads/Low Resolution"))
NAME = sys.argv[2] if len(sys.argv) > 2 else "littlehampton"
DEST = os.path.join(SITE, "images", "photography", "commissions", NAME)
# kept beside the source photos, not in the site, so it never gets published
PICKS = os.path.join(SRC, f".picks-{NAME}.json")
CACHE = os.path.join(tempfile.gettempdir(), "po-photo-picker-thumbs")
PORT = int(os.environ.get("PICKER_PORT", 8092))
EXTS = (".jpg", ".jpeg", ".png", ".webp")

os.makedirs(CACHE, exist_ok=True)


def photos():
    return sorted(f for f in os.listdir(SRC) if f.lower().endswith(EXTS))


def load_picks():
    try:
        with open(PICKS, encoding="utf-8") as fh:
            return json.load(fh).get("picked", [])
    except (OSError, ValueError):
        return []


def thumb(name):
    src = os.path.join(SRC, name)
    key = f"{name}-{int(os.path.getmtime(src))}.jpg"
    path = os.path.join(CACHE, key)
    if not os.path.exists(path):
        im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
        im.thumbnail((640, 640))
        im.save(path, "JPEG", quality=82)
    with open(path, "rb") as fh:
        return fh.read()


def save(picked):
    os.makedirs(DEST, exist_ok=True)
    previous = set(load_picks())
    names = set(photos())
    picked = [p for p in picked if p in names]
    for old in previous - set(picked):
        target = os.path.join(DEST, old)
        if os.path.exists(target):
            os.remove(target)
    for p in picked:
        shutil.copy2(os.path.join(SRC, p), os.path.join(DEST, p))
    with open(PICKS, "w", encoding="utf-8") as fh:
        json.dump({"dest": os.path.relpath(DEST, SITE), "picked": picked}, fh, indent=2)
    return len(picked)


PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Photo picker</title>
<style>
  :root { --navy:#15073d; --off:#f7f7f7; }
  * { box-sizing:border-box; }
  body { margin:0; font:15px/1.4 system-ui,sans-serif; background:var(--off); color:var(--navy); }
  header { position:sticky; top:0; z-index:2; display:flex; gap:16px; align-items:center; flex-wrap:wrap;
           padding:12px 20px; background:var(--navy); color:var(--off); }
  header h1 { font-size:17px; margin:0; font-weight:600; }
  header .src { opacity:.7; font-size:13px; }
  header .sp { flex:1; }
  button { font:inherit; border:2px solid var(--off); background:transparent; color:var(--off);
           padding:6px 14px; border-radius:999px; cursor:pointer; }
  button.primary { background:var(--off); color:var(--navy); font-weight:600; }
  button:focus-visible { outline:3px solid #fff; outline-offset:2px; }
  #msg { font-size:13px; min-width:10ch; }
  main { display:grid; grid-template-columns:repeat(auto-fill,minmax(240px,1fr)); gap:10px; padding:16px 20px 60px; }
  .ph { position:relative; aspect-ratio:3/2; background:#ddd; border-radius:6px; overflow:hidden; cursor:pointer;
        border:0; padding:0; outline:4px solid transparent; outline-offset:-4px; transition:opacity .15s; }
  .ph img { width:100%; height:100%; object-fit:contain; background:#222; display:block; }
  .ph .n { position:absolute; left:6px; bottom:6px; font-size:11px; color:#fff; background:rgba(0,0,0,.5);
           padding:2px 6px; border-radius:4px; }
  .ph .view { position:absolute; right:6px; bottom:6px; font-size:12px; padding:2px 8px; background:rgba(0,0,0,.55);
              border:0; color:#fff; }
  .ph .tick { position:absolute; top:8px; right:8px; width:28px; height:28px; border-radius:50%;
              border:2px solid #fff; background:rgba(0,0,0,.3); display:grid; place-items:center; color:#fff; font-weight:700; }
  .ph.on { outline-color:var(--navy); }
  .ph.on .tick { background:var(--navy); }
  body.only .ph:not(.on) { display:none; }
  body.dim .ph:not(.on) { opacity:.45; }
  #lb { position:fixed; inset:0; z-index:5; background:rgba(10,4,30,.94); display:none; align-items:center; justify-content:center; }
  #lb.open { display:flex; }
  #lb img { max-width:94vw; max-height:86vh; }
  #lb .bar { position:absolute; bottom:16px; left:0; right:0; display:flex; gap:12px; justify-content:center; align-items:center; color:var(--off); }
</style></head>
<body class="dim">
<header>
  <h1>Photo picker</h1><span class="src">__SRC__ &rarr; commissions/__NAME__/</span>
  <span class="sp"></span>
  <span id="count">0 picked</span>
  <button id="dimBtn">Dim unpicked: on</button>
  <button id="onlyBtn">Show picked only</button>
  <button id="clearBtn">Clear</button>
  <button id="saveBtn" class="primary">Save picks</button>
  <span id="msg" role="status" aria-live="polite"></span>
</header>
<main id="grid"></main>
<div id="lb" role="dialog" aria-label="Large view">
  <img id="lbImg" alt="">
  <div class="bar"><button id="prev">&larr; Prev</button><span id="lbName"></span>
    <button id="lbPick" class="primary">Pick</button><button id="next">Next &rarr;</button><button id="close">Close (Esc)</button></div>
</div>
<script>
const DATA = __DATA__;
const picked = new Set(DATA.picked);
const grid = document.getElementById('grid');
let cur = -1, hover = -1;
function count(){ document.getElementById('count').textContent = picked.size + ' picked'; }
DATA.photos.forEach((name, i) => {
  const d = document.createElement('div');
  d.className = 'ph' + (picked.has(name) ? ' on' : '');
  d.tabIndex = 0; d.dataset.i = i;
  d.innerHTML = `<img loading="lazy" src="/thumb?f=${encodeURIComponent(name)}" alt=""><span class="tick">✓</span><span class="n">${name}</span><button class="view">View</button>`;
  d.addEventListener('click', e => { if (e.target.classList.contains('view')) { open(i); return; } toggle(i); });
  d.addEventListener('keydown', e => { if (e.key === 'Enter') toggle(i); if (e.key === ' ') { e.preventDefault(); open(i); } });
  d.addEventListener('mouseenter', () => hover = i);
  grid.appendChild(d);
});
function toggle(i){
  const name = DATA.photos[i], el = grid.children[i];
  if (picked.has(name)) picked.delete(name); else picked.add(name);
  el.classList.toggle('on', picked.has(name)); count(); syncLb();
}
const lb = document.getElementById('lb');
function open(i){ cur = i; lb.classList.add('open'); show(); }
function show(){ const n = DATA.photos[cur]; document.getElementById('lbImg').src = '/full?f=' + encodeURIComponent(n);
  document.getElementById('lbName').textContent = n + '  (' + (cur+1) + ' of ' + DATA.photos.length + ')'; syncLb(); }
function syncLb(){ if (cur < 0) return; document.getElementById('lbPick').textContent = picked.has(DATA.photos[cur]) ? 'Picked ✓ (P)' : 'Pick (P)'; }
function step(d){ cur = (cur + d + DATA.photos.length) % DATA.photos.length; show(); }
function close(){ lb.classList.remove('open'); cur = -1; }
document.getElementById('prev').onclick = () => step(-1);
document.getElementById('next').onclick = () => step(1);
document.getElementById('close').onclick = close;
document.getElementById('lbPick').onclick = () => toggle(cur);
document.addEventListener('keydown', e => {
  if (!lb.classList.contains('open')) { if (e.key === ' ' && hover >= 0 && document.activeElement === document.body) { e.preventDefault(); open(hover); } return; }
  if (e.key === 'Escape') close(); else if (e.key === 'ArrowRight') step(1); else if (e.key === 'ArrowLeft') step(-1);
  else if (e.key === 'p' || e.key === 'P' || e.key === ' ' || e.key === 'Enter') { e.preventDefault(); toggle(cur); }
});
document.getElementById('dimBtn').onclick = e => { const on = document.body.classList.toggle('dim'); e.target.textContent = 'Dim unpicked: ' + (on ? 'on' : 'off'); };
document.getElementById('onlyBtn').onclick = e => { const on = document.body.classList.toggle('only'); e.target.textContent = on ? 'Show all' : 'Show picked only'; };
document.getElementById('clearBtn').onclick = () => { if (!confirm('Unpick everything?')) return; picked.clear(); [...grid.children].forEach(c => c.classList.remove('on')); count(); };
document.getElementById('saveBtn').onclick = async () => {
  const msg = document.getElementById('msg'); msg.textContent = 'Saving…';
  const order = DATA.photos.filter(n => picked.has(n));
  const r = await fetch('/save', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({picked: order})});
  const j = await r.json(); msg.textContent = r.ok ? 'Saved ' + j.saved + ' photos' : 'Error: ' + j.error;
};
count();
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def file_arg(self):
        name = parse_qs(urlparse(self.path).query).get("f", [""])[0]
        return name if name in photos() else None

    def do_GET(self):
        route = urlparse(self.path).path
        if route == "/":
            data = json.dumps({"photos": photos(), "picked": load_picks()})
            html = PAGE.replace("__DATA__", data).replace("__SRC__", os.path.basename(SRC)).replace("__NAME__", NAME)
            self.send(200, html.encode(), "text/html; charset=utf-8")
        elif route in ("/thumb", "/full"):
            name = self.file_arg()
            if not name:
                return self.send(404, b"not found", "text/plain")
            if route == "/thumb":
                body = thumb(name)
            else:
                with open(os.path.join(SRC, name), "rb") as fh:
                    body = fh.read()
            self.send(200, body, "image/jpeg" if name.lower().endswith((".jpg", ".jpeg")) else "image/png")
        else:
            self.send(404, b"not found", "text/plain")

    def do_POST(self):
        if urlparse(self.path).path != "/save":
            return self.send(404, b"not found", "text/plain")
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            n = save(body.get("picked", []))
            self.send(200, json.dumps({"saved": n}).encode(), "application/json")
        except Exception as e:  # report back to the page
            self.send(500, json.dumps({"error": str(e)}).encode(), "application/json")


if __name__ == "__main__":
    if not os.path.isdir(SRC):
        sys.exit(f"No such folder: {SRC}")
    print(f"{len(photos())} photos in {SRC}")
    print(f"Picks go to {DEST}")
    print(f"Open http://127.0.0.1:{PORT}")
    webbrowser.open(f"http://127.0.0.1:{PORT}")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
