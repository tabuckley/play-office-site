#!/usr/bin/env python
"""One-time helper: extract existing post/*.html and programme.html content.

Blog posts are written straight into content/blog/<slug>.md (frontmatter +
Markdown body) -- the source format Decap CMS and generate.py's blog pipeline
both read. Events are written to a CSV ready to paste into the Events tab of
the Google Sheet (Events/Artist Profiles still use the sheet pipeline).

Not part of the ongoing generate.py pipeline -- run this once. Review the
output (especially event dates and the two posts with no original date, see
the warnings printed below) before publishing.

Usage:
  pip install -r build/requirements-migrate.txt
  python build/migrate_legacy_posts.py

Writes content/blog/*.md and build/migration_output/events_seed.csv.
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

import yaml
from bs4 import BeautifulSoup
from markdownify import markdownify

REPO_ROOT = Path(__file__).resolve().parent.parent
CONTENT_BLOG_DIR = REPO_ROOT / "content" / "blog"
OUTPUT_DIR = Path(__file__).resolve().parent / "migration_output"

MONTHS = {name: i for i, name in enumerate(
    ["January", "February", "March", "April", "May", "June", "July", "August",
     "September", "October", "November", "December"], start=1,
)}


def parse_display_date(text: str) -> str:
    """'7 May 2025' -> '2025-05-07'. Returns '' if unparseable."""
    m = re.match(r"(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})", text.strip())
    if not m:
        return ""
    day, month_name, year = m.groups()
    month = MONTHS.get(month_name)
    if not month:
        return ""
    return f"{year}-{month:02d}-{int(day):02d}"


def extract_card_summaries() -> dict[str, str]:
    """slug -> card-desc text, read from journal.html's existing cards."""
    soup = BeautifulSoup((REPO_ROOT / "journal.html").read_text(encoding="utf-8"), "html.parser")
    summaries = {}
    for card in soup.select("a.card"):
        href = card.get("href", "")
        m = re.match(r"post/(.+)\.html$", href)
        if not m:
            continue
        desc = card.select_one(".card-desc")
        if desc:
            summaries[m.group(1)] = desc.get_text(strip=True)
    return summaries


def migrate_posts() -> int:
    summaries = extract_card_summaries()
    CONTENT_BLOG_DIR.mkdir(parents=True, exist_ok=True)
    count = 0
    for path in sorted((REPO_ROOT / "post").glob("*.html")):
        slug = path.stem
        soup = BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")

        h1 = soup.select_one(".article-hero-inner h1")
        title = h1.get_text(strip=True) if h1 else ""

        date_el = soup.select_one(".article-date")
        date_iso = parse_display_date(date_el.get_text()) if date_el else ""

        hero_img = soup.select_one("div[style*='max-width:960px'] img")
        image = hero_img.get("src", "") if hero_img else ""
        if image.startswith("../"):
            image = image[len("../"):]  # store root-relative; generate.py's resolve_asset() adds '../' back for post pages

        body_el = soup.select_one(".article-body")
        body_md = markdownify(str(body_el), heading_style="ATX").strip() if body_el else ""

        frontmatter = {
            "title": title,
            "date": date_iso or "TODO-fix-me",  # placeholder that will hard-fail generate.py's date parser rather than silently publish with a wrong date
            "summary": summaries.get(slug, ""),
        }
        if image:
            frontmatter["image"] = image

        text = (
            "---\n"
            + yaml.safe_dump(frontmatter, sort_keys=False, allow_unicode=True, default_flow_style=False, width=100000)
            + "---\n\n" + body_md + "\n"
        )
        (CONTENT_BLOG_DIR / f"{slug}.md").write_text(text, encoding="utf-8", newline="\n")
        count += 1

        if not date_iso:
            print(f"WARNING: could not parse date for '{slug}' -- date is set to 'TODO-fix-me', edit content/blog/{slug}.md before it'll build", file=sys.stderr)
        if not summaries.get(slug):
            print(f"WARNING: no journal.html card-desc found for '{slug}' -- summary is blank", file=sys.stderr)
    return count


def migrate_events() -> list[dict]:
    soup = BeautifulSoup((REPO_ROOT / "programme.html").read_text(encoding="utf-8"), "html.parser")
    rows = []
    for group in soup.select(".event-year-group"):
        year_el = group.select_one(".event-year")
        year = year_el.get_text(strip=True) if year_el else "0000"
        for item in group.select(".event-item"):
            event_type = item.select_one(".event-type")
            location = item.select_one(".event-location")
            h4 = item.select_one("h4")
            desc = item.select_one("p")
            link = h4.select_one("a") if h4 else None
            related_slug = ""
            if link and link.get("href", "").startswith("post/"):
                related_slug = link["href"][len("post/"):-len(".html")]
            rows.append({
                "Published": "TRUE",
                "Title": h4.get_text(strip=True) if h4 else "",
                "Date": f"{year}-01-01",
                "EventType": event_type.get_text(strip=True) if event_type else "",
                "Location": location.get_text(strip=True) if location else "",
                "Description": desc.get_text(strip=True) if desc else "",
                "RelatedPostSlug": related_slug,
            })
    print(
        f"NOTE: {len(rows)} events migrated with a placeholder day/month (YYYY-01-01) -- "
        "the original archive only recorded the year. Edit the Date column with real "
        "dates where you know them before publishing.",
        file=sys.stderr,
    )
    return rows


def write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows to {path}")


def main() -> int:
    post_count = migrate_posts()
    print(f"Wrote {post_count} files to {CONTENT_BLOG_DIR}")

    events = migrate_events()
    write_csv(
        OUTPUT_DIR / "events_seed.csv", events,
        ["Published", "Title", "Date", "EventType", "Location", "Description", "RelatedPostSlug"],
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
