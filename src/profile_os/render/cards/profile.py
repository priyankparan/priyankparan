"""Signature retro-terminal portrait & identity profile card (deterministic, zero timestamps)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ...model import Profile, Theme
from ..portrait import render_portrait_svg
from ..svg import card_shell, fmt_int, svg_text, truncate


def render_profile_card(
    profile: Profile,
    theme: Theme,
    cfg: dict[str, Any],
    root: Path,
    *,
    variant: str = "dark",
    mode_override: str | None = None,
    cache_dir: Path | None = None,
) -> str:
    w, h = 900, 480
    pal = theme.palette(variant)
    font = theme.font_mono
    portrait_cfg = cfg.get("portrait") or {}
    mode = mode_override or portrait_cfg.get("mode", "dot-matrix")
    motion = (cfg.get("theme") or {}).get("motion", "auto")

    s: list[str] = []
    # Portrait panel (left)
    s.append(f'<rect x="24" y="24" width="444" height="304" rx="14" fill="{pal.panel}" stroke="{pal.border}"/>')
    portrait_markup = render_portrait_svg(
        root,
        portrait_cfg,
        pal,
        x0=36,
        y0=36,
        variant=variant,
        mode_override=mode,
        avatar_url=profile.identity.avatar_url,
        cache_dir=cache_dir,
        font_mono=font,
    )
    s.append(f"<g>{portrait_markup}</g>")

    portrait_name = Path(str(portrait_cfg.get("file", "portrait.png"))).name
    if portrait_cfg.get("source") == "avatar":
        portrait_name = "github-avatar"
    s.append(svg_text(36, 354, f"> {portrait_name} // {mode}", fill=pal.muted, font=font, size=11))

    if profile.identity.favorite:
        s.append(svg_text(36, 378, "FAVORITE", fill=pal.accent2, font=font, size=12, weight=700))
        s.append(svg_text(114, 378, profile.identity.favorite, fill=pal.text, font=font, size=12))

    # Level + EXP bar
    exp_ratio = profile.stats.exp_in_level / max(1, profile.stats.exp_per_level)
    filled_blocks = round(exp_ratio * 10)
    s.append(svg_text(36, 404, f"LV.{profile.stats.level}", fill=pal.accent, font=font, size=12, weight=700))
    bars = "".join(
        f'<rect x="{96 + i * 11}" y="394" width="9" height="11" fill="{pal.accent2 if i < filled_blocks else pal.track}"/>'
        for i in range(10)
    )
    s.append(f'<g shape-rendering="crispEdges">{bars}</g>')
    s.append(
        svg_text(
            216,
            404,
            f"{profile.stats.exp_in_level}/{profile.stats.exp_per_level} EXP",
            fill=pal.muted,
            font=font,
            size=11,
        )
    )

    # Compact focus tags strip at bottom-left
    focus_line = " · ".join(f.name for f in profile.focus[:4])
    s.append(svg_text(36, 434, "FOCUS", fill=pal.accent, font=font, size=11, weight=700))
    s.append(svg_text(36, 452, truncate(focus_line, 56), fill=pal.muted, font=font, size=11))

    # Right column: identity header
    x = 496
    glow_attr = 'filter="url(#glow)"' if variant == "dark" else ""
    s.append(
        svg_text(
            x,
            56,
            profile.identity.username,
            fill=pal.accent,
            font=font,
            size=24,
            weight=800,
            letter_spacing="1",
            extra=glow_attr,
        )
    )
    s.append(
        svg_text(
            x,
            78,
            f"// {profile.identity.tagline}",
            fill=pal.accent2,
            font=font,
            size=11,
            letter_spacing="2.5",
        )
    )
    s.append(
        f'<line x1="{x}" x2="{w - 24}" y1="94" y2="94" stroke="{pal.accent}" stroke-opacity=".35" stroke-dasharray="2 4"/>'
    )

    status_text = truncate(profile.status.display_text or "Online", 32)
    rows = [
        ("OS", truncate(profile.identity.os_label, 34)),
        ("CLASS", truncate(profile.identity.role_class, 34)),
        ("STACK", truncate(profile.identity.stack, 38)),
        ("EDITOR", truncate(profile.identity.editor, 34)),
        ("COMMITS", f"{fmt_int(profile.stats.contributions)} / 365d"),
        ("REPOS", f"{profile.stats.repos} · {profile.stats.stars} stars · {profile.stats.followers} followers"),
        ("STREAK", f"{profile.stats.current_streak}d now · {profile.stats.longest_streak}d best"),
        ("STATUS", status_text),
    ]
    for i, (label, val) in enumerate(rows):
        y = 120 + i * 22
        s.append(svg_text(x, y, label, fill=pal.accent2, font=font, size=12, weight=700))
        s.append(svg_text(x + 84, y, val, fill=pal.text, font=font, size=12))

    # Blinking terminal cursor after STATUS (respects prefers-reduced-motion)
    cursor_x = min(w - 36, int(x + 84 + len(status_text) * 7.4 + 6))
    cursor_y = 120 + (len(rows) - 1) * 22 - 11
    s.append(f'<rect class="cursor-blink" x="{cursor_x}" y="{cursor_y}" width="8" height="13" fill="{pal.accent}"/>')

    # Ability bars section
    s.append(svg_text(x, 314, "ABILITY", fill=pal.accent, font=font, size=12, weight=700, letter_spacing="3"))
    s.append(
        f'<line x1="{x + 86}" x2="{w - 24}" y1="310" y2="310" stroke="{pal.accent}" stroke-opacity=".28" stroke-dasharray="2 4"/>'
    )
    s.append('<g shape-rendering="crispEdges">')
    for j, skill in enumerate(profile.skills[:6]):
        y = 338 + j * 21
        lit = round(skill.score / 5)
        label = skill.name.lower().replace(" / ", "/")[:9]
        s.append(svg_text(x, y, label, fill=pal.text, font=font, size=12))
        seg = "".join(
            f'<rect x="{x + 84 + i * 9}" y="{y - 10}" width="7" height="11" fill="{pal.accent if i < lit else pal.track}"/>'
            for i in range(20)
        )
        s.append(seg)
        s.append(svg_text(x + 84 + 20 * 9 + 8, y, f"{skill.score}%", fill=pal.muted, font=font, size=12))
    s.append("</g>")

    # Quiet deterministic footer tag (theme + mode, NO timestamp!)
    s.append(
        svg_text(
            w - 34,
            h - 16,
            f"profile-os · {theme.name} · {variant}",
            fill=pal.muted,
            font=font,
            size=10,
            anchor="end",
        )
    )

    return card_shell(
        w,
        h,
        title=f"{profile.identity.username} retro profile card",
        aria_label=f"Retro profile card for {profile.identity.display_name} (@{profile.identity.username})",
        theme=theme,
        variant=variant,
        body="".join(s),
        motion=motion,
    )
