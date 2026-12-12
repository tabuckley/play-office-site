"""Fetch a published-to-web Google Sheet tab as a list of row dicts."""
from __future__ import annotations

import csv
import io
from pathlib import Path

import requests


def fetch_csv(source: str) -> list[dict[str, str]]:
    """Fetch and parse a CSV. `source` may be an http(s) URL or a local file
    path (the latter used by tests/fixtures, never in production config)."""
    if source.startswith("http://") or source.startswith("https://"):
        response = requests.get(source, timeout=30)
        response.raise_for_status()
        text = response.text
    else:
        text = Path(source).read_text(encoding="utf-8")

    reader = csv.DictReader(io.StringIO(text))
    return [row for row in reader]


def truthy(value: str) -> bool:
    return (value or "").strip().upper() in ("TRUE", "YES", "1")
