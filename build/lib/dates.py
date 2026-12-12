"""Date parsing/formatting helpers for the content generator."""
from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo


class DateFormatError(ValueError):
    pass


def parse_iso(value: str, *, context: str = "") -> date:
    """Parse a YYYY-MM-DD string from a sheet cell into a date."""
    value = (value or "").strip()
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError as exc:
        prefix = f"{context}: " if context else ""
        raise DateFormatError(
            f"{prefix}invalid date {value!r}, expected YYYY-MM-DD"
        ) from exc


def format_display(value: date) -> str:
    """Format a date as '7 May 2025' (platform-independent, unlike %-d/%#d)."""
    return f"{value.day} {value.strftime('%B %Y')}"


def today_in(timezone: str) -> date:
    return datetime.now(ZoneInfo(timezone)).date()


def is_upcoming(event_date: date, today: date) -> bool:
    return event_date >= today
