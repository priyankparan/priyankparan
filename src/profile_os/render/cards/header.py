"""Monochrome scholarly field-notebook serif typing masthead card."""

from __future__ import annotations

from ...model import Profile, Theme
from ..svg import esc, svg_text, truncate

SERIF_STACK = "Georgia,'Times New Roman',Garamond,Baskerville,serif"


def render_header_card(
    profile: Profile,
    theme: Theme,
    *,
    variant: str = "dark",
    motion: str = "auto",
) -> str:
    """Render a calm, scholarly monochrome serif typing header with ornamental dividers."""
    w, h = 900, 168
    pal = theme.palette(variant)
    mono = theme.font_mono
    idn = profile.identity

    kicker = f"FIELD NOTEBOOK  ·  {idn.tagline}  ·  @{idn.username.upper()}"
    display_title = idn.headline or idn.display_name
    typing_line = truncate(
        profile.about_short or "Building embedded and security hardware from schematic to firmware.",
        120,
    )
    footer_line = f"INSTRUMENTS  ·  {idn.stack.upper()}"

    # Estimate centered epigraph span (~6.35px avg per char at 13px italic Georgia)
    est_w = min(800, max(260, int(round(len(typing_line) * 6.35))))
    start_x = int(round((w - est_w) / 2))
    end_x = start_x + est_w + 5

    is_dark = variant != "light"

    # Pure CSS clip-path typing reveal + synced caret travel (zero JavaScript, respects prefers-reduced-motion)
    if motion == "reduced":
        anim_css = (
            f".type-clip{{width:{est_w + 16}px;}}"
            ".caret{opacity:0;}"
        )
    else:
        anim_css = (
            "@keyframes reveal{"
            "0%,6%{width:0px}"
            f"48%,86%{{width:{est_w + 16}px}}"
            "95%,100%{width:0px}"
            "}"
            "@keyframes caret-move{"
            f"0%,6%{{transform:translateX({start_x}px)}}"
            f"48%,86%{{transform:translateX({end_x}px)}}"
            f"95%,100%{{transform:translateX({start_x}px)}}"
            "}"
            "@keyframes caret-blink{0%,49%{opacity:1}50%,100%{opacity:0}}"
            ".type-clip{animation:reveal 10s steps(56,end) infinite}"
            ".caret-track{animation:caret-move 10s steps(56,end) infinite}"
            ".caret{animation:caret-blink 0.9s steps(1,end) infinite}"
            "@media (prefers-reduced-motion: reduce){"
            f".type-clip{{animation:none;width:{est_w + 16}px}}"
            ".caret-track{animation:none}"
            ".caret{animation:none;opacity:0}"
            "}"
        )

    crt_css = ""
    if is_dark:
        crt_css = (
            ".crt-title{filter:drop-shadow(0 0 4px rgba(57,255,20,0.42)) drop-shadow(0 0 10px rgba(57,255,20,0.18))}"
            ".crt-text{filter:drop-shadow(0 0 3px rgba(57,255,20,0.34)) drop-shadow(0 0 7px rgba(57,255,20,0.14))}"
            ".crt-accent{filter:drop-shadow(0 0 3px rgba(57,255,20,0.48))}"
            ".crt-scanlines{pointer-events:none}"
        )
        if motion != "reduced":
            crt_css += (
                "@keyframes crt-glow-flicker{"
                "0%,41%,43%,45%,83%,85%,100%{filter:drop-shadow(0 0 4px rgba(57,255,20,0.42)) drop-shadow(0 0 10px rgba(57,255,20,0.18));opacity:1}"
                "42%{filter:drop-shadow(0 0 2px rgba(57,255,20,0.22)) drop-shadow(0 0 5px rgba(57,255,20,0.08));opacity:0.95}"
                "44%{filter:drop-shadow(0 0 5px rgba(57,255,20,0.52)) drop-shadow(0 0 12px rgba(57,255,20,0.24));opacity:1}"
                "84%{filter:drop-shadow(0 0 2.5px rgba(57,255,20,0.26)) drop-shadow(0 0 6px rgba(57,255,20,0.10));opacity:0.96}"
                "}"
                "@keyframes crt-glow-flicker-soft{"
                "0%,41%,43%,83%,85%,100%{filter:drop-shadow(0 0 3px rgba(57,255,20,0.34)) drop-shadow(0 0 7px rgba(57,255,20,0.14));opacity:1}"
                "42%{filter:drop-shadow(0 0 1.5px rgba(57,255,20,0.18)) drop-shadow(0 0 4px rgba(57,255,20,0.06));opacity:0.94}"
                "84%{filter:drop-shadow(0 0 2px rgba(57,255,20,0.22)) drop-shadow(0 0 5px rgba(57,255,20,0.08));opacity:0.96}"
                "}"
                ".crt-title,.crt-accent{animation:crt-glow-flicker 9s linear infinite}"
                ".crt-text{animation:crt-glow-flicker-soft 9s linear infinite}"
                "@media (prefers-reduced-motion: reduce){"
                ".crt-title,.crt-text,.crt-accent{animation:none}"
                "}"
            )

    # Double hairline notebook frame with subtle green-phosphor inner rim in dark CRT mode
    inner_stroke = "#39ff14" if is_dark else pal.border
    inner_opacity = "0.16" if is_dark else "0.45"
    frame = (
        f'<rect width="{w}" height="{h}" rx="6" fill="{pal.bg}"/>'
        f'<rect x="6.5" y="6.5" width="{w - 13}" height="{h - 13}" rx="4" fill="none" stroke="{pal.border}" stroke-width="1"/>'
        f'<rect x="11.5" y="11.5" width="{w - 23}" height="{h - 23}" rx="2" fill="none" stroke="{inner_stroke}" stroke-opacity="{inner_opacity}" stroke-width="0.75"/>'
    )

    # Thin ornamental rule with center diamond
    rule_y = 128
    accent_cls = ' class="crt-accent"' if is_dark else ""
    ornament = (
        f'<line x1="160" y1="{rule_y}" x2="432" y2="{rule_y}" stroke="{pal.border}" stroke-width="1"/>'
        f'<g{accent_cls}>'
        f'<polygon points="450,{rule_y - 4.5} 455.5,{rule_y} 450,{rule_y + 4.5} 444.5,{rule_y}" '
        f'fill="none" stroke="{pal.accent}" stroke-width="1.1"/>'
        f'<circle cx="450" cy="{rule_y}" r="1.4" fill="{pal.accent}"/>'
        "</g>"
        f'<line x1="468" y1="{rule_y}" x2="740" y2="{rule_y}" stroke="{pal.border}" stroke-width="1"/>'
    )

    title_extra = 'class="crt-title"' if is_dark else ""
    text_extra = 'class="crt-text"' if is_dark else ""
    epigraph_extra = 'font-style="italic" class="crt-text"' if is_dark else 'font-style="italic"'
    caret_cls = "caret crt-accent" if is_dark else "caret"

    body_parts = [
        frame,
        svg_text(
            w / 2,
            35,
            kicker,
            fill=pal.muted,
            font=mono,
            size=10,
            weight=600,
            anchor="middle",
            letter_spacing="2.4",
            extra=text_extra,
        ),
        svg_text(
            w / 2,
            74,
            display_title,
            fill=pal.text,
            font=SERIF_STACK,
            size=29,
            weight=400,
            anchor="middle",
            letter_spacing="0.8",
            extra=title_extra,
        ),
        # Animated serif typing epigraph inside clipPath
        '<g clip-path="url(#typing-mask)">'
        + svg_text(
            w / 2,
            106,
            typing_line,
            fill=pal.accent2,
            font=SERIF_STACK,
            size=13,
            anchor="middle",
            extra=epigraph_extra,
        )
        + "</g>",
        # Subtle serif blinking cursor traveling directly with the typing reveal
        f'<g class="caret-track" transform="translate({end_x},0)">'
        f'<rect class="{caret_cls}" x="0" y="94" width="1.5" height="15" fill="{pal.accent}"/>'
        "</g>",
        ornament,
        svg_text(
            w / 2,
            148,
            footer_line,
            fill=pal.muted,
            font=mono,
            size=9,
            anchor="middle",
            letter_spacing="2.0",
            extra=text_extra,
        ),
    ]

    defs_parts = [
        '<clipPath id="typing-mask">'
        f'<rect class="type-clip" x="{max(24, start_x - 8)}" y="86" width="{est_w + 16}" height="30"/>'
        "</clipPath>"
    ]
    if is_dark:
        defs_parts.append(
            '<pattern id="crt-scanlines" width="4" height="3" patternUnits="userSpaceOnUse">'
            '<rect width="4" height="1" y="0" fill="#000000" fill-opacity="0.26"/>'
            '<rect width="4" height="1" y="2" fill="#39ff14" fill-opacity="0.03"/>'
            "</pattern>"
        )
        body_parts.append(
            f'<rect class="crt-scanlines" x="6.5" y="6.5" width="{w - 13}" height="{h - 13}" '
            'rx="4" fill="url(#crt-scanlines)"/>'
        )
        inner_markup = f'<g class="crt-screen">{"".join(body_parts)}</g>'
    else:
        inner_markup = "".join(body_parts)

    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-label="{esc(display_title)} — {esc(typing_line)}">'
        f"<title>{esc(display_title)} field-notebook header</title>"
        f"<defs>{''.join(defs_parts)}</defs>"
        f"<style>{anim_css}{crt_css}</style>"
        f"{inner_markup}</svg>"
    )
