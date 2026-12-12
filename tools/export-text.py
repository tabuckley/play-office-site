"""Export the site's visible text to one Markdown file, for rewriting.
Run: python tools/export-text.py [output.md] [--blog-only]"""
import sys, os, re, glob, html
from html.parser import HTMLParser

PAGES = ["index.html", "programme.html", "impact.html", "gallery.html", "journal.html", "accessibility.html"]
SKIP = {"script", "style", "svg", "nav", "noscript", "template"}
BLOCK = {"h1","h2","h3","h4","h5","h6","p","li","figcaption","blockquote","dt","dd","button","summary","td","th","label"}
VOID = {"img","br","hr","input","meta","link","source","wbr","area","col","embed","track"}

class Grab(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out=[]; self.skip=0; self.buf=[]; self.stack=[]; self.in_body=False
    def flush(self, tag=None):
        t=re.sub(r"\s+([,.;:!?’])",r"\1",re.sub(r"\s+"," ","".join(self.buf))).strip(); self.buf=[]
        if not t: return
        if tag and tag[0]=="h" and tag[1:].isdigit(): self.out.append("\n"+"#"*min(int(tag[1])+1,6)+" "+t+"\n")
        elif tag=="li": self.out.append("- "+t)
        else: self.out.append(t+"\n")
    def handle_starttag(self, tag, a):
        a=dict(a)
        if tag=="body": self.in_body=True
        if tag in VOID:
            if tag=="br" and not self.skip: self.buf.append(" / ")
            if tag=="img" and not self.skip and a.get("alt"): self.out.append(f"[image alt: {a['alt']}]")
            return
        if tag=="section" and not self.skip:
            self.flush(); self.out.append(f"\n---\n<!-- section: {a.get('id') or a.get('class','')} -->")
        hidden = a.get("aria-hidden")=="true" or "menu" in (a.get("class") or "") or a.get("class")=="skip-link"
        if tag in SKIP or tag=="footer" or hidden: self.skip+=1; self.stack.append("_skip_"+tag); return
        if tag in ("span","strong","em","a","b","i") and not self.skip: self.buf.append(" ")
        if tag in BLOCK and not self.skip: self.flush()
        self.stack.append(tag)
    def handle_endtag(self, tag):
        if tag in VOID: return
        if tag in ("span","strong","em","a","b","i") and not self.skip: self.buf.append(" ")
        while self.stack:
            t=self.stack.pop()
            if t.startswith("_skip_"):
                self.skip=max(0,self.skip-1)
                if t[6:]==tag: break
                continue
            if t in BLOCK and not self.skip: self.flush(t)
            if t==tag: break
        if tag in ("div","a","section","ul","ol","figure") and not self.skip: self.flush()
    def handle_data(self, d):
        if self.in_body and not self.skip: self.buf.append(d)

def page_text(path):
    g=Grab(); g.feed(open(path,encoding="utf-8").read()); g.flush()
    txt="\n".join(g.out)
    return re.sub(r"\n{3,}","\n\n",txt).strip()

args=[x for x in sys.argv[1:] if not x.startswith("--")]
if "--blog-only" in sys.argv: PAGES=[]
out=args[0] if args else "site-text.md"
parts=["# Play Office blog posts\n\nAll journal posts, one after another. Keep each post's header line so the text can be matched back to its post.\n" if not PAGES else "# Play Office website text\n\nEvery page's visible text, page by page. Headings are marked with #. `[image alt: ...]` lines are image descriptions for screen readers. Blog posts are at the end, from their source files.\n"]
for p in PAGES:
    title=re.search(r"<title>(.*?)</title>",open(p,encoding="utf-8").read(),re.S)
    parts.append(f"\n\n=====================================\n# PAGE: {p}  ({html.unescape(title.group(1).strip()) if title else ''})\n=====================================\n\n"+page_text(p))
for md in sorted(glob.glob("content/blog/*.md")):
    s=open(md,encoding="utf-8").read()
    s=re.sub(r"^---\n.*?\n---\n","",s,flags=re.S) if s.startswith("---") else s
    t=re.search(r"^title:\s*(.+)$",open(md,encoding="utf-8").read(),re.M)
    s=re.sub(r"\\([-*_.!()\[\]#+])", r"\1", s)
    parts.append(f"\n\n=====================================\n# BLOG POST: {os.path.basename(md)}  ({t.group(1).strip() if t else ''})\n=====================================\n\n"+s.strip())
open(out,"w",encoding="utf-8").write("\n".join(parts)+"\n")
print(out, sum(len(x.split()) for x in parts), "words")
