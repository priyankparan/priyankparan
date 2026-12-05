"""Language distribution stacked bar and legend SVG card."""

from __future__ import annotations

from ...model import Profile, Theme
from ..svg import card_shell, svg_text

LANG_COLORS = {
    "C": "#5eead4",
    "Python": "#7dd3fc",
    "Shell": "#86efac",
    "C++": "#f9a8d4",
    "Verilog": "#fcd34d",
    "SystemVerilog": "#fbbf24",
    "CSS": "#c4b5fd",
    "HTML": "#fda4af",
    "Makefile": "#94a3b8",
    "Rust": "#fdba74",
    "TypeScript": "#60a5fa",
    "JavaScript": "#fde047",
}


def render_languages_card(profile: Profile, theme: Theme, *, variant: str = "dark") -> str:
    w, h = 900, 184
    pal = theme.palette(variant)
    font = theme.font_mono

    langs = sorted(profile.stats.languages.items(), key=lambda kv: (-kv[1], kv[0]))[:8]
    total = max(sum(v for _, v in langs), 1)
    fallback_cycle = [pal.accent, pal.accent2, pal.accent3, pal.text, pal.muted]

    s: list[str] = []
    s.append(svg_text(28, 40, "LANGUAGE FOOTPRINT", fill=pal.accent, font=font, size=13, weight=700, letter_spacing="2.5"))
    s.append(svg_text(w - 28, 40, f"{len(langs)} LANGUAGES · {total // 1024} KB", fill=pal.muted, font=font, size=11, anchor="end"))
    s.append(f'<line x1="28" x2="{w - 28}" y1="52" y2="52" stroke="{pal.border}"/>')

    bar_x, bar_y, bar_w, bar_h = 28, 68, w - 56, 16
    s.append(f'<rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="4" fill="{pal.track}"/>')

    cur_x = float(bar_x)
    segments: list[tuple[str, int, float, str]] = []
    for idx, (name, byte_count) in enumerate(langs):
        pct = (byte_count / total) * 100.0
        col = LANG_COLORS.get(name, fallback_cycle[idx % len(fallback_cycle)])
        if variant == "light" and name in ("C", "Python", "Shell", "C++"):
            # Deepen bright phosphor colors for light-mode contrast
            col = {
                "C": "#0d7d72",
                "Python": "#0369a1",
                "Shell": "#15803d",
                "C++": "#be185d",
            }[name]
        seg_w = max(3.0, (byte_count / total) * bar_w)
        if cur_x + seg_w > bar_x + bar_w:
            seg_w = max(0.0, bar_x + bar_w - cur_x)
        if seg_w > 0:
            s.append(f'<rect x="{cur_x:.1f}" y="{bar_y}" width="{seg_w:.1f}" height="{bar_h}" fill="{col}"/>')
        cur_x += seg_w
        segments.append((name, byte_count, pct, col))

    # 4-column x 2-row crisp legend
    for idx, (name, byte_count, pct, col) in enumerate(segments):
        c_idx = idx % 4
        r_idx = idx // 4
        lx = 28 + c_idx * 214
        ly = 114 + r_idx * 30
        s.append(f'<rect x="{lx}" y="{ly - 9}" width="9" height="9" rx="2" fill="{col}"/>')
        s.append(svg_text(lx + 16, ly, name, fill=pal.text, font=font, size=12, weight=700))
        s.append(svg_text(lx + 16, ly + 13, f"{pct:.1f}% · {max(1, byte_count // 1024)} KB", fill=pal.muted, font=font, size=10))

    return card_shell(
        w,
        h,
        title=f"{profile.identity.username} top languages",
        aria_label=f"Top programming languages for {profile.identity.username}",
        theme=theme,
        variant=variant,
        body="".join(s),
    )
