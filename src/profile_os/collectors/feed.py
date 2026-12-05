"""Optional RSS/Atom feed collector (isolated plugin contract)."""

from __future__ import annotations

import urllib.request
import xml.etree.ElementTree as ET
from typing import Any


def collect_feed(url: str, max_items: int = 5, timeout: int = 10) -> dict[str, Any]:
    if not url:
        return {"schema_version": 1, "status": "disabled", "items": []}
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "profile-os/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            root = ET.fromstring(resp.read())
        items: list[dict[str, str]] = []
        for entry in root.findall(".//item")[:max_items]:
            items.append(
                {
                    "title": (entry.findtext("title") or "").strip(),
                    "url": (entry.findtext("link") or "").strip(),
                    "date": (entry.findtext("pubDate") or "").strip(),
                }
            )
        if not items:
            ns = {"atom": "http://www.w3.org/2005/Atom"}
            for entry in root.findall(".//atom:entry", ns)[:max_items]:
                link_el = entry.find("atom:link", ns)
                items.append(
                    {
                        "title": (entry.findtext("atom:title", default="", namespaces=ns) or "").strip(),
                        "url": link_el.attrib.get("href", "") if link_el is not None else "",
                        "date": (entry.findtext("atom:updated", default="", namespaces=ns) or "").strip(),
                    }
                )
        return {"schema_version": 1, "status": "ok", "items": items}
    except Exception as exc:
        return {"schema_version": 1, "status": "unavailable", "error": str(exc), "items": []}
