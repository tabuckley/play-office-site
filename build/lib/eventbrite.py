"""Fetch an organization's live (upcoming/bookable) events from the
Eventbrite API v3. Returns plain dicts, not the generator's Event dataclass,
so this module has no dependency on generate.py."""
from __future__ import annotations

import requests

API_BASE = "https://www.eventbriteapi.com/v3"


def fetch_upcoming_events(token: str, organization_id: str) -> list[dict]:
    """One dict per live event: {title, date (YYYY-MM-DD), location,
    description, external_url}. Uses the inline `summary` field (<=140
    chars) for description rather than the separate per-event /description/
    endpoint -- avoids an extra API call per event and is plenty for the
    site's existing terse event-card copy."""
    events: list[dict] = []
    continuation = None
    while True:
        params = {"status": "live", "expand": "venue", "order_by": "start_asc", "page_size": 50}
        if continuation:
            params["continuation"] = continuation
        response = requests.get(
            f"{API_BASE}/organizations/{organization_id}/events/",
            headers={"Authorization": f"Bearer {token}"},
            params=params,
            timeout=30,
        )
        response.raise_for_status()
        data = response.json()

        for ev in data.get("events", []):
            venue = ev.get("venue") or {}
            addr = venue.get("address") or {}
            logo = ev.get("logo") or {}
            events.append({
                "title": (ev.get("name") or {}).get("text", ""),
                "date": ((ev.get("start") or {}).get("local", "") or "")[:10],
                "location": venue.get("name", ""),
                "description": (ev.get("summary") or "").strip(),
                "external_url": ev.get("url", ""),
                # extra detail for the Programme page's search-engine data (schema.org Event)
                "start": _with_offset(ev.get("start") or {}),
                "end": _with_offset(ev.get("end") or {}),
                "image": ((logo.get("original") or {}).get("url") or logo.get("url") or None),
                "online": bool(ev.get("online_event")),
                "address": {
                    "@type": "PostalAddress",
                    "streetAddress": ", ".join(x for x in (addr.get("address_1"), addr.get("address_2")) if x),
                    "addressLocality": addr.get("city") or "Portsmouth",
                    "postalCode": addr.get("postal_code") or "",
                    "addressCountry": addr.get("country") or "GB",
                } if addr.get("address_1") else None,
            })

        pagination = data.get("pagination", {})
        if pagination.get("has_more_items"):
            continuation = pagination.get("continuation")
        else:
            break
    return events


def _with_offset(when: dict) -> str | None:
    """Eventbrite's {'local': '2027-02-05T18:00:00', 'timezone': 'Europe/London'} as
    '2027-02-05T18:00:00+00:00', the form search engines want for event times."""
    local = when.get("local")
    if not local:
        return None
    try:
        from datetime import datetime
        from zoneinfo import ZoneInfo
        return datetime.fromisoformat(local).replace(tzinfo=ZoneInfo(when.get("timezone") or "Europe/London")).isoformat()
    except Exception:
        return local
