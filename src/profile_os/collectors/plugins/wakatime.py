"""Opt-in WakaTime coding stats plugin."""

from __future__ import annotations

import json
import os
import urllib.request
from typing import Any


def collect(config: dict[str, Any] | None = None) -> dict[str, Any]:
    api_key = os.environ.get("WAKATIME_API_KEY", "").strip()
    if not api_key:
        return {"schema_version": 1, "status": "disabled", "languages": []}
    try:
        url = "https://wakatime.com/api/v1/users/current/stats/last_7_days"
        req = urllib.request.Request(
            url,
            headers={"Authorization": f"Basic {api_key}", "User-Agent": "profile-os/1.0"},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            payload = json.loads(resp.read().decode("utf-8")).get("data", {})
        langs = [
            {"name": l["name"], "percent": l["percent"], "text": l.get("text", "")}
            for l in payload.get("languages", [])[:6]
        ]
        return {
            "schema_version": 1,
            "status": "ok",
            "human_readable_total": payload.get("human_readable_total", ""),
            "languages": langs,
        }
    except Exception as exc:
        return {"schema_version": 1, "status": "unavailable", "error": str(exc), "languages": []}
