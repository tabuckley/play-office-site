"""Search and sharing metadata for every page: one place to change it.

Each page's <head> carries a block between <!-- SEO:START --> and <!-- SEO:END -->
with its title, description, canonical address, social share tags, icons and
schema.org structured data (JSON-LD). The build writes it:

  * blog posts get theirs from post.html.j2 (render_posts passes `seo_head`);
  * every other page gets it from STATIC_PAGES below, via apply_static_pages().

Canonical addresses have no ".html" (https://www.play-office.com/post/resonate-i),
matching the old Wix site's addresses so existing search rankings carry over.
GitHub Pages serves /post/resonate-i from post/resonate-i.html.
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

SITE_URL = "https://www.play-office.com"
SITE_NAME = "Play Office"
LOCALE = "en_GB"
LANG = "en-GB"
DEFAULT_CARD = "images/og/home.jpg"

ORG_ID = f"{SITE_URL}/#organization"
WEBSITE_ID = f"{SITE_URL}/#website"
BLOG_ID = f"{SITE_URL}/journal#blog"

INSTAGRAM = "https://www.instagram.com/_playoffice/"
EVENTBRITE = "https://www.eventbrite.co.uk/o/thomas-buckley-74460247543"
GOOGLE_PROFILE = "https://maps.app.goo.gl/qPWGm58zSCJQGkUg9"   # the Google Business Profile

ADDRESS = {
    "@type": "PostalAddress",
    "streetAddress": "The Old Pay Office, Victory Gate, HM Naval Base",
    "addressLocality": "Portsmouth",
    "addressRegion": "Hampshire",
    "postalCode": "PO1 3LJ",
    "addressCountry": "GB",
}
GEO = {"@type": "GeoCoordinates", "latitude": 50.799129, "longitude": -1.107076}


def organization() -> dict:
    """The full description of Play Office. Lives on the homepage; other pages
    point at it by @id."""
    return {
        "@type": ["LocalBusiness", "ArtsOrganization"],
        "@id": ORG_ID,
        "name": SITE_NAME,
        "alternateName": "Play Office Portsmouth",
        "description": ("Play Office is a free creative technology lab, equipment library and artist "
                        "studio at The Old Pay Office in Portsmouth Historic Quarter. Artists, students "
                        "and community groups borrow VR, projection and sound kit for free, join "
                        "hands-on workshops and make new work with immersive media."),
        "slogan": "Technology should serve everyone.",
        "url": f"{SITE_URL}/",
        "logo": {"@type": "ImageObject", "url": f"{SITE_URL}/icon-512.png", "width": 512, "height": 512},
        "image": f"{SITE_URL}/{DEFAULT_CARD}",
        "email": "hello@play-office.com",
        "telephone": "+44 7530 456839",
        "address": ADDRESS,
        "geo": GEO,
        "hasMap": GOOGLE_PROFILE,
        "containedInPlace": {"@type": "Place", "name": "Portsmouth Historic Quarter"},
        "areaServed": {"@type": "City", "name": "Portsmouth"},
        "foundingDate": "2023",
        "isAccessibleForFree": True,
        "priceRange": "Free",
        "currenciesAccepted": "GBP",
        "openingHoursSpecification": [{
            "@type": "OpeningHoursSpecification",
            "dayOfWeek": "https://schema.org/Friday",
            "opens": "10:00",
            "closes": "17:00",
            "description": "Open studio: drop in, no booking needed",
        }],
        "amenityFeature": [
            {"@type": "LocationFeatureSpecification", "name": "Step-free access", "value": True},
            {"@type": "LocationFeatureSpecification", "name": "Free equipment library", "value": True},
        ],
        "knowsAbout": ["Creative technology", "Virtual reality", "Extended reality (XR)",
                       "Augmented reality", "Projection mapping", "Photogrammetry", "3D scanning",
                       "Immersive media", "TouchDesigner", "Digital art", "Artist development"],
        "employee": [
            {"@type": "Person", "name": "Thomas Buckley", "jobTitle": "Director"},
            {"@type": "Person", "name": "James Wylie", "jobTitle": "Studio Manager"},
        ],
        "funder": [
            {"@type": "Organization", "name": "Arts Council England", "url": "https://www.artscouncil.org.uk/"},
            {"@type": "Organization", "name": "British Council", "url": "https://www.britishcouncil.org/"},
            {"@type": "GovernmentOrganization", "name": "Portsmouth City Council", "url": "https://www.portsmouth.gov.uk/"},
        ],
        "sameAs": [INSTAGRAM, EVENTBRITE, GOOGLE_PROFILE],
    }


def website() -> dict:
    return {"@type": "WebSite", "@id": WEBSITE_ID, "url": f"{SITE_URL}/", "name": SITE_NAME,
            "description": "Portsmouth's free creative technology lab and art studio.",
            "publisher": {"@id": ORG_ID}, "inLanguage": LANG}


def url_for(rel: str) -> str:
    """'index.html' -> https://.../ ; 'post/x.html' -> https://.../post/x"""
    rel = rel.replace("\\", "/")
    if rel in ("index.html", ""):
        return f"{SITE_URL}/"
    return f"{SITE_URL}/{rel[:-5] if rel.endswith('.html') else rel}"


def abs_asset(path: str) -> str:
    if re.match(r"https?://", path):
        return path
    return f"{SITE_URL}/{path.lstrip('./').lstrip('/')}" if not path.startswith("../") else f"{SITE_URL}/{path[3:]}"


def breadcrumbs(items: list[tuple[str, str]]) -> dict:
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": name, "item": url}
        for i, (name, url) in enumerate(items)]}


def _attr(text: str) -> str:
    return html.escape(html.unescape(text), quote=True)


# Cloudflare Web Analytics for www.play-office.com: counts visits without cookies
# or personal data (see privacy-policy.html). The token is public by design.
ANALYTICS = ("<script defer src='https://static.cloudflareinsights.com/beacon.min.js' "
             "data-cf-beacon='{\"token\": \"42303f2fc6154f028a8432cba76a6954\"}'></script>")


def head_block(*, rel: str, prefix: str, title: str, description: str, card: str, card_alt: str,
               og_type: str = "website", graph: list[dict] | None = None,
               published: str | None = None, section: str | None = None,
               robots: str = "index, follow, max-image-preview:large") -> str:
    """The <head> block. `prefix` is '' for top-level pages and '../' inside post/,
    so the icon links also work on the github.io preview address."""
    url = url_for(rel)
    card_url = abs_asset(card)
    t, d, a = _attr(title), _attr(description), _attr(card_alt)
    lines = [
        "<!-- SEO:START (written by build/generate.py from build/lib/seo.py; edit there) -->",
        f"<title>{t}</title>",
        f'<meta name="description" content="{d}">',
        f'<link rel="canonical" href="{url}">',
        f'<meta name="robots" content="{robots}">',
        f'<meta property="og:site_name" content="{SITE_NAME}">',
        f'<meta property="og:locale" content="{LOCALE}">',
        f'<meta property="og:type" content="{og_type}">',
        f'<meta property="og:url" content="{url}">',
        f'<meta property="og:title" content="{t}">',
        f'<meta property="og:description" content="{d}">',
        f'<meta property="og:image" content="{card_url}">',
        f'<meta property="og:image:width" content="1200">',
        f'<meta property="og:image:height" content="630">',
        f'<meta property="og:image:alt" content="{a}">',
    ]
    if published:
        lines.append(f'<meta property="article:published_time" content="{published}">')
    if section:
        lines.append(f'<meta property="article:section" content="{_attr(section)}">')
    lines += [
        '<meta name="twitter:card" content="summary_large_image">',
        f'<meta name="twitter:title" content="{t}">',
        f'<meta name="twitter:description" content="{d}">',
        f'<meta name="twitter:image" content="{card_url}">',
        f'<meta name="twitter:image:alt" content="{a}">',
        '<meta name="theme-color" content="#15073d">',
        f'<link rel="icon" href="{prefix}favicon.ico" sizes="48x48">',
        f'<link rel="icon" href="{prefix}favicon.svg" type="image/svg+xml">',
        f'<link rel="apple-touch-icon" href="{prefix}apple-touch-icon.png">',
        f'<link rel="manifest" href="{prefix}site.webmanifest">',
        f'<link rel="alternate" type="application/rss+xml" title="Play Office Journal" href="{prefix}blog-feed.xml">',
    ]
    if graph:
        data = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False,
                          separators=(",", ":")).replace("</", "<\\/")
        lines.append(f'<script type="application/ld+json">{data}</script>')
    lines.append(ANALYTICS)
    lines.append("<!-- SEO:END -->")
    return "\n  ".join(lines)


# ── pages that aren't blog posts ─────────────────────────────────────────────
# title: under 60 characters (Google cuts longer ones); description: 120 to 160.
STATIC_PAGES = {
    "index.html": {
        "title": "Play Office | Free Creative Technology Lab in Portsmouth",
        "description": ("Play Office is a free creative technology lab and art studio in Portsmouth. "
                        "Borrow VR, projection and sound kit, join free workshops and make new work."),
        "card": "images/og/home.jpg",
        "card_alt": "Play Office: free creative technology lab and art studio, Portsmouth",
        "type": "WebPage", "crumb": None,
    },
    "journal.html": {
        "title": "Journal: Workshops, Exhibitions and News | Play Office",
        "description": ("Stories from Play Office: free creative technology workshops, Resonate artist "
                        "exhibitions and international projects, from Portsmouth to Cairo and Beirut."),
        "card": "images/og/journal.jpg", "card_alt": "Play Office Journal",
        "type": "CollectionPage", "crumb": "Journal",
    },
    "programme.html": {
        "title": "Free Workshops and Open Studio, Portsmouth | Play Office",
        "description": ("What's on at Play Office, Portsmouth: free creative technology workshops, an open "
                        "studio every Friday from 10am to 5pm, and ways to borrow kit and take part."),
        "card": "images/og/programme.jpg", "card_alt": "Play Office Programme",
        "type": "WebPage", "crumb": "Programme",
    },
    "impact.html": {
        "title": "Our Impact Since 2023 | Play Office Portsmouth",
        "description": ("Since 2023 Play Office has engaged 40 artists, reached 2,996 participants and "
                        "welcomed 6,400 exhibition visits through free creative technology in Portsmouth."),
        "card": "images/og/impact.jpg", "card_alt": "Play Office Impact",
        "type": "AboutPage", "crumb": "Impact",
    },
    "commissions.html": {
        "title": "Commissions: Interactive Installations and Projection | Play Office",
        "description": ("Play Office designs and builds interactive installations, projection and digital "
                        "heritage projects for museums, festivals, councils and artists in Portsmouth and beyond."),
        "card": "images/photography/commissions/littlehampton/_R7A6601.jpg", "card_alt": "Play Office Commissions",
        "type": "WebPage", "crumb": "Commissions",
    },
    "gallery.html": {
        "title": "Gallery: Workshops, Exhibitions and Events | Play Office",
        "description": ("Photos from Play Office workshops, exhibitions and events at The Old Pay Office, "
                        "Portsmouth: VR, projection mapping, 3D capture, open studios and more."),
        "card": "images/og/gallery.jpg", "card_alt": "Play Office Gallery",
        "type": "ImageGallery", "crumb": "Gallery",
    },
    "accessibility.html": {
        "title": "Accessibility | Play Office Portsmouth",
        "description": ("Accessibility at Play Office, Portsmouth: step-free access, free places for "
                        "carers and companions, workshop support and how to ask for adjustments."),
        "card": DEFAULT_CARD, "card_alt": "Play Office", "type": "WebPage", "crumb": "Accessibility",
    },
    "privacy-policy.html": {
        "title": "Privacy Policy | Play Office",
        "description": ("How Play Office collects, uses and protects personal information, and your rights "
                        "over your data when you visit the site, book a workshop or borrow kit."),
        "card": DEFAULT_CARD, "card_alt": "Play Office", "type": "WebPage", "crumb": "Privacy policy",
    },
    "terms-conditions.html": {
        "title": "Terms and Conditions | Play Office",
        "description": ("The terms for using the Play Office website and taking part in Play Office "
                        "workshops, open studios, equipment loans and programmes in Portsmouth."),
        "card": DEFAULT_CARD, "card_alt": "Play Office", "type": "WebPage", "crumb": "Terms and conditions",
    },
}

_OLD_HEAD_TAGS = re.compile(
    r'\s*(?:<title>.*?</title>'
    r'|<meta\s+name="(?:description|robots|theme-color|twitter:[^"]*)"[^>]*>'
    r'|<meta\s+property="(?:og|article):[^"]*"[^>]*>'
    r'|<link\s+rel="(?:canonical|icon|apple-touch-icon|manifest|shortcut icon)"[^>]*>'
    r'|<link\s+rel="alternate"\s+type="application/rss\+xml"[^>]*>'
    r'|<script type="application/ld\+json">.*?</script>)', re.S)
_BLOCK = re.compile(r"<!-- SEO:START.*?<!-- SEO:END -->", re.S)


def set_head(page_html: str, block: str) -> str:
    """Put `block` into the page head, replacing an earlier block or the loose tags it supersedes."""
    page_html = re.sub(r'<html lang="[^"]*"', f'<html lang="{LANG}"', page_html, count=1)
    if _BLOCK.search(page_html):
        return _BLOCK.sub(lambda m: block, page_html, count=1)
    head_end = page_html.index("</head>")
    head, rest = page_html[:head_end], page_html[head_end:]
    head = _OLD_HEAD_TAGS.sub("", head)
    vp = re.search(r'<meta name="viewport"[^>]*>', head)
    at = vp.end() if vp else head.index("<head>") + len("<head>")
    return head[:at] + "\n  " + block + head[at:] + rest


def page_graph(rel: str, cfg: dict, extra: list[dict] | None = None) -> list[dict]:
    url = url_for(rel)
    page = {"@type": cfg["type"], "@id": f"{url}#webpage", "url": url, "name": html.unescape(cfg["title"]),
            "description": cfg["description"], "isPartOf": {"@id": WEBSITE_ID}, "inLanguage": LANG,
            "primaryImageOfPage": {"@type": "ImageObject", "url": abs_asset(cfg["card"]), "width": 1200, "height": 630}}
    graph = []
    if rel == "index.html":
        page["about"] = {"@id": ORG_ID}
        graph += [organization(), website()]
    else:
        page["publisher"] = {"@id": ORG_ID}
    if cfg.get("crumb"):
        page["breadcrumb"] = {"@id": f"{url}#breadcrumb"}
        bc = breadcrumbs([("Home", f"{SITE_URL}/"), (cfg["crumb"], url)])
        bc["@id"] = f"{url}#breadcrumb"
        graph.append(bc)
    graph.insert(0 if rel != "index.html" else 2, page)
    return graph + (extra or [])


def blog_graph(posts) -> dict:
    """The Journal as a schema.org Blog listing its posts, newest first."""
    return {"@type": "Blog", "@id": BLOG_ID, "url": url_for("journal.html"), "name": "Play Office Journal",
            "publisher": {"@id": ORG_ID}, "inLanguage": LANG,
            "blogPost": [{"@type": "BlogPosting", "@id": url_for(f"post/{p.slug}.html") + "#article",
                          "headline": html.unescape(p.title), "url": url_for(f"post/{p.slug}.html"),
                          "datePublished": p.date.isoformat()}
                         for p in sorted(posts, key=lambda p: p.date, reverse=True)]}


def apply_static_pages(root: Path, posts, write) -> None:
    """Rewrite the SEO block of every page in STATIC_PAGES. `write(path, text)` saves a page."""
    for rel, cfg in STATIC_PAGES.items():
        path = root / rel
        if not path.exists():
            continue
        extra = [blog_graph(posts)] if rel == "journal.html" else None
        block = head_block(rel=rel, prefix="", title=cfg["title"], description=cfg["description"],
                           card=cfg["card"], card_alt=cfg["card_alt"], graph=page_graph(rel, cfg, extra))
        write(path, set_head(path.read_text(encoding="utf-8"), block))


def post_head(post, card: str, cover: str | None, gallery_abs: list[str], description: str, title: str) -> str:
    rel = f"post/{post.slug}.html"
    url = url_for(rel)
    section = "Workshop" if post.category == "workshop" else "News"
    images = [abs_asset(card)] + ([abs_asset(cover)] if cover else [])
    article = {
        "@type": "BlogPosting", "@id": f"{url}#article", "mainEntityOfPage": {"@id": f"{url}#webpage"},
        "headline": html.unescape(post.title)[:110], "description": html.unescape(description),
        "image": images, "datePublished": post.date.isoformat(), "dateModified": post.date.isoformat(),
        "author": {"@type": "Organization", "@id": ORG_ID, "name": SITE_NAME, "url": f"{SITE_URL}/"},
        "publisher": {"@type": "Organization", "@id": ORG_ID, "name": SITE_NAME,
                      "logo": {"@type": "ImageObject", "url": f"{SITE_URL}/icon-512.png", "width": 512, "height": 512}},
        "isPartOf": {"@id": BLOG_ID}, "articleSection": section, "inLanguage": LANG,
    }
    if gallery_abs:
        article["associatedMedia"] = [{"@type": "ImageObject", "contentUrl": g} for g in gallery_abs[:20]]
    page = {"@type": "WebPage", "@id": f"{url}#webpage", "url": url, "name": html.unescape(title),
            "isPartOf": {"@id": WEBSITE_ID}, "breadcrumb": {"@id": f"{url}#breadcrumb"}, "inLanguage": LANG}
    bc = breadcrumbs([("Home", f"{SITE_URL}/"), ("Journal", url_for("journal.html")), (html.unescape(post.title), url)])
    bc["@id"] = f"{url}#breadcrumb"
    return head_block(rel=rel, prefix="../", title=f"{title} | {SITE_NAME}", description=description,
                      card=card, card_alt=html.unescape(post.title), og_type="article",
                      graph=[page, article, bc], published=post.date.isoformat(), section=section)


def events_graph(events, today) -> str:
    """JSON-LD for the upcoming Eventbrite events on the Programme page."""
    items = []
    for e in events:
        start = e.start or e.date.isoformat()
        ev = {
            "@type": "Event", "name": html.unescape(e.title), "startDate": start,
            "eventStatus": "https://schema.org/EventScheduled",
            "eventAttendanceMode": "https://schema.org/OnlineEventAttendanceMode" if e.online
            else "https://schema.org/OfflineEventAttendanceMode",
            "location": {"@type": "VirtualLocation", "url": e.external_url} if e.online else {
                "@type": "Place", "name": html.unescape(e.location or "The Old Pay Office"),
                "address": e.address or ADDRESS},
            "organizer": {"@type": "Organization", "@id": ORG_ID, "name": SITE_NAME, "url": f"{SITE_URL}/"},
            "isAccessibleForFree": True,
            "image": [e.image or f"{SITE_URL}/{DEFAULT_CARD}"],
        }
        if e.end:
            ev["endDate"] = e.end
        if e.description:
            ev["description"] = html.unescape(e.description)
        if e.external_url:
            ev["url"] = e.external_url
            ev["offers"] = {"@type": "Offer", "price": "0", "priceCurrency": "GBP", "url": e.external_url,
                            "availability": "https://schema.org/InStock", "validFrom": today.isoformat()}
        items.append(ev)
    if not items:
        return ""
    data = json.dumps({"@context": "https://schema.org", "@graph": items}, ensure_ascii=False,
                      separators=(",", ":")).replace("</", "<\\/")
    return f'<script type="application/ld+json">{data}</script>'
