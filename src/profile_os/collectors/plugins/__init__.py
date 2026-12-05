"""Opt-in isolated plugins."""

from .lastfm import collect as collect_lastfm
from .wakatime import collect as collect_wakatime

__all__ = ["collect_wakatime", "collect_lastfm"]
