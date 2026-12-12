"""Markdown -> HTML for article/bio bodies, matching the existing .article-body markup."""
from __future__ import annotations

import markdown as _markdown


def render_body(markdown_text: str) -> str:
    """Vanilla Markdown, no extensions -- output drops straight into .article-body."""
    return _markdown.markdown((markdown_text or "").strip(), extensions=[])
