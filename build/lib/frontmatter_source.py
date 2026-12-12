"""Read content/blog/*.md (YAML frontmatter + Markdown body) -- the source
format both Decap CMS and migrate_legacy_posts.py write. Returns dicts shaped
like the old CSV rows so build_blog_posts() in generate.py needs minimal
changes: {slug, title, date, summary, image, body}."""
from __future__ import annotations

import datetime as _datetime
from pathlib import Path

import yaml


def _coerce_date(value) -> str:
    """YAML's SafeLoader auto-parses bare ISO dates into date/datetime
    objects; Decap's datetime widget may also write a full timestamp. Always
    hand back a plain 'YYYY-MM-DD' string (or the raw value if it's neither,
    so a genuinely bad value still reaches parse_iso()'s error message)."""
    if isinstance(value, _datetime.datetime):
        return value.date().isoformat()
    if isinstance(value, _datetime.date):
        return value.isoformat()
    if isinstance(value, str):
        return value.strip()[:10]
    return str(value)


def _clean_path(value) -> str:
    """The admin panel writes '/images/uploads/x.jpg'; the site stores paths
    root-relative ('images/...'), so drop the leading slash."""
    return str(value or "").strip().lstrip("/")


def _gallery(value) -> list[tuple[str, str]]:
    """Frontmatter `gallery`: a list of image paths, or of
    {image, description} items. Returns [(path, description), ...]."""
    out = []
    for item in value or []:
        if isinstance(item, dict):
            path, desc = _clean_path(item.get("image")), str(item.get("description") or "").strip()
        else:
            path, desc = _clean_path(item), ""
        if path:
            out.append((path, desc))
    return out


def read_posts(content_dir: Path) -> list[dict]:
    posts = []
    for path in sorted(content_dir.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        if not text.startswith("---"):
            posts.append({"slug": path.stem, "_error": f"{path.name}: missing YAML frontmatter (must start with '---')"})
            continue
        try:
            _, fm_text, body = text.split("---", 2)
        except ValueError:
            posts.append({"slug": path.stem, "_error": f"{path.name}: malformed frontmatter (need two '---' fences)"})
            continue

        fm = yaml.safe_load(fm_text) or {}
        if fm.get("draft") is True:   # the admin panel's "Draft" switch: not published yet
            continue
        posts.append({
            "slug": path.stem,
            "title": str(fm.get("title", "")).strip(),
            "date": _coerce_date(fm.get("date", "")),
            "category": str(fm.get("category", "")).strip() or "news",
            "summary": str(fm.get("summary", "")).strip(),
            "image": _clean_path(fm.get("image", "")),
            # optional, for search engines and link previews (see build/lib/seo.py)
            "seo_title": str(fm.get("seo_title", "") or "").strip(),
            "description": str(fm.get("description", "") or "").strip(),
            "body": body.strip(),
            # optional, from the admin panel: extra photos, each with an optional description
            "gallery": _gallery(fm.get("gallery")),
        })
    return posts
