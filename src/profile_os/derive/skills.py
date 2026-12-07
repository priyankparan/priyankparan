"""Pure derivation of primary programming languages and engineering tools for the skills badge row."""

from __future__ import annotations

import re
from dataclasses import dataclass

from ..model import Profile


@dataclass(frozen=True)
class SkillBadge:
    key: str
    label: str
    category: str


_CANONICAL_SKILLS: dict[str, SkillBadge] = {
    "c": SkillBadge("c", "C", "LANG"),
    "python": SkillBadge("python", "Python", "LANG"),
    "py": SkillBadge("python", "Python", "LANG"),
    "c++": SkillBadge("cpp", "C++", "LANG"),
    "cpp": SkillBadge("cpp", "C++", "LANG"),
    "bash": SkillBadge("bash", "Bash", "SHELL"),
    "shell": SkillBadge("bash", "Bash", "SHELL"),
    "sh": SkillBadge("bash", "Bash", "SHELL"),
    "zsh": SkillBadge("bash", "Bash", "SHELL"),
    "verilog": SkillBadge("verilog", "Verilog", "FPGA / RTL"),
    "fpga / verilog": SkillBadge("verilog", "Verilog", "FPGA / RTL"),
    "fpga": SkillBadge("verilog", "Verilog", "FPGA / RTL"),
    "systemverilog": SkillBadge("verilog", "Verilog", "FPGA / RTL"),
    "kicad": SkillBadge("kicad", "KiCad", "PCB / EDA"),
    "esp32": SkillBadge("esp32", "ESP32", "EMBEDDED"),
    "linux": SkillBadge("linux", "Linux", "SYSTEMS"),
    "linux hardening": SkillBadge("linux", "Linux", "SYSTEMS"),
    "arch linux": SkillBadge("linux", "Linux", "SYSTEMS"),
    "gnu octave": SkillBadge("octave", "Octave", "COMPUTE"),
    "octave": SkillBadge("octave", "Octave", "COMPUTE"),
    "javascript": SkillBadge("js", "JavaScript", "LANG"),
    "js": SkillBadge("js", "JavaScript", "LANG"),
    "typescript": SkillBadge("ts", "TypeScript", "LANG"),
    "git": SkillBadge("git", "Git", "VCS"),
}

_SPLIT_RE = re.compile(r"\s*[·,|]\s*")


def _canonicalize_skill(raw: str, *, allow_generic: bool = True) -> SkillBadge | None:
    cleaned = " ".join(str(raw).split()).strip()
    if not cleaned:
        return None
    lower = cleaned.lower()
    if lower in _CANONICAL_SKILLS:
        return _CANONICAL_SKILLS[lower]

    # Match embedded canonical keywords inside concise hardware/software tool labels
    for token, badge in _CANONICAL_SKILLS.items():
        if re.search(rf"(?<![a-z0-9]){re.escape(token)}(?![a-z0-9])", lower):
            return badge

    if not allow_generic:
        return None

    # Skip long descriptive phrases (e.g. "analog and power electronics") as badge labels
    if len(cleaned) > 14 or len(cleaned.split()) > 2:
        return None
    return SkillBadge("generic", cleaned, "TOOL")


def extract_primary_skills(profile: Profile, *, max_items: int = 8) -> tuple[SkillBadge, ...]:
    """Return ordered, deduplicated primary language & tool badges from profile config and repo stats."""
    if max_items <= 0:
        return ()

    candidates: list[tuple[str, bool]] = []
    if profile.identity.stack:
        candidates.extend((item, True) for item in _SPLIT_RE.split(profile.identity.stack))

    ranked_langs = sorted(
        ((name, int(byte_count)) for name, byte_count in profile.stats.languages.items() if int(byte_count) > 0),
        key=lambda item: (-item[1], item[0].lower()),
    )
    candidates.extend((name, True) for name, _ in ranked_langs)

    for area in profile.focus:
        candidates.extend((tag, False) for tag in area.tags)
    for group in profile.skill_groups:
        candidates.extend((item, False) for item in group.items)

    badges: list[SkillBadge] = []
    seen_keys: set[str] = set()
    seen_labels: set[str] = set()
    for raw, allow_generic in candidates:
        badge = _canonicalize_skill(raw, allow_generic=allow_generic)
        if badge is None:
            continue
        dedup_key = badge.label.lower() if badge.key == "generic" else badge.key
        if dedup_key in seen_keys or badge.label.lower() in seen_labels:
            continue
        seen_keys.add(dedup_key)
        seen_labels.add(badge.label.lower())
        badges.append(badge)
        if len(badges) >= max_items:
            break

    return tuple(badges)
