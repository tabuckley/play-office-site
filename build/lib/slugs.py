"""Slug generation for posts/artists."""
from __future__ import annotations

from slugify import slugify as _slugify


def make_slug(explicit: str, fallback_title: str) -> str:
    """Use an explicit slug column if given, else derive one from the title."""
    explicit = (explicit or "").strip()
    if explicit:
        return _slugify(explicit, lowercase=True, separator="-")
    return _slugify(fallback_title, lowercase=True, separator="-")
