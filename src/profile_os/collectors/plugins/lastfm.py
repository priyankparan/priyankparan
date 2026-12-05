"""Opt-in Last.fm recent track plugin."""

from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request
from typing import Any


def collect(config: dict[str, Any] | None = None) -> dict[str, Any]:
    api_key = os.environ.get("LASTFM_API_KEY", "").strip()
    user = (config or {}).get("username") or os.environ.get("LASTFM_USER", "").strip()
    if not api_key or not user:
        return {"schema_version": 1, "status": "disabled", "track": None}
    try:
        qs = urllib.parse.urlencode(
            {
                "method": "user.getrecenttracks",
                "user": user,
                "api_key": api_key,
                "format": "json",
                "limit": 1,
            }
        )
        req = urllib.request.Request(
            f"https://ws.audioscrobbler.com/2.0/?{qs}",
            headers={"User-Agent": "profile-os/1.0"},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        tracks = data.get("recenttracks", {}).get("track", [])
        if not tracks:
            return {"schema_version": 1, "status": "ok", "track": None}
        top = tracks[0] if isinstance(tracks, list) else tracks
        return {
            "schema_version": 1,
            "status": "ok",
            "track": {
                "name": top.get("name", ""),
                "artist": top.get("artist", {}).get("#text", ""),
                "url": top.get("url", ""),
            },
        }
    except Exception as exc:
        return {"schema_version": 1, "status": "unavailable", "error": type(exc).__name__, "track": None}
